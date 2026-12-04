# Jeveration Studio

**Local engine manager, setup launcher, Studio UI and REST API for the [Jeveration](https://github.com/Carol-lyh/Jeveration)
text-to-image model.**

![Images generated locally by Jeveration Studio: a red fox in snow, a lone pine tree at dawn, a lighthouse at sunset, a tiny dragon in a teacup](docs/assets/teaser.webp)

Jeveration Studio does **not** train or convert the model: it runs the **already released weights**, keeps every
requirement of your machine in check, and gives you one place to load/stop the engine, ask for images and browse
the results — from a desktop UI, from a setup launcher, or from a REST API that other programs and AIs can call.

**Project site: <https://marcoand75.github.io/jeveration-studio/>** (repository private; the site follows
[`docs/SITE-TEMPLATE_GUIDE.md`](docs/SITE_TEMPLATE_GUIDE.md), verified with `tools/check_site.py`).

The **gguf** engine (recommended) runs a quantized Q4_K_M copy of the frozen Qwen3.5-4B+LoRA backbone inside
**llama.cpp with CUDA**, and the Jeveration heads + TA-TiTok decoder in PyTorch on the GPU: on an 8 GB laptop GPU
it uses about 5 GB of VRAM and answers a 512×512 image in **about one second** after warm-up. The **pytorch**
engine is the original, unquantized pipeline (all tasks, including image-to-image) and needs a Linux/WSL GPU where
`triton` is installable.

- Setup launcher: **`setup_ui.py`** — every requirement as a green/red tick, and the action that fixes it
- Studio UI: **`app_ui.py`** — engine, statistics, requests, generation, gallery
- REST API: **`api.py`** — `/v1/...` endpoints, OpenAPI docs at `/docs`
- Settings: **`studio.toml`** (paths, default engine, ports)

## Why Jeveration (vs. other image generators)

Most text-to-image models are **diffusion** models: they start from noise and refine it over
**20–50 forward passes** of a denoiser, one task per model family.

**Jeveration is a "System One" model**: a frozen vision-language model (Qwen3.5-4B + a rank-256 LoRA)
that returns the **whole 512×512 image as one joint decision in a single forward pass** — no diffusion
steps. The image is 128 TA-TiTok "decision tokens" decided together (causal prompt + bidirectional
decision tokens), then decoded by the TA-TiTok 512-px decoder.

| | Jeveration | Typical diffusion model |
|---|---|---|
| Forward passes per image | **1** | 20–50 |
| Speed (paper, 1× H200) | **78 ms** | hundreds of ms |
| Tasks from one checkpoint | text-to-image, image-to-image (hed/depth/colorize/3 styles), dense prediction (seg/depth/normals) | usually separate models |
| Output | 512×512, one joint decision | 512×512, iterative denoising |

On an **RTX 4060 Laptop (8 GB)** with the GGUF Q4_K_M engine, Jeveration Studio generates a 512×512
image in **0.4–1.3 s after warm-up** (engine load 13–31 s once per session).

## Examples (generated locally, measured times)

| Image | Time | Seed |
|---|---|---|
| A red fox in fresh snow, golden hour | 4.2 s (first run, incl. warm-up) | 0 |
| A lone pine tree on a small island, at dawn | 0.47 s | 102 |
| A lighthouse on a cliff at sunset (CLI) | 0.74 s | — |
| A tiny dragon sleeping in a porcelain teacup | 3.8 s | 42 |

All four are 512×512, generated on the RTX 4060 Laptop with the GGUF engine, one request at a time
(see `docs/site/assets/examples/`).

## Requirements — using the released model

| | GGUF engine (recommended) | PyTorch engine (original pipeline) |
|---|---|---|
| GPU | NVIDIA, CUDA 12.x driver, **≥ 6 GB VRAM** (8 GB tested on RTX 4060) | NVIDIA GPU with **≥ 12 GB VRAM**, Linux/WSL |
| CPU | 4+ cores (llama.cpp threads) | 8+ cores |
| RAM | 16 GB (8 GB comfortable) | 24 GB (the bf16 backbone is ~8 GB) |
| VRAM in use | ~5 GB (weights 2.6 GB + heads/decoder/CLIP ~2 GB + 0.25 GB buffer) | ~13–16 GB bf16 |
| Disk | **17 GB** (weights 6.5 + GGUF 2.7 + TA-TiTok 1.5 + CLIP 1.6 + venv ~5) | **26 GB** with the Qwen safetensors (+8.7 GB) |
| Network | ~17 GB download on first setup (resumable) | +8.7 GB |
| Software | Windows 10/11 x64 (or Linux), Python 3.12, CUDA toolkit v12.8 + MSVC for the one-time llama.cpp build | Linux/WSL, `triton` pip-installable |

