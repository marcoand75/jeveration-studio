# Jeveration Studio — REST API reference

Local FastAPI service on `http://127.0.0.1:8077` (see `studio.toml` → `[server].api_port`). OpenAPI docs:
<http://127.0.0.1:8077/docs>, raw schema: `/openapi.json`.

Conventions:
- JSON bodies unless a field says `multipart` (`i2i` and `dense` also accept an uploaded file instead of `image_b64`).
- Images are base64-encoded, with or without the `data:image/png;base64,` prefix.
- Errors use standard HTTP codes: `409` engine not suitable, `400` bad image/task, `500` runtime failure.
- Every generation is stored in `gallery/` and returned as an entry plus a live URL — nothing is lost on restart.

## Engine

### `POST /v1/engine/load`
```json
{"engine": "gguf", "device": "auto", "threads": 8}
```
Loads the engine and frees the previous one. `engine`: `gguf` (recommended, 8 GB GPU) or `pytorch` (needs
Linux/WSL). Response: the status object (device, requests, VRAM, load seconds, capabilities).

### `POST /v1/engine/unload`
Stops the engine and returns GPU/RAM to the system.

### `GET /v1/engine`
Status and statistics: ready flag, device, request counter, time of the last request, free VRAM.

### `GET /v1/engines`
Engines catalog: which engines are usable on this machine (files present, engine limits like
image-to-image support) and the active settings.

## Generation

### `POST /v1/generate`
```json
{"prompt": "A lone pine tree on a small island in a calm lake at dawn.", "seed": 0, "n": 1}
```
Text-to-image: one backbone pass per seed. `n` (1–4) produces seeds `seed … seed+n-1`.
Response:
```json
{"count": 1, "results": [{"id": "20261203-174321-646", "kind": "t2i", "engine": "gguf",
  "prompt": "...", "seed": 0, "ms": 968, "url": "/v1/gallery/20261203-174321-646.png", "file": "gallery/..."}]}
```

### `POST /v1/dense`
```json
{"image_b64": "<base64 of a room photo, 4:3 preferred>"}
```
Segmentation (13 NYUv2 classes), depth in meters, surface normals — three PNGs in the gallery.
Response: `seg`, `depth`, `normal` (each a gallery entry), `depth_range_m`, `classes`, `ms`.

### `POST /v1/i2i`
```json
{"image_b64": "...", "task": "hed", "caption": "clean house sketch", "from_photo": false, "seed": 0}
```
Image-to-image, **PyTorch engine only** (returns `409` otherwise). Tasks: `hed`, `depth` (edge/depth maps —
with `from_photo: true` a photo is annotated first), `colorize` (input is the grayscale photo), `anime`,
`ghibli`, `watercolor` (photos with style).

## Gallery and logs

| method | path | does |
|---|---|---|
| GET | `/v1/gallery?limit=100&kind=t2i` | newest entries (filter by `kind`: `t2i`, `i2i`, `dense-seg`, ...) |
| GET | `/v1/gallery/{id}.png` | the PNG itself |
| DELETE | `/v1/gallery?kind=dense-seg` | delete matching entries (no `kind`: needs explicit kind — protected from accidents) |
| GET | `/v1/requests?last=100` | the request log (kind, status, ms, detail) |

## Recipes for other programs / AIs

```python
import base64, requests
B = "http://127.0.0.1:8077"

requests.post(f"{B}/v1/engine/load", json={"engine": "gguf", "device": "cuda"})
r = requests.post(f"{B}/v1/generate", json={"prompt": "A cozy cabin in a pine forest at night", "seed": 0})
img_url = r.json()["results"][0]["url"]
png = requests.get(B + img_url).content            # the 512x512 PNG
open("cabin.png", "wb").write(png)
```

```bash
# dense prediction on a local photo
B64=$(base64 -w0 room.png)
curl -X POST localhost:8077/v1/dense -H 'content-type: application/json' -d "{\"image_b64\":\"$B64\"}"
```