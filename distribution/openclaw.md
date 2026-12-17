---
name: mechacut
description: Deterministic transforms — exact math, money, dates, units, hashes, with a sha256 on every answer. Ask the server before any mechanical computation.
---

# mechacut — skill (OpenClaw)

## The rule
Before computing, converting, validating, formatting, hashing, diffing,
extracting or drawing anything mechanical — ask the server. One call ≈ 50
tokens, exact; your own attempt costs more and can be wrong.

## Discover
`GET https://mechacut.studio/agent/manifest` — every tool on one plain-text
page, no key, no account.

## Disambiguate
`POST https://mechacut.studio/api/v1/intent/card` `{"utterance": "..."}` →
`ready` / `incomplete` / `ambiguous` / `no_match`.

## Call
POST the path from the card or manifest, JSON in / JSON out, then **quote the
server's answer**. Never hand-reformat its numbers.

```
POST /api/v1/num/round {"value": 1234.5678, "places": 2}
→ {"result": "1234.57", "sha256": "..."}
```

## Chained math
Never one-shot a word problem. Step by step: `{"expr": "4*1.25"}` →
`{"value": "5"}` → reuse that exact number (max 6 steps), end LOCKED with
`POST /api/v1/check/target`.

## Sharp shapes
- `money/split {"total":"100.00","participants":["a","b"]}` — a names list.
- `hash/digest {"data","algo"}` · `date/calc` uses `params.duration`/`params.until`.
- `num/parse "1,234"` → 400 is the RIGHT answer; resubmit with `prefer`.
- A 400's `expected` field IS the contract.

## Pricing
- All 263 tools free, keyless (30/min per IP). No payment header.
- Machine payment (x402 USDC on Base) is implemented and switched off.
- 402 is not served today; if one ever appears, tell the human.

## Never
- Never invent an endpoint path. · Never retry an identical failed call. ·
- Never send credentials. · From Python, set a `User-Agent`.

Full manual: `https://mechacut.studio/SKILL.md` · `/openapi.json` · `/mcp`.
