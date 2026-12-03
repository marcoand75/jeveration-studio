"""The gallery: every result of the UI is a PNG in gallery/ plus one line in gallery/index.jsonl."""
import json
import threading
import time
from pathlib import Path

from .paths import GALLERY_DIR

INDEX = GALLERY_DIR / "index.jsonl"
_lock = threading.Lock()


def _next_id():
    return time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}"


def save_image(pil_image, meta):
    """a PIL image + a meta dict -> the gallery entry {id, file, ...meta}"""
    with _lock:
        GALLERY_DIR.mkdir(parents=True, exist_ok=True)
        entry = {"id": _next_id(), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        entry.update(meta)
        entry["file"] = f"gallery/{entry['id']}.png"
        rel = GALLERY_DIR / f"{entry['id']}.png"
        pil_image.save(rel, format="PNG")
        with open(INDEX, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry


def list_items(limit=200, kind=None):
    """the newest entries first; kind: filter by meta['kind'] (t2i, i2i, dense-seg, ...)"""
    if not INDEX.exists():
        return []
    rows = []
    with open(INDEX, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if kind is None or row.get("kind") == kind:
                rows.append(row)
    rows.sort(key=lambda r: r.get("id", ""), reverse=True)
    return rows[:limit]


def absolute_path(entry):
    return GALLERY_DIR.parent / entry.get("file", "")


def delete(item_id):
    """remove one entry and its PNG -> True if something was deleted"""
    rows = []
    deleted = False
    with _lock:
        if INDEX.exists():
            with open(INDEX, encoding="utf-8") as f:
                rows = [json.loads(l) for l in f if l.strip()]
        rows = [r for r in rows if r.get("id") != item_id]
        if len(rows) < sum(1 for _ in open(INDEX) if _.strip()) if INDEX.exists() else False:
            deleted = True
        png = GALLERY_DIR / f"{item_id}.png"
        if png.exists():
            png.unlink()
            deleted = True
        with open(INDEX, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return deleted


def clear():
    with _lock:
        for png in GALLERY_DIR.glob("*.png"):
            png.unlink()
        if INDEX.exists():
            INDEX.unlink()