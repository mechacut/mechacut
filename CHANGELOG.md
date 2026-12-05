# Changelog

One entry per released version, newest first. The live catalogue is
`routing.TABLE` (240 transforms + 16 named recipes = 256 entries) plus the
version pinned in `main.py` and the landing pills.

## 1.85.0

Correction pass (read-only recheck, segments A–D) + 45 proof tests
(bundle 171). No new transform or recipe — `routing.TABLE` stays at 256.

- `check_allowlist`: equal-specificity rules that disagree only at the given
  amount or currency now return `AMBIGUOUS` (previously resolved by rule
  order); an all-DENY tie picks its reason by the fixed precedence
  `rule_deny > currency > missing_currency > missing_amount > over_amount`,
  independent of rule
  order, and `matched_rule` is always a list. Callers treat any verdict other
  than `ALLOW` as a refusal.

- Segment A (dates/cron/ICS): the post-add gap is replayed, the DST fold now
  yields both instants, non-existent wall-times are refused by name, `dow 7`
  is Sunday, `1X` starts at the 10th, an open boundary is `OUTSIDE_BOTH`,
  marc008 rejects the 13th month, `23:59:60` passes only at MJD 57753, US
  observed holidays roll by statute, RRULE/CATEGORIES keep raw separators,
  and `recipe_invoice_due` returns `legal_due` + `shift_days`.
- Segment B (money/numbers): BGN `1.95583` (2026-01-01) and GRD `340.750`
  (2001) come from the consolidated rate table; Kelvin floats to 20 decimals;
  `1e400` JSON floats return `null` instead of a 500; `quatre-vingts millions`
  keeps the s; number-words pair looks for AND before dropping suffixes;
  benford `first_two` is a single 90-value table; `num_human` durations are
  integer `Decimal` (2**53+1 exact); NaN/Infinity are refused by name.
- Segment C (identity/surface): canonical base64 padding, UTF-32 BOM checked
  before UTF-16, URL-escape is a real gate, `%2e%2e` is resolved before dot
  decoding, semver sort refuses non-strings by name, CAIP 534 = Candle /
  534352 = Scroll, postal NG/IE/CA, pkg_name scope + blacklist, JSON-Schema
  errors are named `$schema`, ethabi int range and word padding are enforced,
  CUSIP validates via the standard library.
- Segment D (media/finance): `image_rightsize` is bounded at 1 Mi (4096² named
  at once), regex_test detects nested/adjacent quantifiers, provenance
  `date_unparsed`, `recipe_invoice` bounds `due_days`, net_ratelimit with a
  reset and quota is OPEN, QR penalty N1–N4 re-read from both reference
  encoders, and `recipe_biblio_verify` reports `status: syntax_only`.

## 1.84.0

- `money_tip` (bundle 170): gratuity on a named base (`pre_tax` | `post_tax`),
  the OTHER base rendered side by side; fees are never tipped; the cent-exact
  split reuses `money_split`. 239→240 transforms, routing.TABLE 255→256.

## 1.83.0

- `pdf_provenance_audit` (bundle 169): judge already-extracted provenance
  fields (producer/creator/dates) — re-render vs editor, impossible date —
  MATCH/MISMATCH/NON_VERIFIE; never authorship. 238→239 transforms.

## 1.82.0

- `money_vatnetgross` (bundle 168): net↔gross VAT reversal plus the ×(1−rate)
  trap named (120 TTC at 20 % = 100 HT, never 96). 237→238 transforms.

## 1.81.0

- Recipe series (bundle 167): `recipe_consistency_check`,
  `recipe_payment_run`, `recipe_contact_verify`, `recipe_iso_bundle` shipped;
  `recipe_iban_ci` refused as a duplicate (no added capability).
