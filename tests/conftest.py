"""Pytest fixtures providing isolated temporary config/gallery directories without touching real weights."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture()
def isolated_env(tmp_path, monkeypatch):
    """Redirect studio.toml, gallery_dir, logs_dir into tmp_path cleanly."""
    from ui import config as cfgmod
    from ui import paths as P
    from ui.manager import get_manager

    orig_weights = P.WEIGHTS_DIR
    orig_models = P.MODELS_DIR
    orig_gguf = P.GGUF_DIR
    orig_gallery = P.GALLERY_DIR
    orig_logs = P.LOGS_DIR
    orig_backups = P.BACKUPS_DIR

    cfg_file = tmp_path / "studio.toml"
    cfg_file.write_text(
        '# Studio config comment\n'
        '[paths]\n'
        f'weights_dir = "{(tmp_path / "weights").as_posix()}"\n'
        f'models_dir = "{(tmp_path / "models").as_posix()}"\n'
        f'gguf_dir = "{(tmp_path / "models" / "gguf").as_posix()}"\n'
        f'gallery_dir = "{(tmp_path / "gallery").as_posix()}"\n'
        f'logs_dir = "{(tmp_path / "logs").as_posix()}"\n'
        '\n[engine]\n'
        'default_engine = "gguf"\n'
        'device = "auto"\n'
        'threads = 4\n'
        'auto_load = false\n'
        '\n[ui]\n'
        'language = "it"\n'
        'theme = "dark"\n'
        'check_updates_on_start = true\n',
        encoding="utf-8",
    )

    monkeypatch.setenv("JEV_STUDIO_CONFIG", str(cfg_file))
    cfgmod.apply_paths(cfgmod.load())
    P.BACKUPS_DIR = tmp_path / "data" / "backups"
    get_manager().refresh_paths()

    yield {"tmp": tmp_path, "cfg": cfg_file}

    P.WEIGHTS_DIR = orig_weights
    P.MODELS_DIR = orig_models
    P.GGUF_DIR = orig_gguf
    P.GALLERY_DIR = orig_gallery
    P.LOGS_DIR = orig_logs
    P.BACKUPS_DIR = orig_backups
