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
# the repo README lists every brand under a category heading with a one-line description
AWESOME_README = "https://raw.githubusercontent.com/VoltAgent/awesome-design-md/main/README.md"
AWESOME_OTHER = "其他"
AWESOME_TREE = "https://github.com/VoltAgent/awesome-design-md/tree/main/design-md/"
VF_API = "https://vibefather.ai/api/v1/templates"
VF_SITE = "https://vibefather.ai/templates/"
# (host, path prefix) pairs _get may fetch; nothing else is contacted
ALLOWED = (("api.github.com", "/repos/VoltAgent/awesome-design-md/contents/design-md"),
           ("raw.githubusercontent.com", "/VoltAgent/awesome-design-md/main/design-md/"),
           ("raw.githubusercontent.com", "/VoltAgent/awesome-design-md/main/README.md"),
           ("vibefather.ai", "/api/v1/templates"))

# VibeFather has no facet endpoint; its list API filters by ?type= and ?style= (checked
# 2026-12-07). These are the tag slugs seen most often then, with a Chinese label.
VF_TYPES = (("landing-page", "落地页"), ("portfolio", "作品集"), ("saas", "SaaS"),
            ("dashboard", "仪表盘"), ("ecommerce", "电商"), ("game", "游戏"), ("toy", "互动玩具"),
            ("explainer", "讲解"), ("resume", "简历"), ("personal", "个人站"),
            ("agency", "公司 / 工作室"), ("mobile-app", "移动应用"), ("slides", "幻灯片"),
            ("blog", "博客"), ("docs", "文档"), ("restaurant", "餐厅"), ("event", "活动"),
            ("3d-experience", "3D 体验"))
VF_STYLES = (("minimal", "极简"), ("editorial", "杂志"), ("dark", "暗色"), ("playful", "活泼"),
             ("swiss", "瑞士"), ("luxury", "奢华"), ("glass", "玻璃"), ("bento", "便当格"),
             ("clean", "干净"), ("retro", "复古"), ("technical", "技术感"), ("light", "浅色"),
             ("hand-drawn", "手绘"), ("aurora", "极光"), ("brutalist", "粗野"), ("terminal", "终端"))
FACET = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")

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

_README_CAT = re.compile(r"^#{2,3}\s+(.+?)\s*$")
_README_ITEM = re.compile(r"^\s*[-*]\s+\[\*{0,2}(.+?)\*{0,2}\]\(https://getdesign\.md/([^/)]+)/design-md\)"
                          r"\s*[-–—:]?\s*(.*)$")


def parse_readme(md: str) -> dict:
    """{ref: {title, category, desc}} from the awesome-design-md README (brand items under
    category headings; headings with no brand items are ignored)."""
    out, cat = {}, None
    for line in (md or "").splitlines():
        m = _README_CAT.match(line)
        if m:
            cat = m.group(1).strip()
            continue
        m = _README_ITEM.match(line)
        if m and cat and REF.fullmatch(m.group(2)):
            out.setdefault(m.group(2), {"title": m.group(1).strip(), "category": cat,
                                        "desc": m.group(3).strip()[:200]})
    return out


def _awesome_all() -> list[dict]:
    rows = _json(AWESOME_LIST)
    if not isinstance(rows, list):
        raise DesignMdError("awesome-design-md 列表格式不对", 502)
    try:  # categories and descriptions are a nicety: the folder list alone still works
        info = parse_readme(_get(AWESOME_README, "text/markdown, text/plain"))
    except DesignMdError:
        info = {}
    out = []
    for r in rows:
        name = r.get("name") if isinstance(r, dict) else None
        if r.get("type") == "dir" and isinstance(name, str) and REF.fullmatch(name):
            i = info.get(name) or {}
            out.append({"ref": name, "title": i.get("title") or _title(name), "url": AWESOME_TREE + name,
                        "category": i.get("category") or AWESOME_OTHER, "desc": i.get("desc") or ""})
    order = list(dict.fromkeys(v["category"] for v in info.values())) + [AWESOME_OTHER]
    return sorted(out, key=lambda x: (order.index(x["category"]) if x["category"] in order
                                      else len(order), x["title"].lower()))


_URL_REF = {
    "awesome": re.compile(r"(?:getdesign\.md/|awesome-design-md/(?:tree|blob)/[^/]+/design-md/)"
                          r"([a-z0-9][a-z0-9._-]{0,63})"),
    "vibefather": re.compile(r"vibefather\.ai/(?:api/v1/)?templates/([a-z0-9][a-z0-9._-]{0,63})"),
}


