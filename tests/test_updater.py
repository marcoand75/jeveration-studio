"""Offline tests for GitHub Releases updater security, URL validation, and safe extraction."""
import zipfile
import pytest

from ui import paths as P
from ui import updater


def test_version_comparison():
    assert updater.parse_version("v1.0.0") == (1, 0, 0)
    assert updater.is_newer_version("1.0.1", "1.0.0") is True
    assert updater.is_newer_version("v2.0.0", "1.9.9") is True
    assert updater.is_newer_version("1.0.0", "1.0.0") is False
    assert updater.is_newer_version("0.9.9", "1.0.0") is False


def test_select_release_asset():
    assets = [
        {"name": "Jeveration-Studio-1.0.0-win64-exe.zip", "browser_download_url": "https://example/exe.zip"},
        {"name": "Jeveration-Studio-1.0.0-win64-portable.zip", "browser_download_url": "https://example/portable.zip"},
        {"name": "Jeveration-Studio-1.0.0-linux.tar.gz", "browser_download_url": "https://example/linux.tar.gz"},
    ]
    assert updater.select_release_asset(assets, "win32")["name"] == "Jeveration-Studio-1.0.0-win64-portable.zip"
    assert updater.select_release_asset(assets, "linux")["name"] == "Jeveration-Studio-1.0.0-linux.tar.gz"


def test_allowed_update_urls():
    um = updater.UpdateManager("marcoand75/jeveration-studio")
    assert um._is_allowed_url("https://github.com/marcoand75/jeveration-studio/releases/download/v1.0.0/pkg.zip")
    assert um._is_allowed_url("https://objects.githubusercontent.com/github-production-release-asset-123/foo.zip")
    assert not um._is_allowed_url("http://github.com/marcoand75/jeveration-studio/pkg.zip")
    assert not um._is_allowed_url("https://github.com/otheruser/jeveration-studio/pkg.zip")
    assert not um._is_allowed_url("https://evil.example.com/pkg.zip")


def test_extract_and_apply_preserves_user_data_and_blocks_zip_slip(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "ROOT", tmp_path)
    monkeypatch.setattr(P, "BACKUPS_DIR", tmp_path / "data" / "backups")

    (tmp_path / "studio.toml").write_text("# my user config\n[engine]\nthreads = 16\n", encoding="utf-8")
    (tmp_path / "weights").mkdir()
    (tmp_path / "weights" / "keep.txt").write_text("user-weight", encoding="utf-8")
    (tmp_path / "gguf_src" / "tools").mkdir(parents=True)
    (tmp_path / "gguf_src" / "tools" / "jev-backbone.exe").write_text("binary", encoding="utf-8")

    # 1. Valid update zip
    pkg = tmp_path / "update.zip"
    with zipfile.ZipFile(pkg, "w") as zf:
        zf.writestr("Jeveration-Studio/studio.toml", "OVERWRITTEN")
        zf.writestr("Jeveration-Studio/weights/keep.txt", "OVERWRITTEN")
        zf.writestr("Jeveration-Studio/app_ui.py", "# new studio")
        zf.writestr("Jeveration-Studio/gguf_src/tools/jev-backbone.exe", "BAD")

    um = updater.UpdateManager("marcoand75/jeveration-studio")
    um._extract_and_apply(pkg, tmp_path / "ext", "1.0.1")

    assert "# my user config" in (tmp_path / "studio.toml").read_text(encoding="utf-8")
    assert (tmp_path / "weights" / "keep.txt").read_text(encoding="utf-8") == "user-weight"
    assert (tmp_path / "gguf_src" / "tools" / "jev-backbone.exe").read_text(encoding="utf-8") == "binary"
    assert (tmp_path / "app_ui.py").read_text(encoding="utf-8") == "# new studio"
    assert (tmp_path / "VERSION").read_text(encoding="utf-8").strip() == "1.0.1"
    assert list((tmp_path / "data" / "backups").glob("studio.toml.bak-*"))

    # 2. Zip-slip traversal must raise ValueError
    bad_pkg = tmp_path / "evil.zip"
    with zipfile.ZipFile(bad_pkg, "w") as zf:
        zf.writestr("../../outside.txt", "pwned")
    with pytest.raises(ValueError, match="Unsafe ZIP entry"):
        um._extract_and_apply(bad_pkg, tmp_path / "ext2", "9.9.9")
