"""Jeveration text-to-image with the backbone on llama.cpp (GGUF, e.g. Q4_K_M) and everything else in PyTorch on the CPU.

    prompt -> chat-format token ids ----------------------------\
    random state -> decision-token embeddings (z_in, z_pos, t)  --> jev-backbone (llama.cpp) -> hidden states [128, 2560]
    hidden states -> image head -> code logits -> sample 128 codes -> TA-TiTok 512-px decoder (+ CLIP text) -> PNG

Mirrors JeverationPipeline.text_to_image / Jeveration.decide, minus the PyTorch Qwen backbone.

    python scripts/t2i_gguf.py --prompt "A lone pine tree on a small island in a calm lake at dawn." --seed 0

or from Python (run from the repo root):

    import sys; sys.path.insert(0, "scripts")
    from t2i_gguf import JeverationGGUF
    pipe = JeverationGGUF("jeveration-backbone-Q4_K_M.gguf")
    pipe("A red fox sitting in fresh snow, golden hour.", seed=0).save("fox.png")
"""
import argparse
import os
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from jev_gguf import WORK, Backbone, default_gguf, embd_entries, text_entries   # also puts the Jeveration repo on sys.path
from jeveration import config                               # noqa: E402
from jeveration.heads import CondEmbed, ImageHead, TimeMLP     # noqa: E402
from jeveration.images import to_uint8                         # noqa: E402
from jeveration.prompts import PromptTokenizer                 # noqa: E402
from jeveration.random_state import sample_random_state        # noqa: E402
from jeveration.tokenizer import ImageCodec                    # noqa: E402


class DecisionSide(nn.Module):
    """the parts of the Jeveration checkpoint that live outside the backbone (parameter names as in model.Jeveration)"""

    def __init__(self, hidden):
        super().__init__()
        d, k = config.CODE_DIM, config.CODEBOOK_SIZE
        self.z_in = nn.Linear(d, hidden)
        self.z_pos = nn.Parameter(torch.zeros(config.NUM_CODES, hidden))
        self.mask_emb = nn.Parameter(torch.zeros(d))
        self.t_mlp, self.h_mlp = TimeMLP(hidden), TimeMLP(hidden)
        self.cond = CondEmbed()
        self.head = ImageHead(hidden)
        self.code_head = nn.Linear(d, k)
        self.code_wide = nn.Linear(config.HEAD_WIDTH, k)
        self.requires_grad_(False)

    def load(self, path):
        ck = torch.load(path, map_location="cpu", mmap=True, weights_only=True)   # mmap: the LoRA tensors are never read
        own = dict(self.named_parameters())
        missing = [n for n in own if n not in ck["ema"]]
        assert not missing, f"missing in checkpoint: {missing[:3]}"
        with torch.no_grad():
            for n, p in own.items():
                p.copy_(ck["ema"][n].float())
        return ck["lat_mean"], ck["lat_std"]


@torch.no_grad()
def code_logits(side, backbone, ids, state, t):
    """ONE decision pass (Jeveration.decide + the two code branches) from a given state -> logits [1, 128, K]"""
    tc = (side.t_mlp(t) + side.h_mlp(torch.zeros_like(t)))[:, None]
    c = side.cond(t)
    tail = side.z_in(state.float()) + side.z_pos + tc                          # [1, 128, hidden]
    p = len(ids) + np.arange(tail.shape[1])                                     # text-like positions after the prompt
    h = backbone(text_entries(ids), embd_entries(p, p, p), decision_embd=tail[0].numpy())
    h = torch.from_numpy(h.copy())[None]                                        # [1, 128, hidden]
    proj, u = side.head(h, state.float(), c)
    return (side.code_head(proj) + side.code_wide(u)).float()


def guided_logits(side, backbone, ids, null_ids, state, t, cfg):
    """classifier-free guidance as the paper's correction rounds use it (cfg 1 = off, one pass; else two passes)"""
    cond = code_logits(side, backbone, ids, state, t)
    if cfg == 1.0:
        return cond
    uncond = code_logits(side, backbone, null_ids, state, t)
    return uncond + cfg * (cond - uncond)


def state_from_codes(side, codebook_std, codes, masked, generator, sigma=config.STATE_NOISE):
    """the random state's format with real codes: masked slots -> mask_emb, the others -> their (standardised) code,
    Gaussian noise on all, as random_state.sample_random_state -> (state [1, N, C], masked share t [1])"""
    m = masked.view(1, -1, 1)
    state = torch.where(m, side.mask_emb.view(1, 1, -1).float(), codebook_std[codes])
    state = (1 - sigma ** 2) ** 0.5 * state + sigma * torch.randn(state.shape, generator=generator)
    return state, masked.float().mean(1)


def remask_ratio(step, steps, start=0.5):
    """share of the 128 codes to re-mask before refinement step `step` (1 .. steps-1). Cosine decay from `start`
    (the paper's correction re-masks 50%) towards 0, MaskGIT-style: big fixes first, small touch-ups last."""
    import math
    return start * math.cos(0.5 * math.pi * (step - 1) / max(steps - 1, 1))


