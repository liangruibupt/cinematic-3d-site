"""Clay turntable preview of a model (docs/SPLIT_CONTRACT.md §2), without Remotion.

turntable(glb, meta, out_dir) -> {"thumb.jpg": Path, "turntable.mp4": Path}

Same output as the platform's Remotion turntable: 1280x720, 30 fps, 120 frames (4 s, one full
turn from a three-quarter front view, 20° elevation), clay materials, camera framed on the
meta.json bbox; thumb.jpg is frame 0 (JPEG q85). turntable.html renders with the three.js
vendored in app/site/runtime in headless Chromium (software WebGL via SwiftShader); each frame
is set explicitly (window.__frame(i)), screenshotted and piped to FFmpeg (H.264, yuv420p).
Files reach the page through Playwright request routing; no socket is opened and every other
request is aborted. Any failure raises RuntimeError. Nothing runs at import time.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .. import paths

HERE = Path(__file__).parent
PAGE = HERE / "turntable.html"
VENDOR = HERE.parent / "site" / "runtime" / "vendor"
ORIGIN = "http://turntable.invalid"
CHROMIUM_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
WIDTH, HEIGHT, FPS, FRAMES = 1280, 720, 30, 120
LOAD_TIMEOUT_MS = 120_000
TYPES = {".js": "text/javascript", ".mjs": "text/javascript", ".html": "text/html",
         ".wasm": "application/wasm", ".glb": "model/gltf-binary"}


def _resolve(url: str, glb: Path) -> Path | None:
    """The file for a routed URL: /index.html, /model.glb or a file under the vendor dir."""
    path = unquote(urlsplit(url).path)
    if path in ("/", "/index.html"):
        return PAGE
    if path == "/model.glb":
        return glb
    if path.startswith("/vendor/") and "\x00" not in path:
        base = VENDOR.resolve()
        p = (base / path[len("/vendor/"):]).resolve()
        if p.is_relative_to(base) and p.is_file():
            return p
    return None


def _read_meta(meta: Path) -> dict:
    try:
        m = json.loads(Path(meta).read_text())
        bbox = {"min": [float(x) for x in m["bbox"]["min"]], "max": [float(x) for x in m["bbox"]["max"]]}
        if len(bbox["min"]) != 3 or len(bbox["max"]) != 3:
            raise ValueError("bbox min/max need 3 numbers")
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise RuntimeError(f"turntable: bad meta.json {meta}: {e}") from e
    return {"bbox": bbox, "rig": m.get("rig") if isinstance(m.get("rig"), dict) else None}


def turntable(glb: Path, meta: Path, out_dir: Path) -> dict:
    """thumb.jpg + turntable.mp4 in out_dir (created). Raises RuntimeError on any failure."""
    glb, out_dir = Path(glb).resolve(), Path(out_dir)
    if not glb.is_file():
        raise RuntimeError(f"turntable: GLB not found: {glb}")
    props = {**_read_meta(meta), "width": WIDTH, "height": HEIGHT, "frames": FRAMES}
    try:
        from playwright.sync_api import Error as PwError, sync_playwright
    except ImportError as e:
        raise RuntimeError("turntable: playwright is not installed") from e
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4, jpg = out_dir / "turntable.mp4", out_dir / "thumb.jpg"
    tmp = out_dir / "turntable.part.mp4"
    errors: list[str] = []
    try:
        ff = subprocess.Popen([paths.FFMPEG, "-y", "-v", "error", "-f", "image2pipe",
                               "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
                               "-preset", "medium", "-r", str(FPS), "-movflags", "+faststart",
                               str(tmp)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as e:
        raise RuntimeError(f"turntable: cannot start ffmpeg ({paths.FFMPEG}): {e}") from e
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=CHROMIUM_ARGS)
            try:
                pg = b.new_page(viewport={"width": WIDTH, "height": HEIGHT})
                pg.on("pageerror", lambda e: errors.append(str(e)))
                pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

                def route(r):
                    f = _resolve(r.request.url, glb)
                    if f is None:
                        r.fulfill(status=404, body="not found")
                    else:
                        r.fulfill(status=200, body=f.read_bytes(),
                                  headers={"Content-Type": TYPES.get(f.suffix, "application/octet-stream")})
                pg.route(f"{ORIGIN}/**", route)
                pg.route(lambda u: not u.startswith(ORIGIN), lambda r: r.abort())  # no network
                pg.goto(f"{ORIGIN}/index.html")
                pg.wait_for_function("window.__ready === true", timeout=LOAD_TIMEOUT_MS)
                pg.evaluate("p => window.__setup(p)", props)
                canvas = pg.locator("canvas")
                for i in range(FRAMES):
                    pg.evaluate("i => window.__frame(i)", i)
                    if i == 0:
                        canvas.screenshot(path=str(jpg), type="jpeg", quality=85)
                    ff.stdin.write(canvas.screenshot(type="png"))
            finally:
                b.close()
        ff.stdin.close()
        if ff.wait(timeout=600) != 0:
            raise RuntimeError("turntable: ffmpeg failed: "
                               + ff.stderr.read().decode(errors="replace")[-400:])
        tmp.replace(mp4)
    except PwError as e:
        raise RuntimeError(f"turntable: render failed: {str(e)[:300]}; page errors: "
                           + "; ".join(errors[:5])) from e
    except (BrokenPipeError, subprocess.TimeoutExpired) as e:
        raise RuntimeError("turntable: ffmpeg died: "
                           + (ff.stderr.read().decode(errors="replace")[-400:] if ff.stderr else str(e))) from e
    finally:
        if ff.poll() is None:
            ff.kill()
        tmp.unlink(missing_ok=True)
    if not (jpg.is_file() and mp4.is_file()):
        raise RuntimeError("turntable: thumb.jpg / turntable.mp4 missing after render")
    return {"thumb.jpg": jpg, "turntable.mp4": mp4}
