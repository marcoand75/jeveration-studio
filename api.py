"""Jeveration Studio REST API & Web Server (FastAPI + WebSocket + Studio Web UI).

    python api.py                      # http://127.0.0.1:8077, UI at /, OpenAPI at /docs

Examples:
    curl -X POST http://127.0.0.1:8077/v1/engine/load -H 'content-type: application/json' -d '{"engine":"gguf"}'
    curl -X POST http://127.0.0.1:8077/v1/generate -H 'content-type: application/json' \
         -d '{"prompt":"A red fox in fresh snow, golden hour","seed":0}'
    curl http://127.0.0.1:8077/v1/gallery/20261203-174321-646.png -o image.png
"""
from __future__ import annotations

import asyncio
import base64
import io
import os
import shutil
import string
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import psutil
import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

from ui import config as cfgmod
from ui import gallery as G
from ui import paths as P
from ui.manager import get_manager
from ui.setup_checks import checks as run_setup_checks, get_setup_runner
from ui.updater import update_manager

mgr = get_manager()

DOC_ALLOWLIST = {
    "readme": "README.md",
    "readme_it": "README.it.md",
    "user_guide": "docs/USER_GUIDE.md",
    "api": "docs/API.md",
    "architecture": "docs/ARCHITECTURE.md",
    "models": "docs/MODELS.md",
    "build": "docs/BUILD.md",
    "installer": "docs/INSTALLER.md",
    "faq": "docs/FAQ.md",
    "decisions": "docs/DECISIONS.md",
    "changelog": "CHANGELOG.md",
    "license": "LICENSE.md",
    "third_party": "THIRD_PARTY_LICENSES.md",
}


class LoadRequest(BaseModel):
    engine: str = Field("gguf", description="gguf | pytorch")
    device: str = Field("auto", description="auto | cuda | cpu")
    threads: int = Field(8, ge=1, le=256, description="llama.cpp threads (gguf engine)")


class GenerateRequest(BaseModel):
    prompt: str
    seed: int = 0
    n: int = Field(1, ge=1, le=4, description="images: seed, seed+1, ...")
    include_b64: bool = Field(False, description="include inline base64 PNG data URLs in response")


class ImageB64Request(BaseModel):
    image_b64: str = Field(description="base64 of a PNG/JPEG image")


class DenseRequest(ImageB64Request):
    tasks: Optional[List[str]] = Field(None, description="subset of ['seg', 'depth', 'normal']")
    include_b64: bool = False


class I2IRequest(ImageB64Request):
    task: str = Field("hed", description="hed | depth | colorize | anime | ghibli | watercolor")
    caption: str = ""
    from_photo: bool = False
    seed: int = 0
    include_b64: bool = False


class RawTomlRequest(BaseModel):
    content: str


class SetupRunRequest(BaseModel):
    with_backbone: bool = True


def _b64_to_pil(b64: str) -> Image.Image:
    try:
        raw = base64.b64decode(b64.split(",", 1)[-1])
        return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception as e:
        raise HTTPException(400, f"cannot decode image_b64: {e}") from e


def _bytes_to_pil(raw: bytes) -> Image.Image:
    try:
        return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception as e:
        raise HTTPException(400, f"cannot decode uploaded image: {e}") from e


def _entry_payload(entry: Dict[str, Any], image_b64: bool = False) -> Dict[str, Any]:
    path = G.entry_path(entry)
    out = {
        "id": entry["id"],
        "kind": entry.get("kind"),
        "engine": entry.get("engine"),
        "prompt": entry.get("prompt"),
        "task": entry.get("task"),
        "seed": entry.get("seed"),
        "ms": entry.get("ms"),
        "time": entry.get("time"),
        "bytes": entry.get("bytes"),
        "url": f"/v1/gallery/{entry['id']}.png",
        "file": str(path),
    }
    if image_b64 and path.is_file():
        out["image_b64"] = "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()
    return out