@torch.no_grad()
def sample_codes(side, backbone, codebook_std, ids, generator, steps=1, cfg=1.0, null_ids=None, on_step=None):
    """steps = 1: the released single pass (Jeveration.sample_codes). steps > 1: then refine, each round re-masking the
    least confident codes and letting the model redecide them with the confident codes visible in its state."""
    state, t = sample_random_state(side.mask_emb, codebook_std, 1, generator)
    logits = guided_logits(side, backbone, ids, null_ids, state, t, cfg)
    probs = torch.softmax(logits, -1)[0]                                        # [N, K]
    codes = torch.multinomial(probs, 1, generator=generator).view(1, -1)
    if on_step:
        on_step(0, codes, None)
    for s in range(1, steps):
        conf = probs.gather(1, codes.view(-1, 1)).view(-1)                      # q_i(c_i) under the latest pass
        k = max(1, round(remask_ratio(s, steps) * codes.shape[1]))
        masked = torch.zeros(1, codes.shape[1], dtype=torch.bool)
        masked[0, conf.argsort()[:k]] = True                                    # the k least confident
        state, t = state_from_codes(side, codebook_std, codes, masked, generator)
        logits = guided_logits(side, backbone, ids, null_ids, state, t, cfg)
        probs = torch.softmax(logits, -1)[0]
        new = torch.multinomial(probs, 1, generator=generator).view(1, -1)
        codes = torch.where(masked, new, codes)                                 # only masked slots change
        if on_step:
            on_step(s, codes, masked)
    return codes


class JeverationGGUF:
    """Text-to-image with the backbone on llama.cpp. Loads everything once; each call makes one 512 x 512 picture.

        pipe = JeverationGGUF("jeveration-backbone-Q4_K_M.gguf")
        image = pipe("A red fox sitting in fresh snow, golden hour.", seed=0)     # PIL.Image
        image.save("fox.png")
    """

    def __init__(self, gguf=None, threads=None):
        from transformers import AutoTokenizer
        threads = threads or os.cpu_count()
        torch.set_num_threads(threads)
        self.gguf = str(gguf or default_gguf("Q4_K_M"))
        self.backbone = Backbone(self.gguf, threads)
        self.side = DecisionSide(self.backbone.n_embd).eval()
        lat_mean, lat_std = self.side.load(WORK / "jeveration-weights" / "jeveration.pt")
        self.codec = ImageCodec(str(WORK / "tatitok"), str(WORK / "clip")).eval()
        self.codec.load_decoder(str(WORK / "jeveration-weights" / "decoder512.pt"))
        cb = self.codec.codebook.float().to(torch.float16).float()                 # Jeveration.set_codebook
        self.codebook_std = (cb - lat_mean.float().view(1, -1)) / lat_std.float().view(1, -1)
        self.ptok = PromptTokenizer(AutoTokenizer.from_pretrained(str(WORK / "qwen3.5-4b")))
        self.null_ids = self.ptok.encode("")                                      # unconditional prompt for CFG

    def codes(self, prompt, seed=0, steps=1, cfg=1.0, on_step=None):
        """prompt -> 128 TA-TiTok codes [1, 128]"""
        return sample_codes(self.side, self.backbone, self.codebook_std, self.ptok.encode(prompt),
                            torch.Generator().manual_seed(seed), steps=steps, cfg=cfg, null_ids=self.null_ids, on_step=on_step)

    @torch.no_grad()
    def decode(self, codes, prompt):
        """codes -> PIL.Image (512 x 512)"""
        from PIL import Image
        return Image.fromarray(to_uint8(self.codec.decode(codes, [prompt]))[0])

    def __call__(self, prompt, seed=0, steps=1, cfg=1.0):
        return self.decode(self.codes(prompt, seed, steps, cfg), prompt)

    def close(self):
        self.backbone.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt", action="append", default=[], help="repeat for several")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=1, help="images per prompt (seeds seed, seed+1, ...)")
    ap.add_argument("--gguf", default=default_gguf("Q4_K_M"))
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--out", default=str(WORK / "samples"))
    ap.add_argument("--steps", type=int, default=1, help="1 = the released single pass; >1 = refine with re-masking")
    ap.add_argument("--cfg", type=float, default=1.0, help="classifier-free guidance scale (1 = off; costs 2x)")
    ap.add_argument("--save-steps", action="store_true", help="also decode and save the image after every step")
    a = ap.parse_args()
    prompts = a.prompt or ["A lone pine tree on a small island in a calm lake at dawn."]

    t0 = time.time()
    pipe = JeverationGGUF(a.gguf, a.threads)
    print(f"loaded in {time.time() - t0:.0f}s ({Path(a.gguf).name})", flush=True)
    os.makedirs(a.out, exist_ok=True)
    tag = Path(a.gguf).stem.split("-")[-1] + (f"_steps{a.steps}" if a.steps > 1 else "") + (f"_cfg{a.cfg:g}" if a.cfg != 1 else "")
    for pi, prompt in enumerate(prompts):
        for k in range(a.n):
            seed = a.seed + k
            stem = f"p{pi:02d}_s{seed}_{tag}"

            def on_step(s, codes, masked, stem=stem, prompt=prompt):
                info = "" if masked is None else f", re-masked {int(masked.sum())}"
                print(f"  step {s}{info}", flush=True)
                if a.save_steps:
                    pipe.decode(codes, prompt).save(Path(a.out) / f"{stem}_step{s}.png")

            t1 = time.time()
            codes = pipe.codes(prompt, seed, a.steps, a.cfg, on_step)
            t2 = time.time()
            path = Path(a.out) / f"{stem}.png"
            pipe.decode(codes, prompt).save(path)
            print(f"{path}  backbone+head {t2 - t1:.1f}s, decode {time.time() - t2:.1f}s  | {prompt}", flush=True)
    pipe.close()


if __name__ == "__main__":
    main()
