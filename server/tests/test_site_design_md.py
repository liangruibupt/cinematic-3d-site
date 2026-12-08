"""DESIGN.md fetch + API (docs/DESIGN_MD_CONTRACT.md §2.1, §2.2). No real network: the one
HTTP function design_md._get is replaced by a fake that serves fixed URLs."""
import json

import pytest

from app import paths
from app.site import design_md as D
from app.site import pipeline as P
from test_site_api import env  # noqa: F401 - shared fixture

AW_LIST = D.AWESOME_LIST
VF = D.VF_API


class FakeNet:
    def __init__(self):
        self.pages = {
            AW_LIST: json.dumps([{"name": "stripe", "type": "dir"}, {"name": "claude", "type": "dir"},
                                 {"name": "zed", "type": "dir"},
                                 {"name": "README.md", "type": "file"}, {"name": "Bad Name", "type": "dir"}]),
            D.AWESOME_README: ("# Awesome DESIGN.md\n## Collection\n### AI & LLM Platforms\n"
                               "- [**Claude**](https://getdesign.md/claude/design-md) - Anthropic's AI assistant."
                               " Warm terracotta accent, clean editorial layout\n"
                               "### Fintech & Crypto\n"
                               "- [**Stripe**](https://getdesign.md/stripe/design-md) - Payments. Purple gradients\n"),
            f"{VF}?limit=50&q=&type=game&style=dark": json.dumps({"templates": [
                {"slug": "neon-arcade", "title": "Neon Arcade", "model": "minimax-m4"}]}),
            D.AWESOME_RAW + "claude/DESIGN.md": "# Claude\n## Colors\n- bg #faf9f5\n",
            f"{VF}?limit=3&q=3d": json.dumps({"templates": [
                {"slug": "3d-flower-garden-toy", "title": "3D Flower Garden Toy", "tagline": "t",
                 "model": "kimi-k3-1-pro", "preview": "https://media.vibefather.ai/p.webp",
                 "url": "https://vibefather.ai/templates/3d-flower-garden-toy"},
                {"slug": "../evil", "title": "x"}]}),
            f"{VF}/3d-flower-garden-toy": json.dumps({"slug": "3d-flower-garden-toy",
                                                       "title": "3D Flower Garden Toy", "model": "kimi-k3-1-pro"}),
            f"{VF}/3d-flower-garden-toy/design": "# Garden\n## Typography\n",
            f"{VF}/no-model": json.dumps({"template": {"slug": "no-model", "title": "No Model"}}),
            f"{VF}/no-model/design": "# plain\n",
            # the real single-template shape (2026-12-07): model only inside examples[]
            f"{VF}/real-shape": json.dumps({"slug": "real-shape", "title": "Real Shape",
                                            "examples": [{"model": "kimi-k3-1-pro", "tool": "Kimi Code"},
                                                         {"model": "deepseek-v4-1-flash"}]}),
            f"{VF}/real-shape/design": "---\nname: \"Real Shape\"\n---\n# Real\n",
            D.AWESOME_RAW + "huge/DESIGN.md": "x" * (D.MAX_CHARS + 1),
        }
        self.calls = []

    def __call__(self, url, accept="application/json"):
        assert D._allowed(url), url
        self.calls.append(url)
        if url in self.pages:
            return self.pages[url]
        if "boom" in url:
            raise D.DesignMdError("上游返回 HTTP 500", 502)
        raise D.DesignMdError("找不到这个 DESIGN.md", 404)


@pytest.fixture
def net(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "DATA", tmp_path / "data")  # fresh settings cache per test
    f = FakeNet()
    monkeypatch.setattr(D, "_get", f)
    return f


def test_ref_validation(net):
    for bad in ("", "../x", "Claude", "a/b", "-x", "x" * 65):
        with pytest.raises(D.DesignMdError) as e:
            D.fetch("awesome", bad)
        assert e.value.status == 422
    with pytest.raises(D.DesignMdError) as e:
        D.fetch("figma", "x")
    assert e.value.status == 422
    assert net.calls == []


def test_url_allowlist(monkeypatch):
    def no_net(*a, **k):
        raise AssertionError("network touched")
    monkeypatch.setattr(D.urllib.request, "urlopen", no_net)
    for url in ("https://example.com/api/v1/templates", "http://vibefather.ai/api/v1/templates",
                "https://vibefather.ai/other", "https://api.github.com/repos/other/x",
                "https://raw.githubusercontent.com/VoltAgent/other/main/design-md/x/DESIGN.md",
                "https://vibefather.ai.evil.com/api/v1/templates", "https://u:p@vibefather.ai/api/v1/templates",
                "https://vibefather.ai/api/v1/templatesX"):
        with pytest.raises(D.DesignMdError) as e:
            D._get(url)
        assert e.value.status == 422, url
    assert D._allowed(f"{VF}?limit=2&q=x") and D._allowed(D.AWESOME_RAW + "claude/DESIGN.md")


