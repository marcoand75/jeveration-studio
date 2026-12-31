# Jeveration Studio — REST & WebSocket API

By default `api.py` listens on `http://127.0.0.1:8077` (configurable in `studio.toml`).  
Interactive OpenAPI documentation is available at `/docs`.

---

## Core Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/v1/health` | Liveness check: `{status, version, engine_loaded, engine}` |
| `GET` | `/v1/system` | App metadata, author/license info, CPU, RAM, GPU VRAM, disk, gallery stats, engine state |
| `GET` | `/v1/engines` | Current config + catalog of `gguf` and `pytorch` availability & capabilities |
| `GET` | `/v1/engine` | Status of the currently loaded engine |
| `POST` | `/v1/engine/load` | Load engine: `{"engine": "gguf"\|"pytorch", "device": "auto"\|"cuda"\|"cpu", "threads": 8}` |
| `POST` | `/v1/engine/unload` | Unload engine, terminate `jev-backbone.exe`, and free VRAM |

## Inference Endpoints

| Method | Path | Payload |
|---|---|---|
| `POST` | `/v1/generate` | JSON `{"prompt": "...", "seed": 0, "n": 1, "include_b64": false}` → `{count, results[]}` |
| `POST` | `/v1/dense` | JSON `{"image_b64": "...", "tasks": ["seg","depth","normal"], "include_b64": false}` **OR** `multipart/form-data` (`file`, `tasks`) |
| `POST` | `/v1/i2i` | JSON `{"image_b64": "...", "task": "hed", "caption": "", "from_photo": false, "seed": 0, "include_b64": false}` **OR** `multipart/form-data` (requires `pytorch` engine) |
| `GET` | `/v1/examples` | List bundled sample images exposed under `/examples/*` |

## Gallery, Requests & Telemetry

| Method | Path | Description |
|---|---|---|
| `GET` | `/v1/gallery?limit=100&kind=` | List gallery entries (newest first) + aggregate `stats` |
| `GET` | `/v1/gallery/{item_id}.png` | Download PNG image |
| `DELETE` | `/v1/gallery/{item_id}` | Delete single image & metadata row |
| `DELETE` | `/v1/gallery?kind=...&confirm=true` | Bulk delete (requires `kind` or `confirm=true`; returns `400` otherwise) |
| `GET` | `/v1/requests?last=200` | Recent inference/setup request log |
| `DELETE` | `/v1/requests` | Clear request log |
| `WS` | `/ws/events` | Pushes `{"type": "telemetry", "data": <system snapshot>}` every 2 seconds |

## Settings, Setup, Updater & Docs

| Method | Path | Description |
|---|---|---|
| `GET` | `/v1/settings` | Loaded config, raw `studio.toml` text, and path existence map |
| `PATCH` | `/v1/settings` | Validate & atomically merge partial sections (`paths`, `engine`, `server`, `setup`, `ui`) |
| `PUT` | `/v1/settings/raw` | Validate & atomically replace raw `studio.toml` |
| `GET` | `/v1/fs/browse?path=` | List subdirectories for the UI Folder Picker modal |
| `GET` | `/v1/setup/checks` | Run fast environment/models/helper checklist |
| `GET` | `/v1/setup/state` | Current background setup runner state & log buffer |
| `POST` | `/v1/setup/run/{action}` | Start `create_venv` \| `install_requirements` \| `download_models` \| `build_llama_cpp` |
| `GET` | `/v1/updates/check` | Query `marcoand75/jeveration-studio` GitHub Releases |
| `POST` | `/v1/updates/apply` | Start validated archive update (manual link for frozen `.exe`) |
| `GET` | `/v1/updates/status` | Poll update progress (`idle` / `downloading` / `extracting` / `applying` / `done` / `error`) |
| `GET` | `/v1/docs/{doc_id}` | Return allowlisted Markdown doc (`user_guide`, `readme`, `readme_it`, `architecture`, `models`, `api`, `build`, `installer`, `faq`, `decisions`, `changelog`, `license`, `third_party`) |

## Quick Examples

```bash
# Load GGUF engine on CUDA
curl -X POST http://127.0.0.1:8077/v1/engine/load \
  -H "Content-Type: application/json" \
  -d '{"engine":"gguf","device":"auto","threads":8}'

# Text-to-Image generation
curl -X POST http://127.0.0.1:8077/v1/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"A red fox in fresh snow at golden hour","seed":0,"n":1}'

# Dense Prediction via multipart file upload
curl -X POST http://127.0.0.1:8077/v1/dense \
  -F "file=@examples/room_1.png" \
  -F "tasks=seg,depth,normal"
```
