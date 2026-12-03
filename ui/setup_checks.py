"""Setup requirements and actions: what the Setup launcher checks and what it can fix.

checks():   every requirement -> (ok, detail); green/red ticks in the UI, reusable by the CLI
actions():  the long tasks: create the venv, install the wheels, download the models, build llama.cpp
"""
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from . import paths as P
from .config import load

ROOT = P.ROOT
VENV = ROOT / ".venv"
PY = VENV / "Scripts" / "python.exe" if os.name == "nt" else VENV / "bin" / "python"


def venv_python():
    return PY if PY.exists() else sys.executable


def _run(cmd, cwd=ROOT, on_log=None, timeout=3600):
    lines = []
    try:
        proc = subprocess.Popen(cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1)
    except FileNotFoundError as e:
        msg = f"command not found: {cmd[0]}"
        if on_log:
            on_log(msg + "\n")
        return 127, msg + "\n"
    for line in proc.stdout:
        lines.append(line)
        if on_log:
            on_log(line)
    proc.wait(timeout=timeout)
    return proc.returncode, "".join(lines)


# ----------------------------------------------------------------------------------------------------------------------------- checks
def _check(label, ok, detail=""):
    return {"name": label, "ok": bool(ok), "detail": str(detail)}


def checks():
    cfg = load()
    out = []

    # interpreter and GPU
    v = sys.version_info
    out.append(_check("Python 3.12 in the virtual environment", PY.exists() and v.major == 3 and v.minor == 12,
                      f"{v.major}.{v.minor}.{v.micro}" + ("" if PY.exists() else " (run outside the venv)")))
    try:
        import torch
        cuda = torch.cuda.is_available()
        out.append(_check("PyTorch with CUDA", cuda and "+" in torch.__version__ and "cpu" not in torch.__version__,
                          f"{torch.__version__}, cuda={cuda}" + ("" if cuda else " (CPU wheel: reinstall with the CUDA wheel)")))
    except ImportError:
        out.append(_check("PyTorch with CUDA", False, "torch not importable in this interpreter"))
    for mod in ("transformers", "gradio", "fastapi", "uvicorn", "open_clip_torch", "fla"):
        try:
            __import__(mod)
            out.append(_check(f"package: {mod}", True))
        except ImportError:
            out.append(_check(f"package: {mod}", False, "missing"))

    # GPU
    if shutil.which("nvidia-smi"):
        rc, txt = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
        out.append(_check("NVIDIA GPU visible", rc == 0, txt.strip().splitlines()[0] if rc == 0 else "nvidia-smi failed"))
    else:
        out.append(_check("NVIDIA GPU visible", False, "nvidia-smi not found (CPU-only engine possible)"))

    # weights and model mirrors (paths from the settings)
    wd = P.WEIGHTS_DIR
    out.append(_check(f"Jeveration weights ({(wd / 'jeveration.pt')})", (wd / "jeveration.pt").exists(),
                      "needed: jeveration.pt + decoders"))
    out.append(_check("Qwen3.5-4B backbone (2 shards)", (P.BACKBONE_DIR / "model.safetensors-00002-of-00002.safetensors").exists(),
                      str(P.BACKBONE_DIR)))
    out.append(_check("TA-TiTok tokenizer", (P.TATITOK_DIR / "model.safetensors").exists(), str(P.TATITOK_DIR)))
    out.append(_check("CLIP text tower", (P.CLIP_DIR / "open_clip_model.safetensors").exists(), str(P.CLIP_DIR)))
    out.append(_check("GGUF backbone Q4_K_M", (P.GGUF_DIR / "jeveration-backbone-Q4_K_M.gguf").exists(), str(P.GGUF_DIR)))

    # toolchain and llama.cpp
    out.append(_check("cmake", bool(shutil.which("cmake")), shutil.which("cmake") or "missing"))
    out.append(_check("CUDA toolkit (nvcc)", bool(shutil.which("nvcc") or (Path(os.environ.get("CUDA_PATH", "")) / "bin" / "nvcc.exe").exists()),
                      shutil.which("nvcc") or "try the CUDA v12.8 bin directory"))
    helper = P.GGUF_SRC / "tools" / "jev-backbone.exe"
    dlls = sum(1 for d in ("ggml-base.dll", "ggml.dll", "ggml-cuda.dll", "llama.dll")
               if (P.GGUF_SRC / "tools" / d).exists())
    out.append(_check("llama.cpp helper (jev-backbone.exe)", helper.exists() and dlls == 4,
                      f"{helper} — {dlls}/4 DLLs"))

    # disk
    free = shutil.disk_usage(ROOT).free
    out.append(_check("disk space (> 20 GB free)", free > 20 * 2**30, f"{free / 2**30:.0f} GB free"))
    return out


