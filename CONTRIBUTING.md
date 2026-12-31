# Contributing to Jeveration Studio

Thank you for your interest in contributing to **Jeveration Studio**!

## Scope & License Reminder

Jeveration Studio's source code and Jeveration model weights are distributed under the **PolyForm Noncommercial License 1.0.0** ([LICENSE.md](LICENSE.md)).  
Third-party model weights, tokenizers, and runtime libraries remain governed by their own licenses listed in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

## Development Setup

```bash
git clone https://github.com/marcoand75/jeveration-studio.git
cd jeveration-studio
```

- **Windows**: Run `.\setup.ps1` (or launch `setup_ui.py`) to create `.venv` (Python 3.12+), install CUDA PyTorch & Studio dependencies, download weights, and build `jev-backbone.exe`.
- **Linux / WSL**: Run `./setup.sh` (or `./start.sh`).

## Running Tests & Site Checks

All offline unit, REST API, updater, i18n parity, and build sanity tests run without GPU weights:

```bash
python -m pytest tests -v
python setup_ui.py --check
python tools/check_site.py
```

## Coding & Documentation Standards

1. **Dual-Theme & Bilingual Parity**: Every Studio UI string in [ui/web/index.html](ui/web/index.html) and [ui/web/app.js](ui/web/app.js) must have matching `"it"` and `"en"` entries in [ui/web/i18n.json](ui/web/i18n.json). Both `[data-theme="dark"]` and `[data-theme="light"]` tokens from [ui/web/design-system.css](ui/web/design-system.css) must maintain accessible contrast.
2. **Website Validation**: Any edits under `docs/site/` must pass `python tools/check_site.py` cleanly.
3. **Never Commit Weights or Secrets**: Large binaries (`weights/`, `models/`, `gallery/`, `.venv/`, `dist/`, `build/`, `*.gguf`, `*.pt`, `*.safetensors`) are gitignored.
4. **Pull Requests**: Keep commits focused, reference related issues or docs, and confirm `pytest tests -v` and `tools/check_site.py` pass before opening a PR against `main`.
