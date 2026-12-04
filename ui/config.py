"""Settings: studio.toml (or any path in JEV_STUDIO_CONFIG) over the defaults below."""
import os
import tomllib
from pathlib import Path

DEFAULTS = {
    "paths": {"weights_dir": "weights", "models_dir": "models", "gguf_dir": "models/gguf", "gallery_dir": "gallery"},
    "engine": {"default_engine": "gguf", "device": "auto", "threads": 8},
    "server": {"ui_host": "127.0.0.1", "ui_port": 7861, "api_host": "127.0.0.1", "api_port": 8077,
               "setup_host": "127.0.0.1", "setup_port": 7862},
    "setup": {"auto_build_llama_cpp": True, "auto_download_weights": False},
}


def load(path=None):
    cfg = {k: dict(v) for k, v in DEFAULTS.items()}
    p = Path(path or os.environ.get("JEV_STUDIO_CONFIG", Path(__file__).resolve().parent.parent / "studio.toml"))
    if p.exists():
        with open(p, "rb") as f:
            data = tomllib.load(f)
        for section, values in data.items():
            cfg.setdefault(section, {}).update(values)
    cfg["_path"] = str(p)
    return cfg


def resolve(relative):
    """a path from the settings -> an absolute path (relative paths are taken from the project root)"""
    from .paths import ROOT
    p = Path(relative)
    return p if p.is_absolute() else (ROOT / p)


def get(section, key=None, default=None):
    cfg = load()
    if key is None:
        return cfg.get(section, {})
    return cfg.get(section, {}).get(key, DEFAULTS.get(section, {}).get(key, default))


def apply_paths(cfg=None):
    """point ui.paths at the settings: call once at startup of the UI and the API"""
    from . import paths as P
    cfg = cfg or load()
    p = cfg["paths"]
    P.WEIGHTS_DIR = resolve(p.get("weights_dir", "weights"))
    P.MODELS_DIR = resolve(p.get("models_dir", "models"))
    P.GGUF_DIR = resolve(p.get("gguf_dir", str(Path("models") / "gguf")))
    P.BACKBONE_DIR = P.MODELS_DIR / "Qwen3.5-4B"
    P.TATITOK_DIR = P.MODELS_DIR / "tatitok"
    P.CLIP_DIR = P.MODELS_DIR / "clip"
    P.GALLERY_DIR = resolve(p.get("gallery_dir", "gallery"))
    return cfg