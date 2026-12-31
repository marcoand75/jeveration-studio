<div align="center">
  <img src="ui/web/icon.svg" alt="Jeveration Studio" width="96" height="96" />
  <h1>Jeveration Studio</h1>
  <p><strong>Local System-One Generative Studio · One-Pass Text-to-Image &amp; Dense Prediction</strong></p>
  <p>
    <a href="https://github.com/marcoand75/jeveration-studio/releases"><img src="https://img.shields.io/badge/release-v1.0.0-ffa940?style=flat-square" alt="Release v1.0.0" /></a>
    <a href="https://marcoand75.github.io/jeveration-studio/"><img src="https://img.shields.io/badge/docs-project%20site-37d4a0?style=flat-square" alt="Project Site" /></a>
    <a href="LICENSE.md"><img src="https://img.shields.io/badge/license-PolyForm%20NC%201.0.0-64748b?style=flat-square" alt="License" /></a>
    <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux-38bdf8?style=flat-square" alt="Platform" />
    <img src="https://img.shields.io/badge/theme-Dark%20%26%20Light%20%7C%20IT%20%26%20EN-c2410c?style=flat-square" alt="Dual Theme & Bilingual" />
  </p>
  <p>
    <strong>English</strong> · <a href="README.it.md">Italiano</a> ·
    <a href="https://marcoand75.github.io/jeveration-studio/">Project Site</a> ·
    <a href="https://github.com/marcoand75/jeveration-studio/releases">Downloads</a> ·
    <a href="https://marcoand75.github.io/">Author Hub</a>
  </p>
</div>

---

**Jeveration Studio** is a desktop and REST API studio for **Jeveration** (*"Jeveration: One-Pass System-One Generative Modeling"*, [arXiv:2611.24738](https://arxiv.org/abs/2611.24738)). It runs **512×512 single-pass Text-to-Image synthesis** and **indoor Dense Prediction** (13-class NYUv2 segmentation, metric depth, surface normals) locally — including on **8 GB VRAM Windows GPUs** via the `Q4_K_M` GGUF `llama.cpp` bridge.

## Key Features

- **Unified Cyber-Editorial Desktop & Web UI**: Dual-Theme (**Dark / Light**) and Bilingual (**IT / EN**) interface served by FastAPI (`api.py`) with optional native `pywebview` desktop window, splash screen, Windows System Tray (`tools/tray.ps1`), and silent `JeverationStudio.vbs` launcher.
- **Two Inference Backends**:
  - **GGUF (`Q4_K_M`, default)**: Runs natively on Windows & Linux via `gguf_src/tools/jev-backbone.exe` (`llama.cpp` + CUDA/CPU) — ideal for 8 GB VRAM GPUs (~4.3s per 512×512 image after load on RTX 4060 Laptop).
  - **PyTorch (`BF16`)**: Full reference pipeline (`jeveration/pipeline.py`) for Linux/WSL2 with Triton + `flash-linear-attention`, adding 6 Image-to-Image tasks (`hed`, `depth`, `colorize`, `anime`, `ghibli`, `watercolor`).
- **Live Telemetry & Gallery**: WebSocket (`/ws/events`) VRAM / RAM / CPU sparkline, gallery browser with kind filters, prompt search, lightbox zoom, prompt/seed reuse, and safe confirmation guards.
- **Simplified Settings & Folder Picker**: Visual `studio.toml` editor with interactive folder browser modal, comment-preserving atomic `tomlkit` saves, and collapsible raw TOML mode.
- **Built-in GitHub Releases Updater**: Automatic release checks against `marcoand75/jeveration-studio`, HTTPS URL allowlist, Zip-Slip/symlink protection, `studio.toml` backups, and full preservation of `weights/`, `models/`, `gallery/`, and `.venv/`.

## Screenshots

| Studio — Dark Theme (IT) | Studio — Light Theme (EN) |
|---|---|
| ![Jeveration Studio Dark IT](docs/UI/screenshots/studio_dark_it.png) | ![Jeveration Studio Light EN](docs/UI/screenshots/studio_light_en.png) |

## Quick Start

### Windows (Executable / Portable)
1. Download `Jeveration-Studio-1.0.0-win64-portable.zip` (or the setup installer) from [GitHub Releases](https://github.com/marcoand75/jeveration-studio/releases).
2. Extract and launch `JeverationStudio.exe` (or `start.bat` / `JeverationStudio.vbs`).
3. If running on a fresh PC, follow actions **1 → 4** in **Engine & Setup** to create `.venv`, install CUDA PyTorch, download models, and compile `jev-backbone.exe`.

### From Source
```powershell
git clone https://github.com/marcoand75/jeveration-studio.git
cd jeveration-studio
.\setup.ps1      # Windows (or ./setup.sh on Linux/WSL)
.\start.bat      # Windows (or ./start.sh on Linux/WSL)
```

### CLI Tools
```bash
python generate.py --engine gguf --prompt "A red fox in fresh snow, golden hour" --seed 0 --out fox.png
python dense_predict.py --engine gguf --image examples/room_1.png --out-dir dense_out
python setup_ui.py --check
python api.py --port 8077
```

## Documentation

| Document | Description |
|---|---|
| [User Guide](docs/USER_GUIDE.md) | Interface walkthrough, generation modes, gallery & CLI |
| [Architecture](docs/ARCHITECTURE.md) | System-One topology, `jev-backbone` bridge, lazy `torch` & packaging |
| [Models & Weights](docs/MODELS.md) | Folder layout, upstream sources, VRAM & engine matrix |
| [REST & WebSocket API](docs/API.md) | All `/v1/*` endpoints, JSON/multipart examples & `/ws/events` |
| [Build Guide](docs/BUILD.md) | Compile `jev-backbone`, PyInstaller `.exe`, portable ZIP & Linux `.tar.gz` |
| [Installer Guide](docs/INSTALLER.md) | Windows Inno Setup `.iss` build |
| [Release Process](docs/RELEASE.md) | Versioning, checks, artifacts & GitHub Actions |
| [FAQ](docs/FAQ.md) | Troubleshooting, VRAM, updates & licensing |
| [Architecture Decisions](docs/DECISIONS.md) | ADRs explaining key design choices |
| [Site Profile](docs/SITE-PROFILE.md) · [Site Guide](docs/SITE-TEMPLATE_GUIDE.md) | Multi-page GitHub Pages (`docs/site/`) specification |

## Verification

```bash
python -m pytest tests -v
python setup_ui.py --check
python tools/check_site.py
```

## Author, License & Credits

- **Author**: **Marco Andreacchio** (`@marcoand75`) · [marcoand75.github.io](https://marcoand75.github.io/) · [GitHub](https://github.com/marcoand75)
- **License**: **PolyForm Noncommercial License 1.0.0** ([LICENSE.md](LICENSE.md)) — noncommercial use only.
- **Third-Party Licenses & Notices**: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) · [NOTICE](NOTICE)
- **Research Credits**:
  - `Carol-lyh/Jeveration` & `linlinlinlinsdada/Jeveration` — paper & PyTorch pipeline (`arXiv:2611.24738`)
  - `Meshwa/Jeveration-GGUF` — Qwen3.5-4B `Q4_K_M` GGUF backbone & `jev-backbone` bridge
  - `Qwen/Qwen3.5-4B` (Apache 2.0) · `bytedance/TA-TiTok` (Apache 2.0) · `openai/clip-vit-large-patch14` (MIT) · `ggml-org/llama.cpp` (MIT)
