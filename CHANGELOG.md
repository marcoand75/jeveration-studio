# Changelog

All notable changes to Jeveration Studio are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-12-04

First public release: a local, ready-to-use manager around the pre-trained
Jeveration text-to-image model (arXiv:2611.24738).

### Added

- **Studio UI** (`app_ui.py`, Gradio): engine load/unload (GGUF + PyTorch),
  live statistics (VRAM, RAM, disk, generated images and bytes), request log,
  text-to-image generation (prompt, seed, image count) and gallery with download.
- **Setup launcher** (`setup_ui.py`): every requirement as a green/red tick
  (Python 3.12 venv, torch CUDA, packages, GPU, weights, models, GGUF, cmake,
  nvcc, llama.cpp helper, disk) with one-click corrective actions, plus a
  `studio.toml` editor and automatic venv bootstrap.
- **REST API** (`api.py`, FastAPI + OpenAPI): `/v1/health`, `/v1/engines`,
  `/v1/engine/load`, `/v1/engine/unload`, `/v1/generate`, `/v1/i2i`,
  `/v1/dense`, `/v1/gallery`, `/v1/requests`.
- **Command-line tools**: `generate.py`, `dense_predict.py`,
  `image_to_image.py` (engine-aware, GGUF by default) and `setup.ps1`.
- **GGUF engine on Windows**: llama.cpp (CUDA) + PyTorch codec/decoder, with the
  local Windows/GPU-offload patches in `gguf_src/tools/jev_backbone.cpp`.
- **Settings**: `studio.toml` (paths, engine, device, threads, ports).
- **Project site** (`docs/site/`): bilingual (IT/EN) static site following
  `docs/SITE_TEMPLATE_GUIDE.md`, with `tools/check_site.py` validation and the
  `Site` GitHub Actions workflow.
- **Documentation**: `README.md`, `docs/API.md`, `THIRD_PARTY_LICENSES.md`,
  `LICENSE.md` (PolyForm Noncommercial 1.0.0).

### Notes

- The **PyTorch engine** needs Triton (flash-linear-attention), which has no
  Windows wheel: on Windows use the **GGUF** engine, or run on Linux/WSL.
  Image-to-image is available only in the PyTorch engine.
- Verified on an RTX 4060 Laptop (8 GB VRAM): engine load 13–31 s, generation
  0.4–1.3 s per 512×512 image after warm-up, dense prediction 15–40 s.

[0.1.0]: https://github.com/marcoand75/jeveration-studio/releases/tag/v0.1.0