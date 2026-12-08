"""作品集 card thumbnails: GET /api/sites/{id}/thumb and thumb_url in the list."""
import json

from PIL import Image

from app.site import api
from test_site_api import done_site, env  # noqa: F401 - shared fixture


def _still(d, name, color, size=(1280, 720)):
    (d / "eval" / "stills").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(d / "eval" / "stills" / name)


def test_thumb_from_first_section_near_p05(env):
    sid = done_site(env)
    d = api.P.site_dir(sid)
    _still(d, "hero_0.150.png", (255, 0, 0))
    _still(d, "hero_0.500.png", (0, 255, 0))
    _still(d, "next_0.500.png", (0, 0, 255))
    (d / "eval" / "stills.json").write_text(json.dumps([
        {"path": "/x/hero_0.150.png", "section": "hero", "p": 0.15, "errors": []},
        {"path": "/x/hero_0.500.png", "section": "hero", "p": 0.5, "errors": []},
        {"path": "/x/next_0.500.png", "section": "next", "p": 0.5, "errors": []}]))
    row = next(s for s in env.get("/api/sites").json() if s["id"] == sid)
    assert row["thumb_url"] == f"/api/sites/{sid}/thumb"
    r = env.get(f"/api/sites/{sid}/thumb")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    im = Image.open(d / "eval" / "thumb.jpg")
    assert max(im.size) == api.THUMB_W and im.convert("RGB").getpixel((5, 5))[1] > 200   # the green p=0.5 still
    assert env.get(f"/api/sites/{sid}/thumb").status_code == 200                        # cached file reused


def test_thumb_falls_back_to_any_still_and_404_without(env):
    sid = done_site(env)
    d = api.P.site_dir(sid)
    row = next(s for s in env.get("/api/sites").json() if s["id"] == sid)
    assert row["thumb_url"] is None
    assert env.get(f"/api/sites/{sid}/thumb").status_code == 404
    _still(d, "only_0.300.png", (10, 10, 10))                                           # no stills.json
    assert env.get(f"/api/sites/{sid}/thumb").status_code == 200
    assert env.get("/api/sites/nope/thumb").status_code == 404
