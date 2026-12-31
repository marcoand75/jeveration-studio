# Models & Weight Artifacts

Jeveration Studio separates **model weights** (stored under `weights/` and `models/`, excluded from git and release archives) from application code so updates never re-download gigabytes of weights.

## Storage Layout (`studio.toml`)

```text
Jeveration-Studio/
├── weights/
│   ├── jeveration.pt         (~1.97 GB)  # Custom decision tokens, image heads, connectors
│   ├── decoder512.pt         (~332 MB)   # 512x512 diffusion image decoder
│   └── source_decoder512.pt  (~326 MB)   # Image-to-Image / HED / Depth source decoder
└── models/
    ├── clip/                             # openai/clip-vit-large-patch14 (~1.6 GB)
    ├── tatitok/                          # bytedance/TA-TiTok visual tokenizer (~250 MB)
    ├── gguf/
    │   └── jeveration-backbone-Q4_K_M.gguf   (~2.65 GB)  # Default Q4_K_M GGUF backbone
    └── Qwen3.5-4B/                       # Full BF16 PyTorch backbone (~8.4 GB, optional)
```

## Upstream Sources

| Component | Source | Format | Size | Required For |
|---|---|---|---|---|
| Jeveration Weights (`jeveration.pt`, `decoder512.pt`, `source_decoder512.pt`) | [linlinlinlinsdada/Jeveration](https://huggingface.co/linlinlinlinsdada/Jeveration) | PyTorch `.pt` | ~2.6 GB | All tasks |
| GGUF Q4_K_M Backbone | [Meshwa/Jeveration-GGUF](https://huggingface.co/Meshwa/Jeveration-GGUF) | GGUF `Q4_K_M` | ~2.65 GB | Windows & Linux GGUF Engine |
| Qwen3.5-4B Backbone | [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | Safetensors / Tokenizer | ~8.4 GB (full) | Tokenizer, Dense Prediction, PyTorch Engine |
| TA-TiTok | [bytedance/TA-TiTok](https://huggingface.co/bytedance/TA-TiTok) | PyTorch / Config | ~250 MB | Image tokenization |
| CLIP ViT-L/14 | [openai/clip-vit-large-patch14](https://huggingface.co/openai/clip-vit-large-patch14) | Safetensors | ~1.6 GB | Text prompt encoding & Dense conditioning |

## Engine Capabilities & VRAM Guidelines

| Engine | OS Support | Text-to-Image (512x512) | Dense Prediction (`seg`, `depth`, `normal`) | Image-to-Image (`hed`, `depth`, styles) | Peak VRAM |
|---|---|---|---|---|---|
| **GGUF (`Q4_K_M`)** | Windows, Linux, WSL | Supported | Supported (with tokenizer + `Qwen3.5-4B` or fallback config) | Not supported on GGUF helper yet | ~5.0–6.2 GB |
| **PyTorch (`BF16`)** | Linux / WSL2 (Triton + `flash-linear-attention`) | Supported | Supported | Supported | ~11–14 GB |

> [!TIP]
> On 8 GB VRAM GPUs (e.g., RTX 4060 Laptop), use the default **GGUF** engine (`Q4_K_M`) with `device = "auto"` and click **Stop (free VRAM)** before launching other GPU applications.
