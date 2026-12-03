"""Shared pieces for running Jeveration with the backbone on llama.cpp (tools/jev-backbone)."""
import os
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parent.parent                  # the repo root (scripts/ is in it)


def _code_dir():
    """the Jeveration inference code (github.com/Carol-lyh/Jeveration): $JEV_CODE, else ./Jeveration (setup.sh puts it
    there), else ../Jeveration"""
    for d in (os.environ.get("JEV_CODE"), WORK / "Jeveration", WORK.parent / "Jeveration"):
        if d and (Path(d) / "jeveration" / "config.py").exists():
            return Path(d)
    raise SystemExit("Jeveration code not found: run ./setup.sh, or set JEV_CODE to a clone of github.com/Carol-lyh/Jeveration")


REPO = _code_dir()
sys.path.insert(0, str(REPO))


def default_gguf(quant="Q4_K_M"):
    """jeveration-backbone-<quant>.gguf in the repo root (Hub layout), else in gguf/ (where build_gguf.sh writes)"""
    name = f"jeveration-backbone-{quant}.gguf"
    return str(WORK / name if (WORK / name).exists() else WORK / "gguf" / name)


class Backbone:
    """The jev-backbone helper process. One call = backbone_forward: a causal prefix, then non-causal decision entries.

    Entries are (token, t, y, x): a token id with its text position (t = y = x), or token -1 for an embedding row with its
    M-RoPE position (t, y, x), as jeveration.prompts.build_prefix lays them out."""

    def __init__(self, gguf, threads=4, n_ubatch=256):
        exe = WORK / "tools" / "jev-backbone"
        if not exe.exists():
            raise SystemExit(f"{exe} not found: run ./setup.sh (it builds llama.cpp and the helper)")
        self.log = WORK / "jev-backbone.log"
        self.p = subprocess.Popen([str(exe), str(gguf), str(threads), str(n_ubatch)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=open(self.log, "w"))
        self.n_embd = struct.unpack("<i", self._read(4))[0]

    def close(self):
        """end the helper process (frees the model's RAM)"""
        if self.p.poll() is None:
            self.p.stdin.close()
            self.p.wait()

    def _read(self, n):
        b = self.p.stdout.read(n)
        if len(b) != n:
            raise RuntimeError(f"jev-backbone exited, see {self.log}")
        return b

    def __call__(self, prefix, decision, prefix_embd=None, decision_embd=None):
        """prefix, decision: int arrays [n, 4] of (token, t, y, x); *_embd: float32 [rows, n_embd] for the token -1 entries,
        in order -> final hidden states of the decision entries [n_decision, n_embd]"""
        prefix, decision = np.asarray(prefix, np.int32).reshape(-1, 4), np.asarray(decision, np.int32).reshape(-1, 4)
        rows = [np.asarray(e, np.float32).reshape(-1, self.n_embd) for e in (prefix_embd, decision_embd) if e is not None]
        embd = np.ascontiguousarray(np.concatenate(rows) if rows else np.zeros((0, self.n_embd), np.float32))
        assert embd.shape[0] == (prefix[:, 0] < 0).sum() + (decision[:, 0] < 0).sum(), "one embedding row per token -1 entry"
        self.p.stdin.write(struct.pack("<ii", len(prefix), len(decision)) + prefix.tobytes() + decision.tobytes() + embd.tobytes())
        self.p.stdin.flush()
        status = struct.unpack("<i", self._read(4))[0]
        if status:
            raise RuntimeError(f"jev-backbone status {status}, see {self.log}")
        return np.frombuffer(self._read(len(decision) * self.n_embd * 4), np.float32).reshape(len(decision), self.n_embd)


def text_entries(ids, start=0):
    """token ids at consecutive text positions -> entries [n, 4]"""
    p = np.arange(start, start + len(ids))
    return np.stack([np.asarray(ids), p, p, p], 1)


def embd_entries(t, y, x):
    """positions of embedding rows -> entries [n, 4] (token -1)"""
    t, y, x = (np.broadcast_to(np.asarray(v), np.broadcast(t, y, x).shape) for v in (t, y, x))
    return np.stack([np.full(t.shape, -1), t, y, x], 1)
