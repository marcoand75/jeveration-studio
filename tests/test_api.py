"""Offline FastAPI REST & WebUI route tests using TestClient (no GPU weights required)."""
from fastapi.testclient import TestClient
from PIL import Image

import api
from ui import gallery as G


def test_ui_and_health_routes(isolated_env):
    client = TestClient(api.app)

    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "Jeveration Studio" in r_root.text

    for path in ("/static/design-system.css", "/static/app.js", "/static/i18n.json", "/static/icon.svg", "/favicon.ico", "/splash", "/menu"):
        resp = client.get(path)
        assert resp.status_code == 200, path

    h = client.get("/v1/health").json()
    assert h["status"] == "ok"
    assert h["version"] == "1.0.0"

    sys_info = client.get("/v1/system").json()
    assert sys_info["app"]["author_handle"] == "marcoand75"
    assert sys_info["app"]["license_name"] == "PolyForm Noncommercial 1.0.0"
    assert "ram" in sys_info and "disk" in sys_info


def test_engines_examples_and_docs(isolated_env):
    client = TestClient(api.app)
    eng = client.get("/v1/engines").json()
    assert "gguf" in eng["catalog"] and "pytorch" in eng["catalog"]

    ex = client.get("/v1/examples").json()
    assert any(item["name"].startswith("room_") for item in ex["items"])

    doc = client.get("/v1/docs/license").json()
    assert "PolyForm" in doc["content"]

    assert client.get("/v1/docs/nonexistent").status_code == 404


def test_settings_and_fs_browse_api(isolated_env):
    client = TestClient(api.app)

    r = client.patch(
        "/v1/settings",
        json={"engine": {"threads": 6}, "ui": {"language": "en", "theme": "light"}},
    )
    assert r.status_code == 200
    cfg = r.json()["config"]
    assert cfg["engine"]["threads"] == 6
    assert cfg["ui"]["theme"] == "light"

    r_bad = client.patch("/v1/settings", json={"engine": {"threads": 0}})
    assert r_bad.status_code == 400

    b = client.get("/v1/fs/browse").json()
    assert len(b["entries"]) >= 1


def test_gallery_api_guard_and_crud(isolated_env):
    client = TestClient(api.app)
    e = G.save_image(Image.new("RGB", (32, 32), (200, 120, 40)), {"kind": "t2i", "prompt": "test api"})

    # Bulk DELETE without kind or confirm=true must be rejected
    assert client.delete("/v1/gallery").status_code == 400

    # PNG fetch
    assert client.get(f"/v1/gallery/{e['id']}.png").status_code == 200

    # Single delete
    assert client.delete(f"/v1/gallery/{e['id']}").status_code == 200
    assert client.get(f"/v1/gallery/{e['id']}.png").status_code == 404

    # Confirm bulk delete
    G.save_image(Image.new("RGB", (32, 32), (40, 200, 160)), {"kind": "t2i", "prompt": "bulk"})
    d = client.delete("/v1/gallery?confirm=true")
    assert d.status_code == 200
    assert d.json()["deleted"] == 1
