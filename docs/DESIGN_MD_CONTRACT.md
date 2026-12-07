# Contract: DESIGN.md as a style source (VibeFather, awesome-design-md, pasted)

A site job may take one **DESIGN.md**: a plain Markdown design system (colors, typography,
spacing, components, do's and don'ts) that tells the agent what the page should look like.
It comes from one of three sources:

| source | ref | fetched from (only these URLs) | license recorded |
|---|---|---|---|
| `awesome` | brand folder name, e.g. `claude` | list: `https://api.github.com/repos/VoltAgent/awesome-design-md/contents/design-md`; categories + one-line descriptions: `https://raw.githubusercontent.com/VoltAgent/awesome-design-md/main/README.md`; file: `https://raw.githubusercontent.com/VoltAgent/awesome-design-md/main/design-md/<ref>/DESIGN.md` | `MIT（awesome-design-md 仓库）`; note: describes <brand>'s visual style; borrow the rules, never copy the brand's logo, name or wording |
| `vibefather` | template slug, e.g. `3d-flower-garden-toy` | list/search: `https://vibefather.ai/api/v1/templates?limit=N&q=`; meta: `https://vibefather.ai/api/v1/templates/<ref>`; file: `https://vibefather.ai/api/v1/templates/<ref>/design` | `CC BY-NC 4.0（VibeFather，个人非商用免费）`; record the template's `model` (which AI model built it) |
| `paste` | empty | the text the user pasted | `用户提供` |

No other host is contacted. `ref` must match `^[a-z0-9][a-z0-9._-]{0,63}$`. Text is capped at
80,000 characters (longer = error, not silent truncation). HTTP timeout 20 s. No auth tokens.

## 1. Precedence (design prompt)

HUMAN NOTES > **DESIGN.md** for everything on the page (palette, typography, spacing, cards,
buttons, labels, do's and don'ts) > **style preset** for the 3D scene (moods, light, post,
layout, hotspot style). With a DESIGN.md and `style_preset=auto`, the preset is still picked
as today and only supplies the 3D look. The site stays offline: web fonts named in a DESIGN.md
are **mapped to local/system font stacks with CJK fallbacks** (no font CDN, no @import).

## 2. Interfaces

### 2.1 `server/app/site/design_md.py` (task 1)

```python
SOURCES = ("awesome", "vibefather", "paste")
class DesignMdError(ValueError): status: int  # 404 unknown ref, 422 bad input, 502 upstream
def list_awesome(q: str = "") -> list[dict]        # [{ref, title, url}] sorted; cached 24 h via app.settings.store.cached
def search_vibefather(q: str = "", limit: int = 20) -> list[dict]  # [{ref, title, tagline, model, preview, url}]; cached 1 h per (q, limit)
def fetch(source: str, ref: str = "", text: str = "") -> tuple[str, dict]
    # -> (text, meta); meta = {source, ref, title, url, license, note, model|None, chars, fetched}
def save(job_dir: Path, text: str, meta: dict) -> None   # job_dir/design_md.md + design_md.json
def load(job_dir: Path) -> tuple[str | None, dict | None]
```

### 2.2 HTTP (task 1, in `server/app/site/api.py`; register these routes BEFORE the `/{site_id}/...` routes)

- `GET /api/sites/design-md/awesome?q=&category=` → `[{ref, title, url, category, desc}]`
  (category and desc come from the repo README; q matches name or description)
- `GET /api/sites/design-md/awesome/categories` → `[{name, count}]` in README order
- `GET /api/sites/design-md/vibefather?q=&limit=&type=&style=` → `[{ref, title, tagline, model, preview, url}]`
- `GET /api/sites/design-md/vibefather/facets` → `{types: [{slug, label}], styles: [{slug, label}]}`