def _gpu_snapshot() -> Dict[str, Any]:
    try:
        import torch
        if torch.cuda.is_available():
            free_b, total_b = torch.cuda.mem_get_info()
            used_b = total_b - free_b
            return {
                "available": True,
                "name": torch.cuda.get_device_name(0),
                "free_gb": round(free_b / 2**30, 2),
                "used_gb": round(used_b / 2**30, 2),
                "total_gb": round(total_b / 2**30, 2),
            }
    except Exception:
        pass
    if shutil.which("nvidia-smi"):
        try:
            cf = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            proc = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=2,
                creationflags=cf,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                parts = [p.strip() for p in proc.stdout.strip().splitlines()[0].split(",")]
                if len(parts) >= 3:
                    used_mb = float(parts[1])
                    total_mb = float(parts[2])
                    return {
                        "available": True,
                        "name": parts[0],
                        "free_gb": round((total_mb - used_mb) / 1024.0, 2),
                        "used_gb": round(used_mb / 1024.0, 2),
                        "total_gb": round(total_mb / 1024.0, 2),
                    }
        except Exception:
            pass
    return {"available": False, "name": None, "free_gb": None, "used_gb": None, "total_gb": None}


def _system_snapshot() -> Dict[str, Any]:
    import platform
    vm = psutil.virtual_memory()
    disk_target = P.GALLERY_DIR if P.GALLERY_DIR.exists() else P.ROOT
    du = shutil.disk_usage(disk_target)
    return {
        "app": {
            "name": P.APP_NAME,
            "version": P.get_version(),
            "repo_slug": P.REPO_SLUG,
            "repo_url": P.REPO_URL,
            "site_url": P.SITE_URL,
            "author_name": P.AUTHOR_NAME,
            "author_handle": P.AUTHOR_HANDLE,
            "author_url": P.AUTHOR_URL,
            "author_github": P.AUTHOR_GITHUB,
            "license_name": P.LICENSE_NAME,
            "license_url": P.LICENSE_URL,
            "frozen": getattr(sys, "frozen", False),
            "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        },
        "cpu_pct": round(psutil.cpu_percent(interval=None), 1),
        "cpu_cores": psutil.cpu_count(),
        "ram": {
            "used_gb": round((vm.total - vm.available) / 2**30, 2),
            "available_gb": round(vm.available / 2**30, 2),
            "total_gb": round(vm.total / 2**30, 2),
            "percent": vm.percent,
        },
        "disk": {
            "free_gb": round(du.free / 2**30, 2),
            "total_gb": round(du.total / 2**30, 2),
            "percent": round((du.used / du.total) * 100, 1) if du.total else 0,
        },
        "gpu": _gpu_snapshot(),
        "gallery": G.stats(),
        "engine": mgr.status(),
        "setup": get_setup_runner().state(),
        "update": update_manager.progress.to_dict(),
    }


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    cfg = cfgmod.load()
    cfgmod.apply_paths(cfg)
    P.ensure_dirs()
    if cfg.get("engine", {}).get("auto_load"):
        eng_cfg = cfg["engine"]
        kind = eng_cfg.get("default_engine", "gguf")
        cat = mgr.catalog()
        if cat.get(kind, {}).get("usable"):
            def _bg_load():
                try:
                    mgr.load_engine(
                        kind,
                        device=eng_cfg.get("device", "auto"),
                        threads=int(eng_cfg.get("threads", 8)),
                    )
                except Exception:
                    pass
            await asyncio.to_thread(_bg_load)
    try:
        yield
    finally:
        mgr.unload_engine()


app = FastAPI(
    title="Jeveration Studio API",
    version=P.get_version(),
    description=(
        "Local inference with the released Jeveration model: text-to-image, dense prediction, "
        "image-to-image (PyTorch engine), gallery, simplified settings, setup checks, and GitHub updates."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
@app.get("/v1/health")
def health():
    return {
        "status": "ok",
        "version": P.get_version(),
        "engine_loaded": mgr.engine is not None,
        "engine": mgr.kind,
    }


@app.get("/v1/system")
def system_info():
    return _system_snapshot()


@app.get("/v1/engines")
def engines():
    return {"config": cfgmod.load(), "catalog": mgr.catalog()}


@app.get("/v1/engine")
def engine_status():
    return mgr.status()


@app.post("/v1/engine/load")
def engine_load(req: LoadRequest):
    try:
        device = req.device
        if device == "auto":
            try:
                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"
            except ImportError:
                device = "cpu"
        mgr.load_engine(req.engine, device=device, threads=req.threads)
    except Exception as e:
        raise HTTPException(500, f"engine load failed: {e}") from e
    return mgr.status()


@app.post("/v1/engine/unload")
def engine_unload():
    mgr.unload_engine()
    return {"loaded": False}


@app.post("/v1/generate")
def generate(req: GenerateRequest):
    """Text-to-image: one forward pass per seed; each image is saved in the gallery."""
    prompt = (req.prompt or "").strip()
    if not prompt:
        raise HTTPException(400, "prompt cannot be empty")
    with mgr.lock:
        if mgr.engine is None or not mgr.engine.can_t2i:
            raise HTTPException(409, "no engine loaded with text-to-image support: call /v1/engine/load first")
        results = []
        for k in range(req.n):
            seed = req.seed + k
            arr, ms = mgr.generate("t2i", lambda e, s=seed: e.text_to_image(prompt, seed=s), f"{prompt[:60]} seed={seed}")
            entry = G.save_image(
                Image.fromarray(arr),
                {"kind": "t2i", "engine": mgr.kind, "prompt": prompt, "seed": seed, "ms": round(ms)},
            )
            results.append(_entry_payload(entry, image_b64=req.include_b64))
    return {"count": len(results), "results": results}


@app.post(
    "/v1/dense",
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {"schema": DenseRequest.model_json_schema()},
                "multipart/form-data": {"schema": {"type": "object", "properties": {"file": {"type": "string", "format": "binary"}, "tasks": {"type": "string"}}}},
            }
        }
    },
)
async def dense(request: Request):
    """Segmentation (13 NYUv2 classes), depth (meters), surface normals; accepts JSON or multipart file upload."""
    from jeveration import config as jc
    from jeveration.dense import depth_view, normal_view, seg_view

    ct = (request.headers.get("content-type") or "").lower()
    tasks_raw: Optional[List[str]] = None
    include_b64 = False

    if "multipart/form-data" in ct:
        form = await request.form()
        up = form.get("file") or form.get("image")
        if up is None or not hasattr(up, "read"):
            raise HTTPException(400, "multipart upload requires a 'file' field")
        pil = _bytes_to_pil(await up.read())
        t_str = str(form.get("tasks") or "").strip()
        if t_str:
            tasks_raw = [x.strip() for x in t_str.split(",") if x.strip()]
        include_b64 = str(form.get("include_b64") or "").lower() in ("1", "true", "yes")
    else:
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(400, f"invalid JSON body: {exc}") from exc
        req = DenseRequest.model_validate(body)
        pil = _b64_to_pil(req.image_b64)
        tasks_raw = req.tasks
        include_b64 = req.include_b64

    use_tasks = tuple(tasks_raw) if tasks_raw else jc.DENSE_TASKS
    bad = [t for t in use_tasks if t not in jc.DENSE_TASKS]
    if bad:
        raise HTTPException(400, f"unknown dense task(s): {', '.join(bad)}")

    picture = np.asarray(pil)
    with mgr.lock:
        if mgr.engine is None or not getattr(mgr.engine, "can_dense", False):
            raise HTTPException(409, "no engine with dense support loaded: call /v1/engine/load first")
        pred, ms = mgr.generate("dense", lambda e: e.dense_predict(picture, tasks=use_tasks), ",".join(use_tasks))

    out: Dict[str, Any] = {"ms": round(ms)}
    view_builders = {
        "seg": lambda: seg_view(pred["seg"].astype(np.uint8), picture),
        "depth": lambda: depth_view(pred["depth"].astype(np.float32)),
        "normal": lambda: normal_view(pred["normal"].astype(np.float32)),
    }
    for kind in use_tasks:
        view = view_builders[kind]()
        entry = G.save_image(
            Image.fromarray(view.astype(np.uint8)),
            {"kind": f"dense-{kind}", "engine": mgr.kind, "ms": round(ms)},
        )
        out[kind] = _entry_payload(entry, image_b64=include_b64)

    if "depth" in pred:
        depth_arr = pred["depth"].astype(np.float32)
        out["depth_range_m"] = [round(float(depth_arr.min()), 2), round(float(depth_arr.max()), 2)]
    if "seg" in pred:
        out["classes"] = [jc.NYU13[i] for i in sorted(set(pred["seg"].flatten().tolist()))]
    return out