Notes on memory:

- the GGUF engine streams Q4_K_M weights (2.6 GB) into an offloaded llama.cpp context and keeps the Jeveration
  LoRA-less heads, the 512-px decoder and the CLIP text tower in PyTorch fp32/fp16 on the GPU;
- the PyTorch engine loads the whole Qwen3.5-4B in bf16 (~8 GB) plus the heads and codecs — it does not fit an
  8 GB card, which is why it is Linux/WSL-only here;
- the dense-prediction task (segmentation, depth, normals) adds the Qwen vision tower fp32 on the GPU (~0.9 GB)
  and one backbone pass per task (~10 s for all three maps).

## Requirements — building the environment (one time)

Handled by the Setup launcher (`setup_ui.py`) or `setup.ps1`, each with a green/red checklist: Python 3.12 venv,
`pip install` (torch 2.7.1+cu128 ~3 GB + the pinned Jeveration requirements + gradio/fastapi/uvicorn), model
download (~17 GB), and the one-time llama.cpp + helper build (cmake + NVIDIA CUDA Toolkit v12.8 + MSVC 2022
build tools; about 15 minutes on 16 cores).

## Requirements — converting / rebuilding the model (optional, not needed)

The studio runs the released weights. If you ever want to **rebuild the GGUF from scratch** (merge the LoRA into
Qwen3.5-4B, re-quantize, re-publish), that is a different, much heavier profile: the 5.3 GB `model.safetensors`
shard 1, ~16 GB RAM for the merge, ~20 GB extra disk, and the community scripts (`gguf_src/scripts/`,
`third_party/llama.cpp` build with the CUDA toolkit). It is not part of this studio and not required for any of
the features here — see `THIRD_PARTY_LICENSES.md` for the upstream project that provides it.

## Quick start

```powershell
# create the venv once, then activate it for all commands
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 1) start the Setup launcher: check the ticks, run "Create the virtual environment",
#    "Install requirements", "Download the weights and models", "Build llama.cpp"
python setup_ui.py

# 2) start the Studio UI (open the Motore tab, engine=gguf, Carica engine, then Text-to-image)
python app_ui.py

# 3) or call the REST API
python api.py    # http://127.0.0.1:8077/docs
```

On a machine where everything is already prepared the launcher shows all ticks green in seconds.

## Engines

| engine | backbone | what it can do | notes |
|---|---|---|---|
| `gguf` | llama.cpp, Q4_K_M, CUDA | text-to-image, dense prediction (seg/depth/normal) | 8 GB GPU friendly, ~1 s/image |
| `pytorch` | transformers Qwen3.5-4B bf16 + LoRA | text-to-image, image-to-image (hed, depth, colorize, anime, ghibli, watercolor), dense prediction | Linux/WSL; needs triton |

## REST API (for scripts and other AIs)

Base URL `http://127.0.0.1:8077` (see `studio.toml`). Interactive docs at `/docs`.

| method | path | does |
|---|---|---|
| GET | `/v1/health` | service + engine state |
| GET | `/v1/engines` | engines catalog + settings |
| GET | `/v1/engine` | engine status, statistics, VRAM |
| POST | `/v1/engine/load` | load `{engine, device, threads}` |
| POST | `/v1/engine/unload` | stop and free VRAM |
| POST | `/v1/generate` | text-to-image `{prompt, seed, n}` → images + gallery entries |
| POST | `/v1/dense` | `{image_b64}` → segmentation, depth, normals |
| POST | `/v1/i2i` | image-to-image (PyTorch engine) `{image_b64, task, caption, seed}` |
| GET | `/v1/gallery` | entries; `GET /v1/gallery/{id}.png` the PNG; `DELETE /v1/gallery?kind=` |
| GET | `/v1/requests` | request log |

Images come back as gallery entries (`url`, `file`) plus optional inline `image_b64`; every request is stored in
`gallery/index.jsonl` and in the request log. Examples:

```bash
curl -X POST localhost:8077/v1/engine/load -H 'content-type: application/json' -d '{"engine":"gguf","device":"cuda"}'
curl -X POST localhost:8077/v1/generate    -H 'content-type: application/json' \
     -d '{"prompt":"A red fox in fresh snow, golden hour","seed":0,"n":2}'
curl localhost:8077/v1/gallery/20261203-174321-646.png -o fox.png
```