def test_cap(net):
    with pytest.raises(D.DesignMdError) as e:
        D.fetch("awesome", "huge")
    assert e.value.status == 422
    with pytest.raises(D.DesignMdError):
        D.fetch("paste", text="y" * (D.MAX_CHARS + 1))
    with pytest.raises(D.DesignMdError):
        D.fetch("paste", text="  ")
    text, meta = D.fetch("paste", text="z" * D.MAX_CHARS)
    assert meta["chars"] == D.MAX_CHARS and meta["license"] == "用户提供" and meta["ref"] == ""


def test_awesome_list_mapping_and_cache(net):
    rows = D.list_awesome()
    # README category order, then title; a folder missing from the README goes to 其他
    assert [(r["ref"], r["category"]) for r in rows] == [
        ("claude", "AI & LLM Platforms"), ("stripe", "Fintech & Crypto"), ("zed", D.AWESOME_OTHER)]
    assert rows[0] == {"ref": "claude", "title": "Claude",
                       "url": "https://github.com/VoltAgent/awesome-design-md/tree/main/design-md/claude",
                       "category": "AI & LLM Platforms",
                       "desc": "Anthropic's AI assistant. Warm terracotta accent, clean editorial layout"}
    assert [r["ref"] for r in D.list_awesome("STR")] == ["stripe"]
    assert [r["ref"] for r in D.list_awesome("terracotta")] == ["claude"]       # by description
    assert [r["ref"] for r in D.list_awesome(category="Fintech & Crypto")] == ["stripe"]
    assert D.awesome_categories() == [{"name": "AI & LLM Platforms", "count": 1},
                                      {"name": "Fintech & Crypto", "count": 1},
                                      {"name": D.AWESOME_OTHER, "count": 1}]
    assert net.calls.count(AW_LIST) == 1 and net.calls.count(D.AWESOME_README) == 1  # cached


def test_awesome_list_without_readme(net):
    del net.pages[D.AWESOME_README]          # README unavailable: folder list still works
    rows = D.list_awesome()
    assert [r["ref"] for r in rows] == ["claude", "stripe", "zed"]
    assert {r["category"] for r in rows} == {D.AWESOME_OTHER} and rows[0]["desc"] == ""


def test_parse_readme_ignores_non_brand_lines():
    md = ("## Collection\n### Automotive\n- [**BMW**](https://getdesign.md/bmw/design-md) - Cars.\n"
          "- [Request](https://getdesign.md/request)\n### Empty\n## Contributing\n"
          "- [**Bad**](https://getdesign.md/Bad Name/design-md) - x\n")
    assert D.parse_readme(md) == {"bmw": {"title": "BMW", "category": "Automotive", "desc": "Cars."}}


def test_vibefather_mapping(net):
    rows = D.search_vibefather("3d", 3)
    assert rows == [{"ref": "3d-flower-garden-toy", "title": "3D Flower Garden Toy", "tagline": "t",
                     "model": "kimi-k3-1-pro", "preview": "https://media.vibefather.ai/p.webp",
                     "url": "https://vibefather.ai/templates/3d-flower-garden-toy"}]
    D.search_vibefather("3d", 3)
    assert len(net.calls) == 1  # cached per (q, limit, type, style)


def test_vibefather_browse_filters(net):
    rows = D.search_vibefather("", 50, "game", "dark")
    assert [r["ref"] for r in rows] == ["neon-arcade"]
    assert net.calls[-1] == f"{VF}?limit=50&q=&type=game&style=dark"
    for bad in ("Game", "a b", "x/y", "-x"):
        with pytest.raises(D.DesignMdError) as e:
            D.search_vibefather("", 50, bad, "")
        assert e.value.status == 422
    f = D.vibefather_facets()
    assert {"slug": "game", "label": "游戏"} in f["types"] and {"slug": "dark", "label": "暗色"} in f["styles"]
    assert all(D.FACET.fullmatch(x["slug"]) for x in f["types"] + f["styles"])


def test_fetch_save_load(net, tmp_path):
    text, meta = D.fetch("vibefather", "3d-flower-garden-toy")
    assert text.startswith("# Garden") and meta["model"] == "kimi-k3-1-pro"
    assert meta["license"].startswith("CC BY-NC 4.0") and meta["source"] == "vibefather"
    assert set(meta) == {"source", "ref", "title", "url", "license", "note", "model", "chars", "fetched"}
    t2, m2 = D.fetch("vibefather", "no-model")
    assert t2 == "# plain\n" and m2["model"] is None and m2["title"] == "No Model"
    t4, m4 = D.fetch("vibefather", "real-shape")
    assert t4.startswith("---") and m4["model"] == "kimi-k3-1-pro"   # from examples[0]
    t3, m3 = D.fetch("awesome", "claude")
    assert m3["license"].startswith("MIT") and "Claude" in m3["note"] and m3["model"] is None
    D.save(tmp_path, text, meta)
    assert D.load(tmp_path) == (text, meta)
    assert D.load(tmp_path / "nope") == (None, None)