@app.post(
    "/v1/i2i",
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {"schema": I2IRequest.model_json_schema()},
                "multipart/form-data": {"schema": {"type": "object", "properties": {"file": {"type": "string", "format": "binary"}, "task": {"type": "string"}, "caption": {"type": "string"}}}},
            }
        }
    },
)
async def image_to_image(request: Request):
    """Image-to-image (PyTorch engine only): hed, depth, colorize, anime, ghibli, watercolor."""
    from jeveration import config as jc
    from ui.images_util import pil_to_engine_source

    ct = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in ct:
        form = await request.form()
        up = form.get("file") or form.get("image")
        if up is None or not hasattr(up, "read"):
            raise HTTPException(400, "multipart upload requires a 'file' field")
        pil = _bytes_to_pil(await up.read())
        task = str(form.get("task") or "hed").strip()
        caption = str(form.get("caption") or "")
        from_photo = str(form.get("from_photo") or "").lower() in ("1", "true", "yes")
        seed = int(form.get("seed") or 0)
        include_b64 = str(form.get("include_b64") or "").lower() in ("1", "true", "yes")
    else:
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(400, f"invalid JSON body: {exc}") from exc
        req = I2IRequest.model_validate(body)
        pil = _b64_to_pil(req.image_b64)
        task = req.task
        caption = req.caption
        from_photo = req.from_photo
        seed = req.seed
        include_b64 = req.include_b64

    if task not in jc.I2I_TASKS:
        raise HTTPException(400, f"invalid i2i task '{task}' (choose from {', '.join(jc.I2I_TASKS)})")

    source = pil_to_engine_source(pil)
    with mgr.lock:
        if mgr.engine is None or not mgr.engine.can_i2i:
            raise HTTPException(409, "the loaded engine has no image-to-image support (PyTorch engine, Linux/WSL)")
        arr, ms = mgr.generate(
            "i2i",
            lambda e: e.image_to_image(source, task, caption=caption, from_photo=from_photo, seed=seed),
            f"{task} {caption[:40]}",
        )
    entry = G.save_image(
        Image.fromarray(arr),
        {"kind": "i2i", "engine": mgr.kind, "task": task, "prompt": caption, "seed": seed, "ms": round(ms)},
    )
    return _entry_payload(entry, image_b64=include_b64)


