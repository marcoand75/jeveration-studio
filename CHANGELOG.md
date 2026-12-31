# Changelog

All notable changes to **Jeveration Studio** are documented in this file.  
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-12-31

See full bilingual release notes in [docs/RELEASE_NOTES/1.0.0.md](docs/RELEASE_NOTES/1.0.0.md).

### Added
- **Unified Dual-Theme & Bilingual Studio Web UI (`ui/web/`)**: Cyber-Editorial Dark & Light themes, full Italian (`it`) / English (`en`) runtime switch (`ui/web/i18n.json`), font scaling (`XS–XL`), Amber/Teal visual identity (`data-section="ai"`), and responsive layout replacing separate Gradio prototypes.
- **Native Desktop Launcher & System Tray (`ui/desktop.py`, `tools/tray.ps1`, `JeverationStudio.vbs`)**: Optional `pywebview` window with branded splash screen, Windows Job Object cleanup, automatic `.venv` delegation when frozen, and browser fallback (`--no-desktop`).
- **Simplified Settings & Folder Picker**: Form-based `studio.toml` configuration (`PATCH /v1/settings`) with interactive `/v1/fs/browse` folder modal, comment-preserving atomic `tomlkit` saves, and collapsible raw TOML editor (`PUT /v1/settings/raw`).
- **Built-in GitHub Releases Updater (`ui/updater.py`)**: Checks `marcoand75/jeveration-studio`, restricts downloads to official HTTPS release URLs, guards against Zip-Slip/symlink traversal, backs up `studio.toml` to `data/backups/`, and preserves `weights/`, `models/`, `gallery/`, `.venv/`, and compiled CUDA helpers.
- **Live Telemetry & Gallery UX**: 2-second WebSocket (`/ws/events`) sparkline plotting VRAM, RAM, and CPU; lightbox preview; kind filter; prompt search; reuse prompt/seed; confirmation dialog for bulk clear.
- **Complete Docs, Governance & Packaging**: `README.it.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `NOTICE`, `docs/USER_GUIDE.md`, `docs/ARCHITECTURE.md`, `docs/MODELS.md`, `docs/BUILD.md`, `docs/INSTALLER.md`, `docs/RELEASE.md`, `docs/FAQ.md`, `docs/DECISIONS.md`, `docs/SITE-PROFILE.md`, `docs/SITE-TEMPLATE_GUIDE.md`, `docs/RELEASE_NOTES/1.0.0.md`, PyInstaller spec, Inno Setup script, Linux desktop entry, CI/CD workflows, and offline `pytest` suite (`tests/`).
- **Multi-Page Project Site (`docs/site/`)**: Upgraded to `SITE_STANDARD.md` v2.1 with `index.html`, `download.html`, `architecture.html`, `models.html`, `install.html`, `api.html`, `docs.html`, `404.html`, Amber/Teal `favicon.svg`, and unclipped 1200×630 `og-cover.png`.

### Changed
- `api.py`: Version read dynamically from `VERSION`; added `lifespan` auto-load/unload, multipart upload support and `include_b64` on `/v1/dense` and `/v1/i2i`, safe confirmation guard on `DELETE /v1/gallery`, `/v1/system`, `/v1/settings`, `/v1/fs/browse`, `/v1/setup/*`, `/v1/updates/*`, `/v1/docs/{id}`, `/v1/examples`, `/examples`, `/favicon.ico`, and `/ws/events`.
- `ui/engines.py`: Truly lazy `torch` import (`torch = None` until `_require_torch()`), keeping startup/setup/CLI instantaneous without loading PyTorch CUDA DLLs.
- `ui/setup_checks.py`: Fast `importlib.util.find_spec` & metadata checks (`setup_ui.py --check` runs in ~1s), dynamic disk threshold (`2 GB` when models are already present), CUDA 12/13 auto-detection, and Windows `CREATE_NO_WINDOW`.
- `requirements.txt`: Removed mandatory `gradio` dependency; added `httpx`, `tomlkit`, `python-multipart`, and `pywebview` (Windows).

### Fixed
- `GGUFEngine.unload()` now terminates `jev-backbone.exe` and closes `logs/jev-backbone.log`, eliminating leaked VRAM/handles.
- Fixed `-DLLANA_BUILD_SERVER=OFF` typo -> `-DLLAMA_BUILD_SERVER=OFF` in `gguf_src/tools/build_helper.ps1`, added `vswhere.exe` VS 2022 + CUDA 12/13 auto-detection, and added Linux/WSL `gguf_src/tools/build_helper.sh`.
- Fixed gallery ID collision risk and safe cross-drive `entry_path()` resolution.
- Added `CREATE_NO_WINDOW` to `nvidia-smi` and setup subprocess calls on Windows.

## [0.1.0] — 2026-12-03
- Initial Jeveration Studio prototype with GGUF Q4_K_M Windows support, PyTorch pipeline wrapper, CLI scripts (`generate.py`, `dense_predict.py`, `image_to_image.py`), Gradio UI prototype, FastAPI v0.1 endpoints, and single-page documentation site.
