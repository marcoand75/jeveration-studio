"""Settings: studio.toml (or JEV_STUDIO_CONFIG) with validation and comment-preserving atomic save."""
import copy
import os
import tomllib
from pathlib import Path

DEFAULTS = {
    "paths": {
        "weights_dir": "weights",
        "models_dir": "models",
        "gguf_dir": "models/gguf",
        "gallery_dir": "gallery",
        "logs_dir": "logs",
    },
    "engine": {
        "default_engine": "gguf",
        "device": "auto",
        "threads": 8,
        "auto_load": False,
    },
    "server": {
        "ui_host": "127.0.0.1",
        "ui_port": 7861,
        "api_host": "127.0.0.1",
        "api_port": 8077,
        "setup_host": "127.0.0.1",
        "setup_port": 7862,
    },
    "setup": {
        "auto_build_llama_cpp": True,
        "auto_download_weights": False,
    },
    "ui": {
        "language": "it",
        "theme": "dark",
        "check_updates_on_start": True,
    },
}


def config_path(path=None) -> Path:
    from .paths import ROOT
    if path:
        return Path(path)
    env_cfg = os.environ.get("JEV_STUDIO_CONFIG")
    if env_cfg:
        return Path(env_cfg)
    return ROOT / "studio.toml"


def load(path=None):
    cfg = copy.deepcopy(DEFAULTS)
    p = config_path(path)
    if p.exists():
        with open(p, "rb") as f:
            data = tomllib.load(f)
        for section, values in data.items():
            if isinstance(values, dict):
                cfg.setdefault(section, {}).update(values)
    cfg["_path"] = str(p)
    return cfg


def resolve(relative):
    """A path from settings -> absolute path (relative paths are taken from ROOT)."""
    from .paths import ROOT
    p = Path(relative)
    return p if p.is_absolute() else (ROOT / p)


def get(section, key=None, default=None):
    cfg = load()
    if key is None:
        return cfg.get(section, {})
    return cfg.get(section, {}).get(key, DEFAULTS.get(section, {}).get(key, default))


def _validate_updates(updates: dict):
    eng = updates.get("engine") or {}
    if "default_engine" in eng and eng["default_engine"] not in ("gguf", "pytorch"):
        raise ValueError("default_engine must be 'gguf' or 'pytorch'")
    if "device" in eng and eng["device"] not in ("auto", "cuda", "cpu"):
        raise ValueError("device must be 'auto', 'cuda', or 'cpu'")
    if "threads" in eng:
        th = int(eng["threads"])
        if th < 1 or th > 256:
            raise ValueError("threads must be between 1 and 256")
        eng["threads"] = th
    if "auto_load" in eng:
        eng["auto_load"] = bool(eng["auto_load"])

    srv = updates.get("server") or {}
    for pk in ("ui_port", "api_port", "setup_port"):
        if pk in srv:
            port = int(srv[pk])
            if port < 1 or port > 65535:
                raise ValueError(f"{pk} must be between 1 and 65535")
            srv[pk] = port

    ui_sec = updates.get("ui") or {}
    if "language" in ui_sec and ui_sec["language"] not in ("it", "en"):
        raise ValueError("language must be 'it' or 'en'")
    if "theme" in ui_sec and ui_sec["theme"] not in ("dark", "light"):
        raise ValueError("theme must be 'dark' or 'light'")
    if "check_updates_on_start" in ui_sec:
        ui_sec["check_updates_on_start"] = bool(ui_sec["check_updates_on_start"])

    paths_sec = updates.get("paths") or {}
    for k, v in list(paths_sec.items()):
        s = str(v).strip()
        if not s:
            raise ValueError(f"paths.{k} cannot be empty")
        paths_sec[k] = s


def _atomic_write(target: Path, text: str):
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".toml.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, target)


def save(updates: dict, path=None):
    """Merge partial section updates into studio.toml atomically, preserving comments."""
    import tomlkit

    cleaned = copy.deepcopy(updates)
    cleaned.pop("_path", None)
    _validate_updates(cleaned)

    target = config_path(path)
    if target.exists():
        doc = tomlkit.parse(target.read_text(encoding="utf-8"))
    else:
        doc = tomlkit.document()

    for section, values in cleaned.items():
        if not isinstance(values, dict):
            continue
        if section not in doc:
            doc[section] = tomlkit.table()
        for key, val in values.items():
            doc[section][key] = val

    _atomic_write(target, tomlkit.dumps(doc))
    cfg = load(target)
    apply_paths(cfg)
    return cfg


def save_raw(toml_text: str, path=None):
    """Validate and atomically write raw TOML text to studio.toml."""
    import tomlkit
    parsed = tomlkit.parse(toml_text)
    data = {k: dict(v) for k, v in parsed.items() if isinstance(v, dict)}
    _validate_updates(data)
    target = config_path(path)
    _atomic_write(target, toml_text)
    cfg = load(target)
    apply_paths(cfg)
    return cfg


def apply_paths(cfg=None):
    """Point ui.paths at the settings: call at startup and whenever settings change."""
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
    P.LOGS_DIR = resolve(p.get("logs_dir", "logs"))
    return cfg
