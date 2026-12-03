"""Local Setup launcher and Studio UI (recommended first entry).

If the virtual environment is missing, this creates one (needs a Python 3.12 interpreter, e.g. `py -3.12`
or the `JEV_PYTHON` variable) and re-executes itself inside it.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENV = HERE / ".venv"
PY = (VENV / "Scripts" / "python.exe") if os.name == "nt" else (VENV / "bin" / "python")


def ensure_venv():
    if PY.exists():
        return
    base = os.environ.get("JEV_PYTHON") or ("py" if Path(sys.executable).name == "py.exe" else "python")
    print(f"[setup] creating {VENV} with {base} -3.12 ...", flush=True)
    rc = subprocess.run([base, "-3.12", "-m", "venv", str(VENV)]).returncode
    if rc != 0 or not PY.exists():
        sys.exit("[setup] cannot create the venv: set JEV_PYTHON to a Python 3.12 interpreter and retry")


if __name__ == "__main__":
    if Path(sys.executable).resolve() != PY.resolve():
        ensure_venv()
        os.execv(str(PY), [str(PY)] + sys.argv)

    import ui.setup_ui                                    # noqa: E402  (inside the venv from here)
    ui.setup_ui.main()