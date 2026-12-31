"""Paths and project identity of the local Jeveration Studio workspace."""
import os
import sys
from pathlib import Path

APP_NAME = "Jeveration Studio"
REPO_SLUG = "marcoand75/jeveration-studio"
REPO_URL = f"https://github.com/{REPO_SLUG}"
SITE_URL = "https://marcoand75.github.io/jeveration-studio/"
AUTHOR_NAME = "Marco Andreacchio"
AUTHOR_HANDLE = "marcoand75"
AUTHOR_URL = "https://marcoand75.github.io/"
AUTHOR_GITHUB = f"https://github.com/{AUTHOR_HANDLE}"
LICENSE_NAME = "PolyForm Noncommercial 1.0.0"
LICENSE_URL = "https://polyformproject.org/licenses/noncommercial/1.0.0"


def _detect_root() -> Path:
    env_root = os.environ.get("JEV_ROOT")
    if env_root:
        return Path(env_root).resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


ROOT = _detect_root()
BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", ROOT)).resolve() if getattr(sys, "frozen", False) else ROOT

WEIGHTS_DIR = ROOT / "weights"                     # linlinlinlinsdada/Jeveration (gitignored)
MODELS_DIR = ROOT / "models"                       # public models mirrored locally (gitignored)
GGUF_DIR = MODELS_DIR / "gguf"                     # Meshwa/Jeveration-GGUF backbone files
BACKBONE_DIR = MODELS_DIR / "Qwen3.5-4B"
TATITOK_DIR = MODELS_DIR / "tatitok"
CLIP_DIR = MODELS_DIR / "clip"
GALLERY_DIR = ROOT / "gallery"                     # results of the Studio UI and API (gitignored)
LOGS_DIR = ROOT / "logs"                           # runtime & llama.cpp helper logs (gitignored)
BACKUPS_DIR = ROOT / "data" / "backups"            # config backups before updates (gitignored)
GGUF_SRC = ROOT / "gguf_src"                       # GGUF helper + runner scripts


def bundled_path(rel: str) -> Path:
    """Resolve a read-only bundled resource, preferring ROOT over PyInstaller _MEIPASS."""
    candidate = ROOT / rel
    if candidate.exists():
        return candidate
    return BUNDLE_ROOT / rel


def web_dir() -> Path:
    """Directory containing the Studio HTML/CSS/JS frontend."""
    return bundled_path("ui/web")


def get_version() -> str:
    """Read canonical SemVer string from VERSION."""
    for base in (ROOT, BUNDLE_ROOT):
        vf = base / "VERSION"
        if vf.is_file():
            try:
                v = vf.read_text(encoding="utf-8").strip()
                if v:
                    return v
            except OSError:
                pass
    return "1.0.0"


def ensure_dirs():
    for d in (WEIGHTS_DIR, MODELS_DIR, GGUF_DIR, GALLERY_DIR, LOGS_DIR, BACKUPS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def ensure_runtime_dirs():
    ensure_dirs()


def venv_python() -> Path:
    return ROOT / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")


def missing_files(items):
    """[(label, path)] -> the labels of the paths that do not exist yet."""
    return [label for label, path in items if not Path(path).exists()]


def human(path):
    try:
        return os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")
