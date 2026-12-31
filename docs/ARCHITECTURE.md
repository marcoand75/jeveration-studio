# Jeveration Studio — System Architecture

Jeveration Studio wraps **System-One one-pass generative modeling** ([arXiv:2611.24738](https://arxiv.org/abs/2611.24738)) into a local-first studio with two selectable inference backends, a FastAPI + WebSocket backend, a Cyber-Editorial Dual-Theme/Bilingual Web UI, and an optional native Windows `pywebview` desktop shell.

## High-Level Topology

```
+-------------------------------------------------------------------------+
| Desktop / Browser Client (ui/desktop.py · pywebview / Edge / Chrome)    |
|  ui/web/index.html · app.js · design-system.css · i18n.json (IT / EN)   |
+------------------------------+------------------------------------------+
                               | HTTP REST (/v1/*) + WebSocket (/ws/events)
                               v
+-------------------------------------------------------------------------+
| FastAPI Server (api.py · 127.0.0.1:8077)                                |
|  - ui/manager.py    (single loaded engine + lock + request log)         |
|  - ui/config.py     (atomic tomlkit config studio.toml)                 |
|  - ui/gallery.py    (PNG files + gallery/index.jsonl + stats)           |
|  - ui/setup_checks.py (checks + threaded .venv/deps/hf/cmake runner)    |
|  - ui/updater.py    (GitHub Releases checker + safe zip/tar updater)    |
+------+-------------------------------------------+----------------------+
       |                                           |
       v (Default on Windows/CUDA)                 v (Linux / WSL + Triton)
+-------------------------------+         +-------------------------------+
| GGUFEngine (ui/engines.py)    |         | PyTorchEngine (ui/engines.py) |
|  t2i_gguf.py / dense_gguf.py  |         |  jeveration/pipeline.py       |
|  + jev-backbone binary pipe   |         |  BF16 Qwen3.5-4B (FLA/Triton) |
|  (stdin/stdout int32/f32)     |         |  Text-to-Image, Dense, I2I    |
+-------------------------------+         +-------------------------------+
```

## Key Architectural Choices

1. **Lazy `torch` Initialization**: Importing `ui.engines` never imports `torch` at module load time (`_require_torch()`). This allows `api.py`, setup diagnostics, `settings`, and `JeverationStudio.exe` to boot instantaneously even on a fresh PC before `.venv` or CUDA PyTorch is installed.
2. **Binary `jev-backbone` Bridge**: On Windows, `flash-linear-attention` requires Triton for the fast Gated DeltaNet path. The GGUF engine bypasses this cleanly by spawning `gguf_src/tools/jev-backbone.exe` (compiled against `llama.cpp` + CUDA/CPU) and exchanging binary tensors (`[n_prefix, n_decision]` int32 arrays + float32 embeddings) over `stdin`/`stdout`, logging helper stderr to `logs/jev-backbone.log`.
3. **Lightweight Packaged Executable + External `.venv` Delegation**: `JeverationStudio.exe` stays ~30 MB by excluding multi-gigabyte `torch` wheels from PyInstaller. At runtime (`ui/desktop.py`), if `ROOT\.venv\Scripts\python.exe` exists, the executable supervises FastAPI inside `.venv` under a Windows Job Object (`KILL_ON_JOB_CLOSE`); on a fresh PC without `.venv`, it launches FastAPI in-process directly on `/?tab=setup` so the user can bootstrap the environment visually.
4. **Comment-Preserving Atomic Config**: `ui/config.py` uses `tomlkit` + `.toml.tmp` -> `os.replace()` so user comments in `studio.toml` are preserved and partial writes never corrupt configuration.
