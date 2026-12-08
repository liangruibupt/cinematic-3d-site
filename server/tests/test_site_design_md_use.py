"""DESIGN.md in generation (docs/DESIGN_MD_CONTRACT.md §2.3): design prompt, section brief,
credits. design_md.py (task 1) is replaced by a fake module with load(job_dir) -> (text, meta)."""
import json
import sys
import types
from pathlib import Path

import pytest

from app.site import design as D
from app.site import evaluate as ev
from app.site import workers as W
from test_site_workers import ASSET, FACTS, mk_plan

DOC = """# Claude Design System

Intro paragraph about the brand.

## Colors
- Background: #faf9f5
- Accent: #d97757

## Typography
| role | font | size |
|---|---|---|
| Display | Tiempos Headline | 64px |
- Body: Styrene B 16px

## Voice
Claude helps people think. """ + "lorem ipsum " * 400 + """

## Layout
Max width 1200px, 8px spacing grid.

## Components
Buttons are pill shaped.

## Do's and Don'ts
- Do use warm neutrals.
- Don't use pure black.
"""

META = {"source": "awesome", "ref": "claude", "title": "Claude <DS>",
        "url": "https://raw.githubusercontent.com/VoltAgent/awesome-design-md/main/design-md/claude/DESIGN.md",
        "license": "MIT（awesome-design-md 仓库）", "note": "borrow <rules>", "model": None}


@pytest.fixture
def fake_md(monkeypatch):
    store = {}
    mod = types.ModuleType("app.site.design_md")
    mod.load = lambda job_dir: store.get(str(job_dir), (None, None))
    monkeypatch.setitem(sys.modules, "app.site.design_md", mod)
    import app.site as pkg
    monkeypatch.setattr(pkg, "design_md", mod, raising=False)
    return store


def ctx(tmp_path):
    return W.SiteContext(d=tmp_path, plan=mk_plan(), theme={}, assets=[ASSET], facts=FACTS)


# ---- design_md_text --------------------------------------------------------------------------

def test_design_md_text_structure():
    t = D.design_md_text(DOC, META)
    assert t.startswith("## DESIGN.md (Claude <DS>, awesome/claude)")
    assert "HUMAN NOTES > this DESIGN.md" in t and "style preset" in t
    assert '"Noto Serif CJK SC","Songti SC","Source Han Serif SC",serif' in t
    assert '"Noto Sans CJK SC","PingFang SC",system-ui,sans-serif' in t
    assert "ui-monospace,monospace" in t and "Never use a font URL" in t
    assert "never copy the brand's logo, name" in t
    assert "Don't use pure black." in t and "[DESIGN.md cut" not in t


def test_design_md_text_cut_keeps_priority_sections():
    t = D.design_md_text(DOC, META, limit=2500)
    body = t[t.index("# Claude Design System"):]
    assert len(body) <= 2500
    for h in ("## Colors", "## Typography", "## Voice", "## Layout", "## Components",
              "## Do's and Don'ts"):
        assert h in body                       # every heading stays
    for x in ("#d97757", "Tiempos Headline", "8px spacing grid", "pill shaped", "pure black"):
        assert x in body                       # priority bodies stay
    assert "lorem ipsum" not in body
    assert "[DESIGN.md cut from" in body and "Voice" in body.split("[DESIGN.md cut")[1]


def test_design_md_cut_chinese_headings_and_front_matter():
    doc = ("---\nname: Garden\ncolors:\n  bg: '#102010'\ntypography:\n  head: Playfair Display\n---\n"
           "# 花园\n## 故事\n" + "很长的故事。" * 900 + "\n## 颜色\n主色 #ff8800\n## 字体\n- 标题 衬线 48px\n"
           "## 组件\n卡片圆角 16px\n")
    t = D.design_md_cut(doc, 3000)
    assert t.startswith("---\nname: Garden") and len(t) <= 3000
    assert "#ff8800" in t and "衬线 48px" in t and "圆角 16px" in t and "## 故事" in t
    assert "很长的故事" not in t
    rules = D.design_rules(doc)
    assert "标题 衬线 48px" in rules


def test_design_md_cut_short_text_unchanged():
    assert D.design_md_cut(DOC, 100000) == DOC


