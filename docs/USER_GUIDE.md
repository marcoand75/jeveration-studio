# Jeveration Studio — User Guide

**Jeveration Studio** runs single-pass (**System-One**) Text-to-Image synthesis and indoor Dense Prediction locally on your GPU without iterative diffusion denoising steps.

---

## 1. Quick Start

### Option A — Windows Executable / Portable Package
1. Extract `Jeveration-Studio-1.0.0-win64-portable.zip` (or run the Inno Setup installer).
2. Double-click `JeverationStudio.exe` (or `JeverationStudio.vbs` / `start.bat`).
3. If your environment is not set up yet, Studio automatically opens on **Engine & Setup**. Click actions **1 → 4** sequentially to create `.venv`, install PyTorch CUDA dependencies, download the models (~17 GB), and compile `jev-backbone.exe` (or run `setup.ps1` once in PowerShell).

### Option B — From Source (Git)
```powershell
git clone https://github.com/marcoand75/jeveration-studio.git
cd jeveration-studio
.\setup.ps1
.\start.bat
```
Linux / WSL:
```bash
./setup.sh && ./start.sh
```

---

## 2. Studio Interface

- **Header**: Live engine indicator, GPU VRAM telemetry, font scaling (`XS / S / M / L / XL`), **Dark / Light theme** toggle, and **IT / EN** bilingual switch.
- **Tab 1 — Studio**:
  - **Text-to-Image**: Type an English prompt (or pick a preset), choose seed + batch count (1–4), and click **Generate image**. First generation after loading triggers warmup; subsequent passes run in ~4 seconds on an RTX 4060 8 GB.
  - **Dense Prediction**: Upload a 4:3 room photo (or click one of the bundled `room_1.png..room_4.png` samples), select `Segmentation (NYUv2)`, `Metric Depth`, and/or `Surface Normals`, and click **Run Dense Prediction**.
  - **Image-to-Image**: Active when using the **PyTorch** engine on Linux/WSL with Triton (`hed`, `depth`, `colorize`, `anime`, `ghibli`, `watercolor`).
  - **Right Sidebar**: Load/Unload engine in one click, inspect the real-time VRAM / RAM / CPU sparkline, and preview or reuse outputs.
- **Tab 2 — Gallery**: Filter generated images by type (`t2i`, `dense`, `i2i`), search prompts, zoom into PNGs via the lightbox, reuse prompt/seed settings, download, or delete individual/all items.
- **Tab 3 — Engine & Setup**: Switch between `gguf` and `pytorch`, inspect capability badges, monitor checklist items, and run automated setup actions with a live log console.
- **Tab 4 — Logs & API**: Inspect request timings and call local REST / WebSocket endpoints (`/docs` opens Swagger UI).
- **Tab 5 — Settings & About**:
  - **Simplified Settings**: Configure engine defaults, auto-load on startup, port, UI language/theme, and storage directories via the interactive **Folder Picker** modal (plus an optional raw `studio.toml` editor).
  - **GitHub Updates**: Check `marcoand75/jeveration-studio` for newer releases and update safely while preserving `studio.toml`, `weights/`, `models/`, and `gallery/`.
  - **Author, Licenses & Credits**: View project attribution, PolyForm Noncommercial 1.0.0 details, third-party licenses, and academic citation.
  - **Built-in Documentation**: Read every Studio guide offline directly inside the UI.

---

## 3. Command-Line Usage

```bash
python generate.py --engine gguf --prompt "A red fox in fresh snow, golden hour" --seed 0 --out fox.png
python dense_predict.py --engine gguf --image examples/room_1.png --out-dir dense_out
python setup_ui.py --check
python api.py --port 8077
```
