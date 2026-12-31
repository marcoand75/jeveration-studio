"""Jeveration Studio core package: paths from studio.toml, engines, gallery, setup, updater, UI."""
import os

from .paths import ROOT

os.environ.setdefault("JEV_CODE", str(ROOT))     # GGUF scripts locate jeveration package here

from .config import apply_paths                   # noqa: E402

apply_paths()

__all__ = [
    "paths",
    "config",
    "gallery",
    "engines",
    "manager",
    "setup_checks",
    "updater",
    "images_util",
    "webui",
    "setup_ui",
    "desktop",
]