See `docs/API.md` for the full reference (payload schemas, error codes, workflow recipes).

## Repository layout

```
app_ui.py          Studio UI (Gradio): engine, stats, requests, generation, gallery
api.py             REST API (FastAPI/OpenAPI)
setup_ui.py        Setup launcher (Gradio): requirements + one-click actions
studio.toml        settings (paths, engine, ports)
setup.ps1          the same setup as a CLI script
ui/                package: engines, manager, gallery, config, webui, setup_ui, setup_checks
jeveration/        the Jeveration inference library (upstream, Apache 2.0)
gguf_src/          llama.cpp helper + the GGUF runner scripts (third-party, see THIRD_PARTY_LICENSES.md)
examples/          test images (room, food, face, ...)
weights/, models/  downloaded weights — created on demand, never committed
gallery/           results of the UI and the API — never committed
docs/API.md        REST API reference
LICENSE.md         PolyForm Noncommercial 1.0.0 for the Studio's authored code (noncommercial, open to all uses except commercial)
THIRD_PARTY_LICENSES.md  every component, its license and how it is used
```

## License

- The **Studio's authored code** (UI, API, engine management, setup, docs) is © 2026 Marco Andreacchio
  ([marcoand75](https://github.com/marcoand75)) under the **PolyForm Noncommercial License 1.0.0**: everyone may
  use, study and modify it — personal, hobby, research, education, government — but not commercially. See
  `LICENSE.md`.
- **Jeveration and the other components** stay under their own licenses (Apache 2.0, MIT, ...), listed in
  `THIRD_PARTY_LICENSES.md`. Respect those terms when using the model and the weights.

## References

- **Paper**: Jeveration: System One Models Now Generate — [arXiv:2611.24738](https://arxiv.org/abs/2611.24738)
  (Liu, Li, Zhang, Wang, 2026)
- **Model and code**: [Carol-lyh/Jeveration](https://github.com/Carol-lyh/Jeveration) ·
  [linlinlinlinsdada/Jeveration](https://huggingface.co/linlinlinlinsdada/Jeveration) (Apache-2.0,
  ~980 downloads/month)
- **GGUF conversion**: [Meshwa/Jeveration-GGUF](https://huggingface.co/Meshwa/Jeveration-GGUF) (Q4_K_M, 2.7 GB,
  Apache-2.0) — includes the YoLlama-style helper and scripts this studio builds on
- **Backbone**: [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) (Apache-2.0) · **TA-TiTok** tokenizer
  ([arXiv:2501.07730](https://arxiv.org/abs/2501.07730)) · **CLIP** text tower
  ([arXiv:2103.00020](https://arxiv.org/abs/2103.00020))
- **llama.cpp**: [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT), pinned commit
  `918fe468dbaae80bcdaf975c1b368023f2578ead`

If you study or use Jeveration, please cite the paper (BibTeX in `THIRD_PARTY_LICENSES.md`); if the GGUF route is
useful, credit Meshwa's conversion as well.

## Analytics

The project site uses **Google Tag Manager** (container `GTM-WBH5H325`) + **Analytics 4** (`G-Q7WG7KLZ7C`), off by default and consent-gated:

- The IDs live in `docs/site/index.html` → `<meta name="jeveration-gtm" content="GTM-WBH5H325">` and `<meta name="jeveration-ga4" content="G-Q7WG7KLZ7C">` (mirrored in `site.config.json` → `analytics.gtm` / `analytics.ga4`).
- While the values are placeholders (`GTM-XXXXXXXXXX` / `G-XXXXXXXXXX`) or empty, **no tracker is loaded and no banner is shown**.
- With real IDs, EU visitors see a consent banner; `gtm.js` (and `gtag.js`) loads only after **Accept** (async, `anonymize_ip`, `allow_google_signals: false`), and the choice is stored in `localStorage`.
- The GA4 "code installed" check may report "not installed" until a visitor accepts: the tag is injected dynamically after consent, not present in the static HTML. Use **GTM Preview** or **GA4 Realtime** (after accepting) to verify.
- Registered as derogation **D-002** in `docs/SITE-PROFILE.md`.

## Credits

- **Jeveration** — the model and the reference pipeline: https://github.com/Carol-lyh/Jeveration
- **Qwen3.5-4B** base model — TongYi/Qwen team
- **Meshwa/Jeveration-GGUF** — the llama.cpp conversion this studio runs
- **llama.cpp** — ggml-org
- **Studio** — © 2026 Marco Andreacchio ([marcoand75](https://github.com/marcoand75))