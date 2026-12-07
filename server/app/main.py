"""FastAPI app: /api/health, /api/settings/*, the 3D website generator (/api/sites/*,
/sites/{id}/...) and the built web UI (web/dist) at / with history fallback."""
import importlib
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="cinematic-3d-site")
WEB = Path(__file__).resolve().parents[2] / "web" / "dist"


@app.get("/api/health")
def health():
    return {"ok": True}


_log = logging.getLogger(__name__)

# A part that is not present yet is skipped, so the split tasks can be built and tested
# independently (an import error inside a present module still raises).
for _part in ("settings", "site"):
    try:
        app.include_router(importlib.import_module(f"app.{_part}.api").router)
    except ModuleNotFoundError as _e:
        if _e.name not in (f"app.{_part}", f"app.{_part}.api"):
            raise
        _log.warning("part %s not present", _part)
    except ImportError:
        # shortcut: app.site still imports platform-only modules (app.pipeline, app.canvas)
        # until split task A lands; skip it loudly instead of refusing to start. Remove this
        # branch once task A is merged so a broken site import fails startup again.
        if _part != "site":
            raise
        _log.exception("app.site.api failed to import; /api/sites/* not mounted")


if WEB.exists():
    app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        return FileResponse(WEB / "index.html")
