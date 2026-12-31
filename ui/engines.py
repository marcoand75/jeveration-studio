"""The two inference engines behind Jeveration Studio.

PyTorchEngine   The released JeverationPipeline: text-to-image, image-to-image (6 tasks), dense prediction.
GGUFEngine      The llama.cpp runner: quantized Qwen3.5-4B+LoRA backbone (GGUF) + PyTorch heads & TA-TiTok decoder;
                text-to-image and dense prediction.

Torch is imported lazily so lightweight launchers and the Setup wizard work even before PyTorch is installed.
"""
import gc
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from . import paths as P

torch = None


def _require_torch():
    global torch
    if torch is None:
        try:
            import torch as _t
            torch = _t
        except ImportError as exc:
            raise EngineError(
                "PyTorch is not installed in this environment yet — run Setup -> Install requirements first"
            ) from exc
    return torch


def _env_code():
    """Tell the GGUF scripts where the Jeveration inference code lives."""
    os.environ.setdefault("JEV_CODE", str(P.ROOT))


def gguf_scripts():
    _env_code()
    d = str(P.GGUF_SRC / "scripts")
    if d not in sys.path:
        sys.path.insert(0, d)


def triton_stub():
    """Windows has no triton wheel; flash-linear-attention imports it at module level.
    The vision tower does not call those kernels, so a stub lets transformers' Qwen3_5VisionModel import.
    """
    if "triton" in sys.modules:
        return
    try:
        import triton  # noqa: F401
        return
    except ImportError:
        pass
    import inspect
    import types

    def ident(fn=None, **kw):
        if fn is None or not callable(fn):
            return lambda f: ident(f)
        if not hasattr(fn, "arg_names"):
            try:
                fn.arg_names = list(inspect.signature(fn).parameters)
            except (TypeError, ValueError):
                fn.arg_names = []
        return fn

    tr = types.ModuleType("triton")
    tr.__version__ = "3.0.0"
    tr.jit = ident
    tr.autotune = ident
    tr.heuristics = ident
    tr.Config = lambda *a, **kw: None
    tr.compile = lambda *a, **kw: None
    tr.cdiv = lambda a, b: -(-a // b)

    class _Any:
        def __init__(self, *a, **kw):
            pass

        def __call__(self, *a, **kw):
            return None

        def __getattr__(self, name):
            return None

    tl = types.ModuleType("triton.language")
    tl.__getattr__ = lambda name: ident()
    for extra in ("constexpr", "core", "math", "standard", "extra"):
        setattr(tl, extra, _Any())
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
    mods = {
        "triton": tr,
        "triton.language": tl,
        "triton.runtime": rt,
        "triton.runtime.driver": dr,
        "triton.runtime.autotuner": au,
    }
    for n in ("constexpr", "core", "math", "standard", "extra"):
        mods[f"triton.language.{n}"] = types.ModuleType(f"triton.language.{n}")
    sys.modules.update(mods)


def _cuda_cleanup():
    if torch is not None and torch.cuda.is_available():
        torch.cuda.synchronize()
        torch.cuda.empty_cache()
    gc.collect()


def _free_vram():
    if torch is not None and torch.cuda.is_available():
        free, total = torch.cuda.mem_get_info()
        return {"free_gb": free / 2**30, "total_gb": total / 2**30}
    return {"free_gb": None, "total_gb": None}


def _triton_real():
    """Return True only when the real Triton package (not the Windows stub) is importable."""
    try:
        import triton
        return bool(getattr(triton, "__file__", None))
    except ImportError:
        return False


def _resolve_device(device):
    if device != "auto":
        return device
    if torch is not None and torch.cuda.is_available():
        return "cuda"
    return "cpu"


def _log_tail(log_path: Path, max_lines: int = 8) -> str:
    try:
        lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-max_lines:])
    except OSError:
        return ""


class EngineError(RuntimeError):
    pass


