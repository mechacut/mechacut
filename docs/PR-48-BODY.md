## What

Two description-polish edits on the served `/mcp` surface, from the
run-5 autopsy (klickd-ai #650, GO `8149159892`). Docs state it offline
first: root cause was agents treating `pack="web"` as a web search and
rebinding `N` as a variable inside `mecha_scientific_calc`.

- `mechacut_search` spec: states `pack="web"` is **offline deterministic
  URL/HTML/HTTP-header transforms only — no internet access, no web
  search**.
- `mecha_scientific_calc` spec: states `N` is **reserved** — the
  numeric-evaluation function, never a variable name.

Both strings serve from their single source
(`mcpcompactkit.SEARCH_SPEC`; the MCP_TOOLS sci entry, also served by
`/mcp/full`). The note thus reaches the compact surface and the flat
catalog directly; `/agent/manifest` carries route/surface pointers (it
lists the compact MCP pointer line), not per-tool descriptions.

## Measured, labeled serialization (o200k_base)

| surface | before (#47 merge) | after | delta |
|---|---|---|---|
| compact `tools/list` wire body | 3 203 B / 799 tok | **3 390 B / 838 tok** | +187 B / +39 |
| compact tools array alone | 3 282 B / 887 | 3 475 B / 932 | +193 B / +45 |
| flat wire body (263 tools) | 519 193 B / 148 668 | 519 263 B / 148 682 | +70 B / +14 |

Byte counts are UTF-8 wire (`len(body)`), corrected per RED 8152045593
#5 — the round-1 figures for non-array serializations were character
counts (em dashes and accented tool text inflate +4 to +2 298 bytes;
the tools-array figures, `json.dumps` ASCII-escaped, were already exact
bytes). Token counts (o200k_base) were exact in both rounds.

Budget stays −99.4 % against the flat wire (838 vs 148 682 tokens).
README and SKILL.md carry the new exact numbers.

## Gate neutrality

The `main.py` hunk sits at line 11331 — strictly **below** every pinned
anchor: the 16 `pin_source` verdict lines (6864…10028) and the
`SOURCES_TABLE` NO_NORM rows (7507/7510) are byte- and
line-number-identical to master. `test_gate_canary` passes unmodified.
`mcpcompactkit.py` is already in the Dockerfile COPY list (no image
digest change); `.dockerignore` untouched.

## Tests

Targeted: `test_mcp_compact` (28) + probe + `test_gate_canary` +
`test_chantier3_no_norm` + `test_gate_freeze` + `test_gate_intake` +
`test_catalogue_examples` → 109 passed / 5 skipped, unmodified
assertions. Full battery: see the #650 lot note (head-vs-base counts).
