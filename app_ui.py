"""Local Jeveration control UI (Gradio): engine, models, statistics, requests, generation, gallery.

    python app_ui.py                     # http://127.0.0.1:7860
    python app_ui.py --port 7861 --share

Engines:
    pytorch  the released JeverationPipeline (text-to-image, image-to-image, dense prediction)
    gguf     the quantized llama.cpp backbone + the same PyTorch heads (text-to-image, dense prediction)
"""
from ui.webui import main

if __name__ == "__main__":
    main()