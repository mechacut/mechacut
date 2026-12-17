# docs/proposals — the inbox of the network door

One file per accepted proposal: `<name>.json`, where `<name>` is the
proposed contract's name and the content is the `blob` field of the
`POST /api/v1/agent/propose` response, committed **verbatim** — never
edited after receipt, because the bench replays the golds as received.
Hand-traced golds before code, always; the file is evidence of what was
asked, not of what was built.

A new transform is not mergeable until it has its catalogue example
captured by `scripts/build_catalogue_examples.py` — the guard in
`tests/test_catalogue_examples.py` fails the build on any
`routing.TABLE` route without one.

Lifecycle of a blob:

1. An agent proposes a contract (never code) at the door; the verdict is
   named and returned with the thresholds echoed in the response.
   A `DUPLICATE-OF` ships no blob — it ships a pointer to the existing tool.
2. An `ELIGIBLE` blob is committed here by the operator or the digest
   loop, verbatim, in its own commit.
3. The bench replays the examples against any existing candidate and
   against the new build when one starts.
4. A human ships it as a bundle or refuses it by name — both outcomes
   close a row in `../../VERDICTS.md` with evidence. Nothing here is
   ever silently dropped; an unshipped blob stays in the inbox with its
   row open.

A `SUSPECT-DUPLICATE` blob may also land here when the human asks to
keep the evidence (score, matched tags) for arbitration — the file then
carries the response's `matches` block too, verbatim.

Asks that arrived before the door existed (2026-11-20 → 2026-11-23, via
the Moltbook digest and launch threads) are recorded directly in
`VERDICTS.md` — no retroactive blobs; the door's receipts start with the
door.

Money follows admission, never causes it: every tool is free today; the
proposer's owner is credited in the registry row, and the dormant
machine-payment design (archive/revenue-split/) keeps that credit path.

## store/ — receipts of the opt-in writer (chantier 5 lot 5.2)

`POST /proposals/store` is a separate route from the door. It judges a
proposal with the door's read-only function once, and on `ELIGIBLE`
only, opens one pull request adding one file here, under `store/`:
`store/<name>--<record sha256>.json`, sorted keys, compact separators,
trailing newline, never overwritten. It carries the proposal as
received plus the whole judgement — verdict, checks, thresholds,
matches, the difference record, every gate line — so any reviewer can
re-run the judgement from the file alone.

A stored receipt is not an admission. Nothing in `store/` enters
`registry.jsonl` or `VERDICTS.md` by itself: the bench still commits
the reviewed blob at the top level — verbatim, in its own commit — and
adds its rows by its own pull request. The top-level rule above is
unchanged; `store/` files are deliberately one directory deeper so
they never masquerade as reviewed blobs.

Receipts are kept forever. The writer never touches `registry.jsonl`,
`docs/gate/`, `.github/` or `master`; the daily caps (20 per IP, 200
global) live in process memory until midnight UTC; the proposer's IP
appears in no file, no log and no pull request.
