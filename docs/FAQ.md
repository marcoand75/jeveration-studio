# Frequently Asked Questions (FAQ)

### Why is Image-to-Image disabled when using the GGUF engine?
On Windows, `flash-linear-attention` / Triton kernels do not have official PyTorch wheels. The GGUF engine runs the Qwen3.5-4B backbone via `jev-backbone.exe` (`llama.cpp`) for single-pass Text-to-Image and Dense Prediction. On Linux/WSL2 with Triton installed, switching to the `pytorch` engine enables full `hed`, `depth`, `colorize`, `anime`, `ghibli`, and `watercolor` Image-to-Image workflows.

### How much VRAM and disk space do I need?
- **GGUF Q4_K_M + CUDA** runs comfortably inside **8 GB VRAM** (e.g., RTX 4060 Laptop GPU uses ~5–6 GB VRAM).
- **Disk space**: ~17 GB with all models including optional `Qwen3.5-4B` BF16 backbone, or ~9 GB with just `weights/`, `clip/`, `tatitok/`, and `jeveration_qwen35_4b-Q4_K_M.gguf`.

### Can I update Jeveration Studio without re-downloading models?
Yes. In **Settings & About → GitHub Updates**, clicking **Download & Update** backs up `studio.toml` to `data/backups/`, verifies archive contents, and preserves `studio.toml`, `weights/`, `models/`, `gallery/`, `.venv/`, and compiled `*.exe` / `*.dll` binaries in `gguf_src/tools/`.

### Why did `jev-backbone.exe` log something to `logs/jev-backbone.log`?
All stderr output from `llama.cpp` (CUDA device allocation, KV cache info, or backend diagnostics) is captured cleanly to `logs/jev-backbone.log` instead of popping up console windows or polluting stdout. If the helper exits abnormally, the last lines of `logs/jev-backbone.log` are surfaced directly in the error banner and API response.

### How do I move `weights/` or `gallery/` to another drive?
Open **Settings & About → Simplified Settings**, click **Browse...** beside `weights_dir`, `models_dir`, `gguf_dir`, or `gallery_dir`, pick a target folder on another drive, and click **Save settings**. Paths are written atomically to `studio.toml`.

### Is commercial use allowed?
No. Both the Jeveration research weights and Jeveration Studio authored code are licensed under **PolyForm Noncommercial 1.0.0** ([LICENSE.md](../LICENSE.md)).
