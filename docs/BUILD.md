# Build Guide — Native Helper, Executable & Packages

This guide describes how to build every binary component of **Jeveration Studio**.

---

## 1. Building the `jev-backbone` llama.cpp Helper

### Windows (CUDA + MSVC)
Prerequisites:
- Visual Studio 2022 or VS 2022 Build Tools (Desktop development with C++)
- NVIDIA CUDA Toolkit (v12.x or v13.x with `nvcc.exe`)
- `cmake` and `git`

Run:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\gguf_src\tools\build_helper.ps1
```
Output placed into `gguf_src\tools\`:
- `jev-backbone.exe`
- `ggml.dll`, `ggml-base.dll`, `ggml-cpu.dll`, `ggml-cuda.dll`, `llama.dll`

### Linux / WSL
```bash
bash ./gguf_src/tools/build_helper.sh
```

---

## 2. Building the Windows Standalone Executable (`JeverationStudio.exe`)

Prerequisites: active `.venv` with `pyinstaller>=6.0` and `pywebview>=5.0`.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\build_exe.ps1
```
Output:
- `dist\JeverationStudio\JeverationStudio.exe` (~30 MB lightweight desktop/FastAPI bundle excluding multi-GB PyTorch wheels; delegates automatically to local `.venv` when present or boots directly into Setup Wizard on a fresh PC).
- `dist\Jeveration-Studio-<VERSION>-win64-exe.zip`

---

## 3. Building the Complete Portable Package

```powershell
# Windows ZIP
pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\build_portable.ps1

# Linux tar.gz
bash ./tools/build_portable.sh
```
Outputs in `dist/`:
- `Jeveration-Studio-<VERSION>-win64-portable.zip`
- `Jeveration-Studio-<VERSION>-linux.tar.gz`

---

## 4. Generating Checksums

All build scripts update `dist\SHA256SUMS.txt` cleanly. See [INSTALLER.md](INSTALLER.md) for the Windows Inno Setup `.exe` installer build.
