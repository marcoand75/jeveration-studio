"""The engine manager: shared singleton for UI, API, and CLI. One loaded engine at a time, request log, stats."""
import json
import threading
import time
from pathlib import Path

from . import paths as P
from .engines import GGUFEngine, PyTorchEngine, build_engine


class RequestLog:
    def __init__(self, path, limit=500):
        self.path = Path(path)
        self.limit = limit
        self.rows = []
        self.load()

    def load(self):
        if self.path.exists():
            try:
                self.rows = json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self.rows = []

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.rows[-self.limit:], ensure_ascii=False, indent=1), encoding="utf-8")

    def add(self, kind, status, ms, detail=""):
        self.rows.append({
            "time": time.strftime("%H:%M:%S"),
            "kind": kind,
            "status": status,
            "ms": round(ms) if ms is not None else None,
            "detail": str(detail)[:300],
        })
        self.save()

    def clear(self):
        self.rows = []
        self.save()


class Manager:
    def __init__(self):
        self.engine = None
        self.kind = None
        self.lock = threading.RLock()
        self.log = RequestLog(P.GALLERY_DIR / "requests.json")

    def refresh_paths(self):
        new_path = P.GALLERY_DIR / "requests.json"
        if new_path != self.log.path:
            self.log = RequestLog(new_path)

    # ---- engine lifecycle ------------------------------------------------------------------------------------------------
    def load_engine(self, kind, **kw):
        with self.lock:
            if self.engine is not None:
                self.unload_engine()
            t0 = time.perf_counter()
            self.engine = build_engine(kind, **kw)
            self.kind = kind
            self.log.add("engine", "load", (time.perf_counter() - t0) * 1000, f"{kind} ready on {self.engine.device}")
            return self.engine

    def unload_engine(self):
        with self.lock:
            if self.engine is not None:
                try:
                    self.engine.unload()
                finally:
                    self.engine = None
                    self.kind = None
                self.log.add("engine", "unload", 0, "engine stopped")

    def status(self):
        with self.lock:
            if self.engine is None:
                return {"loaded": False}
            st = self.engine.stats()
            st["loaded"] = True
            st["label"] = self.engine.label
            st["loaded_at"] = getattr(self.engine, "loaded_at", None)
            st["can_t2i"] = self.engine.can_t2i
            st["can_i2i"] = self.engine.can_i2i
            st["can_dense"] = getattr(self.engine, "can_dense", False)
            return st

    def catalog(self):
        """Engines and whether their local files + runtime requirements are complete."""
        out = {}
        try:
            import torch  # noqa: F401
            torch_ok = True
        except ImportError:
            torch_ok = False
        triton_note = ""
        try:
            import triton
            if not getattr(triton, "__file__", None):
                triton_note = "triton is not installable on Windows: needs Linux/WSL"
        except ImportError:
            triton_note = "triton is not installable on Windows: needs Linux/WSL"

        for eng in (PyTorchEngine(), GGUFEngine()):
            miss = P.missing_files(eng.required_files())
            helper_missing = False
            if eng.name == "gguf" and not eng._helper_exe().exists():
                helper_missing = True
                miss = list(miss) + [eng._helper_exe().name]
            note = triton_note if eng.name == "pytorch" else ""
            if not torch_ok:
                note = (note + "; " if note else "") + "PyTorch not installed yet"
            out[eng.name] = {
                "label": eng.label,
                "missing": miss,
                "files_ok": not miss,
                "helper_ok": not helper_missing,
                "usable": (not miss) and torch_ok and (eng.name != "pytorch" or not triton_note),
                "t2i": eng.can_t2i,
                "i2i": eng.can_i2i,
                "dense": getattr(eng, "can_dense", False),
                "note": note,
            }
        return out

    # ---- requests ---------------------------------------------------------------------------------------------------------
    def generate(self, kind, fn, meta_extra=None):
        """Run fn(engine) under the lock, log it, return (result, ms)."""
        with self.lock:
            if self.engine is None:
                raise RuntimeError("no engine loaded: load one from Engine & Setup first")
            t0 = time.perf_counter()
            try:
                out = fn(self.engine)
            except Exception as e:
                self.log.add(kind, "error", (time.perf_counter() - t0) * 1000, f"{e.__class__.__name__}: {str(e)[:200]}")
                raise
            ms = (time.perf_counter() - t0) * 1000
            self.log.add(kind, "ok", ms, meta_extra or "")
            return out, ms


_manager = None


def get_manager():
    global _manager
    if _manager is None:
        _manager = Manager()
    return _manager
