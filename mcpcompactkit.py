"""mcpcompactkit — compact /mcp surface (PR #47, spec #8094244073).

ONE dispatcher surface instead of 263 flat wire tools:
  mechacut_search / mechacut_call / mechacut_batch / mecha_scientific_calc.
The flat catalog keeps living on POST /mcp/full (canonical) and
?mode=full — byte-identical to today's tools/list.

SINGLE SOURCE OF TRUTH discipline: every fact this module serves is
read live from routing.TABLE / TOOL_RUN / MCP_TOOLS /
catalogue_examples — nothing is hand-copied, so the catalog can never
drift from REST, /agent/manifest or /tools/<name>.json.

Zero payment vocabulary: nothing here emits pricing text; descriptions
are built from routing purposes (closed, already payment-free) and
the MCP wire specs below.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

# --- registry access (injected by main.py wiring to avoid import cycle) ---


class Kit:
    """Bound at startup to the live registries; re-reads on every call
    so a hot table edit (proposals merge flow) is visible immediately —
    same doctrine as /agent/manifest."""

    def __init__(self, routing, tool_run, mcp_tools, recipe_specs,
                 agent_description, run_batch_fn, sci_schema):
        self.routing = routing
        self.tool_run = tool_run
        self.mcp_tools = mcp_tools
        self.recipe_specs = recipe_specs
        self.agent_description = agent_description
        self.run_batch = run_batch_fn
        self.sci_schema = sci_schema

    # ---------------- search ----------------

    @staticmethod
    def _extra(args, allowed):
        """R2-T2: the wire specs declare additionalProperties:false —
        the dispatcher enforces it by name, it is not decoration."""
        bad = sorted(set(args) - set(allowed))
        if bad:
            return ("arguments", "unknown key(s) %s; this tool accepts "
                    "only: %s" % (", ".join(bad), ", ".join(allowed)))
        return None

    # B4 (audit RED 8124467014, Round-2 fix 8124895524): the compact
    # surface never SERVES payment claims — but it never mutates the
    # canonical example bytes either (round-1 regex rewrite corrupted
    # served JSON and its sha256: withdrawn). The only transformation
    # is the pre-existing claim literal, removed from the description
    # BEFORE agent_description appends the byte-faithful Example block.
    # Anything else that leaks is fixed AT SOURCE in its kit, so the
    # served example and its sha256 stay 100 % consistent everywhere
    # (REST, /mcp/full, compact search all replay the same bytes).
    @staticmethod
    def _pay_clean(text: str) -> str:
        import routing
        return text.replace(routing.SCRUB_PAY_CLAIM, "")

    def _catalog(self) -> List[Dict[str, Any]]:
        out = []
        for name, path, pack, purpose, tags in self.routing.TABLE:
            out.append({"name": name, "pack": pack, "purpose": purpose,
                        "tags": tags, "path": path})
        return out

    def search(self, args: Dict[str, Any]):
        q = args.get("query")
        pack = args.get("pack")
        limit = args.get("limit", 12)
        want_schema = args.get("include_schema", False)
        e = self._extra(args, ("query", "pack", "limit",
                               "include_schema"))
        if e:
            return None, e
        if not isinstance(q, str) or not q.strip():
            return None, ("query", "query must be a non-empty string "
                          "(or pass an exact tool name)")
        # B5 (audit RED 8124467014): bounded work per call — a 5 KB
        # query used to cost seconds of regex inside the event loop.
        if len(q) > 200:
            return None, ("query", "query capped at 200 characters")
        if not isinstance(pack, (str, type(None))):
            return None, ("pack", "pack must be a string")
        if not isinstance(want_schema, bool):
            return None, ("include_schema", "include_schema must be a "
                          "boolean")
        if pack is not None and pack not in self.routing.PACKS:
            return None, ("pack", "unknown pack %r; packs: %s"
                          % (pack, ", ".join(self.routing.PACKS)))
        if (not isinstance(limit, int) or isinstance(limit, bool)
                or not 1 <= limit <= 100):
            return None, ("limit", "limit must be an integer 1..100")
        toks = list(dict.fromkeys(
            t for t in re.split(r"[^a-z0-9]+", q.lower()) if t))[:24]
        if not toks:
            return None, ("query", "query has no alnum tokens")
        ql = q.strip().lower()
        scored = []
        for e in self._catalog():
            if pack is not None and e["pack"] != pack:
                continue
            hay_name = e["name"].lower()
            # word-boundary semantics WITHOUT per-candidate regex:
            # tags/purpose split once into sets (bounded, deterministic)
            purpose_l = e["purpose"].lower()
            tag_words = set(e["tags"].lower().split())
            purpose_words = set(re.split(r"[^a-z0-9]+", purpose_l))
            if ql == hay_name:
                score = 10_000          # exact name lookup wins outright
            else:
                score = 0
                if ql in hay_name:
                    score += 40
                for t in toks:
                    if t in hay_name:
                        score += 6
                    if t in purpose_l:
                        score += 3
                    if t in tag_words or t in purpose_words:
                        score += 2
            if score:
                scored.append((score, e))
        scored.sort(key=lambda se: (-se[0], se[1]["name"]))
        hits = []
        for score, e in scored[:limit]:
            h = {"name": e["name"], "pack": e["pack"],
                 "summary": self._pay_clean(e["purpose"])}
            if want_schema:
                spec = self._wire_spec(e["name"])
                if spec is not None:
                    h["description"] = self.agent_description(
                        e["name"],
                        self._pay_clean(spec["description"]))
                    h["inputSchema"] = spec["inputSchema"]
                h["path"] = e["path"]
            hits.append(h)
        return {"query": q, "total_catalog": len(self.routing.TABLE),
                "matched": len(scored), "returned": len(hits),
                "tools": hits,
                "next": ("call mechacut_call {\"tool\": \"<name>\", "
                         "\"params\": {...}} — or include_schema:true "
                         "for exact inputSchema + served example")}, None

    def _wire_spec(self, name: str) -> Optional[dict]:
        for t in self.mcp_tools:
            if t.get("name") == name:
                return t
        for t in self.recipe_specs:
            if t.get("name") == name:
                return t
        return None

    # ---------------- call ----------------

    def call(self, args: Dict[str, Any]):
        tool = args.get("tool")
        params = args.get("params")
        e = self._extra(args, ("tool", "params"))
        if e:
            return None, e
        if not isinstance(tool, str) or not tool:
            return None, ("tool", "tool must be a non-empty string; "
                          "discover names via mechacut_search")
        if tool.startswith("mechacut_"):
            return None, ("tool", "%s is dispatcher surface, not a "
                          "catalog tool (no recursion)" % tool)
        runner = self.tool_run.get(tool)
        if runner is None:
            names = sorted(self.routing.PACK_OF)
            return None, ("tool", "unknown tool %r; the catalog has %d "
                          "names (mechacut_search finds them); full flat "
                          "surface: POST /mcp/full" % (tool, len(names)))
        if params is None:
            params = {}
        if not isinstance(params, dict):
            return None, ("params", "params must be an object")
        result, err = runner(params)
        if err is not None:
            return None, ("upstream", err)
        return result, None

    # ---------------- batch ----------------

    def batch(self, args: Dict[str, Any]):
        tool = args.get("tool")
        payloads = args.get("payloads")
        e = self._extra(args, ("tool", "payloads", "stop_on_error"))
        if e:
            return None, e
        if (isinstance(tool, str)
                and (tool.startswith("mechacut_")
                     or tool in ("batch", "pipeline"))):
            return None, ("tool", "recursion refused: mechacut_batch "
                          "executes catalog tools, not dispatcher or "
                          "recipe-composition tools")
        if "stop_on_error" in args and not isinstance(
                args["stop_on_error"], bool):
            return None, ("stop_on_error", "stop_on_error must be a "
                          "boolean")
        if not isinstance(payloads, list) or not payloads:
            return None, ("payloads", "payloads must be a non-empty "
                          "array of param objects")
        if len(payloads) > 100:
            return None, ("payloads", "payloads capped at 100 steps "
                          "(same limit as /api/v1/batch)")
        inner = {"tool": tool, "payloads": payloads}
        if "stop_on_error" in args:
            inner["stop_on_error"] = bool(args["stop_on_error"])
        return self.run_batch(inner)

    # ---------------- wire specs (the compact tools/list) ----------------

    def compact_tools(self) -> List[dict]:
        return [SEARCH_SPEC, CALL_SPEC, BATCH_SPEC, self.sci_schema()]


SEARCH_SPEC = {
    "name": "mechacut_search",
    "description": (
        "Find the right tool in a live catalog of deterministic data "
        "transforms before calling one. query: free text or an exact "
        "tool name (ranked by name > purpose > tags, FR+EN tags). "
        "Optional pack filter, limit 1..100 (default 12), "
        "include_schema:true adds the exact inputSchema and the served "
        "example for each hit. pack=\"web\" means OFFLINE deterministic "
        "URL/HTML/HTTP-header transforms only — no internet access, no "
        "web search. Same registry as REST and /mcp/full: "
        "never stale, never hardcoded. No key, no account, nothing "
        "stored."),
    "inputSchema": {
        "type": "object", "required": ["query"],
        "properties": {
            "query": {"type": "string"},
            "pack": {"type": "string", "enum": [
                "core", "repair", "code", "dates", "numbers", "identity",
                "checks", "text", "design", "extract", "logic", "time",
                "web"]},
            "limit": {"type": "integer", "minimum": 1, "maximum": 100,
                      "default": 12},
            "include_schema": {"type": "boolean", "default": False},
        },
        "additionalProperties": False,
    },
}

CALL_SPEC = {
    "name": "mechacut_call",
    "description": (
        "Execute one catalog tool by exact name through the same "
        "deterministic engine, validation, rule and sha256 as REST: "
        "same request -> same sha256, nothing stored. tool: exact "
        "catalog name (mechacut_search finds it). params: that tool's "
        "input object. Refusals come back named with the offending "
        "field, never a silent wrong answer. The catalog is "
        "free to search; each tool states its own terms on "
        "/mcp/full."),
    "inputSchema": {
        "type": "object", "required": ["tool"],
        "properties": {
            "tool": {"type": "string"},
            "params": {"type": "object"},
        },
        "additionalProperties": False,
    },
}

BATCH_SPEC = {
    "name": "mechacut_batch",
    "description": (
        "Run one catalog tool over 1..100 param objects server-side in "
        "a single round trip, ordered results with per-item ok/error "
        "(the exact /api/v1/batch engine). stop_on_error:true (default "
        "false) halts the run at the first error. Recursion and "
        "oversized step counts are refused by name."),
    "inputSchema": {
        "type": "object", "required": ["tool", "payloads"],
        "properties": {
            "tool": {"type": "string"},
            "payloads": {"type": "array", "minItems": 1,
                         "maxItems": 100,
                         "items": {"type": "object"}},
            "stop_on_error": {"type": "boolean", "default": False},
        },
        "additionalProperties": False,
    },
}
