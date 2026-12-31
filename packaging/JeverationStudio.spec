# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Jeveration Studio (lightweight desktop + FastAPI launcher).

Excludes multi-GB ML packages (torch/transformers/open_clip/fla) so the executable
stays ~30 MB and launches immediately on any Windows PC to run Setup or delegate
inference to a local `.venv` containing CUDA PyTorch.
"""
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent

datas = [
    (str(ROOT / "VERSION"), "."),
    (str(ROOT / "studio.toml"), "."),
    (str(ROOT / "LICENSE.md"), "."),
    (str(ROOT / "THIRD_PARTY_LICENSES.md"), "."),
    (str(ROOT / "NOTICE"), "."),
    (str(ROOT / "README.md"), "."),
    (str(ROOT / "README.it.md"), "."),
    (str(ROOT / "CHANGELOG.md"), "."),
    (str(ROOT / "ui" / "web"), "ui/web"),
    (str(ROOT / "docs" / "USER_GUIDE.md"), "docs"),
    (str(ROOT / "docs" / "ARCHITECTURE.md"), "docs"),
    (str(ROOT / "docs" / "MODELS.md"), "docs"),
    (str(ROOT / "docs" / "API.md"), "docs"),
    (str(ROOT / "docs" / "BUILD.md"), "docs"),
    (str(ROOT / "docs" / "INSTALLER.md"), "docs"),
    (str(ROOT / "docs" / "FAQ.md"), "docs"),
    (str(ROOT / "docs" / "DECISIONS.md"), "docs"),
    (str(ROOT / "tools" / "tray.ps1"), "tools"),
    (str(ROOT / "examples"), "examples"),
]

hiddenimports = [
    "uvicorn",
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.wsproto_impl",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "fastapi",
    "starlette",
    "pydantic",
    "httpx",
    "tomlkit",
    "psutil",
    "multipart",
    "webview",
    "api",
    "ui",
    "ui.desktop",
    "ui.paths",
    "ui.config",
    "ui.gallery",
    "ui.engines",
    "ui.manager",
    "ui.setup_checks",
    "ui.updater",
    "ui.images_util",
    "ui.webui",
    "ui.setup_ui",
]

excludes = [
    "torch",
    "torchvision",
    "torchaudio",
    "transformers",
    "open_clip",
    "timm",
    "fla",
    "triton",
    "scipy",
    "sklearn",
    "matplotlib",
    "pandas",
    "gradio",
    "pytest",
    "IPython",
    "jupyter",
    "tkinter",
]

a = Analysis(
    [str(ROOT / "app_ui.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="JeverationStudio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ROOT / "ui" / "web" / "icon.ico"),
    version=str(ROOT / "packaging" / "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="JeverationStudio",
)
