# Split contract: cinematic-3d-site out of explainer_video_platform

The 3D website generator (`/site` in explainer_video_platform) becomes its own repo. Its git
history (PRs #59, #60, #61) came over with `git filter-repo`. Shared code it used from the
platform is **copied** (not imported), so this repo runs alone. After this repo works, the
platform removes its copy and links here.

Source repo for copying: `/home/ubuntu/workplace/explainer_video_platform` at master
(read only; never edit it from a split task).

## 1. Layout

```
server/app/
  paths.py            DONE (bootstrap): ROOT, DATA, TOOLS, PY, FFMPEG, FFPROBE
  main.py             FastAPI app (task B)
  llm.py              copied from platform (task A)
  canvas/             copied + trimmed: research, websearch, workers, review, page, design (task A)
  settings/           store.py + api.py (task B)
  assets/             store.py = the model library (task B)
  previs/assets_build.py   turntable() only, re-implemented without Remotion (task C)
  site/               the generator (history kept)
server/tests/         test_site_* (history kept) + new tests; conftest.py (task B)
infra/site/           node packages setup (history kept)
infra/websearch/      setup_gateway.py copied (task A)
web/                  standalone Vite + React app (task D)
scripts/studio.sh     start | stop | status on 127.0.0.1:8766 (task B)
docs/                 SITE.md, SITE_CONTRACT.md (history kept), README (task E)
```

## 2. Fixed interfaces

- **paths** (`server/app/paths.py`, already written): every former use of the platform's
  `app.pipeline` constants becomes `from .. import paths` / `paths.DATA`, `paths.FFMPEG`,
  `paths.FFPROBE`, `paths.TOOLS`, `paths.PY`. No module may import `app.pipeline`.
- **Module names stay the same** as in the platform so `app.site.*` imports need no change
  except `pipeline` → `paths`: `app.llm`, `app.canvas.{research,websearch,workers,review,page,design}`,
  `app.assets.store`, `app.settings.store`, `app.previs.assets_build`.
- **app.previs.assets_build.turntable(glb: Path, meta: Path, out_dir: Path) -> dict**
  returns `{"thumb.jpg": Path, "turntable.mp4": Path}`; raises `RuntimeError` on failure
  (callers already catch RuntimeError / TimeoutExpired / OSError). Nothing else from previs.
- **app.assets.store**: same public functions as the platform's (`list_all(kind)`, `get(id)`,
  `asset_path(id)`, `ingest(path, name, ...)`, `check_glb(path)`, `AssetError`), data under
  `paths.DATA / "library"` (whatever the platform used, rooted at `paths.DATA`).
- **app.settings.store**: `DEFAULTS` keeps `ui`, `websearch` (`websearch_url`) and
  `sketchfab` (`token`); `get`, `put`, `root`, `cached` unchanged.
- **HTTP** (task B mounts, task D calls):
  - `/api/sites/*` and `/sites/{id}/...` from `app.site.api.router` (unchanged)
  - `GET/PUT /api/settings/sketchfab` (same shape as the platform: `{configured, source, masked}`,
    PUT `{token}`), `GET/PUT /api/settings/websearch` (`{websearch_url}`)
  - `GET /api/health` → `{"ok": true}`
  - SPA: `web/dist` served at `/` with history fallback (same as platform main.py)
- **Env**: `SITE_DATA`, `SITE_TOOLS`, `SITE_PYTHON` (EVP_* still read), `SKETCHFAB_TOKEN`,
  AWS credentials from the machine (Bedrock for Opus, S3/CloudFront for deploy).
- **Port**: 8766 (the platform studio keeps 8765, so both can run).

## 3. Tasks (each ≤ 30 min, each owns its files, branch per task, PR, do not merge)

| Task | Owns | Done when |
|---|---|---|
| A vendor | `server/app/llm.py`, `server/app/canvas/**`, `infra/websearch/**`, import lines in `server/app/site/*.py` | `python -c` imports every `app.site.*` module; no `app.pipeline` import anywhere; canvas files trimmed to what site needs (no presets/fast/evaluate/storyboard/timing) |
| B app shell | `server/app/main.py`, `server/app/settings/**`, `server/app/assets/**`, `server/app/__init__.py`, `server/tests/conftest.py`, `server/requirements.txt`, `scripts/studio.sh`, `.gitignore`, new `server/tests/test_app_shell.py` | app starts on 8766, `/api/health` ok, settings + library tests pass |
| C turntable | `server/app/previs/**`, `server/tests/test_turntable.py` | turntable() renders thumb.jpg + a ~4 s mp4 of a test GLB with Playwright + the vendored three in `server/app/site/runtime` + ffmpeg |
| D web | `web/**` | `npm run build` passes; Layout with 3D 网站 list/detail and a small 设置 page (Sketchfab token, websearch URL) |
| E docs | `README.md`, `docs/SITE.md`, `docs/SITE_CONTRACT.md` | README (what, quick start, setup, structure, references from the platform README «3D 网站» section incl. 参考案例); dead links to platform-only docs replaced by absolute GitHub links to explainer_video_platform |

Integration (main agent): merge A→B→C→D→E, run `server/tests`, start the studio, smoke test.
