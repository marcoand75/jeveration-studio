"""Jeveration Studio REST API (FastAPI). Every capability of the local engines, for scripts and other AIs.

    python api.py                      # http://127.0.0.1:8077, docs at /docs

Examples:
    curl -X POST http://127.0.0.1:8077/v1/engine/load -H 'content-type: application/json' -d '{"engine":"gguf"}'
    curl -X POST http://127.0.0.1:8077/v1/generate -H 'content-type: application/json' \
         -d '{"prompt":"A red fox in fresh snow, golden hour","seed":0}'
    curl -X POST http://127.0.0.1:8077/v1/dense -H 'content-type: application/json' \
         -d '{"image_b64":"<base64 png>"}'
    curl http://127.0.0.1:8077/v1/gallery/20261203-174321-646.png -o image.png
"""
import base64
import io
import threading
from pathlib import Path

import numpy as np
import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image
from pydantic import BaseModel, Field

from ui import config as cfgmod
from ui import gallery as G
from ui.manager import get_manager

app = FastAPI(title="Jeveration Studio API", version="1.0.0",
              description="Local inference with the released Jeveration model: text-to-image, dense prediction, "
                          "image-to-image (PyTorch engine), gallery and engine control.")
mgr = get_manager()


class LoadRequest(BaseModel):
    engine: str = Field("gguf", description="gguf | pytorch")
    device: str = Field("auto", description="auto | cuda | cpu")
    threads: int = Field(8, description="llama.cpp threads (gguf engine)")


class GenerateRequest(BaseModel):
    prompt: str
    seed: int = 0
    n: int = Field(1, ge=1, le=4, description="images: seed, seed+1, ...")


class ImageB64Request(BaseModel):
    image_b64: str = Field(description="base64 of a PNG/JPEG image")


class DenseRequest(ImageB64Request):
    pass


class I2IRequest(ImageB64Request):
    task: str = Field("hed", description="hed | depth | colorize | anime | ghibli | watercolor")
    caption: str = ""
    from_photo: bool = False
    seed: int = 0


def _b64_to_pil(b64):
    try:
        return Image.open(io.BytesIO(base64.b64decode(b64.split(",", 1)[-1]))).convert("RGB")
    except Exception as e:                                    # noqa: BLE001  (client error)
        raise HTTPException(400, f"cannot decode image_b64: {e}") from e


def _entry_payload(entry, image_b64=False):
    from ui.paths import ROOT
    path = G.gallery_dir().parent / entry["file"]
    out = {"id": entry["id"], "kind": entry.get("kind"), "engine": entry.get("engine"),
           "prompt": entry.get("prompt"), "task": entry.get("task"), "seed": entry.get("seed"),
           "ms": entry.get("ms"), "url": f"/v1/gallery/{entry['id']}.png", "file": str(path)}
    if image_b64:
        out["image_b64"] = "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()
    return out


@app.get("/v1/health")
def health():
    return {"status": "ok", "engine_loaded": mgr.engine is not None, "engine": mgr.kind}


@app.get("/v1/engines")
def engines():
    return {"config": cfgmod.load(), "catalog": mgr.catalog()}


@app.get("/v1/engine")
def engine_status():
    return mgr.status()


@app.post("/v1/engine/load")
def engine_load(req: LoadRequest):
    device = "auto" if req.device == "auto" else req.device
    try:
        if device == "auto":
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
        mgr.load_engine(req.engine, device=device, threads=req.threads)
    except Exception as e:                                    # noqa: BLE001  (report cleanly)
        raise HTTPException(500, f"engine load failed: {e}") from e
    return mgr.status()


@app.post("/v1/engine/unload")
def engine_unload():
    mgr.unload_engine()
    return {"loaded": False}