@app.get("/v1/gallery")
def gallery(limit: int = 100, kind: str = ""):
    items = G.list_items(limit=limit, kind=kind or None)
    return {"count": len(items), "stats": G.stats(), "items": [_entry_payload(i) for i in items]}


@app.get("/v1/gallery/{item_id}.png")
def gallery_image(item_id: str):
    if "/" in item_id or "\\" in item_id or ".." in item_id:
        raise HTTPException(400, "invalid gallery item id")
    path = G.gallery_dir() / f"{item_id}.png"
    if not path.exists():
        raise HTTPException(404, f"no gallery image {item_id}")
    return FileResponse(path, media_type="image/png", filename=f"{item_id}.png")


@app.delete("/v1/gallery/{item_id}")
def gallery_delete_one(item_id: str):
    if "/" in item_id or "\\" in item_id or ".." in item_id:
        raise HTTPException(400, "invalid gallery item id")
    if not G.delete(item_id):
        raise HTTPException(404, f"no gallery image {item_id}")
    return {"deleted": item_id}


@app.delete("/v1/gallery")
def gallery_delete(kind: str = "", confirm: bool = Query(False)):
    if not kind and not confirm:
        raise HTTPException(400, "pass ?kind=<kind> or ?confirm=true to delete gallery items")
    items = G.list_items(limit=10000, kind=kind or None)
    n = 0
    for i in items:
        if G.delete(i["id"]):
            n += 1
    return {"deleted": n}