# ---- design_user -----------------------------------------------------------------------------

def test_design_user_without_design_md(tmp_path, fake_md):
    u = D.design_user(ctx(tmp_path), "s2", preset={"name": "p", "palette": {}})
    assert "## DESIGN.md" not in u and "## Style preset" in u


def test_design_user_with_design_md_before_preset(tmp_path, fake_md):
    fake_md[str(tmp_path)] = (DOC, META)
    u = D.design_user(ctx(tmp_path), "s2", notes=["暖色"], preset={"name": "p", "palette": {}})
    assert u.index("## HUMAN NOTES") < u.index("## Kit API") < u.index("## DESIGN.md (") \
        < u.index("## Style preset")
    u2 = D.design_user(ctx(tmp_path), "s2")
    assert "## DESIGN.md (" in u2


def test_load_design_md_reads_the_real_module(tmp_path, monkeypatch):
    monkeypatch.delitem(sys.modules, "app.site.design_md", raising=False)
    from app.site import design_md as M
    assert D.load_design_md(tmp_path) == (None, None)               # no DESIGN.md saved
    M.save(tmp_path, "# Doc\n## Colors\n- ink #111\n", {"source": "paste", "ref": "", "title": "t"})
    text, meta = D.load_design_md(tmp_path)
    assert text.startswith("# Doc") and meta["source"] == "paste"


def test_theme_font_cannot_load_a_resource():
    t, probs = D.normalize_theme({"font": {"head": "x; } @import url(https://fonts.x/y.css)",
                                           "body": "'Tiempos', serif"}})
    assert t["font"]["head"] == D.DEFAULT_THEME["font"]["head"]
    assert t["font"]["body"] == "'Tiempos', serif"
    assert any("font.head" in p for p in probs)


# ---- section brief ---------------------------------------------------------------------------

def test_brief_design_rules_absent_without_design_md(tmp_path, fake_md):
    b = W.section_brief(ctx(tmp_path), "s2")
    assert "design_rules" not in b


def test_brief_design_rules_with_design_md(tmp_path, fake_md):
    fake_md[str(tmp_path)] = (DOC, META)
    b = W.section_brief(ctx(tmp_path), "s2")
    r = b["design_rules"]
    assert "Don't use pure black." in r and "Tiempos Headline" in r and "Body: Styrene B" in r
    assert "Buttons are pill shaped." in r and "8px spacing grid" in r          # components, layout
    assert "|---" not in r and "#d97757" not in r                                # no table rule, no colours
    assert r.count("lorem") < 200     # the long Voice section is clipped to its share
    assert r.index("Typography") < r.index("Do's and Don'ts") < r.index("Components")
    json.dumps(b)


VF_DOC = """---
name: "Trip"
typography:
  display: { family: "Lora", weights: [500] }
---
# Trip — Design System
## Colors
- **Coral** `#D96A4B` — the one accent.
## Spacing & shape
- Radius: 10px on cards, buttons and photos.
## Motion
- Nothing bounces.
## Imagery
Real photography: big skies, fjords, cool blues and greens with warm light.
## Tone
Calm, plain, confident.
"""


def test_design_rules_vibefather_layout_without_dos():
    # VibeFather files have no Do's and Don'ts section; their rules live elsewhere
    r = D.design_rules(VF_DOC)
    for want in ("Lora", "Radius: 10px", "Nothing bounces.", "big skies, fjords", "Calm, plain"):
        assert want in r, want
    assert "#D96A4B" not in r
    assert D.has_imagery(VF_DOC) and not D.has_imagery(DOC)


def test_imagery_rule_only_with_an_imagery_section():
    assert D.IMAGERY_RULE in D.design_md_text(VF_DOC, {"title": "Trip"})
    assert D.IMAGERY_RULE not in D.design_md_text(DOC, META)
    assert "signature page components" in D.design_md_text(DOC, META)


def test_brief_design_rules_cap(tmp_path, fake_md):
    big = "## Do's and Don'ts\n" + "".join(f"- Don't do thing {i} at all.\n" for i in range(400))
    fake_md[str(tmp_path)] = (big, META)
    r = W.section_brief(ctx(tmp_path), "s2")["design_rules"]
    assert len(r) <= D.RULES_LIMIT and r.endswith("...")


