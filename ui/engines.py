"""The two inference engines behind the UI.

PyTorchEngine   the released JeverationPipeline: text-to-image, image-to-image (6 tasks), dense prediction
GGUFEngine      the llama.cpp runner: the quantized Qwen3.5-4B+LoRA backbone (GGUF) + the same PyTorch heads
                and decoder; text-to-image and dense prediction (the GGUF converter has no image-to-image yet)

Both engines load their weights from the local weights/ and models/ folders and expose load()/unload(), a stats()
dict and the request methods. Loading the backbone is where 8 GB of VRAM matter; see the engine notes in the UI.
"""
import gc
import os
import struct
import subprocess
import sys
import threading
import time

import numpy as np
import torch

from . import paths as P


def _env_code():
    """tell the GGUF scripts where the Jeveration inference code is (this repository)"""
    os.environ.setdefault("JEV_CODE", str(P.ROOT))


def gguf_scripts():
    _env_code()
    d = str(P.GGUF_SRC / "scripts")
    if d not in sys.path:
        sys.path.insert(0, d)


def triton_stub():
    """Windows has no triton wheel; flash-linear-attention imports it at module level. The vision tower does not call
    those kernels, so a stub lets transformers' Qwen3_5VisionModel import. Only used for dense prediction."""
    if "triton" in sys.modules:
        return
    try:
        import triton  # noqa: F401
        return
    except ImportError:
        pass
    import inspect
    import types

    def ident(fn=None, **kw):                     # jit / autotune / heuristics: return the function, with arg_names
        if fn is None or not callable(fn):    # called with options: return the decorator
            return lambda f: ident(f)
        if not hasattr(fn, "arg_names"):
            try:
                fn.arg_names = list(inspect.signature(fn).parameters)
            except (TypeError, ValueError):
                fn.arg_names = []
        return fn

    tr = types.ModuleType("triton")
    tr.__version__ = "3.0.0"                       # a parseable stub; the real package is absent on Windows
    tr.jit = ident
    tr.autotune = ident
    tr.heuristics = ident
    tr.Config = lambda *a, **kw: None
    tr.compile = lambda *a, **kw: None
    tr.cdiv = lambda a, b: -(-a // b)
    class _Any:                                   # Autotuner/Heuristics base classes that accept everything
        def __init__(self, *a, **kw):
            pass

        def __call__(self, *a, **kw):
            return None

        def __getattr__(self, name):
            return None

    tl = types.ModuleType("triton.language")
    tl.__getattr__ = lambda name: ident()    # any tl.<dtype> / ...: absent on this stub
    for extra in ("constexpr", "core", "math", "standard", "extra"):
        setattr(tl, extra, _Any())            # tl.core.CONSTEXPR_0 and friends resolve to None
    setattr(tl, "extra", types.ModuleType("triton.language.extra"))
    sys.modules.setdefault("triton.language.extra.libdevice", types.ModuleType("triton.language.extra.libdevice"))
    rt = types.ModuleType("triton.runtime")
    dr = types.ModuleType("triton.runtime.driver")
    au = types.ModuleType("triton.runtime.autotuner")
    au.Autotuner = _Any
    au.Heuristics = _Any
    au.describe = lambda cfg: cfg
    rt.driver, rt.autotuner = dr, au
    tr.language, tr.runtime = tl, rt
    mods = {"triton": tr, "triton.language": tl, "triton.runtime": rt,
            "triton.runtime.driver": dr, "triton.runtime.autotuner": au}
    for n in ("constexpr", "core", "math", "standard", "extra"):
        mods[f"triton.language.{n}"] = types.ModuleType(f"triton.language.{n}")
    sys.modules.update(mods)


def _cuda_cleanup():
    if torch.cuda.is_available():
        torch.cuda.synchronize()
        torch.cuda.empty_cache()
    gc.collect()


def _free_vram():
    if torch.cuda.is_available():
        free, total = torch.cuda.mem_get_info()
        return {"free_gb": free / 2**30, "total_gb": total / 2**30}
    return {"free_gb": None, "total_gb": None}


def _triton_real():
    """the real Triton package (the Windows stub of dense prediction does not count)"""
    try:
        import triton
        return bool(getattr(triton, "__file__", None))
    except ImportError:
        return False


def _resolve_device(device):
    """"auto" (from studio.toml) -> cuda when available, else cpu"""
    if device != "auto":
        return device
    return "cuda" if torch.cuda.is_available() else "cpu"


class EngineError(RuntimeError):
    pass


# -----------------------------------------------------------------------------------------------------------------------------
# the llama.cpp backbone helper (tools/jev-backbone): the protocol of gguf_src/scripts/jev_gguf.py
# -----------------------------------------------------------------------------------------------------------------------------
class GGUFRunner:
    """Runs tools/jev-backbone: n_prefix causal tokens, then n_decision embedding rows read non-causally."""

    def __init__(self, exe, gguf, threads, n_ubatch, device="cpu"):
        env = dict(os.environ)
        if device != "cpu":                     # CUDA build: llama.cpp offloads what fits (local patch of the helper)
            env.setdefault("JEV_N_GPU_LAYERS", "999")
        self.p = subprocess.Popen([str(exe), str(gguf), str(threads), str(n_ubatch)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env,
                                  stderr=open(P.GGUF_SRC / "jev-backbone.log", "w"))
        raw = self.p.stdout.read(4)
        if len(raw) != 4:
            raise EngineError(f"the llama.cpp helper exited at startup (see {P.GGUF_SRC / 'jev-backbone.log'})")
        self.n_embd = struct.unpack("<i", raw)[0]

    def __call__(self, prefix, decision, prefix_embd=None, decision_embd=None):
        prefix = np.asarray(prefix, np.int32).reshape(-1, 4)
        decision = np.asarray(decision, np.int32).reshape(-1, 4)
        rows = [np.asarray(e, np.float32).reshape(-1, self.n_embd) for e in (prefix_embd, decision_embd) if e is not None]
        embd = np.ascontiguousarray(np.concatenate(rows) if rows else np.zeros((0, self.n_embd), np.float32))
        payload = struct.pack("<ii", len(prefix), len(decision)) + prefix.tobytes() + decision.tobytes() + embd.tobytes()
        if self.p.poll() is not None:
            raise EngineError(f"the llama.cpp helper exited (rc {self.p.returncode}), see {P.GGUF_SRC / 'jev-backbone.log'}")
        chunk = 1 << 16                                    # write through the pipe in blocks, whatever its capacity
        try:
            for i in range(0, len(payload), chunk):
                self.p.stdin.write(payload[i:i + chunk])
                self.p.stdin.flush()
        except (BrokenPipeError, OSError) as e:
            rc = self.p.poll()
            raise EngineError(f"write to the helper failed ({e}); helper rc={rc}; entries n1={len(prefix)} n2={len(decision)} "
                              f"embd_rows={embd.shape[0]}; see {P.GGUF_SRC / 'jev-backbone.log'}") from e
        status = struct.unpack("<i", self.p.stdout.read(4))[0]
        if status:
            raise EngineError(f"the llama.cpp helper returned status {status} (see {P.GGUF_SRC / 'jev-backbone.log'})")
        buf = self.p.stdout.read(len(decision) * self.n_embd * 4)
        return np.frombuffer(buf, np.float32).reshape(len(decision), self.n_embd)

    def close(self):
        if self.p.poll() is None:
            self.p.stdin.close()
            self.p.wait()


# -----------------------------------------------------------------------------------------------------------------------------
class BaseEngine:
    name = "?"
    label = "?"
    can_t2i = can_i2i = False

    def __init__(self):
        self.ready = False
        self.device = None
        self.load_seconds = None
        self.loaded_at = None
        self.n_requests = 0
        self.last_ms = None
        self.notes = ""

    def load(self, **kw):
        raise NotImplementedError

    def unload(self):
        raise NotImplementedError

    def stats(self):
        return {"engine": self.name, "ready": self.ready, "device": str(self.device),
                "requests": self.n_requests, "last_ms": self.last_ms, "vram": _free_vram(),
                "load_seconds": self.load_seconds}

    def _mark(self, t0):
        self.n_requests += 1
        self.last_ms = (time.perf_counter() - t0) * 1000


class PyTorchEngine(BaseEngine):
    name = "pytorch"
    label = "PyTorch (released pipeline, full tasks)"
    can_t2i = can_i2i = True
    can_dense = True

    def required_files(self):
        return [("jeveration.pt", P.WEIGHTS_DIR / "jeveration.pt"),
                ("decoder512.pt", P.WEIGHTS_DIR / "decoder512.pt"),
                ("source_decoder512.pt", P.WEIGHTS_DIR / "source_decoder512.pt"),
                ("Qwen3.5-4B backbone", P.BACKBONE_DIR), ("TA-TiTok tokenizer", P.TATITOK_DIR), ("CLIP text tower", P.CLIP_DIR)]

    def load(self, device="cuda", **kw):
        need = self.required_files()
        miss = P.missing_files(need)
        if miss:
            raise EngineError("missing files: " + ", ".join(miss))
        device = _resolve_device(device)
        if not _triton_real():
            raise EngineError("the PyTorch engine needs Triton (flash-linear-attention), which has no Windows wheel: "
                              "use the GGUF engine, or run on Linux/WSL")
        t0 = time.perf_counter()
        from jeveration import JeverationPipeline
        self.pipe = JeverationPipeline(str(P.WEIGHTS_DIR / "jeveration.pt"), decoder=str(P.WEIGHTS_DIR / "decoder512.pt"),
                                       source_decoder=str(P.WEIGHTS_DIR / "source_decoder512.pt"),
                                       backbone=str(P.BACKBONE_DIR), tatitok=str(P.TATITOK_DIR), clip=str(P.CLIP_DIR),
                                       device=device)
        _cuda_cleanup()
        self.device = torch.device(device)
        self.ready = True
        self.load_seconds = time.perf_counter() - t0
        self.loaded_at = time.strftime("%H:%M:%S")

    def unload(self):
        self.pipe = None
        _cuda_cleanup()
        self.ready = False
        self.device = None

    # ---- requests ---------------------------------------------------------------------------------------------------------
    def text_to_image(self, prompts, seed=0, **kw):
        assert self.ready
        t0 = time.perf_counter()
        with torch.no_grad():
            images = self.pipe.text_to_image([prompts], self.pipe.generator(seed))
        self._mark(t0)
        return images[0]

    def image_to_image(self, source, task, caption="", from_photo=False, seed=0, **kw):
        assert self.ready
        from jeveration.images import to_gray
        t0 = time.perf_counter()
        if task == "colorize":
            source = to_gray(source)
        elif from_photo and task in ("hed", "depth"):
            from jeveration.annotators import structure_map
            source = structure_map(source, task, self.device)
        with torch.no_grad():
            images = self.pipe.image_to_image(source[None], task, [caption], 0, self.pipe.generator(seed))
        self._mark(t0)
        return images[0]

    def dense_predict(self, picture, **kw):
        assert self.ready
        t0 = time.perf_counter()
        with torch.no_grad():
            pred = self.pipe.dense_predict(picture[None])
        pred = {t: v[0].cpu().numpy() for t, v in pred.items()}
        self._mark(t0)
        return pred


class GGUFEngine(BaseEngine):
    name = "gguf"
    label = "GGUF (llama.cpp Q4_K_M backbone, t2i + dense)"
    can_t2i = True
    can_i2i = False
    can_dense = True

    def required_files(self):
        return [("jeveration.pt", P.WEIGHTS_DIR / "jeveration.pt"),
                ("decoder512.pt", P.WEIGHTS_DIR / "decoder512.pt"),
                ("GGUF backbone Q4_K_M", P.GGUF_DIR / "jeveration-backbone-Q4_K_M.gguf"),
                ("TA-TiTok tokenizer", P.TATITOK_DIR), ("CLIP text tower", P.CLIP_DIR),
                ("Qwen tokenizer/config", P.BACKBONE_DIR / "config.json")]

    def load(self, device="cuda", threads=os.cpu_count(), gguf=None, **kw):
        need = self.required_files()
        miss = P.missing_files(need)
        if miss:
            raise EngineError("missing files: " + ", ".join(miss))
        exe = P.GGUF_SRC / "tools" / "jev-backbone.exe"
        if not exe.exists():
            raise EngineError(f"missing {exe}: build the helper with build_llama.ps1")
        gguf_scripts()
        from t2i_gguf import DecisionSide                                   # noqa: E402  (the GGUF runner code)
        t0 = time.perf_counter()
        dev = torch.device(_resolve_device(device))
        self.runner = GGUFRunner(exe, gguf or (P.GGUF_DIR / "jeveration-backbone-Q4_K_M.gguf"), threads, 512,
                                 device="gpu" if dev.type == "cuda" else "cpu")   # 512: the 432 dense queries fit one batch
        hidden = self.runner.n_embd
        from jeveration.tokenizer import ImageCodec                        # noqa: E402
        self.side = DecisionSide(hidden).eval()
        lat_mean, lat_std = self.side.load(str(P.WEIGHTS_DIR / "jeveration.pt"))
        self.codec = ImageCodec(str(P.TATITOK_DIR), str(P.CLIP_DIR)).eval()
        self.codec.load_decoder(str(P.WEIGHTS_DIR / "decoder512.pt"))
        if dev.type == "cuda":
            self.side = self.side.to(dev)
            self.codec = self.codec.to(dev)
            cb = self.codec.codebook.float().to(dev).to(torch.float16).float()
        else:
            cb = self.codec.codebook.float().to(torch.float16).float()
        dev_ok = dev if dev.type == "cuda" else torch.device("cpu")
        self.codebook_std = ((cb - lat_mean.float().view(1, -1).to(dev_ok)) / lat_std.float().view(1, -1).to(dev_ok))
        from transformers import AutoTokenizer                              # noqa: E402
        from jeveration.prompts import PromptTokenizer                     # noqa: E402
        self.ptok = PromptTokenizer(AutoTokenizer.from_pretrained(str(P.BACKBONE_DIR)))
        self.device = dev
        self.threads = threads
        self.ready = True
        self.load_seconds = time.perf_counter() - t0
        self.loaded_at = time.strftime("%H:%M:%S")

    def unload(self):
        for attr in ("runner", "side", "codec", "ptok", "dside", "sptok", "visual"):
            if getattr(self, attr, None) is not None:
                setattr(self, attr, None)
        _cuda_cleanup()
        self.ready = False
        self.device = None

    def image_to_image(self, *a, **kw):
        raise EngineError("image-to-image needs the PyTorch engine (the GGUF converter has no i2i yet); "
                          "the PyTorch engine needs Triton, which is not available on Windows")

    def _vision_tower(self):
        """the Qwen vision tower (dense prediction), loaded once, fp32 on the engine's device"""
        if getattr(self, "visual", None) is None:
            triton_stub()                                                   # noqa: E402  (dense: the Qwen vision tower path)
            from dense_gguf import load_vision_tower                        # noqa: E402
            miss = P.missing_files([("vision tower shard", P.BACKBONE_DIR / "model.safetensors-00002-of-00002.safetensors")])
            if miss:
                raise EngineError("dense prediction also needs " + ", ".join(miss))
            self.visual = load_vision_tower(str(P.BACKBONE_DIR))
            if self.device.type == "cuda":
                self.visual = self.visual.to(self.device)
            self.visual.eval()
        return self.visual

    # ---- requests ---------------------------------------------------------------------------------------------------------
    def _logits(self, ids, state, t):
        """t2i_gguf.code_logits, device-aware: the helper takes numpy rows, the heads run on the engine's device"""
        from jev_gguf import embd_entries, text_entries                       # noqa: E402  (helpers of the GGUF scripts)
        side = self.side
        tc = (side.t_mlp(t) + side.h_mlp(torch.zeros_like(t)))[:, None]
        c = side.cond(t)
        tail = side.z_in(state.float()) + side.z_pos + tc                          # [1, 128, hidden]
        p = len(ids) + np.arange(tail.shape[1])                                   # text-like positions after the prompt
        h = self.runner(text_entries(ids), embd_entries(p, p, p), decision_embd=tail[0].to("cpu").numpy())
        h = torch.from_numpy(h.copy())[None].to(self.device)                       # [1, 128, hidden]
        proj, u = side.head(h, state.float(), c)
        return (side.code_head(proj) + side.code_wide(u)).float()

    def text_to_image(self, prompt, seed=0, **kw):
        assert self.ready
        from jeveration.random_state import sample_random_state            # noqa: E402
        t0 = time.perf_counter()
        gen = torch.Generator(device=self.device).manual_seed(seed)
        ids = self.ptok.encode(prompt)
        state, t = sample_random_state(self.side.mask_emb.to(self.device), self.codebook_std, 1, gen)
        state, t = state.to(self.device), t.to(self.device)
        logits = self._logits(ids, state, t)
        probs = torch.softmax(logits, -1)
        codes = torch.multinomial(probs.view(-1, probs.shape[-1]), 1, generator=gen).view(1, -1)
        with torch.no_grad():
            image = self.codec.decode(codes.to(self.device), [prompt])
        from jeveration.images import to_uint8                             # noqa: E402
        self._mark(t0)
        return to_uint8(image)[0]

    def dense_predict(self, picture, **kw):
        assert self.ready
        from dense_gguf import DenseSide                                        # noqa: E402  (the GGUF runner code)
        from jeveration.dense import resize_for_vision, to_predictions         # noqa: E402
        from jeveration.prompts import SourcePromptTokenizer, vision_tokens    # noqa: E402
        import torch.nn.functional as F
        from jev_gguf import embd_entries, text_entries                        # noqa: E402
        t0 = time.perf_counter()
        if getattr(self, "dside", None) is None:
            self.dside = DenseSide(self.runner.n_embd).eval()
            self.dside.load(str(P.WEIGHTS_DIR / "jeveration.pt"))
            self.sptok = SourcePromptTokenizer(self.ptok.tok)
            if self.device.type == "cuda":
                self.dside = self.dside.to(self.device)
        x = resize_for_vision(torch.from_numpy(np.asarray(picture).copy())[None])
        with torch.no_grad():
            vis, grid = vision_tokens(self._vision_tower(), x.to(self.device))
        from jeveration import config as jc
        side = self.dside
        out = {}
        for task in ("seg", "depth", "normal"):
            # dense_gguf.dense_request + dense_hidden, device-aware (the helper takes numpy rows)
            gh, gw = side.grid
            s = len(self.sptok.head_ids)
            row = np.repeat(np.arange(gh), gw)
            col = np.tile(np.arange(gw), gh)
            after_ids = self.sptok.mid_ids + self.sptok.encode(jc.DENSE_INSTRUCTIONS[task], cut=False) + self.sptok.tail_ids
            after = s + max(gh, gw)
            prefix = np.concatenate([text_entries(self.sptok.head_ids, 0),
                                     embd_entries(s, s + row, s + col),
                                     text_entries(after_ids, after)])
            t_q = after + len(after_ids)
            queries = side.dense_queries + side.dense_q_vis(vis[0].to(side.dense_q_vis.weight.device))
            h = self.runner(prefix, embd_entries(t_q, s + row, s + col), prefix_embd=vis[0].to("cpu").numpy(),
                            decision_embd=queries.to("cpu").numpy())
            hq = torch.from_numpy(h.copy())[None].to(self.device)
            with torch.no_grad():
                raw = F.interpolate(side.readout(task, hq).float(), size=picture.shape[:2],
                                    mode="bilinear", align_corners=False)
            out[task] = to_predictions(task, raw)[0].cpu().numpy()
        self._mark(t0)
        return out


def build_engine(kind, **kw):
    engine = {"pytorch": PyTorchEngine, "gguf": GGUFEngine}[kind]()
    engine.load(**kw)
    return engine