"""Offline unit tests for paths, configuration validation, and gallery persistence."""
from PIL import Image
import pytest

from ui import config as cfgmod
from ui import gallery as G
from ui import paths as P


def test_version_and_identity():
    assert P.get_version() == "1.0.0"
    assert P.REPO_SLUG == "marcoand75/jeveration-studio"
    assert P.AUTHOR_HANDLE == "marcoand75"
    assert P.AUTHOR_URL == "https://marcoand75.github.io/"
    assert P.SITE_URL == "https://marcoand75.github.io/jeveration-studio/"


def test_config_roundtrip_and_comment_preservation(isolated_env):
    cfg = cfgmod.load()
    assert cfg["engine"]["threads"] == 4
    assert cfg["ui"]["language"] == "it"

    saved = cfgmod.save({
        "engine": {"threads": 12, "device": "cpu", "auto_load": True},
        "ui": {"language": "en", "theme": "light"},
    })
    assert saved["engine"]["threads"] == 12
    assert saved["engine"]["device"] == "cpu"
    assert saved["engine"]["auto_load"] is True
    assert saved["ui"]["language"] == "en"
    assert saved["ui"]["theme"] == "light"

    raw = isolated_env["cfg"].read_text(encoding="utf-8")
    assert "# Studio config comment" in raw


def test_config_validation_rejects_invalid(isolated_env):
    with pytest.raises(ValueError):
        cfgmod.save({"engine": {"default_engine": "invalid"}})
    with pytest.raises(ValueError):
        cfgmod.save({"engine": {"threads": 999}})
    with pytest.raises(ValueError):
        cfgmod.save({"server": {"api_port": 70000}})
    with pytest.raises(ValueError):
        cfgmod.save({"ui": {"theme": "neon"}})


def test_gallery_save_list_stats_delete(isolated_env):
    im1 = Image.new("RGB", (64, 64), (255, 169, 64))
    im2 = Image.new("RGB", (64, 64), (55, 212, 160))

    e1 = G.save_image(im1, {"kind": "t2i", "prompt": "orange fox", "seed": 1, "ms": 120.5})
    e2 = G.save_image(im2, {"kind": "dense-depth", "task": "depth", "ms": 80.0})
    assert e1["id"] != e2["id"]
    assert G.entry_path(e1).is_file()

    all_items = G.list_items()
    assert len(all_items) == 2
    assert G.get_item(e1["id"])["prompt"] == "orange fox"

    st = G.stats()
    assert st["count"] == 2
    assert st["by_kind"]["t2i"] == 1
    assert st["by_kind"]["dense-depth"] == 1
    assert st["total_bytes"] > 0

    assert G.delete(e1["id"]) is True
    assert G.delete("missing-id") is False
    assert len(G.list_items()) == 1
