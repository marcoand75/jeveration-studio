"""The Studio: paths from studio.toml, then the submodules."""
import os

from .paths import ROOT

os.environ.setdefault("JEV_CODE", str(ROOT))     # the GGUF runner scripts locate the Jeveration code here

from .config import apply_paths                   # noqa: E402  (apply_pathes the paths from studio.toml at startup)

apply_paths()

__all__ = ["paths", "config", "gallery", "engines", "manager", "webui", "setup_ui", "setup_checks", "images_util"]