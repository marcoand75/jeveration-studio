"""The gallery: every result of the Studio UI/API is a PNG in gallery/ plus an entry in gallery/index.jsonl."""
import json
import os
import threading
import time
from pathlib import Path

_lock = threading.Lock()
_seq = 0


def gallery_dir() -> Path:
    from .paths import GALLERY_DIR
    GALLERY_DIR.mkdir(parents=True, exist_ok=True)
    return GALLERY_DIR


def _index() -> Path:
    return gallery_dir() / "index.jsonl"


def _next_id() -> str:
    global _seq
    _seq = (_seq + 1) % 1000
    gdir = gallery_dir()
    base = time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}"
    candidate = base
    n = 0
    while (gdir / f"{candidate}.png").exists():
        n += 1
        candidate = f"{base}-{_seq:03d}{n}"
    return candidate


def entry_path(entry) -> Path:
    """Resolve the PNG path on disk reliably even when gallery_dir is outside ROOT."""
    return gallery_dir() / f"{entry['id']}.png"


def save_image(pil_image, meta):
    """A PIL image + a meta dict -> the gallery entry {id, file, ...meta}."""
    with _lock:
        gdir = gallery_dir()
        item_id = _next_id()
        entry = {"id": item_id, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        entry.update(meta)
        png = gdir / f"{item_id}.png"
        try:
            entry["file"] = os.path.relpath(png, gdir.parent).replace("\\", "/")
        except ValueError:
            entry["file"] = str(png).replace("\\", "/")
        pil_image.save(png, format="PNG")
        entry["bytes"] = png.stat().st_size
        with open(_index(), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry


def list_items(limit=200, kind=None):
    """Newest entries first; kind filters by meta['kind'] (t2i, i2i, dense-seg, ...)."""
    index = _index()
    if not index.exists():
        return []
    rows = []
    with open(index, encoding="utf-8") as f:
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


def get_item(item_id: str):
    for row in list_items(limit=10000):
        if row.get("id") == item_id:
            return row
    return None


def stats():
    """Aggregate gallery counts and disk footprint."""
    gdir = gallery_dir()
    items = list_items(limit=100000)
    by_kind = {}
    for row in items:
        k = str(row.get("kind") or "unknown")
        by_kind[k] = by_kind.get(k, 0) + 1
    total_bytes = sum(p.stat().st_size for p in gdir.glob("*.png") if p.is_file())
    return {"count": len(items), "total_bytes": total_bytes, "by_kind": by_kind}


def delete(item_id: str) -> bool:
    """Remove one entry and its PNG -> True if entry or PNG existed."""
    with _lock:
        deleted = False
        index = _index()
        rows = []
        if index.exists():
            with open(index, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                        if row.get("id") == item_id:
                            deleted = True
                        else:
                            rows.append(row)
                    except json.JSONDecodeError:
                        continue
        png = gallery_dir() / f"{item_id}.png"
        if png.exists():
            png.unlink()
            deleted = True
        with open(index, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return deleted


def clear():
    with _lock:
        for png in gallery_dir().glob("*.png"):
            png.unlink()
        index = _index()
        if index.exists():
            index.unlink()
