"""Image-to-image at 512 px: one forward pass per image.

    structure -> image    --task hed | depth      --image <map or photo> --caption "<what the image should show>"
    colorization          --task colorize         --image <photo>          (read as grey)
    style transfer        --task anime | ghibli | watercolor   --image <photo>

    python image_to_image.py --task hed --image edges.png --caption "a red vintage car" --out car.png

Needs the PyTorch engine: the GGUF converter has no image-to-image yet, and the PyTorch engine
needs Triton (flash-linear-attention), which has no Windows wheel -> Linux/WSL.
For hed / depth the input is the task's map (soft edges, white on black / a depth map, bright = near); with --from-photo
it is a photo and the map is computed first.
"""
import argparse


def main():
    from jeveration import config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--task", required=True, choices=config.I2I_TASKS)
    ap.add_argument("--image", required=True)
    ap.add_argument("--caption", default="", help="hed / depth: a caption of the wanted image")
    ap.add_argument("--from-photo", action="store_true", help="hed / depth: --image is a photo; compute its map first")
    ap.add_argument("--save-source", default="", help="also save the prepared 512-px input (the map / the grey picture) here")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="output.png")
    ap.add_argument("--device", default=None, help="default: the one in studio.toml")
    a = ap.parse_args()

    from PIL import Image
    from ui import config as cfgmod
    from ui.images_util import pil_to_engine_source
    from ui.manager import get_manager
    cfg = cfgmod.get("engine")
    mgr = get_manager()
    try:
        mgr.load_engine("pytorch", device=a.device or cfg.get("device", "auto"))
    except Exception as e:
        raise SystemExit(f"image-to-image needs the PyTorch engine: {e}")
    source = pil_to_engine_source(Image.open(a.image).convert("RGB"))
    if a.save_source:
        Image.fromarray(source).save(a.save_source)
    arr, ms = mgr.generate("i2i", lambda e: e.image_to_image(source, a.task, caption=a.caption,
                                                            from_photo=a.from_photo, seed=a.seed), a.task)
    Image.fromarray(arr).save(a.out)
    print(f"{a.out} ({ms:.0f} ms)")


if __name__ == "__main__":
    main()