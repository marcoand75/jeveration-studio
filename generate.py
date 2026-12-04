"""Text-to-image at 512 px: one forward pass per image.

    python generate.py --prompt "An oil painting of sunflowers in a blue ceramic vase" --out samples/
    python generate.py --prompt "..." --n 4 --seed 0        # images with seed, seed+1, ...
    python generate.py --prompts-file prompts.txt           # one prompt per line
    python generate.py --engine pytorch ...                 # the full pipeline (Linux/WSL with Triton)

Writes <out>/<index>.png for every image; image i is drawn with seed + i. The engine, device and
threads come from studio.toml unless given on the command line.
"""
import argparse
import os


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt", action="append", default=[], help="a prompt; repeat for several")
    ap.add_argument("--prompts-file", default="", help="a text file with one prompt per line")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=1, help="images per prompt (seed, seed+1, ...)")
    ap.add_argument("--engine", default="gguf", choices=["gguf", "pytorch"])
    ap.add_argument("--device", default=None, help="default: the one in studio.toml")
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--out", default="samples")
    a = ap.parse_args()
    prompts = list(a.prompt)
    if a.prompts_file:
        prompts += [l.strip() for l in open(a.prompts_file, encoding="utf-8") if l.strip()]
    assert prompts, "give --prompt or --prompts-file"

    from PIL import Image
    from ui import config as cfgmod
    from ui.manager import get_manager
    cfg = cfgmod.get("engine")
    mgr = get_manager()
    mgr.load_engine(a.engine, device=a.device or cfg.get("device", "auto"),
                    threads=a.threads or int(cfg.get("threads", 8)))
    os.makedirs(a.out, exist_ok=True)
    i = 0
    try:
        for p in prompts:
            for k in range(a.n):
                img, ms = mgr.generate("t2i", lambda e: e.text_to_image(p, seed=a.seed + i), f"{p[:60]} seed={a.seed + i}")
                path = os.path.join(a.out, f"{i:05d}.png")
                Image.fromarray(img).save(path)
                print(f"{path}: {p} ({ms:.0f} ms)")
                i += 1
    finally:
        mgr.unload_engine()


if __name__ == "__main__":
    main()