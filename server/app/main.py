"""FastAPI app: /api/health, /api/settings/*, the 3D website generator (/api/sites/*,
/sites/{id}/...) and the built web UI (web/dist) at / with history fallback."""
import importlib
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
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


if WEB.exists():
    app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        # unknown /api/* paths stay 404 instead of returning the web UI
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "not found")
        return FileResponse(WEB / "index.html")
