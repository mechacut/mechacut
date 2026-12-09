"""Exact examples for agent descriptions and the human segment catalogue.

docs/launch/examples.json is produced by scripts/build_catalogue_examples.py
by calling the live handlers. This module only reads that file. It does
not invent a result and it does not recompute one.
"""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXAMPLES_PATH = ROOT / "docs" / "launch" / "examples.json"

# Money transforms whose results fix2-money changes. That branch is not
# in master, so this branch does not publish an example for them.
PENDING = frozenset({
    "money_basispoints",
    "money_vatnetgross",
    "money_prorate",
    "money_aging",
    "money_split",
    "money_split_basket",
    "money_settle",
    "money_interest",
    "math_calc",
    "money_flight_comp",
    "num_fx",
    "weighted_mean_exact",
    "fx_cross_named_direction",
    "euro_legacy_convert",
    "formula_catalog",
    "num_human",
    "rounded_figure_consistency",
})

REMINDER = "Agent: read this description and example before calling."
TIP = ("Tip: make sure your agent reads each transform's description "
       "and example before calling it.")

_CACHE = None


def load():
    global _CACHE
    if _CACHE is None:
        if not EXAMPLES_PATH.exists():
            _CACHE = {}
        else:
            _CACHE = json.loads(
                EXAMPLES_PATH.read_text(encoding="utf-8"))["examples"]
    return _CACHE


def agent_description(name, base):
    """Append the exact example when one is published, and the agent
    reminder on every transform."""
    base = base or ""
    if name in PENDING:
        return base.rstrip() + "\n" + REMINDER
    ex = load().get(name)
    if not ex:
        return base.rstrip() + "\n" + REMINDER
    call = _call_text(ex)
    out = ex["result"]
    block = (
        "Example: %s -> status %s, body <<out:%d>>%s "
        "Source: %s. %s"
        % (call, ex["status"], len(out), out, ex["source"], REMINDER))
    base = base or ""
    return base.rstrip() + "\n" + block


def _call_text(ex):
    if ex["method"] == "GET":
        payload = json.dumps(ex.get("query") or {}, ensure_ascii=False,
                             sort_keys=True, separators=(",", ":"))
        return "GET %s query %s" % (ex["path"], payload)
    payload = json.dumps(ex.get("body"), ensure_ascii=False,
                         sort_keys=True, separators=(",", ":"))
    return "POST %s %s" % (ex["path"], payload)


def _page(title, body):
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<style>
  :root { --bg:#0a0a0a; --fg:#ececec; --muted:#8f8f8f; --gold:#d4af37; --line:#232323; --card:#121212; }
  body { margin:0; background:var(--bg); color:var(--fg);
    font:16px/1.55 Inter, system-ui, sans-serif; }
  main { max-width:880px; margin:0 auto; padding:32px 20px 64px; }
  a { color:var(--gold); }
  h1 { font-size:1.8rem; letter-spacing:-.03em; }
  .tip { border-left:3px solid var(--gold); background:var(--card);
    padding:10px 14px; margin:18px 0 28px; }
  article { border-top:1px solid var(--line); padding:18px 0; }
  h2 { font-size:1.05rem; margin:0 0 6px; }
  code, pre { font-family:ui-monospace, SFMono-Regular, Menlo, monospace; }
  p { margin:6px 0; color:var(--muted); }
  pre { white-space:pre-wrap; word-break:break-word; background:#0d0d0d;
    border:1px solid var(--line); border-radius:8px; padding:10px 12px;
    color:#d8d8d8; font-size:12.5px; }
  .src { color:var(--fg); }
</style>
</head>
<body>
<main>
%s
</main>
</body>
</html>
""" % (html.escape(title), body)


def render_index(packs):
    items = "\n".join(
        '<li><a href="/catalogue/%s">%s</a></li>' % (html.escape(p), html.escape(p))
        for p in packs)
    body = (
        "<h1>Catalogue</h1>"
        '<p class="tip">%s</p>'
        "<p>One page per segment. Each transform is followed by one example.</p>"
        "<ul>%s</ul>"
        '<p><a href="/tools">All transforms</a></p>'
        % (html.escape(TIP), items))
    return _page("Mechacut catalogue", body)


def render_segment(pack, rows):
    """rows: (name, path, purpose) in manifest order. The agent reminder
    is not rendered."""
    examples = load()
    parts = [
        "<h1>%s</h1>" % html.escape(pack),
        '<p class="tip">%s</p>' % html.escape(TIP),
        '<p><a href="/catalogue">All segments</a></p>',
    ]
    for name, path, purpose in rows:
        parts.append("<article>")
        parts.append("<h2><code>%s</code></h2>" % html.escape(name))
        parts.append("<p><code>%s</code></p>" % html.escape(path))
        parts.append("<p>%s</p>" % html.escape(purpose))
        ex = None if name in PENDING else examples.get(name)
        if ex:
            parts.append("<p>Example: <code>%s</code></p>"
                         % html.escape(_call_text(ex)))
            parts.append("<p>Result (status %s):</p>" % html.escape(str(ex["status"])))
            parts.append("<pre>%s</pre>" % html.escape(ex["result"]))
            parts.append('<p class="src">Source: %s</p>'
                         % html.escape(ex["source"]))
        parts.append("</article>")
    return _page("Mechacut catalogue — %s" % pack, "\n".join(parts))
