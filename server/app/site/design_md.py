"""DESIGN.md as a style source (docs/DESIGN_MD_CONTRACT.md §2.1).

One job may carry one DESIGN.md taken from awesome-design-md (GitHub), VibeFather, or pasted
by the user. Only the contract's URLs are contacted (see _get); no auth tokens are sent.
The text lives in <job>/design_md.md, its meta in <job>/design_md.json.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SOURCES = ("awesome", "vibefather", "paste")
REF = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
MAX_CHARS = 80_000
MAX_BYTES = 4 * 1024 * 1024  # raw response cap (list JSON can exceed the text cap)
TIMEOUT = 20

AWESOME_LIST = "https://api.github.com/repos/VoltAgent/awesome-design-md/contents/design-md"
AWESOME_RAW = "https://raw.githubusercontent.com/VoltAgent/awesome-design-md/main/design-md/"
AWESOME_TREE = "https://github.com/VoltAgent/awesome-design-md/tree/main/design-md/"
VF_API = "https://vibefather.ai/api/v1/templates"
VF_SITE = "https://vibefather.ai/templates/"
# (host, path prefix) pairs _get may fetch; nothing else is contacted
ALLOWED = (("api.github.com", "/repos/VoltAgent/awesome-design-md/contents/design-md"),
           ("raw.githubusercontent.com", "/VoltAgent/awesome-design-md/main/design-md/"),
           ("vibefather.ai", "/api/v1/templates"))

LICENSES = {"awesome": "MIT（awesome-design-md 仓库）",
            "vibefather": "CC BY-NC 4.0（VibeFather，个人非商用免费）",
            "paste": "用户提供"}


class DesignMdError(ValueError):
    """status: 404 unknown ref, 422 bad input, 502 upstream failure."""

    def __init__(self, msg: str, status: int = 422):
        super().__init__(msg)
        self.status = status


def _allowed(url: str) -> bool:
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or u.username or u.password or u.port:
        return False
    return any(u.hostname == h and (u.path == p or u.path.startswith(p.rstrip("/") + "/"))
               for h, p in ALLOWED)


def _get(url: str, accept: str = "application/json") -> str:
    """GET one allowed URL -> body text. Not allowed: DesignMdError 422; 404: 404; else 502."""
    if not _allowed(url):
        raise DesignMdError(f"不允许访问的地址：{url[:200]}", 422)
    req = urllib.request.Request(url, headers={"User-Agent": "evp-site/1", "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310 - allowlisted above
            body = r.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise DesignMdError("找不到这个 DESIGN.md", 404) from None
        raise DesignMdError(f"上游返回 HTTP {e.code}", 502) from None
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise DesignMdError(f"读取失败：{str(e)[:200]}", 502) from None
    if len(body) > MAX_BYTES:
        raise DesignMdError("上游返回内容过大", 502)
    return body.decode("utf-8", errors="replace")


def _json(url: str):
    try:
        return json.loads(_get(url, "application/json"))
    except json.JSONDecodeError:
        raise DesignMdError("上游返回的不是 JSON", 502) from None


def _ref(ref: str) -> str:
    ref = (ref or "").strip()
    if not REF.fullmatch(ref):
        raise DesignMdError(f"无效的 ref：{ref[:80]}", 422)
    return ref


def _cap(text: str) -> str:
    if not isinstance(text, str) or not text.strip():
        raise DesignMdError("DESIGN.md 是空的", 422)
    if len(text) > MAX_CHARS:
        raise DesignMdError(f"DESIGN.md 超过 {MAX_CHARS} 字符（{len(text)}）", 422)
    return text


def _cached(key: str, ttl: float, fn):
    from ..settings import store
    return store.cached("design_md", key, ttl, fn)[0]


def _title(ref: str) -> str:
    return " ".join(w.capitalize() for w in re.split(r"[-_.]+", ref) if w) or ref


# ---------------------------------------------------------------- lists

def _awesome_all() -> list[dict]:
    rows = _json(AWESOME_LIST)
    if not isinstance(rows, list):
        raise DesignMdError("awesome-design-md 列表格式不对", 502)
    out = []
    for r in rows:
        name = r.get("name") if isinstance(r, dict) else None
        if r.get("type") == "dir" and isinstance(name, str) and REF.fullmatch(name):
            out.append({"ref": name, "title": _title(name), "url": AWESOME_TREE + name})
    return sorted(out, key=lambda x: x["ref"])


def list_awesome(q: str = "") -> list[dict]:
    """[{ref, title, url}] sorted by ref; the full list is cached 24 h, q filters it."""
    rows = _cached("awesome", 24 * 3600, _awesome_all)
    q = (q or "").strip().lower()
    return [r for r in rows if not q or q in r["ref"] or q in r["title"].lower()]


def _vf_row(t: dict) -> dict | None:
    slug = t.get("slug") or t.get("ref")
    if not isinstance(slug, str) or not REF.fullmatch(slug):
        return None
    return {"ref": slug, "title": t.get("title") or t.get("name") or _title(slug),
            "tagline": t.get("tagline") or t.get("description") or "",
            "model": t.get("model") or None, "preview": t.get("preview") or t.get("image") or None,
            "url": t.get("url") or VF_SITE + slug}


def search_vibefather(q: str = "", limit: int = 20) -> list[dict]:
    """[{ref, title, tagline, model, preview, url}]; cached 1 h per (q, limit)."""
    q = (q or "").strip()[:100]
    limit = max(1, min(int(limit or 20), 50))

    def go():
        data = _json(VF_API + "?" + urllib.parse.urlencode({"limit": limit, "q": q}))
        items = data.get("templates") if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise DesignMdError("VibeFather 返回格式不对", 502)
        return [r for r in (_vf_row(t) for t in items if isinstance(t, dict)) if r][:limit]
    return _cached(f"vf|{q}|{limit}", 3600, go)


# ---------------------------------------------------------------- one DESIGN.md

def fetch(source: str, ref: str = "", text: str = "") -> tuple[str, dict]:
    """-> (text, meta); meta = {source, ref, title, url, license, note, model, chars, fetched}."""
    if source not in SOURCES:
        raise DesignMdError(f"未知来源：{source}", 422)
    model = None
    if source == "paste":
        ref, title, url, note = "", "粘贴的 DESIGN.md", None, ""
        body = _cap(text)
    elif source == "awesome":
        ref = _ref(ref)
        title, url = _title(ref), AWESOME_TREE + ref
        note = f"描述 {title} 的视觉风格；只借用设计规则，不得复制该品牌的 logo、名称或文案"
        body = _cap(_get(AWESOME_RAW + ref + "/DESIGN.md", "text/markdown, text/plain"))
    else:
        ref = _ref(ref)
        m = _json(f"{VF_API}/{ref}")
        m = m.get("template", m) if isinstance(m, dict) else {}
        row = _vf_row({"slug": ref, **m}) or {}
        title, url, model = row.get("title") or _title(ref), row.get("url") or VF_SITE + ref, row.get("model")
        note = f"VibeFather 模板「{title}」的设计规范；个人非商用免费"
        body = _get(f"{VF_API}/{ref}/design", "text/markdown, text/plain")
        # shortcut: the /design endpoint may wrap the text in JSON; unwrap the common keys
        if body.lstrip().startswith("{"):
            try:
                j = json.loads(body)
                body = next((j[k] for k in ("design", "content", "markdown", "text")
                             if isinstance(j.get(k), str)), body)
            except ValueError:
                pass
        body = _cap(body)
    meta = {"source": source, "ref": ref, "title": title, "url": url, "license": LICENSES[source],
            "note": note, "model": model, "chars": len(body), "fetched": time.time()}
    return body, meta


def save(job_dir: Path, text: str, meta: dict) -> None:
    job_dir = Path(job_dir)
    (job_dir / "design_md.md").write_text(text, encoding="utf-8")
    (job_dir / "design_md.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))


def load(job_dir: Path) -> tuple[str | None, dict | None]:
    job_dir = Path(job_dir)
    try:
        text = (job_dir / "design_md.md").read_text(encoding="utf-8")
        meta = json.loads((job_dir / "design_md.json").read_text())
    except (OSError, ValueError):
        return None, None
    return text, meta
