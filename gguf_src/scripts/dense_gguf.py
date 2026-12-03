"""Jeveration dense prediction (13-class segmentation, depth, surface normals) with the backbone on llama.cpp.

    picture -> Qwen3.5 vision tower (PyTorch) -> 432 visual tokens --\
    [chat head][visual tokens][end of vision] instruction [chat tail] --> jev-backbone, prefix causal
    432 spatial queries (learned + projection of their visual token)  --> jev-backbone, non-causal -> task head -> maps

Mirrors JeverationPipeline.dense_predict / Jeveration.dense_states. One backbone pass per task (the instruction differs).

    python scripts/dense_gguf.py --image ../Jeveration/examples/room_1.png
    python scripts/dense_gguf.py --image rgb.png --gt depth_gt.npy        # + depth metrics against ground truth (meters)
"""
import argparse
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

from jev_gguf import WORK, Backbone, default_gguf, embd_entries, text_entries   # also puts the Jeveration repo on sys.path
from jeveration import config                                     # noqa: E402
from jeveration.dense import assemble, depth_view, normal_view, resize_for_vision, seg_view, to_predictions   # noqa: E402
from jeveration.prompts import SourcePromptTokenizer, vision_tokens                                          # noqa: E402


class DenseSide(nn.Module):
    """the dense parts of the Jeveration checkpoint (parameter names as in model.Jeveration)"""

    def __init__(self, hidden):
        super().__init__()
        gh, gw = (s // config.DENSE_CELL for s in config.DENSE_INPUT_HW)
        self.grid = (gh, gw)
        win = 2 * config.DENSE_SUB
        self.dense_queries = nn.Parameter(torch.zeros(gh * gw, hidden))
        self.dense_q_vis = nn.Linear(hidden, hidden)
        self.dense_heads = nn.ModuleDict({t: nn.Sequential(nn.Linear(hidden, config.DENSE_HEAD_WIDTH), nn.SiLU(),
                                                           nn.Linear(config.DENSE_HEAD_WIDTH, win * win * config.DENSE_CHANNELS[t]))
                                          for t in config.DENSE_TASKS})
        self.requires_grad_(False)

    def load(self, path):
        sd = torch.load(path, map_location="cpu", mmap=True, weights_only=True)["ema"]
        own = dict(self.named_parameters())
        with torch.no_grad():
            for n, p in own.items():
                p.copy_(sd[n].float())

    def readout(self, task, hq):
        """[1, gh*gw, hidden] -> raw map [1, C, gh*8, gw*8] (Jeveration.dense_readout)"""
        gh, gw = self.grid
        return assemble(self.dense_heads[task](hq), gh, gw, config.DENSE_SUB, config.DENSE_CHANNELS[task])


def load_vision_tower(qwen_dir):
    """only the Qwen3.5 vision tower (model.visual.*), float32, without the 4B language model"""
    from safetensors import safe_open
    from transformers import AutoConfig
    from transformers.models.qwen3_5.modeling_qwen3_5 import Qwen3_5VisionModel
    import json
    cfg = AutoConfig.from_pretrained(qwen_dir)
    visual = Qwen3_5VisionModel._from_config(cfg.vision_config, dtype=torch.float32)
    idx = json.loads((Path(qwen_dir) / "model.safetensors.index.json").read_text())["weight_map"]
    sd = {}
    for shard in sorted({f for k, f in idx.items() if k.startswith("model.visual.")}):
        with safe_open(str(Path(qwen_dir) / shard), "pt") as f:
            sd.update({k[len("model.visual."):]: f.get_tensor(k).float() for k in f.keys() if k.startswith("model.visual.")})
    missing, unexpected = visual.load_state_dict(sd, strict=False)
    assert not unexpected and all("rotary" in m or "inv_freq" in m for m in missing), (missing[:3], unexpected[:3])
    return visual.eval().requires_grad_(False)


@torch.no_grad()
def dense_request(side, sptok, vis, task):
    """the backbone request for one task: the prefix of prompts.build_prefix + the spatial queries of
    Jeveration.dense_states -> (prefix entries, query entries, prefix embeddings, query embeddings)"""
    gh, gw = side.grid
    s = len(sptok.head_ids)
    row = np.repeat(np.arange(gh), gw)
    col = np.tile(np.arange(gw), gh)
    after_ids = sptok.mid_ids + sptok.encode(config.DENSE_INSTRUCTIONS[task], cut=False) + sptok.tail_ids
    after = s + max(gh, gw)                                                    # next text position after the image
    prefix = np.concatenate([text_entries(sptok.head_ids, 0),
                             embd_entries(s, s + row, s + col),               # image: t = s, (y, x) on the grid
                             text_entries(after_ids, after)])
    t_q = after + len(after_ids)                                               # last prefix position + 1
    queries = side.dense_queries + side.dense_q_vis(vis[0])                     # [gh*gw, hidden]
    return prefix, embd_entries(t_q, s + row, s + col), vis[0].numpy(), queries.numpy()


def dense_hidden(backbone, side, sptok, vis, task):
    """ONE backbone pass for one task -> the queries' final hidden states [1, gh*gw, hidden]"""
    prefix, decision, prefix_embd, decision_embd = dense_request(side, sptok, vis, task)
    h = backbone(prefix, decision, prefix_embd=prefix_embd, decision_embd=decision_embd)
    return torch.from_numpy(h.copy())[None]


def depth_metrics(pred, gt, crop=True):
    """standard NYUv2 depth metrics on valid pixels (0.001 < gt < 10 m), optional Eigen crop"""
    m = (gt > 1e-3) & (gt < 10)
    if crop and gt.shape == (480, 640):
        c = np.zeros_like(m)
        c[45:471, 41:601] = True
        m &= c
    p, g = np.clip(pred[m], 1e-3, 10), gt[m]
    r = np.maximum(p / g, g / p)
    return {"AbsErr": float(np.mean(np.abs(p - g))),      # meters; the "depth error" of the paper's Table 3 (MTAN protocol)
            "AbsRel": float(np.mean(np.abs(p - g) / g)), "RMSE": float(np.sqrt(np.mean((p - g) ** 2))),
            "log10": float(np.mean(np.abs(np.log10(p) - np.log10(g)))),
            "d1": float((r < 1.25).mean()), "d2": float((r < 1.25 ** 2).mean()), "d3": float((r < 1.25 ** 3).mean())}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", action="append", required=True, help="repeat for several")
    ap.add_argument("--gt", action="append", default=[], help="ground-truth depth per --image: .npy in meters, or 16-bit .png in mm")
    ap.add_argument("--tasks", default=",".join(config.DENSE_TASKS))
    ap.add_argument("--gguf", default=default_gguf("Q4_K_M"))
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", default=str(WORK / "dense"))
    a = ap.parse_args()
    tasks = [t for t in a.tasks.split(",") if t]
    torch.set_num_threads(a.threads)

    t0 = time.time()
    backbone = Backbone(a.gguf, a.threads, n_ubatch=512)                      # 432 queries in one non-causal ubatch
    side = DenseSide(backbone.n_embd).eval()
    side.load(WORK / "jeveration-weights" / "jeveration.pt")
    visual = load_vision_tower(WORK / "qwen3.5-4b")
    from transformers import AutoTokenizer
    sptok = SourcePromptTokenizer(AutoTokenizer.from_pretrained(str(WORK / "qwen3.5-4b")))
    print(f"loaded in {time.time() - t0:.0f}s ({Path(a.gguf).name})", flush=True)

    all_metrics = []
    for i, path in enumerate(a.image):
        image = np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
        out = Path(a.out) / Path(path).stem
        out.mkdir(parents=True, exist_ok=True)
        t1 = time.time()
        x = resize_for_vision(torch.from_numpy(image.copy())[None])                    # [1, 576, 768, 3]
        with torch.no_grad():
            vis, grid = vision_tokens(visual, x)
        assert tuple(grid) == side.grid, grid
        msg = [f"vision {time.time() - t1:.1f}s"]
        pred = {}
        for t in tasks:
            t2 = time.time()
            hq = dense_hidden(backbone, side, sptok, vis.float(), t)
            raw = F.interpolate(side.readout(t, hq).float(), size=image.shape[:2], mode="bilinear", align_corners=False)
            pred[t] = to_predictions(t, raw)[0].numpy()
            msg.append(f"{t} {time.time() - t2:.1f}s")
        if "seg" in pred:
            seg = pred["seg"].astype(np.uint8)
            Image.fromarray(seg).save(out / "seg.png")
            Image.fromarray(seg_view(seg, image)).save(out / "seg_color.png")
            msg.append("classes: " + ", ".join(config.NYU13[c] for c in np.unique(seg)))
        if "depth" in pred:
            d = pred["depth"].astype(np.float32)
            np.save(out / "depth.npy", d)
            Image.fromarray(depth_view(d)).save(out / "depth.png")
            msg.append(f"depth {d.min():.2f}-{d.max():.2f} m")
            if i < len(a.gt):
                g = a.gt[i]
                gt = np.load(g) if g.endswith(".npy") else np.asarray(Image.open(g), dtype=np.float32) / 1000.0
                m = depth_metrics(d, gt.astype(np.float32))
                all_metrics.append(m)
                msg.append("  ".join(f"{k} {v:.3f}" for k, v in m.items()))
        if "normal" in pred:
            n = pred["normal"].astype(np.float32)
            np.save(out / "normal.npy", n)
            Image.fromarray(normal_view(n)).save(out / "normal.png")
        print(f"{out}: " + " | ".join(msg), flush=True)

    if len(all_metrics) > 1:
        print("MEAN over", len(all_metrics), "images: " + "  ".join(f"{k} {np.mean([m[k] for m in all_metrics]):.3f}"
                                                              for k in all_metrics[0]))


if __name__ == "__main__":
    main()
