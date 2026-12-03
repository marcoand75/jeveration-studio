"""Jeveration Studio — the Studio UI (Gradio): engine, statistics, requests, generation, gallery.

Use the virtual environment:  py -3.12 -m venv .venv ; .\.venv\Scripts\Activate.ps1
(or run `python setup_ui.py` once, which prepares everything).

    python app_ui.py               # http://127.0.0.1:7861
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = (HERE / ".venv" / "Scripts" / "python.exe") if os.name == "nt" else (HERE / ".venv" / "bin" / "python")

if PY.exists() and Path(sys.executable).resolve() != PY.resolve():
    print("[app_ui] this project's packages live in .venv — activate it "
          "(.venv\\Scripts\\Activate.ps1) or run setup_ui.py once", flush=True)
    sys.exit(2)
if not PY.exists():
    print("[app_ui] no .venv yet — run 'python setup_ui.py' once to prepare everything", flush=True)
    sys.exit(2)

from ui.webui import main                                   # noqa: E402

if __name__ == "__main__":
    main()