Added 2026-12-07: both pickers browse first (dropdowns + lists), search is optional.
- `GET /api/sites/design-md/preview?source=&ref=` → `{meta, text}` (paste is not previewed)
- `POST /api/sites` body gains optional `design_md: {source, ref?, text?}`; the server fetches
  it before creating the job (errors → the DesignMdError status), `create_job(..., design_md=(text, meta))`
  saves it and sets `job["design_md"] = meta` (no text in job.json). `summary()` and
  `GET /api/sites/{id}` include `design_md` (meta or null).

### 2.3 Use in generation (task 2)

- `design.py`: `design_md_text(text, meta, limit=12000) -> str` builds a prompt section
  `## DESIGN.md (<title>, <source>/<ref>)` with the precedence rule of §1 and the font rule;
  `design_user` appends it (after the plan, before the preset) when `design_md.load(sd.d)`
  returns text. Over `limit` chars: keep the headings and the Colors, Typography, Layout,
  Components and Do's/Don'ts sections first, then cut, and say it was cut.
- `workers.py`: the per-section brief gets a short `design_rules` string (≤ 2,500 chars: the
  Do's and Don'ts plus the typography hierarchy) so each section writer follows it.
- `evaluate.py`: `credits_html` lists the DESIGN.md source (title with link, license, note,
  and for VibeFather the model that built the template) under a heading 「设计规范」.

### 2.4 UI (task 3)

`web/src/pages/SitesPage.jsx`: a 「设计规范（DESIGN.md，可选）」 panel with four choices:
不用 (default) / awesome-design-md (searchable list) / VibeFather (search box, results show
title, tagline, model and preview image) / 粘贴. Selecting one shows the license line and a
collapsible preview (`/design-md/preview`). The create request sends `design_md`.
`SitePage.jsx` shows the source, link, license and model when the job has `design_md`.

### 2.5 Docs (task 4)

README: a 「设计规范：DESIGN.md」 section describing both resources (with the owner's wording
below) and how to use them in the generator; the 参考案例 entries for VibeFather and
awesome-design-md updated to match. `docs/SITE.md`: how the DESIGN.md is fetched, its
precedence, offline fonts, licenses and credits. `docs/SITE_CONTRACT.md`: link to this file.

Owner's wording (use it):
- VibeFather (https://vibefather.ai/)：1,240 个网站模板，每个都附带完整提示词，并标注用的是哪个模型（包括 GLM-5.4、Kimi K3.1 Pro、Opus 5.5 等）。站上有同一提示词交给不同模型生成的并排对比，也有 10 个模型的"鹈鹕骑自行车" SVG 基准。每个模板配一份 DESIGN.md，可以通过 Skill、MCP 或 npx vibefather add 取用，个人非商用免费。
- awesome-design-md (https://github.com/VoltAgent/awesome-design-md)：从真实品牌网站提炼出来的 DESIGN.md 合集，覆盖 Claude、OpenAI、Cursor 等。DESIGN.md 告诉 Agent 页面"应该长什么样"，AGENTS.md 告诉它"怎么构建"，两者是互补的。

## 3. Tasks (≤ 30 min each, own files only, branch + PR, do not merge)

| Task | Owns |
|---|---|
| 1 fetch + API | `server/app/site/design_md.py`, `server/app/site/api.py`, `create_job` in `server/app/site/pipeline.py` (signature + save only), `server/tests/test_site_design_md.py` |
| 2 generation | `design_user` / new `design_md_text` in `server/app/site/design.py`, section brief in `server/app/site/workers.py`, `credits_html` in `server/app/site/evaluate.py`, `server/tests/test_site_design_md_use.py` |
| 3 UI | `web/src/pages/SitesPage.jsx`, `web/src/pages/SitePage.jsx` |
| 4 docs | `README.md`, `docs/SITE.md`, `docs/SITE_CONTRACT.md` |

Tests never call the real hosts (monkeypatch the HTTP function). Integration (main agent):
merge 1→2→3→4, full tests, one live run with a DESIGN.md.
