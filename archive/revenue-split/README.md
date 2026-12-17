# Revenue-split protocol — dormant, kept for the future

Dormant revenue-split protocol (50/50 via SplitterFactory on Base).
Not used by the running service. Kept for a future re-activation.

Contents (moved out of the live tree 2026-12-17, lot/free-all):

- `splitter.sol`, `mockusdc.sol`, `build/artifacts.json` — contracts
  and compiled artifacts (the factory at 0xFB209Eb9…3709a and the
  first chart clone 0x3108…Ce64 stay on-chain; nothing references
  them any more).
- `deploy_splitter.py`, `splitter_proof.py` — deployment + proof scripts.
- `splitters.json` — the per-tool splitter registry (git, human-committed).
- `PAYOUTS.md` — the payout page as it was served at /PAYOUTS.
- `test_bundle91.py` — the splitter proof test (not collected by the
  main suite any more).
- `PROTOCOL-KIT-part-gains-2024-11.md` — the "Part des gains" section
  as it lived in PROTOCOL-KIT.md.

Re-activation is a decision, not a revert: the running product today
is 263 tools, all free, one `payTo` when payments are armed.
