THIRD-PARTY LICENSES — Jeveration Studio

This file lists every external component used by Jeveration Studio, the license of each, and how it is used.
This project adds no license grant beyond the licenses below; the original authors keep their rights.

Components under the same license
---------------------------------
Qwen3.5-4B — Apache License 2.0
    https://huggingface.co/Qwen/Qwen3.5-4B
    The frozen base model; the language model and the vision tower (dense prediction).

Jeveration (model, LoRA adapters, heads, TA-TiTok decoder, inference code) — Apache License 2.0
    https://github.com/Carol-lyh/Jeveration · https://huggingface.co/linlinlinlinsdada/Jeveration
    Authors of the underlying model and of JeverationPipeline (backbone.py/generate.py).

Jeveration-GGUF — Apache License 2.0 (inherits upstream terms)
    https://huggingface.co/Meshwa/Jeveration-GGUF
    Community conversion of the backbone + merged LoRA into llama.cpp Q4_K_M.

llama.cpp — MIT License
    https://github.com/ggml-org/llama.cpp (commit 918fe468dbaae80bcdaf975c1b368023f2578ead)
    GGUF inference engine used by the "gguf" engine, plus the local helper
    gguf_src/tools/jev_backbone.cpp (MIT; local Windows patches marked in the source).

PyTorch / torchvision — BSD-style
    https://github.com/pytorch/pytorch
transformers — Apache License 2.0
    https://github.com/huggingface/transformers
tokenizers — Apache License 2.0
    https://github.com/huggingface/tokenizers
flash-linear-attention (fla) — MIT License
    https://github.com/fla-org/flash-linear-attention
timm / OpenCLIP model ViT-L/14-336 — Apache License 2.0; CLIP text tower — OpenAI CLIP terms (MIT-style)
    https://huggingface.co/timm/vit_large_patch14_clip_336.openai
TA-TiTok tokenizer (turkeyju) — terms of the original repository
    https://huggingface.co/turkeyju/tokenizer_tatitok_bl128_vq
huggingface-hub / huggingface_hub CLI — Apache License 2.0
    https://github.com/huggingface/huggingface_hub
gradio (Studio UI and Setup launcher) — Apache License 2.0
    https://github.com/gradio-app/gradio
fastapi + uvicorn (REST API) — MIT License
    https://github.com/fastapi/fastapi · https://github.com/encode/uvicorn
Pillow / numpy — HPND / BSD-3-Clause
    https://github.com/python-pillow/Pillow · https://github.com/numpy/numpy
pydantic — MIT License
    https://github.com/pydantic/pydantic
Click (CLI for the hf downloader) — BSD License
    https://github.com/pallets/click

Data / model weights notes
--------------------------
The weights (weights/, models/) are not part of this repository (see .gitignore) and are downloaded on demand by
the Setup launcher; they remain under the licenses of the originating repositories listed above.

Citations
---------
Studying or using the Jeveration model means citing the paper; the GGUF route also has its own community work.

```
@article{liu2026jeveration,
  title   = {Jeveration: System One Models Now Generate},
  author  = {Liu, Yuhe and Li, Qi and Zhang, Shihua and Wang, Xinchao},
  journal = {arXiv preprint arXiv:2611.24738},
  year    = {2026}
}

@misc{jeveration_gguf_2026,
  title        = {Jeveration GGUF: quantized Jeveration backbone and CPU inference with llama.cpp},
  author       = {Meshwa},
  year         = {2026},
  howpublished = {\url{https://huggingface.co/Meshwa/Jeveration-GGUF}}
}
```

Jeveration itself builds on Qwen3.5 (<https://huggingface.co/Qwen/Qwen3.5-4B>, Apache-2.0), the TA-TiTok
masked generative tokenizer (arXiv:2501.07730, <https://github.com/bytedance/1d-tokenizer>) and CLIP
(arXiv:2103.00020, <https://huggingface.co/timm/vit_large_patch14_clip_336.openai>).

Local modifications
-------------------
- gguf_src/tools/jev_backbone.cpp: three small Windows-compatibility / GPU-offload patches, marked "local patch".
- ui/engines.py: a minimal Triton stub so the Qwen vision tower imports on Windows where Triton wheels do not
  exist (the vision tower does not call those kernels).