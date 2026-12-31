"""Setup requirements and actions: what the Setup panel checks and what it can fix."""
import glob
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import paths as P
from .config import load

ROOT = P.ROOT
VENV = ROOT / ".venv"
PY = VENV / "Scripts" / "python.exe" if os.name == "nt" else VENV / "bin" / "python"


def venv_python():
    return PY if PY.exists() else Path(sys.executable)


def _find_nvcc() -> str:
    found = shutil.which("nvcc")
    if found:
        return found
    cuda_env = os.environ.get("CUDA_PATH", "")
    if cuda_env:
        cand = Path(cuda_env) / "bin" / ("nvcc.exe" if os.name == "nt" else "nvcc")
        if cand.exists():
            return str(cand)
    if os.name == "nt":
        matches = sorted(glob.glob(r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v*\bin\nvcc.exe"))
        if matches:
            return matches[-1]
    return ""


def _run(cmd, cwd=ROOT, on_log=None, timeout=3600):
    lines = []
    cf = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            errors="replace",
            creationflags=cf,
        )
    except FileNotFoundError:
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


def _check(key: str, label: str, ok: bool, detail: str = "", optional: bool = False):
    return {"id": key, "name": label, "ok": bool(ok), "detail": str(detail), "optional": optional}


def checks():
    load()
    out = []
    in_venv = PY.exists() and Path(sys.executable).resolve() == PY.resolve()
    v = sys.version_info
    out.append(_check(
        "python_venv",
        "Python 3.12+ in .venv",
        PY.exists() and (in_venv or True) and v.major == 3 and v.minor >= 12,
        f"{v.major}.{v.minor}.{v.micro}" + ("" if PY.exists() else " (.venv not created yet)"),
    ))

    try:
        import importlib.metadata
        import importlib.util
        spec_t = importlib.util.find_spec("torch")
        if spec_t is None:
            raise ImportError("torch not found")
        ver = importlib.metadata.version("torch")
        loaded_t = sys.modules.get("torch")
        cuda_ok = loaded_t.cuda.is_available() if loaded_t is not None else ("+" in ver and "cpu" not in ver and bool(shutil.which("nvidia-smi")))
        out.append(_check(
            "torch_cuda",
            "PyTorch with CUDA",
            cuda_ok and "+" in ver and "cpu" not in ver,
            f"{ver}, cuda={cuda_ok}" + ("" if ("+" in ver and "cpu" not in ver) else " (CPU wheel: reinstall CUDA wheel)"),
        ))
    except ImportError:
        out.append(_check("torch_cuda", "PyTorch with CUDA", False, "torch not installed in current interpreter"))

    import importlib.util
    for mod in ("transformers", "fastapi", "uvicorn", "httpx", "tomlkit", "open_clip"):
        ok_mod = importlib.util.find_spec(mod) is not None
        out.append(_check(f"pkg_{mod}", f"package: {mod}", ok_mod, "" if ok_mod else "missing"))

    ok_fla = importlib.util.find_spec("fla") is not None
    out.append(_check("pkg_fla", "package: flash-linear-attention (fla)", ok_fla, "" if ok_fla else "missing"))

    ok_wv = importlib.util.find_spec("webview") is not None
    out.append(_check(
        "pkg_webview",
        "desktop window: pywebview",
        ok_wv,
        "native desktop mode ready" if ok_wv else "optional (browser fallback active)",
        optional=True,
    ))

    if shutil.which("nvidia-smi"):
        rc, txt = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
        out.append(_check("gpu", "NVIDIA GPU visible", rc == 0, txt.strip().splitlines()[0] if rc == 0 and txt.strip() else "nvidia-smi failed"))
    else:
        out.append(_check("gpu", "NVIDIA GPU visible", False, "nvidia-smi not found (CPU mode possible)"))

    has_weights = (P.WEIGHTS_DIR / "jeveration.pt").exists()
    has_backbone = (P.BACKBONE_DIR / "model.safetensors-00002-of-00002.safetensors").exists()
    has_tatitok = (P.TATITOK_DIR / "model.safetensors").exists()
    has_clip = (P.CLIP_DIR / "open_clip_model.safetensors").exists()
    has_gguf = (P.GGUF_DIR / "jeveration-backbone-Q4_K_M.gguf").exists()

    out.append(_check("weights", f"Jeveration weights ({P.human(P.WEIGHTS_DIR / 'jeveration.pt')})", has_weights, "needed: jeveration.pt + decoders"))
    out.append(_check("backbone", "Qwen3.5-4B backbone (2 shards)", has_backbone, str(P.BACKBONE_DIR)))
    out.append(_check("tatitok", "TA-TiTok tokenizer", has_tatitok, str(P.TATITOK_DIR)))
    out.append(_check("clip", "CLIP text tower", has_clip, str(P.CLIP_DIR)))
    out.append(_check("gguf", "GGUF backbone Q4_K_M", has_gguf, str(P.GGUF_DIR)))

    cmake_path = shutil.which("cmake")
    out.append(_check("cmake", "cmake", bool(cmake_path), cmake_path or "missing"))
    nvcc_path = _find_nvcc()
    out.append(_check("nvcc", "CUDA toolkit (nvcc)", bool(nvcc_path), nvcc_path or "install CUDA Toolkit 12.8+"))

    helper_name = "jev-backbone.exe" if os.name == "nt" else "jev-backbone"
    helper = P.GGUF_SRC / "tools" / helper_name
    if os.name == "nt":
        dlls = sum(1 for d in ("ggml-base.dll", "ggml.dll", "ggml-cuda.dll", "llama.dll") if (P.GGUF_SRC / "tools" / d).exists())
        out.append(_check("helper", f"llama.cpp helper ({helper_name})", helper.exists() and dlls == 4, f"{helper} — {dlls}/4 DLLs"))
    else:
        out.append(_check("helper", f"llama.cpp helper ({helper_name})", helper.exists(), str(helper)))

    # Disk space check accounts for models already present on disk
    all_core_present = has_weights and has_tatitok and has_clip and has_gguf
    req_gb = 2 if all_core_present else 20
    free = shutil.disk_usage(ROOT).free
    out.append(_check(
        "disk",
        f"disk space (> {req_gb} GB free)",
        free > req_gb * 2**30,
        f"{free / 2**30:.1f} GB free" + (" (models already present)" if all_core_present else " (models download needs ~17 GB)"),
    ))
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
    """Create Python 3.12+ venv at .venv and upgrade pip."""
    if VENV.exists():
        on_log("venv exists, skipping\n")
        return 0
    base = os.environ.get("JEV_PYTHON")
    if not base and not getattr(sys, "frozen", False):
        base = sys.executable
    cmd = [base, "-m", "venv", str(VENV)] if base else ["py", "-3.12", "-m", "venv", str(VENV)]
    on_log(f"creating {VENV} with {' '.join(cmd)}\n")
    rc, _ = _run(cmd, on_log=on_log)
    if rc:
        return rc
    return _run([str(PY), "-m", "pip", "install", "-U", "pip", "setuptools", "wheel"], on_log=on_log)[0]


@action("install_requirements")
def install_requirements(on_log=lambda l: None):
    """Install torch CUDA wheel + pinned requirements into .venv."""
    py = str(venv_python())
    rc, txt = _run([py, "-m", "pip", "show", "torch"], on_log=lambda l: None)
    version = next((l.split(" ", 1)[1] for l in txt.splitlines() if l.startswith("Version")), "")
    if version and "cpu" not in version and "+" in version:
        on_log(f"torch {version} already installed\n")
    else:
        on_log("installing torch 2.7.1+cu128 (GPU wheels, ~3 GB)...\n")
        rc, _ = _run(
            [py, "-m", "pip", "install", "--no-deps", "torch==2.7.1+cu128", "torchvision==0.22.1+cu128",
             "--index-url", "https://download.pytorch.org/whl/cu128"],
            on_log=on_log,
        )
        if rc:
            return rc
    on_log("installing Jeveration Studio requirements...\n")
    req_file = P.bundled_path("requirements.txt")
    return _run([py, "-m", "pip", "install", "-r", str(req_file)], on_log=on_log)[0]


@action("download_models")
def download_models(on_log=lambda l: None, with_backbone=True):
    """Mirror weights and public models locally (resumable)."""
    jobs = [
        ("linlinlinlinsdada/Jeveration", None, str(P.WEIGHTS_DIR)),
        ("turkeyju/tokenizer_tatitok_bl128_vq", None, str(P.TATITOK_DIR)),
        ("timm/vit_large_patch14_clip_336.openai", "open_clip_model.safetensors", str(P.CLIP_DIR)),
        ("Meshwa/Jeveration-GGUF", "jeveration-backbone-Q4_K_M.gguf", str(P.GGUF_DIR)),
    ]
    if with_backbone:
        jobs.append(("Qwen/Qwen3.5-4B", None, str(P.BACKBONE_DIR)))

    hf = VENV / ("Scripts/hf.exe" if os.name == "nt" else "bin/hf")
    if hf.exists():
        for repo, fname, dst in jobs:
            args = [str(hf), "download", repo] + ([fname] if fname else []) + ["--local-dir", dst]
            on_log(f"download {repo}{(':' + fname) if fname else ''} -> {dst}\n")
            rc, _ = _run(args, on_log=on_log)
            if rc:
                return rc
        return 0

    try:
        from huggingface_hub import hf_hub_download, snapshot_download
    except ImportError:
        on_log("huggingface_hub not installed — run Install requirements first\n")
        return 1
    for repo, fname, dst in jobs:
        Path(dst).mkdir(parents=True, exist_ok=True)
        on_log(f"download {repo}{(':' + fname) if fname else ''} -> {dst}\n")
        if fname:
            hf_hub_download(repo_id=repo, filename=fname, local_dir=dst)
        else:
            snapshot_download(repo_id=repo, local_dir=dst)
    return 0


@action("build_llama_cpp")
def build_llama_cpp(on_log=lambda l: None):
    """Build llama.cpp shared libs + jev-backbone helper."""
    if os.name == "nt":
        shell = shutil.which("pwsh") or shutil.which("powershell") or "powershell"
        script = str(P.GGUF_SRC / "tools" / "build_helper.ps1")
        rc, _ = _run([shell, "-ExecutionPolicy", "Bypass", "-File", script, "-Cuda"], on_log=on_log)
        return rc
    script = str(P.GGUF_SRC / "tools" / "build_helper.sh")
    rc, _ = _run(["bash", script], on_log=on_log)
    return rc


class SetupRunner:
    """Thread-safe background runner for long setup actions with log ring buffer."""

    def __init__(self):
        self.lock = threading.Lock()
        self.running = False
        self.action = None
        self.code = None
        self.logs = []
        self.started_at = None
        self.finished_at = None

    def start(self, name: str, **kw) -> dict:
        if name not in ACTIONS:
            raise ValueError(f"unknown setup action: {name}")
        with self.lock:
            if self.running:
                return {"started": False, "message": f"action '{self.action}' is already running"}
            self.running = True
            self.action = name
            self.code = None
            self.logs = [f"[{time.strftime('%H:%M:%S')}] starting {name}...\n"]
            self.started_at = time.time()
            self.finished_at = None

        def sink(line: str):
            with self.lock:
                self.logs.append(line)
                if len(self.logs) > 2000:
                    self.logs = self.logs[-1500:]

        def worker():
            rc = 0
            try:
                rc = ACTIONS[name](on_log=sink, **kw)
            except Exception as exc:
                rc = 1
                sink(f"{type(exc).__name__}: {exc}\n")
            finally:
                with self.lock:
                    self.code = rc
                    self.running = False
                    self.finished_at = time.time()
                    sink(f"[{time.strftime('%H:%M:%S')}] finished {name} (exit={rc})\n")

        threading.Thread(target=worker, daemon=True).start()
        return {"started": True, "action": name}

    def state(self) -> dict:
        with self.lock:
            return {
                "running": self.running,
                "action": self.action,
                "code": self.code,
                "started_at": self.started_at,
                "finished_at": self.finished_at,
                "log": "".join(self.logs),
            }


_setup_runner = SetupRunner()


def get_setup_runner() -> SetupRunner:
    return _setup_runner


def run_action(name, on_log=lambda l: None, **kw):
    fn = ACTIONS[name]
    result = {"code": 0, "error": ""}

    def worker():
        try:
            result["code"] = fn(on_log=on_log, **kw)
        except Exception as e:
            result["code"] = 1
            result["error"] = f"{type(e).__name__}: {e}"
            on_log(result["error"] + "\n")

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    return thread