@app.get("/v1/requests")
def requests_log(last: int = 200):
    return {"rows": mgr.log.rows[-last:]}


@app.delete("/v1/requests")
def requests_clear():
    mgr.log.clear()
    return {"cleared": True}


# ---- Settings (Simplified + Raw studio.toml) ---------------------------------------------------------------------------
@app.get("/v1/settings")
def settings_get():
    cfg = cfgmod.load()
    raw_path = Path(cfg["_path"])
    raw_text = raw_path.read_text(encoding="utf-8") if raw_path.exists() else ""
    path_status = {
        "weights_dir": P.WEIGHTS_DIR.exists(),
        "models_dir": P.MODELS_DIR.exists(),
        "gguf_dir": P.GGUF_DIR.exists(),
        "gallery_dir": P.GALLERY_DIR.exists(),
        "logs_dir": P.LOGS_DIR.exists(),
    }
    return {"config": cfg, "raw_toml": raw_text, "path_status": path_status}


@app.patch("/v1/settings")
def settings_patch(updates: Dict[str, Any]):
    try:
        cfg = cfgmod.save(updates)
        mgr.refresh_paths()
        P.ensure_dirs()
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except Exception as e:
        raise HTTPException(500, f"failed to save settings: {e}") from e
    return {"saved": True, "config": cfg}


@app.put("/v1/settings/raw")
def settings_put_raw(req: RawTomlRequest):
    try:
        cfg = cfgmod.save_raw(req.content)
        mgr.refresh_paths()
        P.ensure_dirs()
    except Exception as e:
        raise HTTPException(400, f"invalid studio.toml: {e}") from e
    return {"saved": True, "config": cfg}


@app.get("/v1/fs/browse")
def fs_browse(path: str = ""):
    if not path:
        if os.name == "nt":
            drives = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]
            return {"path": "", "parent": "", "entries": [{"name": d, "path": d, "is_dir": True} for d in drives]}
        path = "/"
    target = Path(path).expanduser()
    if not target.exists():
        target = P.ROOT
    if target.is_file():
        target = target.parent
    entries = []
    try:
        for item in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            if item.is_dir():
                entries.append({"name": item.name, "path": str(item), "is_dir": True})
    except PermissionError:
        pass
    parent = str(target.parent) if target.parent != target else ""
    return {"path": str(target), "parent": parent, "entries": entries[:250]}


# ---- Setup checklist & actions -----------------------------------------------------------------------------------------
@app.get("/v1/setup/checks")
def setup_checks_api():
    items = run_setup_checks()
    required = [r for r in items if not r.get("optional")]
    ready = sum(1 for r in required if r["ok"])
    return {
        "checks": items,
        "ready": ready,
        "total": len(required),
        "runner": get_setup_runner().state(),
    }


@app.get("/v1/setup/state")
def setup_state_api():
    return get_setup_runner().state()


@app.post("/v1/setup/run/{action_name}")
def setup_run_api(action_name: str, req: Optional[SetupRunRequest] = None):
    kw: Dict[str, Any] = {}
    if action_name == "download_models" and req is not None:
        kw["with_backbone"] = req.with_backbone
    try:
        res = get_setup_runner().start(action_name, **kw)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if not res.get("started"):
        raise HTTPException(409, res.get("message", "setup action already running"))
    return res