# -----------------------------------------------------------------------------------------------------------------------------
# llama.cpp backbone helper (gguf_src/tools/jev-backbone)
# -----------------------------------------------------------------------------------------------------------------------------
class GGUFRunner:
    """Runs jev-backbone: n_prefix causal tokens, then n_decision embedding rows read non-causally."""

    def __init__(self, exe, gguf, threads, n_ubatch, device="cpu"):
        env = dict(os.environ)
        if device != "cpu":
            env.setdefault("JEV_N_GPU_LAYERS", "999")
        P.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        self.log_path = P.LOGS_DIR / "jev-backbone.log"
        self._log_file = open(self.log_path, "w", encoding="utf-8", errors="replace")
        popen_kw = {}
        if os.name == "nt":
            popen_kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            self.p = subprocess.Popen(
                [str(exe), str(gguf), str(threads), str(n_ubatch)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=self._log_file,
                env=env,
                **popen_kw,
            )
            raw = self._read_exact(4)
        except Exception:
            self.close()
            raise
        self.n_embd = struct.unpack("<i", raw)[0]

    def _read_exact(self, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = self.p.stdout.read(n - len(buf))
            if not chunk:
                tail = _log_tail(self.log_path)
                rc = self.p.poll()
                hint = f"\n{tail}" if tail else ""
                raise EngineError(
                    f"the llama.cpp helper exited unexpectedly (rc={rc}; log: {self.log_path}){hint}"
                )
            buf.extend(chunk)
        return bytes(buf)

    def __call__(self, prefix, decision, prefix_embd=None, decision_embd=None):
        prefix = np.asarray(prefix, np.int32).reshape(-1, 4)
        decision = np.asarray(decision, np.int32).reshape(-1, 4)
        rows = [np.asarray(e, np.float32).reshape(-1, self.n_embd) for e in (prefix_embd, decision_embd) if e is not None]
        embd = np.ascontiguousarray(np.concatenate(rows) if rows else np.zeros((0, self.n_embd), np.float32))
        payload = struct.pack("<ii", len(prefix), len(decision)) + prefix.tobytes() + decision.tobytes() + embd.tobytes()
        if self.p.poll() is not None:
            tail = _log_tail(self.log_path)
            raise EngineError(f"the llama.cpp helper exited (rc={self.p.returncode}); log: {self.log_path}\n{tail}")
        chunk = 1 << 16
        try:
            for i in range(0, len(payload), chunk):
                self.p.stdin.write(payload[i:i + chunk])
                self.p.stdin.flush()
        except (BrokenPipeError, OSError) as e:
            rc = self.p.poll()
            tail = _log_tail(self.log_path)
            raise EngineError(
                f"write to helper failed ({e}); helper rc={rc}; n1={len(prefix)} n2={len(decision)} "
                f"embd_rows={embd.shape[0]}; log: {self.log_path}\n{tail}"
            ) from e
        status = struct.unpack("<i", self._read_exact(4))[0]
        if status:
            tail = _log_tail(self.log_path)
            raise EngineError(f"the llama.cpp helper returned status {status} (log: {self.log_path})\n{tail}")
        buf = self._read_exact(len(decision) * self.n_embd * 4)
        return np.frombuffer(buf, np.float32).reshape(len(decision), self.n_embd)

    def close(self):
        proc = getattr(self, "p", None)
        if proc is not None:
            try:
                if proc.stdin:
                    try:
                        proc.stdin.close()
                    except OSError:
                        pass
                if proc.poll() is None:
                    try:
                        proc.wait(timeout=3.0)
                    except subprocess.TimeoutExpired:
                        proc.terminate()
                        try:
                            proc.wait(timeout=2.0)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            proc.wait()
            finally:
                self.p = None
        lf = getattr(self, "_log_file", None)
        if lf is not None:
            try:
                lf.close()
            except OSError:
                pass
            self._log_file = None


# -----------------------------------------------------------------------------------------------------------------------------
class BaseEngine:
    name = "?"
    label = "?"
    can_t2i = can_i2i = can_dense = False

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
        return {
            "engine": self.name,
            "ready": self.ready,
            "device": str(self.device),
            "requests": self.n_requests,
            "last_ms": self.last_ms,
            "vram": _free_vram(),
            "load_seconds": self.load_seconds,
        }

    def _mark(self, t0):
        self.n_requests += 1
        self.last_ms = (time.perf_counter() - t0) * 1000


class PyTorchEngine(BaseEngine):
    name = "pytorch"
    label = "PyTorch (released pipeline, full tasks)"
    can_t2i = can_i2i = True
    can_dense = True

    def required_files(self):
        return [
            ("jeveration.pt", P.WEIGHTS_DIR / "jeveration.pt"),
            ("decoder512.pt", P.WEIGHTS_DIR / "decoder512.pt"),
            ("source_decoder512.pt", P.WEIGHTS_DIR / "source_decoder512.pt"),
            ("Qwen3.5-4B backbone", P.BACKBONE_DIR),
            ("TA-TiTok tokenizer", P.TATITOK_DIR),
            ("CLIP text tower", P.CLIP_DIR),
        ]

    def load(self, device="cuda", **kw):
        t = _require_torch()
        need = self.required_files()
        miss = P.missing_files(need)
        if miss:
            raise EngineError("missing files: " + ", ".join(miss))
        device = _resolve_device(device)
        if not _triton_real():
            raise EngineError(
                "the PyTorch engine needs Triton (flash-linear-attention), which has no Windows wheel: "
                "use the GGUF engine, or run on Linux/WSL"
            )
        t0 = time.perf_counter()
        from jeveration import JeverationPipeline
        self.pipe = JeverationPipeline(
            str(P.WEIGHTS_DIR / "jeveration.pt"),
            decoder=str(P.WEIGHTS_DIR / "decoder512.pt"),
            source_decoder=str(P.WEIGHTS_DIR / "source_decoder512.pt"),
            backbone=str(P.BACKBONE_DIR),
            tatitok=str(P.TATITOK_DIR),
            clip=str(P.CLIP_DIR),
            device=device,
        )
        _cuda_cleanup()
        self.device = t.device(device)
        self.ready = True
        self.load_seconds = time.perf_counter() - t0
        self.loaded_at = time.strftime("%H:%M:%S")

    def unload(self):
        self.pipe = None
        _cuda_cleanup()
        self.ready = False
        self.device = None

    def text_to_image(self, prompts, seed=0, **kw):
        assert self.ready
        t = _require_torch()
        t0 = time.perf_counter()
        with t.no_grad():
            images = self.pipe.text_to_image([prompts], self.pipe.generator(seed))
        self._mark(t0)
        return images[0]

    def image_to_image(self, source, task, caption="", from_photo=False, seed=0, **kw):
        assert self.ready
        t = _require_torch()
        from jeveration.images import to_gray
        t0 = time.perf_counter()
        if task == "colorize":
            source = to_gray(source)
        elif from_photo and task in ("hed", "depth"):
            from jeveration.annotators import structure_map
            source = structure_map(source, task, self.device)
        with t.no_grad():
            images = self.pipe.image_to_image(source[None], task, [caption], 0, self.pipe.generator(seed))
        self._mark(t0)
        return images[0]

    def dense_predict(self, picture, tasks=None, **kw):
        assert self.ready
        t = _require_torch()
        from jeveration import config as jc
        use_tasks = tuple(tasks) if tasks else jc.DENSE_TASKS
        t0 = time.perf_counter()
        with t.no_grad():
            pred = self.pipe.dense_predict(picture[None], tasks=use_tasks)
        pred = {k: v[0].cpu().numpy() for k, v in pred.items()}
        self._mark(t0)
        return pred


class GGUFEngine(BaseEngine):
    name = "gguf"
    label = "GGUF (llama.cpp Q4_K_M backbone, t2i + dense)"
    can_t2i = True
    can_i2i = False
    can_dense = True

    def required_files(self):
        return [
            ("jeveration.pt", P.WEIGHTS_DIR / "jeveration.pt"),
            ("decoder512.pt", P.WEIGHTS_DIR / "decoder512.pt"),
            ("GGUF backbone Q4_K_M", P.GGUF_DIR / "jeveration-backbone-Q4_K_M.gguf"),
            ("TA-TiTok tokenizer", P.TATITOK_DIR),
            ("CLIP text tower", P.CLIP_DIR),
            ("Qwen tokenizer/config", P.BACKBONE_DIR / "config.json"),
        ]

    def _helper_exe(self) -> Path:
        name = "jev-backbone.exe" if os.name == "nt" else "jev-backbone"
        return P.GGUF_SRC / "tools" / name

    def load(self, device="cuda", threads=None, gguf=None, **kw):
        t = _require_torch()
        threads = int(threads or os.cpu_count() or 8)
        need = self.required_files()
        miss = P.missing_files(need)
        if miss:
            raise EngineError("missing files: " + ", ".join(miss))
        exe = self._helper_exe()
        if not exe.exists():
            hint = "pwsh gguf_src/tools/build_helper.ps1 -Cuda" if os.name == "nt" else "bash gguf_src/tools/build_helper.sh"
            raise EngineError(f"missing {exe}: run Setup -> Build llama.cpp (or `{hint}`)")
        gguf_scripts()
        from t2i_gguf import DecisionSide
        t0 = time.perf_counter()
        dev = t.device(_resolve_device(device))
        self.runner = GGUFRunner(
            exe,
            gguf or (P.GGUF_DIR / "jeveration-backbone-Q4_K_M.gguf"),
            threads,
            512,
            device="gpu" if dev.type == "cuda" else "cpu",
        )
        try:
            hidden = self.runner.n_embd
            from jeveration.tokenizer import ImageCodec
            self.side = DecisionSide(hidden).eval()
            lat_mean, lat_std = self.side.load(str(P.WEIGHTS_DIR / "jeveration.pt"))
            self.codec = ImageCodec(str(P.TATITOK_DIR), str(P.CLIP_DIR)).eval()
            self.codec.load_decoder(str(P.WEIGHTS_DIR / "decoder512.pt"))
            if dev.type == "cuda":
                self.side = self.side.to(dev)
                self.codec = self.codec.to(dev)
                cb = self.codec.codebook.float().to(dev).to(t.float16).float()
            else:
                cb = self.codec.codebook.float().to(t.float16).float()
            dev_ok = dev if dev.type == "cuda" else t.device("cpu")
            self.codebook_std = (cb - lat_mean.float().view(1, -1).to(dev_ok)) / lat_std.float().view(1, -1).to(dev_ok)
            from transformers import AutoTokenizer
            from jeveration.prompts import PromptTokenizer
            self.ptok = PromptTokenizer(AutoTokenizer.from_pretrained(str(P.BACKBONE_DIR)))
        except Exception:
            self.unload()
            raise
        self.device = dev
        self.threads = threads
        self.ready = True
        self.load_seconds = time.perf_counter() - t0
        self.loaded_at = time.strftime("%H:%M:%S")

    def unload(self):
        runner = getattr(self, "runner", None)
        if runner is not None:
            try:
                runner.close()
            finally:
                self.runner = None
        for attr in ("side", "codec", "ptok", "dside", "sptok", "visual"):
            if getattr(self, attr, None) is not None:
                setattr(self, attr, None)
        _cuda_cleanup()
        self.ready = False
        self.device = None

    def image_to_image(self, *a, **kw):
        raise EngineError(
            "image-to-image needs the PyTorch engine (the GGUF converter has no i2i yet); "
            "the PyTorch engine needs Triton, which is not available on Windows"
        )

    def _vision_tower(self):
        """Qwen vision tower (dense prediction), loaded once, fp32 on the engine's device."""
        if getattr(self, "visual", None) is None:
            triton_stub()
            from dense_gguf import load_vision_tower
            miss = P.missing_files([
                ("vision tower shard", P.BACKBONE_DIR / "model.safetensors-00002-of-00002.safetensors")
            ])
            if miss:
                raise EngineError("dense prediction also needs " + ", ".join(miss))
            self.visual = load_vision_tower(str(P.BACKBONE_DIR))
            if self.device.type == "cuda":
                self.visual = self.visual.to(self.device)
            self.visual.eval()
        return self.visual

    def _logits(self, ids, state, t_mask):
        t = _require_torch()
        from jev_gguf import embd_entries, text_entries
        side = self.side
        with t.no_grad():
            tc = (side.t_mlp(t_mask) + side.h_mlp(t.zeros_like(t_mask)))[:, None]
            c = side.cond(t_mask)
            tail = side.z_in(state.float()) + side.z_pos + tc
            p = len(ids) + np.arange(tail.shape[1])
            h = self.runner(text_entries(ids), embd_entries(p, p, p), decision_embd=tail[0].to("cpu").numpy())
            h = t.from_numpy(h.copy())[None].to(self.device)
            proj, u = side.head(h, state.float(), c)
            return (side.code_head(proj) + side.code_wide(u)).float()

    def text_to_image(self, prompt, seed=0, **kw):
        assert self.ready
        t = _require_torch()
        from jeveration.images import to_uint8
        from jeveration.random_state import sample_random_state
        t0 = time.perf_counter()
        with t.no_grad():
            gen = t.Generator(device=self.device).manual_seed(seed)
            ids = self.ptok.encode(prompt)
            state, t_mask = sample_random_state(self.side.mask_emb.to(self.device), self.codebook_std, 1, gen)
            state, t_mask = state.to(self.device), t_mask.to(self.device)
            logits = self._logits(ids, state, t_mask)
            probs = t.softmax(logits, -1)
            codes = t.multinomial(probs.view(-1, probs.shape[-1]), 1, generator=gen).view(1, -1)
            image = self.codec.decode(codes.to(self.device), [prompt])
            arr = to_uint8(image)[0]
        self._mark(t0)
        return arr

    def dense_predict(self, picture, tasks=None, **kw):
        assert self.ready
        t = _require_torch()
        import torch.nn.functional as F
        from dense_gguf import DenseSide
        from jeveration import config as jc
        from jeveration.dense import resize_for_vision, to_predictions
        from jeveration.prompts import SourcePromptTokenizer, vision_tokens
        from jev_gguf import embd_entries, text_entries

        use_tasks = tuple(tasks) if tasks else jc.DENSE_TASKS
        t0 = time.perf_counter()
        if getattr(self, "dside", None) is None:
            self.dside = DenseSide(self.runner.n_embd).eval()
            self.dside.load(str(P.WEIGHTS_DIR / "jeveration.pt"))
            self.sptok = SourcePromptTokenizer(self.ptok.tok)
            if self.device.type == "cuda":
                self.dside = self.dside.to(self.device)
        x = resize_for_vision(t.from_numpy(np.asarray(picture).copy())[None])
        with t.no_grad():
            vis, _grid = vision_tokens(self._vision_tower(), x.to(self.device))
        side = self.dside
        out = {}
        for task in use_tasks:
            gh, gw = side.grid
            s = len(self.sptok.head_ids)
            row = np.repeat(np.arange(gh), gw)
            col = np.tile(np.arange(gw), gh)
            after_ids = (
                self.sptok.mid_ids
                + self.sptok.encode(jc.DENSE_INSTRUCTIONS[task], cut=False)
                + self.sptok.tail_ids
            )
            after = s + max(gh, gw)
            prefix = np.concatenate([
                text_entries(self.sptok.head_ids, 0),
                embd_entries(s, s + row, s + col),
                text_entries(after_ids, after),
            ])
            t_q = after + len(after_ids)
            with t.no_grad():
                queries = side.dense_queries + side.dense_q_vis(vis[0].to(side.dense_q_vis.weight.device))
                h = self.runner(
                    prefix,
                    embd_entries(t_q, s + row, s + col),
                    prefix_embd=vis[0].to("cpu").numpy(),
                    decision_embd=queries.to("cpu").numpy(),
                )
                hq = t.from_numpy(h.copy())[None].to(self.device)
                raw = F.interpolate(
                    side.readout(task, hq).float(),
                    size=picture.shape[:2],
                    mode="bilinear",
                    align_corners=False,
                )
                out[task] = to_predictions(task, raw)[0].cpu().numpy()
        self._mark(t0)
        return out


def build_engine(kind, **kw):
    engine = {"pytorch": PyTorchEngine, "gguf": GGUFEngine}[kind]()
    engine.load(**kw)
    return engine
