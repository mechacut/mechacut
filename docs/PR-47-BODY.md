## What changes

`POST /mcp` becomes a **compact dispatcher surface**: `tools/list` returns
exactly 4 meta-tools instead of the full flat catalog —

| tool | job |
|---|---|
| `mechacut_search` | live catalog search (name > purpose > tags, EN/FR), pack filter, `include_schema` serves the exact wire schema + the served example |
| `mechacut_call` | execute any catalog tool by name through the same `TOOL_RUN` dispatch as the flat surface and REST |
| `mechacut_batch` | 1..100 payloads, the exact `/api/v1/batch` engine, recursion refused by name |
| `mecha_scientific_calc` | exposed directly (compact wire spec) |

The flat catalog keeps living, canonical and untouched, at
**`POST /mcp/full`** (also reachable as `/mcp?mode=full`).

## Measurements (exact, offline, this head)

Serialization is stated, not implied: `wire` = the exact HTTP body
bytes served; `tools array` = `json.dumps(tools)` (identical to
`sort_keys=True` here, closed dict order).

| surface | tools | bytes | tokens (`o200k_base`) |
|---|---|---|---|
| flat tools/list, wire body | 263 | 516 897 | 148 668 |
| flat tools/list, array only | 263 | 532 557 | 160 603 unsorted /
  160 366 sort_keys |
| compact tools/list, wire body | 4 | **3 199** | **799** |
| compact tools/list, array only | 4 | 3 282 | 887 |
| per-tool (array): search 238 · call 148 · batch 167 · sci 332 | | | −99.5 % |

`/mcp/full` and `/mcp?mode=full` responses are byte-identical to each
other and to the pre-PR `/mcp` listing (same builder, untouched path).

## Parity (contract of this repo: same bytes -> same answer)

- `mechacut_call` 200: `validate_iban` — compact result `sort_keys` dump
  **identical** to the REST response.
- named 400: upstream error envelope rides on the wire **byte-identical**
  as JSON-RPC `-32000` (message string + `data` = the exact REST body).
- `mechacut_batch` result identical to `POST /api/v1/batch` for the same
  input; cap 1..100 and recursion refusals named.
- `N(integrate(1/(1+x**2), (x, 0, oo)))` through compact sci =
  `1.5707963267948966192` (engine 1.2.1 quadrature).

## Compatibility

- Existing flat MCP clients: point them at `POST /mcp/full` (or
  `/mcp?mode=full`). `GET /mcp` still lists every tool name and now
  describes both surfaces (`surface`, `compact_tools` keys).
- A flat tool name called on the compact surface gets a named `-32602`
  redirect to `mechacut_call` / `/mcp/full` — never a silent breakage.
- Protocol: `initialize` unchanged (`2024-11-05`); unknown methods stay
  `-32601`; `ping` answers method-not-found (optional in Streamable
  HTTP for a stateless server).

## Single source of truth

Search counts, names, purposes, tags, schemas, examples all read the
live registries (`routing.TABLE`, `TOOL_RUN`, `MCP_TOOLS`,
`catalogue_examples.agent_description`) at call time — nothing is
hand-copied, so the compact surface cannot drift from REST,
`/agent/manifest` or `/tools/<name>.json`. `total_catalog` in every
search response is the live `len(TABLE)`.

## Tests & docs

- `tests/test_mcp_compact.py` — 18 offline contract tests (shape,
  payment-vocabulary scan, search refusals, parity 200/400, batch
  parity/caps/recursion, protocol, docs pointers) +
  `tests/test_mcp_compact_probe.py` quadrature pin = **19 passed**.
- Full suite attached in the PR discussion (running at head).
- Docs: new `GET /llms.txt` pointer page; `/SKILL.md`, README, module
  header, endpoint index and `GET /mcp` info all describe
  `/mcp` (compact) vs `/mcp/full` (flat canonical).
- `/agent/manifest` deliberately **not** touched: live byte ledger
  measured at 10 079 B against the 10 240 hard ceiling — an MCP line
  would eat the margin the next pruning cycle already owns. The
  pointer lives on `/llms.txt` instead.

## Deliberate omissions

- No `mcp-session-id`: the server is stateless (unchanged doctrine).
- No cursor on compact `tools/list` (4 tools — one page, spec-legal).
- No payment vocabulary anywhere on the compact surface (asserted by
  test; the flat listing keeps its existing behaviour untouched).
