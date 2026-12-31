"""Desktop application launcher for Jeveration Studio.

Handles:
- FastAPI/Uvicorn server startup (in-process OR delegated to local `.venv` when frozen)
- Port reuse/probing so multiple launches focus cleanly instead of failing
- Windows Job Object (`KILL_ON_JOB_CLOSE`) to prevent orphaned server/helper/tray processes
- Native `pywebview` window with branded splash screen -> Studio UI, or browser fallback (`--no-desktop`)
"""
from __future__ import annotations

import argparse
import ctypes
import http.client
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from typing import Optional

from ui import config as cfgmod
from ui import paths as P


SPLASH_HTML = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{P.APP_NAME}</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 100%; height: 100%; overflow: hidden; background: #090b10; color: #f1f5f9; font-family: "Segoe UI", system-ui, sans-serif; }}
  .wrap {{ height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px; padding: 28px;
    background: radial-gradient(circle at 22% 18%, rgba(255,169,64,.14), transparent 46%),
                radial-gradient(circle at 78% 82%, rgba(55,212,160,.12), transparent 46%), #090b10; }}
  .logo {{ width: 72px; height: 72px; border-radius: 18px; box-shadow: 0 12px 32px rgba(0,0,0,.6); }}
  h1 {{ font-size: 26px; font-weight: 800; letter-spacing: -0.02em; }}
  .sub {{ font-size: 13px; color: #94a3b8; }}
  .bar {{ width: 260px; height: 5px; border-radius: 99px; background: #1e2536; overflow: hidden; }}
  .fill {{ width: 42%; height: 100%; border-radius: 99px; background: linear-gradient(90deg,#ffa940,#37d4a0); animation: slide 1.3s ease-in-out infinite; }}
  @keyframes slide {{ 0% {{ transform: translateX(-110%); }} 100% {{ transform: translateX(260%); }} }}
  .credit {{ font-size: 11px; color: #64748b; margin-top: 8px; }}
</style>
</head>
<body>
  <div class="wrap">
    <img class="logo" src="/static/icon.svg" alt="Jeveration Studio" />
    <h1>{P.APP_NAME}</h1>
    <div class="sub" id="msg">Starting System-One Inference Engine &amp; Studio UI...</div>
    <div class="bar"><div class="fill"></div></div>
    <div class="credit">by Marco Andreacchio ({P.AUTHOR_HANDLE}) · PolyForm Noncommercial 1.0.0</div>
  </div>
<script>
  (function poll() {{
    fetch("/v1/health", {{ cache: "no-store" }})
      .then(function (r) {{ if (!r.ok) throw 0; return r.json(); }})
      .then(function () {{
        var target = new URLSearchParams(location.search).get("next") || "/?tab=studio";
        location.replace(target);
      }})
      .catch(function () {{ setTimeout(poll, 350); }});
  }})();
</script>
</body>
</html>"""


MENU_HTML = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{P.APP_NAME} — Launcher</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 24px; background: #090b10; color: #f1f5f9; font-family: "Segoe UI", system-ui, sans-serif; }}
  .card {{ max-width: 520px; width: 100%; background: #0f131c; border: 1px solid rgba(148,163,184,.22); border-radius: 16px; padding: 28px; box-shadow: 0 20px 50px rgba(0,0,0,.55); }}
  .head {{ display: flex; align-items: center; gap: 14px; margin-bottom: 18px; }}
  .head img {{ width: 46px; height: 46px; }}
  h1 {{ margin: 0; font-size: 20px; }}
  p {{ margin: 4px 0 0; font-size: 13px; color: #94a3b8; }}
  .actions {{ display: grid; gap: 10px; margin: 20px 0; }}
  a.btn {{ display: block; text-align: center; padding: 12px 16px; border-radius: 10px; font-weight: 700; text-decoration: none; }}
  a.pri {{ background: linear-gradient(135deg,#ffa940,#37d4a0); color: #1c1206; }}
  a.sec {{ background: #161b28; border: 1px solid rgba(148,163,184,.24); color: #f1f5f9; }}
  .foot {{ font-size: 11px; color: #64748b; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; }}
  .foot a {{ color: #ffa940; text-decoration: none; }}
</style>
</head>
<body>
  <div class="card">
    <div class="head">
      <img src="/static/icon.svg" alt="Jeveration Studio" />
      <div>
        <h1>{P.APP_NAME}</h1>
        <p>Local System-One Text-to-Image &amp; Dense Prediction</p>
      </div>
    </div>
    <div class="actions">
      <a class="btn pri" href="/?tab=studio">Open Jeveration Studio</a>
      <a class="btn sec" href="/?tab=setup">Engine &amp; Setup Wizard</a>
      <a class="btn sec" href="/docs">OpenAPI Documentation (/docs)</a>
    </div>
    <div class="foot">
      <span>&copy; 2026 {P.AUTHOR_NAME} ({P.AUTHOR_HANDLE})</span>
      <span><a href="{P.SITE_URL}" target="_blank" rel="noopener">Project Site</a> &middot; <a href="{P.REPO_URL}" target="_blank" rel="noopener">GitHub</a></span>
    </div>
  </div>
</body>
</html>"""


class _WinJobObject:
    """Assign child processes to a Windows Job Object so they exit cleanly when the desktop host exits."""

    def __init__(self) -> None:
        self._handle = None
        if os.name != "nt":
            return
        try:
            kernel32 = ctypes.windll.kernel32
            job = kernel32.CreateJobObjectW(None, None)
            if not job:
                return

            class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
                _fields_ = [
                    ("PerProcessUserTimeLimit", ctypes.c_int64),
                    ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", ctypes.c_uint32),
                    ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", ctypes.c_uint32),
                    ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", ctypes.c_uint32),
                    ("SchedulingClass", ctypes.c_uint32),
                ]

            class IO_COUNTERS(ctypes.Structure):
                _fields_ = [(f, ctypes.c_uint64) for f in (
                    "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                    "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
                )]

            class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
                _fields_ = [
                    ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                    ("IoInfo", IO_COUNTERS),
                    ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t),
                ]

            info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            ok = kernel32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
            if ok:
                self._handle = job
            else:
                kernel32.CloseHandle(job)
        except Exception:
            self._handle = None

    def assign(self, proc: subprocess.Popen) -> None:
        if os.name != "nt" or not self._handle or not proc:
            return
        try:
            ctypes.windll.kernel32.AssignProcessToJobObject(self._handle, int(proc._handle))
        except Exception:
            pass

    def close(self) -> None:
        if os.name == "nt" and self._handle:
            try:
                ctypes.windll.kernel32.CloseHandle(self._handle)
            except Exception:
                pass
            self._handle = None


def _is_port_open(host: str, port: int, timeout: float = 0.4) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _probe_jeveration_health(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
        conn.request("GET", "/v1/health")
        resp = conn.getresponse()
        if resp.status != 200:
            return False
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return "engine_loaded" in data and "version" in data
    except Exception:
        return False


def _find_free_port(host: str, preferred: int) -> tuple[int, bool]:
    """Return (port, already_running_jeveration)."""
    if not _is_port_open(host, preferred):
        return preferred, False
    if _probe_jeveration_health(host, preferred):
        return preferred, True
    for candidate in range(preferred + 1, preferred + 40):
        if not _is_port_open(host, candidate):
            return candidate, False
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return s.getsockname()[1], False


def _wait_ready(host: str, port: int, timeout: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _probe_jeveration_health(host, port, timeout=0.6):
            return True
        time.sleep(0.25)
    return False


def _venv_python_ready() -> Optional[Path]:
    py = P.venv_python()
    if not py.is_file():
        return None
    return py


def _spawn_tray(host: str, port: int, job: _WinJobObject) -> Optional[subprocess.Popen]:
    if os.name != "nt":
        return None
    tray_script = P.bundled_path("tools/tray.ps1")
    if not tray_script.is_file():
        return None
    shell = "pwsh" if os.system("where pwsh >nul 2>nul") == 0 else "powershell"
    try:
        proc = subprocess.Popen(
            [
                shell,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-WindowStyle",
                "Hidden",
                "-File",
                str(tray_script),
                "-Url",
                f"http://{host}:{port}",
                "-Root",
                str(P.ROOT),
                "-HostPid",
                str(os.getpid()),
            ],
            cwd=str(P.ROOT),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        job.assign(proc)
        return proc
    except Exception:
        return None


def launch_studio(
    *,
    host: Optional[str] = None,
    port: Optional[int] = None,
    initial_tab: Optional[str] = None,
    headless: bool = False,
    no_desktop: bool = False,
    no_tray: bool = False,
) -> int:
    """Start the FastAPI backend + native pywebview window (or browser fallback)."""
    P.ensure_runtime_dirs()
    # Guard against PyInstaller `console=False` where sys.stdout / sys.stderr are None
    if sys.stdout is None or sys.stderr is None:
        _stdio_log = open(P.LOGS_DIR / "desktop.log", "a", encoding="utf-8", errors="replace", buffering=1)
        if sys.stdout is None:
            sys.stdout = _stdio_log
        if sys.stderr is None:
            sys.stderr = _stdio_log
    cfg = cfgmod.load()
    bind_host = host or cfg["server"]["api_host"]
    connect_host = "127.0.0.1" if bind_host in ("0.0.0.0", "::", "") else bind_host
    preferred_port = int(port or cfg["server"]["api_port"])

    chosen_port, already_up = _find_free_port(connect_host, preferred_port)
    job = _WinJobObject()
    server_proc: Optional[subprocess.Popen] = None
    uvicorn_server = None
    tray_proc: Optional[subprocess.Popen] = None
    log_fp = None

    frozen = getattr(sys, "frozen", False)
    venv_py = _venv_python_ready()
    needs_setup = not venv_py or P.missing_files([
        ("decoder512.pt", P.WEIGHTS_DIR / "decoder512.pt"),
        ("jeveration-backbone-Q4_K_M.gguf", P.GGUF_DIR / "jeveration-backbone-Q4_K_M.gguf"),
    ])
    tab = initial_tab or ("setup" if needs_setup else "studio")

    try:
        if not already_up:
            if frozen and venv_py is not None and (P.ROOT / "api.py").is_file():
                # Frozen exe delegates backend to full `.venv` Python so CUDA + PyTorch run natively!
                log_path = P.LOGS_DIR / "desktop-server.log"
                log_fp = open(log_path, "w", encoding="utf-8", errors="replace")
                cf = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
                server_proc = subprocess.Popen(
                    [
                        str(venv_py),
                        "-m",
                        "uvicorn",
                        "api:app",
                        "--host",
                        bind_host,
                        "--port",
                        str(chosen_port),
                        "--log-level",
                        "warning",
                    ],
                    cwd=str(P.ROOT),
                    stdout=log_fp,
                    stderr=subprocess.STDOUT,
                    creationflags=cf,
                )
                job.assign(server_proc)
                if not _wait_ready(connect_host, chosen_port, timeout=20.0):
                    # Fallback in-process if `.venv` failed to start uvicorn
                    try:
                        server_proc.terminate()
                    except Exception:
                        pass
                    server_proc = None
            if not already_up and server_proc is None:
                import uvicorn
                from api import app as fastapi_app

                uconfig = uvicorn.Config(fastapi_app, host=bind_host, port=chosen_port, log_level="warning", log_config=None)
                uvicorn_server = uvicorn.Server(uconfig)
                t = threading.Thread(target=uvicorn_server.run, daemon=True, name="jev-uvicorn")
                t.start()
                _wait_ready(connect_host, chosen_port, timeout=20.0)

        url = f"http://{connect_host}:{chosen_port}/?tab={tab}"
        if headless:
            print(f"Jeveration Studio API listening on {url}")
            while True:
                time.sleep(1.0)

        if not no_tray:
            tray_proc = _spawn_tray(connect_host, chosen_port, job)

        use_webview = False
        if not no_desktop:
            try:
                import webview  # type: ignore
                use_webview = True
            except ImportError:
                use_webview = False

        if use_webview:
            import webview  # type: ignore

            start_url = f"http://{connect_host}:{chosen_port}/splash?next={urllib.parse.quote('/?tab=' + tab)}"
            win = webview.create_window(
                f"{P.APP_NAME} v{P.get_version()}",
                url=start_url if not already_up else url,
                width=1380,
                height=880,
                min_size=(960, 640),
                background_color="#090b10",
                text_select=True,
            )
            icon_ico = P.web_dir() / "icon.ico"
            gui_kw = {"gui": "edgechromium"} if os.name == "nt" else {}
            if icon_ico.is_file() and os.name == "nt":
                try:
                    webview.start(**gui_kw)
                except TypeError:
                    webview.start()
            else:
                webview.start(**gui_kw)
        else:
            webbrowser.open(url)
            if already_up:
                return 0
            print(f"Jeveration Studio opened in browser: {url} (Ctrl+C to quit)")
            while True:
                if server_proc is not None and server_proc.poll() is not None:
                    break
                time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        if uvicorn_server is not None:
            uvicorn_server.should_exit = True
        for proc in (tray_proc, server_proc):
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=3.0)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
        job.close()
        if log_fp is not None:
            try:
                log_fp.close()
            except OSError:
                pass
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Jeveration Studio Desktop Launcher")
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--tab", default=None, choices=["studio", "gallery", "setup", "api", "settings"])
    ap.add_argument("--setup", action="store_true", help="Open directly on Engine & Setup tab")
    ap.add_argument("--no-desktop", action="store_true", help="Open in default browser instead of pywebview")
    ap.add_argument("--no-tray", action="store_true", help="Disable Windows system tray helper")
    ap.add_argument("--headless", action="store_true", help="Run API server without UI window")
    args = ap.parse_args(argv)
    return launch_studio(
        host=args.host,
        port=args.port,
        initial_tab="setup" if args.setup else args.tab,
        headless=args.headless,
        no_desktop=args.no_desktop,
        no_tray=args.no_tray,
    )


if __name__ == "__main__":
    raise SystemExit(main())