@app.post("/v1/generate")
def generate(req: GenerateRequest):
    """text-to-image: one forward pass per seed; each image is saved in the gallery"""
    if mgr.engine is None or not mgr.engine.can_t2i:
        raise HTTPException(409, "no engine loaded with text-to-image support: call /v1/engine/load first")
    from PIL import Image as PILImage
    results = []
    for k in range(req.n):
        seed = req.seed + k
        arr, ms = mgr.generate("t2i", lambda e: e.text_to_image(req.prompt, seed=seed), f"seed {seed}")
        entry = G.save_image(PILImage.fromarray(arr), {"kind": "t2i", "engine": mgr.kind, "prompt": req.prompt,
                                                       "seed": seed, "ms": round(ms)})
        results.append(_entry_payload(entry))
    return {"count": len(results), "results": results}


@app.post("/v1/dense")
def dense(req: DenseRequest):
    """segmentation (13 NYUv2 classes), depth (meters), surface normals; PNGs saved in the gallery"""
    if mgr.engine is None or not getattr(mgr.engine, "can_dense", False):
        raise HTTPException(409, "no engine with dense support loaded: call /v1/engine/load first")
    from PIL import Image as PILImage
    from jeveration import config as jc
    from jeveration.dense import depth_view, normal_view, seg_view
    picture = np.asarray(_b64_to_pil(req.image_b64))
    pred, ms = mgr.generate("dense", lambda e: e.dense_predict(picture))
    out, images = {"ms": round(ms)}, {}
    for kind, view in (("seg", seg_view(pred["seg"].astype(np.uint8), picture)),
                       ("depth", depth_view(pred["depth"].astype(np.float32))),
                       ("normal", normal_view(pred["normal"].astype(np.float32)))):
        entry = G.save_image(PILImage.fromarray(view.astype(np.uint8)), {"kind": f"dense-{kind}", "engine": mgr.kind,
                                                                        "ms": round(ms)})
        out[kind] = _entry_payload(entry)
    depth = pred["depth"].astype(np.float32)
    out["depth_range_m"] = [round(float(depth.min()), 2), round(float(depth.max()), 2)]
    out["classes"] = [jc.NYU13[i] for i in sorted(set(pred["seg"].flatten().tolist()))]
    return out


@app.post("/v1/i2i")
def image_to_image(req: I2IRequest):
    """image-to-image (PyTorch engine only): hed, depth, colorize, anime, ghibli, watercolor"""
    if mgr.engine is None or not mgr.engine.can_i2i:
        raise HTTPException(409, "the loaded engine has no image-to-image support (PyTorch engine, Linux/GPU)")
    from PIL import Image as PILImage
    from ui.images_util import pil_to_engine_source
    source = pil_to_engine_source(_b64_to_pil(req.image_b64))
    arr, ms = mgr.generate("i2i", lambda e: e.image_to_image(source, req.task, caption=req.caption,
                                                             from_photo=req.from_photo, seed=req.seed), req.task)
    entry = G.save_image(PILImage.fromarray(arr), {"kind": "i2i", "engine": mgr.kind, "task": req.task,
                                                   "prompt": req.caption, "seed": req.seed, "ms": round(ms)})
    return _entry_payload(entry)


@app.get("/v1/gallery")
def gallery(limit: int = 100, kind: str = ""):
    items = G.list_items(limit=limit)
    if kind:
        items = [i for i in items if i.get("kind") == kind]
    return {"count": len(items), "items": [_entry_payload(i) for i in items]}


@app.get("/v1/gallery/{item_id}.png")
def gallery_image(item_id: str):
    path = G.gallery_dir() / f"{item_id}.png"
    if not path.exists():
        raise HTTPException(404, f"no gallery image {item_id}")
    return FileResponse(path, media_type="image/png", filename=f"{item_id}.png")


@app.delete("/v1/gallery")
def gallery_delete(kind: str = ""):
    items = G.list_items(limit=1000)
    n = 0
    for i in items:
        if not kind or i.get("kind") == kind:
            G.delete(i["id"])
            n += 1
    return {"deleted": n}


@app.get("/v1/requests")
def requests(last: int = 100):
    return {"rows": mgr.log.rows[-last:]}


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    a = ap.parse_args()
    cfg = cfgmod.load()
    uvicorn.run(app, host=a.host or cfg["server"]["api_host"], port=a.port or cfg["server"]["api_port"])


if __name__ == "__main__":
    main()