"""Shared helpers copied from explainer_video_platform's Canvas design part
(server/app/canvas/design.py), trimmed to what app.site and app.canvas.workers use:

  REQUIRED_API    kit functions every kit.js must return (used by canvas.workers)
  unfence(t)      strip one surrounding code fence
  json_obj(t)     first {...} object in a model answer, parsed
"""
from __future__ import annotations

import json
import re

# Kit functions every kit.js must return (contract §7 plus the helpers this part adds:
# beatAt, font, safe). Signatures are fixed here so sub-agents can call them blind.
REQUIRED_API = [
    {"name": "title", "sig": "title(ctx, text, opts) -> {x, y, w, h}",
     "desc": "scene heading at the top-left safe margin; opts {f, sub, align, color}; with f it enters per the transition rule"},
    {"name": "panel", "sig": "panel(ctx, text|lines, x, y, opts) -> {x, y, w, h}",
     "desc": "text in a rounded panel sized from measureText; wraps to opts.maxW (total panel width); opts {size, weight, maxW, pad, align, anchor:'tl'|'center', fill, stroke, color, alpha, radius}"},
    {"name": "label", "sig": "label(ctx, text, x, y, opts) -> {x, y, w, h}",
     "desc": "one short text without a panel; opts {size, weight, color, align, baseline, alpha}"},
    {"name": "arrow", "sig": "arrow(ctx, x1, y1, x2, y2, opts)",
     "desc": "straight arrow drawn up to opts.t (0..1 progress); opts {t, color, width, head, dash}"},
    {"name": "ease", "sig": "ease(t, kind) -> 0..1", "desc": "easing; kind default style.motion.ease; ease(0)=0, ease(1)=1"},
    {"name": "reveal", "sig": "reveal(f, at, dur) -> 0..1", "desc": "eased progress of an element that starts at frame at and takes dur frames"},
    {"name": "beat", "sig": "beat(word) -> frame | null", "desc": "frame of that beat word in the current scene (T.sceneBeats)"},
    {"name": "beatAt", "sig": "beatAt(word, fallback) -> frame", "desc": "beat(word) - style.motion.beat_lead_frames, or fallback when the word has no beat"},
    {"name": "enter", "sig": "enter(f) -> 0..1", "desc": "scene-level alpha of the entrance (0 at f=0, 1 after in_frames)"},
    {"name": "exit", "sig": "exit(f, n) -> 0..1", "desc": "scene-level alpha of the exit (1 until n-out_frames, ~0 at the last frame)"},
    {"name": "rand", "sig": "rand(seed) -> () => [0, 1)", "desc": "seeded PRNG (Math.random is banned)"},
    {"name": "wrap", "sig": "wrap(ctx, text, maxW) -> [lines]", "desc": "wraps with the CURRENT ctx.font: CJK per character, latin per word; never drops characters"},
    {"name": "font", "sig": "font(kind, weight) -> css font string", "desc": "kind = title|subtitle|label|small (style.type fractions of H) or a px number"},
    {"name": "safe", "sig": "safe(ctx) -> {x0, y0, x1, y1, w, h}", "desc": "usable box: margins, and y1 above the caption zone"},
]
REQUIRED = [a["name"] for a in REQUIRED_API]


def _unfence(t: str) -> str:
    t = re.sub(r"^\s*```[a-zA-Z]*\s*\n", "", t.strip())
    return re.sub(r"\n\s*```\s*$", "", t).strip()


def _json_obj(t: str) -> dict:
    t = _unfence(t)
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j < i:
        raise ValueError("no JSON object")
    return json.loads(t[i: j + 1])


# public names for reuse by other modules (app.site.design)
unfence = _unfence
json_obj = _json_obj