# ----------------------------------------------------------------------------------------------------------------------------- actions
ACTIONS = {}


def action(name):
    def deco(fn):
        ACTIONS[name] = fn
        return fn
    return deco


@action("create_venv")
def create_venv(on_log=lambda l: None):
    """py -3.12 venv .venv + pip upgrade (uv wheels on PATH or the Python from the launcher)"""
    if VENV.exists():
        on_log("venv exists, skipping\n")
        return 0
    base = os.environ.get("JEV_PYTHON") or sys.executable
    on_log(f"creating {VENV} with {base}\n")
    rc, _ = _run([base, "-m", "venv", str(VENV)], on_log=on_log)
    if rc:
        return rc
    return _run([str(PY), "-m", "pip", "install", "-U", "pip", "setuptools", "wheel"], on_log=on_log)[0]


@action("install_requirements")
def install_requirements(on_log=lambda l: None):
    """torch 2.7.1+cu128 (when the installed one is the CPU wheel) + the pinned requirements + studio components"""
    py = str(venv_python())
    rc, txt = _run([py, "-m", "pip", "show", "torch"], on_log=lambda l: None)
    version = next((l.split(" ", 1)[1] for l in txt.splitlines() if l.startswith("Version")), "")
    if "cpu" not in version:                       # the CPU wheel from PyPI has "+cpu" in the version
        on_log(f"torch {version} already installed\n")
    else:
        on_log("installing torch 2.7.1+cu128 (GPU wheels, about 3 GB)...\n")
        rc, _ = _run([py, "-m", "pip", "install", "--no-deps", "torch==2.7.1+cu128", "torchvision==0.22.1+cu128",
                      "--index-url", "https://download.pytorch.org/whl/cu128"], on_log=on_log)
        if rc:
            return rc
    on_log("installing the Jeveration + studio requirements (gradio, fastapi, uvicorn)...\n")
    return _run([py, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")], on_log=on_log)[0]


@action("download_models")
def download_models(on_log=lambda l: None, with_backbone=True):
    """mirror the weights and the public models locally (resumable, tuned to reply 'no' to keep it offline)"""
    hf = VENV / "Scripts" / "hf.exe"
    jobs = [("linlinlinlinsdada/Jeveration", str(P.WEIGHTS_DIR)),
            ("turkeyju/tokenizer_tatitok_bl128_vq", str(P.TATITOK_DIR)),
            ("timm/vit_large_patch14_clip_336.openai:open_clip_model.safetensors", str(P.CLIP_DIR)),
            ("Meshwa/Jeveration-GGUF:jeveration-backbone-Q4_K_M.gguf", str(P.GGUF_DIR))]
    if with_backbone:
        jobs.append(("Qwen/Qwen3.5-4B", str(P.BACKBONE_DIR)))
    for repo, dst in jobs:
        arg = repo.split(":")
        on_log(f"download {arg[0]} -> {dst}\n")
        rc, _ = _run([str(hf), "download", *arg, "--local-dir", dst], on_log=on_log)
        if rc:
            return rc
    return 0


@action("build_llama_cpp")
def build_llama_cpp(on_log=lambda l: None):
    """llama.cpp shared libs + the Jeveration helper (needs the VS 2022 Build Tools and the CUDA toolkit)"""
    rc, _ = _run(["pwsh", "-File", str(P.GGUF_SRC / "tools" / "build_helper.ps1"), "-Cuda"], on_log=on_log)
    return rc


def run_action(name, on_log=lambda l: None, **kw):
    fn = ACTIONS[name]
    result = {"code": 0, "error": ""}

    def worker():
        try:
            result["code"] = fn(on_log=on_log, **kw)
        except Exception as e:                                    # noqa: BLE001  (report back to the UI)
            result["code"] = 1
            result["error"] = f"{type(e).__name__}: {e}"
            on_log(result["error"] + "\n")

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    return thread


def wait(thread, on_log):
    thread.join()
    return ACTIONS