"""The engine manager: what the UI talks to. One loaded engine at a time, a request log, aggregate statistics."""
import json
import threading
import time
import traceback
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
        self.path.write_text(json.dumps(self.rows[-self.limit:], ensure_ascii=False, indent=1), encoding="utf-8")

    def add(self, kind, status, ms, detail=""):
        self.rows.append({"time": time.strftime("%H:%M:%S"), "kind": kind, "status": status,
                          "ms": round(ms) if ms is not None else None, "detail": str(detail)[:300]})
        self.save()


class Manager:
    def __init__(self):
        self.engine = None
        self.kind = None
        self.lock = threading.RLock()
        self.log = RequestLog(P.GALLERY_DIR / "requests.json")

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
        """the engines and whether their local files are complete"""
        out = {}
        triton_note = ""
        if PyTorchEngine.name:
            try:
                import triton  # noqa: F401
            except ImportError:
                triton_note = "triton is not installable on Windows: needs Linux/WSL"
        for eng in (PyTorchEngine(), GGUFEngine()):
            miss = P.missing_files(eng.required_files())
            note = triton_note if eng.name == "pytorch" else ""
            out[eng.name] = {"label": eng.label, "missing": miss, "files_ok": not miss,
                             "usable": not miss and not note, "t2i": eng.can_t2i, "i2i": eng.can_i2i,
                             "dense": getattr(eng, "can_dense", False), "note": note}
        return out

    # ---- requests ---------------------------------------------------------------------------------------------------------
    def generate(self, kind, fn, meta_extra=None):
        """run fn(engine) under the lock, log it, return (result, ms)"""
        with self.lock:
            if self.engine is None:
                raise RuntimeError("no engine loaded: load one from the Engine tab")
            t0 = time.perf_counter()
            try:
                out = fn(self.engine)
            except Exception as e:
                self.log.add(kind, "error", (time.perf_counter() - t0) * 1000, e.__class__.__name__ + ": " + str(e)[:200])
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