# ---- GitHub Updates ----------------------------------------------------------------------------------------------------
@app.get("/v1/updates/check")
async def updates_check():
    return await update_manager.check_for_updates()


@app.get("/v1/updates/status")
def updates_status():
    return update_manager.progress.to_dict()


@app.post("/v1/updates/apply")
async def updates_apply(payload: Optional[Dict[str, Any]] = None):
    body = payload or {}
    return await update_manager.start_update(
        asset_url=body.get("asset_url"),
        target_version=str(body.get("target_version") or ""),
    )


# ---- Built-in Docs Viewer ----------------------------------------------------------------------------------------------
@app.get("/v1/docs/{doc_id}")
def get_doc(doc_id: str):
    rel = DOC_ALLOWLIST.get(doc_id)
    if not rel:
        raise HTTPException(404, f"unknown doc '{doc_id}'")
    target = P.bundled_path(rel)
    if not target.is_file():
        raise HTTPException(404, f"document not found: {rel}")
    return {"id": doc_id, "path": rel, "content": target.read_text(encoding="utf-8", errors="replace")}


# ---- Live WebSocket Telemetry ------------------------------------------------------------------------------------------
@app.websocket("/ws/events")
async def ws_events(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            await ws.send_json({"type": "telemetry", "data": _system_snapshot()})
            await asyncio.sleep(2.0)
    except WebSocketDisconnect:
        return
    except Exception:
        return


# ---- Studio Web UI & Native Desktop Routes -----------------------------------------------------------------------------
_WEB_DIR = P.web_dir()
if _WEB_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(_WEB_DIR)), name="static")
_EXAMPLES_DIR = P.bundled_path("examples")
if _EXAMPLES_DIR.is_dir():
    app.mount("/examples", StaticFiles(directory=str(_EXAMPLES_DIR)), name="examples")


@app.get("/v1/examples")
def list_examples():
    ex_dir = P.bundled_path("examples")
    if not ex_dir.is_dir():
        return {"items": []}
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    items = [
        {"name": p.name, "url": f"/examples/{p.name}"}
        for p in sorted(ex_dir.iterdir(), key=lambda x: x.name.lower())
        if p.is_file() and p.suffix.lower() in exts
    ]
    return {"items": items}


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    ico = P.web_dir() / "icon.ico"
    if ico.is_file():
        return FileResponse(ico, media_type="image/x-icon")
    svg = P.web_dir() / "icon.svg"
    if svg.is_file():
        return FileResponse(svg, media_type="image/svg+xml")
    raise HTTPException(404, "favicon not found")


@app.get("/splash", response_class=HTMLResponse)
def ui_splash():
    from ui.desktop import SPLASH_HTML
    return HTMLResponse(SPLASH_HTML, headers={"Cache-Control": "no-store"})


@app.get("/menu", response_class=HTMLResponse)
def ui_menu():
    from ui.desktop import MENU_HTML
    return HTMLResponse(MENU_HTML, headers={"Cache-Control": "no-store"})


@app.get("/menu/start")
def ui_menu_start():
    return RedirectResponse("/?tab=studio")


@app.get("/menu/setup")
def ui_menu_setup():
    return RedirectResponse("/?tab=setup")


@app.get("/", response_class=HTMLResponse)
def serve_ui():
    index_path = P.web_dir() / "index.html"
    if index_path.is_file():
        return HTMLResponse(index_path.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})
    return HTMLResponse("<h1>Jeveration Studio API</h1><p>Open <a href='/docs'>/docs</a></p>")


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    a = ap.parse_args()
    cfg = cfgmod.load()
    uvicorn.run(app, host=a.host or cfg["server"]["api_host"], port=a.port or int(cfg["server"]["api_port"]))


if __name__ == "__main__":
    main()
