# Windows Inno Setup Installer Guide

Jeveration Studio provides an [Inno Setup 6](https://jrsoftware.org/isinfo.php) installer definition at [packaging/installer/JeverationStudio.iss](../packaging/installer/JeverationStudio.iss).

## Prerequisites

1. Build the desktop bundle first:
   ```powershell
   pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\build_exe.ps1
   ```
2. Install Inno Setup 6 (`ISCC.exe`), for example via Winget:
   ```powershell
   winget install JRSoftware.InnoSetup
   ```

## Build the Setup `.exe`

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\build_installer.ps1
```

This compiles `dist\Jeveration-Studio-<VERSION>-win64-setup.exe` and refreshes `dist\SHA256SUMS.txt`.

## Installer Behavior

- Installs per-user by default (`{localappdata}\Programs\Jeveration Studio`) so UAC elevation is not required.
- Creates Start Menu entries (`Jeveration Studio`, `Setup Wizard`, `Uninstall`) and optional Desktop shortcut.
- Bundles `JeverationStudio.exe`, runtime scripts (`api.py`, `app_ui.py`, `setup_ui.py`, `setup.ps1`, `start.bat`, `tools/`, `ui/`, `jeveration/`, `gguf_src/`, `docs/`, `LICENSE.md`, `THIRD_PARTY_LICENSES.md`, `studio.toml`).
- Preserves user `weights/`, `models/`, `gallery/`, `.venv/`, and modified `studio.toml` (`onlyifdoesntexist uninsneveruninstall`).