# ---- credits ---------------------------------------------------------------------------------

def test_credits_design_md_block_escaped():
    h = ev.credits_html({"title": "t"}, [], None, META)
    assert "<h2>设计规范</h2>" in h
    assert f'href="{META["url"]}"' in h and "Claude &lt;DS&gt;" in h
    assert "MIT（awesome-design-md 仓库）" in h and "borrow &lt;rules&gt;" in h
    assert "模板由" not in h


def test_credits_vibefather_model_and_unsafe_url():
    meta = {"source": "vibefather", "ref": "garden", "title": "Garden", "model": "Opus <5.5>",
            "url": "javascript:alert(1)", "license": "CC BY-NC 4.0（VibeFather，个人非商用免费）"}
    h = ev.credits_html({}, [], None, meta)
    assert "模板由 Opus &lt;5.5&gt; 生成" in h and "javascript:" not in h


def test_credits_without_design_md():
    assert "设计规范" not in ev.credits_html({}, [])


def test_write_credits_reads_design_md(tmp_path, fake_md):
    fake_md[str(tmp_path)] = (DOC, META)
    out = ev.write_credits(tmp_path, {"title": "t"}, [])
    assert "设计规范" in out.read_text()
    out = ev.write_credits(tmp_path / "other", {"title": "t"}, [])
    assert "设计规范" not in out.read_text()


# ---- theme.ui (page components from a DESIGN.md) ---------------------------------------------

def test_theme_ui_defaults_keep_the_old_look():
    t, problems = D.normalize_theme({}, None)
    assert t["ui"] == D.DEFAULT_UI and problems == []


def test_theme_ui_checked_and_resolved():
    pal = {"bg": "#F6F2E9", "ink": "#163A4A", "dim": "#5C7385", "accent": "#D96A4B", "accent2": "#C9A227"}
    t, problems = D.normalize_theme({"palette": pal, "ui": {
        "radius": 10, "kicker": "rule", "kicker_color": "dim", "heading_weight": 520,
        "specs": "card", "label": "solid", "card_bg": "#FCFAF4", "rule": "#DDD5C4",
        "hero": "overlay", "hero_overlay": "ink", "hero_ink": "#FCFAF4"}})
    ui = t["ui"]
    assert ui["radius"] == 10 and ui["kicker"] == "rule" and ui["heading_weight"] == 500
    assert ui["hero"] == "overlay" and ui["hero_overlay"] == "#163A4A"     # palette name resolved
    assert problems == []


def test_theme_ui_rejects_bad_values_and_low_contrast_hero():
    t, problems = D.normalize_theme({"ui": {"radius": 99, "kicker": "fancy", "card_bg": "url(x)",
                                            "hero": "overlay", "hero_overlay": "#777777",
                                            "hero_ink": "#888888"}})
    ui = t["ui"]
    assert ui["radius"] == 24 and ui["kicker"] == "plain" and ui["card_bg"] is None
    assert ui["hero"] == "page" and ui["hero_overlay"] is None                # 1.2:1 contrast
    assert any("ui.kicker" in p for p in problems) and any("contrast" in p for p in problems)
    assert D.contrast("#000000", "#ffffff") > 20


def test_runtime_applies_theme_ui():
    root = Path(D.__file__).parent / "runtime"
    js, html = (root / "site.js").read_text(), (root / "index.html").read_text()
    for k in ("ui-kicker-rule", "ui-specs-card", "ui-label-solid", "ui-hero-overlay", "--ui-radius",
              "--hero-ink"):
        assert k in js or k.replace("ui-", "") in js, k
        assert k in html, k
    assert "theme.ui" in D.design_md_text("# X\n## Colors\n- a", {"title": "X"})


def test_overlay_hero_left_out_of_sky_checks():
    plan = {"sections": [{"id": "hero", "kind": "hero"}, {"id": "a", "kind": "feature"}]}
    assert ev.overlay_hero_ids(plan, {"ui": {"hero": "overlay"}}) == ["hero"]
    assert ev.overlay_hero_ids(plan, {"ui": {"hero": "page"}}) == []
    assert ev.overlay_hero_ids(plan, {}) == []
