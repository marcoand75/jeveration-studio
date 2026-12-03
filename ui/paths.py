"""Paths of the local Jeveration workspace: weights, downloaded models, gallery of the results."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # the repository root
WEIGHTS_DIR = ROOT / "weights"                     # linlinlinlinsdada/Jeveration (gitignored)
MODELS_DIR = ROOT / "models"                       # the public models, mirrored locally (gitignored)
GGUF_DIR = MODELS_DIR / "gguf"                     # Meshwa/Jeveration-GGUF backbone files
BACKBONE_DIR = MODELS_DIR / "Qwen3.5-4B"
TATITOK_DIR = MODELS_DIR / "tatitok"
CLIP_DIR = MODELS_DIR / "clip"
GALLERY_DIR = ROOT / "gallery"                     # results of the web UI (gitignored)
GGUF_SRC = ROOT / "gguf_src"                       # the GGUF runner code (helper + scripts)


def ensure_dirs():
    for d in (WEIGHTS_DIR, MODELS_DIR, GGUF_DIR, GALLERY_DIR):
        d.mkdir(parents=True, exist_ok=True)


def missing_files(items):
    """[(label, path)] -> the labels of the paths that do not exist yet"""
    return [label for label, path in items if not Path(path).exists()]


def human(path):
    return os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")