@pytest.mark.parametrize("dm", [{"source": "awesome", "ref": "claude"},
                                {"source": "vibefather", "ref": "3d-flower-garden-toy"},
                                {"source": "paste", "text": "# Mine\n"}])
def test_create_site_with_design_md(env, net, dm):
    r = env.post("/api/sites", json={"topic": "主题", "design_md": dm})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    d = P.site_dir(sid)
    job = json.loads((d / "job.json").read_text())
    assert job["design_md"]["source"] == dm["source"] and "text" not in job["design_md"]
    assert "# " not in json.dumps(job)  # no DESIGN.md text in job.json
    assert (d / "design_md.md").read_text().startswith("#")
    assert env.get(f"/api/sites/{sid}").json()["design_md"]["source"] == dm["source"]
    assert env.get("/api/sites").json()[0]["design_md"]["source"] == dm["source"]


def test_create_site_without_design_md(env, net):
    sid = env.post("/api/sites", json={"topic": "主题"}).json()["id"]
    assert env.get(f"/api/sites/{sid}").json()["design_md"] is None
    assert not (P.site_dir(sid) / "design_md.md").exists()


def test_errors_map(env, net):
    def post(dm):
        return env.post("/api/sites", json={"topic": "主题", "design_md": dm}).status_code
    assert post({"source": "awesome", "ref": "missing"}) == 404
    assert post({"source": "awesome", "ref": "../x"}) == 422
    assert post({"source": "awesome", "ref": "boom"}) == 502
    assert post({"source": "other"}) == 422
    assert post({"source": "paste", "text": "x" * (D.MAX_CHARS + 1)}) == 422
    assert env.get("/api/sites").json() == []  # nothing created
    assert env.get("/api/sites/design-md/preview?source=awesome&ref=boom").status_code == 502
    assert env.get("/api/sites/design-md/preview?source=vibefather&ref=missing").status_code == 404


def test_routes(env, net):
    assert env.get("/api/sites/design-md/awesome?q=cla").json()[0]["ref"] == "claude"
    assert env.get("/api/sites/design-md/vibefather?q=3d&limit=3").json()[0]["model"] == "kimi-k3-1-pro"
    assert [r["ref"] for r in env.get("/api/sites/design-md/vibefather?limit=50&type=game&style=dark").json()] \
        == ["neon-arcade"]
    assert env.get("/api/sites/design-md/vibefather?type=Bad").status_code == 422
    assert env.get("/api/sites/design-md/vibefather/facets").json()["types"][0]["slug"] == "landing-page"
    assert env.get("/api/sites/design-md/awesome/categories").json()[0]["name"] == "AI & LLM Platforms"
    assert [r["ref"] for r in env.get("/api/sites/design-md/awesome?category=Fintech %26 Crypto").json()] \
        == ["stripe"]
    p = env.get("/api/sites/design-md/preview?source=awesome&ref=claude").json()
    assert p["text"].startswith("# Claude") and p["meta"]["ref"] == "claude"
    assert env.get("/api/sites/design-md/preview?source=paste&ref=x").status_code == 422
    # not shadowed by /{site_id}: that route would answer 404 "no such site"
    assert env.get("/api/sites/design-md/awesome").status_code == 200
    paths_ = [r.path for r in __import__("app.site.api", fromlist=["router"]).router.routes]
    assert paths_.index("/api/sites/design-md/preview") < paths_.index("/api/sites/{site_id}")


def test_ref_from_pasted_links():
    f = D.ref_from_text
    assert f("awesome", " https://getdesign.md/claude/design-md ") == "claude"
    assert f("awesome", "https://github.com/VoltAgent/awesome-design-md/tree/main/design-md/bmw-m") == "bmw-m"
    assert f("awesome", "Claude") == "Claude"                       # plain names pass through
    assert f("vibefather", "https://vibefather.ai/templates/3d-flower-garden-toy?x=1") == "3d-flower-garden-toy"
    assert f("vibefather", "garden") == "garden"


def test_vibefather_slug_or_link_is_looked_up(net):
    # VibeFather's own q matches titles, not slugs: a copied slug or link is fetched directly
    net.pages[f"{VF}?limit=50&q=real-shape"] = json.dumps({"templates": []})
    rows = D.search_vibefather("https://vibefather.ai/templates/real-shape", 50)
    assert [r["ref"] for r in rows] == ["real-shape"] and rows[0]["model"] == "kimi-k3-1-pro"
    net.pages[f"{VF}?limit=50&q=no-such-thing"] = json.dumps({"templates": []})
    assert D.search_vibefather("no-such-thing", 50) == []           # unknown slug: empty, no error


def test_awesome_filter_accepts_a_link(net):
    assert [r["ref"] for r in D.list_awesome("https://getdesign.md/stripe/design-md")] == ["stripe"]