def ref_from_text(source: str, q: str) -> str:
    """A pasted link (getdesign.md/<brand>, the GitHub folder, vibefather.ai/templates/<slug>)
    becomes its brand / slug; anything else is returned stripped."""
    q = (q or "").strip()
    m = _URL_REF[source].search(q)
    return m.group(1) if m else q


def list_awesome(q: str = "", category: str = "") -> list[dict]:
    """[{ref, title, url, category, desc}] in README category order, then by title. The full
    list is cached 24 h; q (name or description) and category filter it."""
    rows = _cached("awesome2", 24 * 3600, _awesome_all)
    q, category = ref_from_text("awesome", q).lower(), (category or "").strip()
    return [r for r in rows if (not category or r["category"] == category)
            and (not q or q in r["ref"] or q in r["title"].lower() or q in r["desc"].lower())]


def awesome_categories() -> list[dict]:
    """[{name, count}] in README order (the full list, cached)."""
    counts: dict = {}
    for r in _cached("awesome2", 24 * 3600, _awesome_all):
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    return [{"name": k, "count": v} for k, v in counts.items()]


def vibefather_facets() -> dict:
    """{types: [{slug, label}], styles: [{slug, label}]} for the browse dropdowns."""
    return {"types": [{"slug": s, "label": l} for s, l in VF_TYPES],
            "styles": [{"slug": s, "label": l} for s, l in VF_STYLES]}


def _vf_row(t: dict) -> dict | None:
    slug = t.get("slug") or t.get("ref")
    if not isinstance(slug, str) or not REF.fullmatch(slug):
        return None
    return {"ref": slug, "title": t.get("title") or t.get("name") or _title(slug),
            "tagline": t.get("tagline") or t.get("description") or "",
            "model": t.get("model") or None, "preview": t.get("preview") or t.get("image") or None,
            "url": t.get("url") or VF_SITE + slug}


def search_vibefather(q: str = "", limit: int = 20, type: str = "", style: str = "") -> list[dict]:
    """[{ref, title, tagline, model, preview, url}]; cached 1 h per (q, limit, type, style).
    type / style are VibeFather tag slugs (VF_TYPES / VF_STYLES or any slug)."""
    q = ref_from_text("vibefather", q)[:100]
    limit = max(1, min(int(limit or 20), 50))
    type, style = (type or "").strip(), (style or "").strip()
    for v in (type, style):
        if v and not FACET.fullmatch(v):
            raise DesignMdError(f"无效的筛选值：{v[:40]}", 422)
    params = {"limit": limit, "q": q} | ({"type": type} if type else {}) | ({"style": style} if style else {})

    def go():
        data = _json(VF_API + "?" + urllib.parse.urlencode(params))
        items = data.get("templates") if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise DesignMdError("VibeFather 返回格式不对", 502)
        rows = [r for r in (_vf_row(t) for t in items if isinstance(t, dict)) if r][:limit]
        # VibeFather's q matches titles, not slugs: a slug copied from a template URL
        # (vibefather.ai/templates/<slug>) is looked up directly
        if "-" in q and REF.fullmatch(q) and not any(r["ref"] == q for r in rows):
            try:
                m = _json(f"{VF_API}/{q}")
                m = m.get("template", m) if isinstance(m, dict) else {}
                row = _vf_row({"slug": q, **m})
                if row:
                    ex = [e for e in (m.get("examples") or []) if isinstance(e, dict) and e.get("model")]
                    row["model"] = row["model"] or (str(ex[0]["model"]) if ex else None)
                    rows = [row] + rows[: limit - 1]
            except DesignMdError:
                pass
        return rows
    return _cached(f"vf|{q}|{limit}|{type}|{style}", 3600, go)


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
        title, url = row.get("title") or _title(ref), row.get("url") or VF_SITE + ref
        # the single-template JSON has no top-level model; the demo build is examples[0]
        # ({model, tool}), checked live 2026-12-07 (search rows do carry "model")
        ex = [e for e in (m.get("examples") or []) if isinstance(e, dict) and e.get("model")]
        model = row.get("model") or (str(ex[0]["model"]) if ex else None)
        note = f"VibeFather 模板「{title}」的设计规范；个人非商用免费"
        # /design returns the DESIGN.md as plain text (checked live 2026-12-07)
        body = _cap(_get(f"{VF_API}/{ref}/design", "text/markdown, text/plain"))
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
