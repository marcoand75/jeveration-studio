"""Verify launchers, required repository scripts, syntax validity, and setup --check CLI."""
import py_compile
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_python_sources_compile():
    py_files = [
        ROOT / "api.py",
        ROOT / "app_ui.py",
        ROOT / "setup_ui.py",
        ROOT / "generate.py",
        ROOT / "dense_predict.py",
        ROOT / "image_to_image.py",
        ROOT / "gguf_src" / "scripts" / "t2i_gguf.py",
        ROOT / "gguf_src" / "scripts" / "dense_gguf.py",
        ROOT / "gguf_src" / "scripts" / "jev_gguf.py",
        *sorted((ROOT / "ui").glob("*.py")),
        *sorted((ROOT / "jeveration").glob("*.py")),
    ]
    for p in py_files:
        assert p.is_file(), f"Missing source: {p}"
        py_compile.compile(str(p), doraise=True)


def test_required_launchers_exist():
    for rel in ("start.bat", "start.sh", "setup.ps1", "setup.sh", "JeverationStudio.vbs", "tools/tray.ps1", "ui/web/icon.ico", "ui/web/icon.svg"):
        assert (ROOT / rel).is_file(), f"Missing launcher/asset: {rel}"


def test_setup_check_cli_runs():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "setup_ui.py"), "--check"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert "Python 3.12+" in proc.stdout
    assert "PyTorch" in proc.stdout
