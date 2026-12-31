"""Launch Jeveration Studio Desktop & Web UI (`python app_ui.py`)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _reexec_venv_if_needed() -> None:
    if getattr(sys, "frozen", False):
        return
    venv_py = ROOT / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
    if venv_py.is_file() and Path(sys.executable).resolve() != venv_py.resolve():
        raise SystemExit(subprocess.call([str(venv_py), __file__, *sys.argv[1:]]))


def main() -> int:
    _reexec_venv_if_needed()
    from ui.webui import main as webui_main
    return webui_main(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
