"""App shell: health, settings API, model library store (docs/SPLIT_CONTRACT.md task B)."""
import json
import struct

import pytest
from fastapi.testclient import TestClient

from app import paths
from app.assets import store as library
from app.main import app

client = TestClient(app)


def _glb(path, doc=None):
    j = json.dumps(doc or {"asset": {"version": "2.0"}}).encode()
    j += b" " * (-len(j) % 4)
    body = struct.pack("<II", len(j), 0x4E4F534A) + j
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    return path


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"ok": True}


def test_data_is_temp():
    assert "site-test-data-" in str(paths.DATA)


def test_sketchfab_token_masked():
    tok = "abcdef0123456789WXYZ"
    r = client.put("/api/settings/sketchfab", json={"token": tok})
    assert r.status_code == 200
    body = r.json()
    assert body == {"configured": True, "source": "settings", "masked": "•" * 8 + "WXYZ"}
    assert tok not in r.text
    assert tok not in client.get("/api/settings/sketchfab").text
    assert client.put("/api/settings/sketchfab", json={"token": "short"}).status_code == 422
    assert client.put("/api/settings/sketchfab", json={"token": "has space 0123456789"}).status_code == 422
    # clear it again: the settings file is shared by the whole test session (test_site_api
    # expects no saved token)
    assert client.put("/api/settings/sketchfab", json={"token": ""}).status_code == 200


def test_websearch_validation():
    assert client.get("/api/settings/websearch").json() == {"websearch_url": ""}
    url = "https://gw.example.com/mcp"
    assert client.put("/api/settings/websearch", json={"websearch_url": url}).json() == {"websearch_url": url}
    assert client.get("/api/settings/websearch").json() == {"websearch_url": url}
    for bad in ("http://gw.example.com", "ftp://x", "https://a b"):
        assert client.put("/api/settings/websearch", json={"websearch_url": bad}).status_code == 422
    assert client.put("/api/settings/websearch", json={"websearch_url": ""}).json() == {"websearch_url": ""}


def test_ui_settings():
    assert client.put("/api/settings/ui", json={"theme": "dark", "density": "compact"}).status_code == 200
    assert client.get("/api/settings/ui").json() == {"theme": "dark", "density": "compact"}
    assert client.put("/api/settings/ui", json={"theme": "pink", "density": "compact"}).status_code == 422


def test_no_platform_endpoints():
    for p in ("/api/settings/deploy", "/api/settings/cost", "/api/settings/suno"):
        assert client.get(p).status_code in (404, 405)


def test_library_round_trip(tmp_path):
    glb = _glb(tmp_path / "car.glb")
    thumb = tmp_path / "thumb.jpg"
    from PIL import Image
    Image.new("RGB", (8, 8), (200, 0, 0)).save(thumb)
    meta = library.ingest(glb, "car.glb", name="测试车",
                          model_meta={"kind": "model", "size": [4.5, 1.4, 1.9], "source": "test"},
                          files={"thumb.jpg": thumb})
    aid = meta["id"]
    assert library.valid_id(aid) and meta["kind"] == "model" and meta["thumb"] is True
    assert meta["size"] == [4.5, 1.4, 1.9] and meta["bytes"] == glb.stat().st_size
    assert library.get(aid)["name"] == "测试车"
    p = library.asset_path(aid)
    assert p.is_file() and p.parent.parent == paths.DATA / "library"
    assert any(m["id"] == aid for m in library.list_all("model"))
    assert not any(m["id"] == aid for m in library.list_all("image"))
    assert library.thumb_path(aid) is not None
    assert library.delete(aid) and library.get(aid) == {}
    with pytest.raises(KeyError):
        library.asset_path(aid)


def test_library_rejects(tmp_path):
    glb = _glb(tmp_path / "raw.glb")
    with pytest.raises(library.AssetError):  # model without normalized meta
        library.ingest(glb, "raw.glb")
    bad = tmp_path / "bad.glb"
    bad.write_bytes(glb.read_bytes() + b"xx")  # header length no longer matches
    with pytest.raises(library.AssetError):
        library.check_glb(bad)
    txt = tmp_path / "a.png"
    txt.write_text("not an image")
    with pytest.raises(library.AssetError):
        library.ingest(txt, "a.png")
    assert library.get("../etc") == {}
