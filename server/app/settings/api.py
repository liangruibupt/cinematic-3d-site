"""HTTP API for the settings page: /api/settings/*.

Only the user settings files are written (data/settings/*.json). The Sketchfab token never
leaves the server: every response carries it masked.
"""
import os
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from . import store

router = APIRouter(prefix="/api/settings", tags=["settings"])


class UiIn(BaseModel):
    theme: Literal["light", "dark", "auto"]
    density: Literal["comfortable", "compact"]


class SketchfabIn(BaseModel):
    token: str = Field("", max_length=200)


class WebsearchIn(BaseModel):
    websearch_url: str = Field("", max_length=500)


def _mask(tok: str) -> str:
    return ("•" * 8 + tok[-4:]) if len(tok) > 8 else ("•" * len(tok))


def sketchfab_status() -> dict:
    """Where the Sketchfab token comes from, masked (the token itself never leaves the server)."""
    tok = (store.get("sketchfab").get("token") or "").strip()
    if tok:
        return {"configured": True, "source": "settings", "masked": _mask(tok)}
    from ..site import assets as site_assets
    env = site_assets.read_token()
    if env:
        return {"configured": True, "source": "env" if os.environ.get("SKETCHFAB_TOKEN") else "dotenv",
                "masked": _mask(env)}
    return {"configured": False, "source": None, "masked": ""}


@router.get("/sketchfab")
def sketchfab_get():
    return sketchfab_status()


@router.put("/sketchfab")
def sketchfab_put(body: SketchfabIn):
    """Saves the token (an empty string clears it, falling back to the environment)."""
    tok = body.token.strip()
    if tok and (len(tok) < 16 or not tok.isalnum()):
        raise HTTPException(422, "Sketchfab API token 应该是一串字母和数字")
    store.put("sketchfab", {"token": tok})
    return sketchfab_status()


@router.get("/websearch")
def websearch_get():
    return store.get("websearch")


@router.put("/websearch")
def websearch_put(body: WebsearchIn):
    """Saves the AgentCore Gateway URL for web search; empty clears it."""
    url = body.websearch_url.strip()
    if url and (not url.startswith("https://") or any(c.isspace() for c in url)):
        raise HTTPException(422, "网页搜索地址需要以 https:// 开头")
    return store.put("websearch", {"websearch_url": url})


@router.get("/ui")
def ui_get():
    return store.get("ui")


@router.put("/ui")
def ui_put(body: UiIn):
    return store.put("ui", body.model_dump())
