# Quality gate — how faulty transforms entered, and what should have stopped them

Research only. Read against master `85f4932104a196e4d4d496dc66b4ddda56883127` (PR #5, "Exact catalogue examples from live handler output"). No product code, test, workflow, page, API, or manifest was changed for this note.

Vince, 2026-12-09: "c'est à la base, là que les erreurs sont rentrées."

The base is the admission path. A transform becomes production when a commit reaches `master` and the image in `Dockerfile:4` (`python:3.13-slim`) is what mechacut.studio runs. The checks that exist on that path compare a handler to itself. They do not compare it to a cited source.

Counts below are from this tree and from `git log` unless marked **non prouvé**. The 74-name roster and the rail sample (671 and 13) are Vince's measurements and are not stored as a log in the repository, so this note does not re-partition them. The suite count of 8 is measured, and is stated in the third bullet.

- Correctness audit of master `38104201` (2026-12-04): 74 FAIL out of 256 items (240 transforms + 16 recipes). The itemized roster of 74 names is not a file in git. **non prouvé** as a stored list. What is in git is the repair history after that commit.
- Rail check of master, 2026-12-09: 671 sampled calls return HTTP 500, 13 calls never return. The sample log is not in the repo. **non prouvé** as a per-call partition. Section 3 gives the mechanisms in the code that produce a 500 or a hang, with one request each.
- 8 pytest failures on master `85f4932`, measured by the Gate control on Python 3.13.5 (full suite: 11 failed / 3172 passed; the 3 `test_verdict_ledger` failures appear only in a non-git copy and pass in a git worktree). The 8 are `test_api` golden continuity (the chart drift), `test_bundle114`, `test_bundle52`, `test_bundle55` ×3, `test_bundle72` ×2. Commit messages at `38104201` name the 5 pre-existing reds (`114`, `52`, `55` ×3). The other 3 are the ones that bring the measured total to 8. The same run's `golden.py check` reports `DRIFT: chart_bar_series, chart_pie_csv`.

## 1. Entry paths

A transform or a recipe reaches master, then production, only along the paths below. There is no other writer in this tree.

### 1.1 Direct push to `master`

`git rev-list --count 85f4932` is 548 (`origin/master` is 549 since PR #6, `eb40231`, a Dockerfile-only squash made after the base). `git log --merges` shows 4 merge commits, all local merges that were then pushed: `9d57bbb`, `4942146`, `208a3a6`, `7e737b6` (the last two are inside the kits history). Up to `85f4932` the only change that arrived through a GitHub pull request is PR #5, a single-parent squash merge, not a merge commit. `eb40231` (PR #6) is a second squash made after the base. Commits that did not arrive through a pull request: 547.

Authors on master: 540 commits `Davincc77`, 7 `mechahermes`, 1 `Davinc'C`.

GitHub rulesets for the repository return an empty list. The classic branch-protection endpoint answered 403 to this token, but `GET /repos/mechacut/mechacut/branches/master` returns `"protected": false` (`protection.enabled: false`) with no required status checks. The history is enough: hundreds of commits landed on `master` without a pull request. Open PRs #1, #2, and #3 (the 2026-12-04 audit fixes, base `ba569399`) are still open. The repairs that did land (`4942146`, `9d57bbb`) were pushed, not merged through those PRs.

The documented ship ritual is `docs/BUNDLE-REGISTER.md:60`: commit, push, then `railway up`, then check the live manifest. There is no deploy job in `.github/workflows/`. The only workflow is `.github/workflows/catalogue-examples.yml:1-16`. Whether Railway rebuilds on every push to `master` is **non prouvé** from this repo (no `railway.toml`). The image production runs is the Dockerfile. An older origin path, `deploy/deploy.sh:10-16`, creates a venv with whatever `python3` is on that host and restarts systemd. It is not the Python 3.13 image.

`.git/hooks/` on this clone contains only GitHub's sample hooks. `scripts/prepush_guard.py:1-13` refuses banned paths and secret-shaped blobs. It does not run a correctness test, and the hook that would call it is not installed in this clone.

### 1.2 The catalogue tables (the commit that adds a tool)

A new transform is admitted by editing, in one commit, the tables the bundle register lists (`docs/BUNDLE-REGISTER.md:10-31`):

- `routing.py:20-21` — thirteen segments (`PACKS`): `core`, `repair`, `code`, `dates`, `numbers`, `identity`, `checks`, `text`, `design`, `extract`, `logic`, `time`, `web`. `routing.py:24` starts `TABLE` (name, path, segment, purpose, tags).
- `main.py` — request model, `run_*`, route, `TOOL_RUN` (the batch dispatcher), `MCP_TOOLS`.
- `corpus/<name>_pin.json` — one pinned request.
- `scripts/golden.py` — see 1.5.

The register's rule (`docs/BUNDLE-REGISTER.md:10-11` and `:71-72`) says golds are traced by hand before the implementation, and that a gold the implementation "corrects" was a false gold. The harness in 1.5 does the opposite: it stores the implementation.

### 1.3 `POST /api/v1/agent/propose` (the door)

`main.py:2167-2170` is `POST /api/v1/agent/propose`. It calls `run_agent_propose`, which calls `proposekit.propose` at `main.py:2154-2157`. `proposekit.py:25-92` checks shape only: snake_case name (`NAME_RE` at `:14`), purpose length 20..140 (`:31-35`), 1..10 objects that each have `input` and `expected` dicts (`:36-44`), `why` capped at 300 (`:45-47`), `source` capped at 200 (`:48-49`). `as_of` is stored (`:97-98`) and is not length-capped. An optional EIP-55 account is checked at `:51-69`. It then scores the purpose against `routing.TABLE`. Verdicts are `DUPLICATE-OF`, `SUSPECT-DUPLICATE` (score ≥ 8 and ≥ 2 matched tags, `:12-13` and `:75-90`), or `ELIGIBLE`.

It does not run the examples. It does not compare `expected` to a source. `stored` is false (`proposekit.py:125`). `next_steps` (`:117-120`) tell the caller to commit the blob verbatim as `docs/proposals/<name>.json`. Shipping is a later human commit, which is path 1.1.

`docs/LOOP.md:18-30` states the bar the door was meant to enforce: golds hand-traced from primary sources, recomputed against an independent oracle, the test following the oracle. `proposekit.py` does not implement that bar. `intake.py` is a different surface (the intent card). It does not admit tools.

`VERDICTS.md` records door verdicts that were then shipped by commit (for example `semver_satisfies` from a scout artifact, bundle 148, commit `bb6441b` in that register row). The door's `expected` objects travelled with the blob.

### 1.4 Recipes

Recipes are transforms composed in process. `main.py:8384` is `RECIPE_SPECS` (name, description, input schema). `main.py:9765-9780` serves `GET /recipes` and `GET /api/v1/recipes` from that list. `main.py:17220-17224` appends any recipe missing from `MCP_TOOLS`. Routes are ordinary `@app.post` handlers (the block from `main.py:6641` and `main.py:7501`).

On this commit, 16 `TABLE` rows have a name starting with `recipe_` (and `RECIPE_SPECS` has 16 entries). The audit's "16 recipes" is the 2026-12-04 scope. **non prouvé** that the two sets are the same sixteen.

There is no separate recipe service. A recipe enters by the same push as a transform. `docs/BUNDLE-REGISTER.md:77-78` says this file is also for a sister cron agent. No cron script in the repository proposes or merges recipes. The cron as code is **non prouvé** here. What is in the tree is the instruction that a second agent commits, and the `VERDICTS.md` rows that cite "relevé scout" golds copied into a proposal (the `semver_satisfies` row points at scout artifact sha `23939559`).

### 1.5 The pin that records the handler

`scripts/golden.py:35-45` posts every `corpus/*.json` to the in-process app and stores `status:sha256(response)`. `write` (`:68-116`) overwrites the three pin files: `:68-70` writes `golden.json`, `:71-101` writes `integrity.json`, and `:102-110` writes `static/agent_examples.json` (the `write_text` call is at `:110`). The comment at `golden.py:102-104` says the site's examples cannot lie because they are the build's own stdout. A bug and its pin move together. The file was born with the product: `8be62ea` (2026-11-22).

`scripts/build_catalogue_examples.py:1-5` captures one example per transform by calling the live handlers. `tests/test_catalogue_examples.py:54-62` fails when the stored body differs from a fresh call. PR #5 (`85f4932`) committed that capture. The test is green whenever the handler is stable, including when the handler is wrong.

`catalogue_examples.py:15-35` leaves 17 names without an example because `origin/fix2-money` (`b347312`) changes them and is not in master. Merge-base of that branch and master is `9d57bbb` (ancestor check of `b347312` against `85f4932` is false). The 17 names:

`money_basispoints`, `money_vatnetgross`, `money_prorate`, `money_aging`, `money_split`, `money_split_basket`, `money_settle`, `money_interest`, `math_calc`, `money_flight_comp`, `num_fx`, `weighted_mean_exact`, `fx_cross_named_direction`, `euro_legacy_convert`, `formula_catalog`, `num_human`, `rounded_figure_consistency`.

### 1.6 What runs in CI

`.github/workflows/catalogue-examples.yml` runs on every push and every pull request, on `python-version: "3.13"`, and executes only `tests/test_catalogue_examples.py`. That is the self-compare in 1.5. It is not a required status check (rulesets empty; history of direct pushes). It does not run the suite, the golden harness, or a source oracle.

## 2. Root causes

Each pattern is a missing check at path 1.1. Counts are of names this tree supports. Where the audit's 74 cannot be matched name-by-name, the gap is marked.

### 2.1 Expected value copied from the module, then re-pinned

**Missing check:** an expected value must be a quote or an exact calculation from a named source, computed without calling the transform. `scripts/golden.py write` and `scripts/build_catalogue_examples.py` are the opposite check.

**Admission:** `8be62ea` (harness born), then every bundle commit that regenerated pins. Examples on master after the audit: `38104201` ("golden 522 regenere"), `7d3c7fc` and `8fec3f7` (regen after a revert), `c67d17e` ("re-pin golden"), `03def62`, and `85f4932` (catalogue examples taken from the handlers). The public replay file `integrity.json` is produced by the same write (`golden.py:71-101`), so a third party who replays production is checking the pin, not the law.

**Also inside the repair branch.** `origin/fix2-money` repeatedly sets results back to master bytes when no ruling names the value: `65ddacf` ("200 du maitre rétablis là ou aucune décision ne couvre"), `b43efd8`, `c18e98b`, `99a2fd6`, `d77234f` (7 pins returned to the bytes of `9d57bbb`). The missing check is the same one: silence of the source was filled with the handler.

**Transforms:** every name that has a `corpus/*.json` pin (the harness walks the whole directory) and every name in `docs/launch/examples.json` except the 17 pending. That is the catalogue, not a subset. The 17 pending are the ones someone refused to re-pin because a later branch disagrees. They are not independently oracled either.

The audit count this pattern would have touched: all 74, if each FAIL was a wrong value that a self-pin would have blessed. **non prouvé** that every one of the 74 was a pinned golden rather than an untested input. The mechanism covers every pinned tool.

### 2.2 No source-cited vector

**Missing check:** the source-first rule in section 4. `docs/LOOP.md:27-30` already states it. Nothing in CI reads it.

`docs/launch/INVENTORY.md:272` (measured on `9d57bbb`, before PR #5 added example text) counts source cited y: 55 / n: 202, out of 257 transforms. The row for `cvss_base_score` (`:185`, and the missing-source list at `:449`) is n. Gate's recount with PR #5's `CITE` regex on purpose, MCP description, and example response is 56 cited / 201 uncited. The one name in the difference is `cvss_base_score`: the regex's `\bCVSS:4\.0` matches the vector-field schema text at `main.py:16709` (`CVSS:4.0/AV:N/...`), which the inventory did not count as a citation. No other name differs. The exact uncited count under that regex is 201; the inventory's count is 202; the gap is that one name.

PR #5 attaches a citation only from the response, the purpose, or the MCP description (`scripts/build_catalogue_examples.py:122-132`, `_source_for`). `_index_code` (`:88-119`) stores a kit citation in `CODE_INDEX` (`:315`). Nothing reads `CODE_INDEX` (it is assigned there and cleared at `:377`), so a kit line never becomes the published source. That harvest does not create an oracle.

**Judge transform.** `rounded_figure_consistency` was admitted in `9ac36fb` (bundle 160, "10 golds RE-TRACES MAISON"). It is one of the 17 that `fix2-money` still changes. The audit shard that included this judge had no vector that was a quoted rounding identity from a cited standard, independent of `roundkit.py`.

**Calendar and civil dates** were hand-rolled, then found wrong at `38104201`, then repaired on `fix2-cal` / `fix2-calrec` and pushed as `4942146`. Named in those commits and in `tests/test_recheck_cal.py` and `tests/test_recheck_cal_r4.py`: `date_calc`, `date_window`, `date_tz`, `cron_next` / `cron_validate`, `date_edtf_interval`, `ics_validate` / `ics_parse`, `csv_types` (datetime), `recurrkit` (April 31), `shop_return_deadline` (Dell and Apple FR, `returndeadkit.py`), `pdf` CreationDate, `marc008` (earlier, inside `38104201`). Introducing commit of the date engine is the product birth `8be62ea` (`dates.py` added there). Later bundles added EDTF, ICS, shop deadlines, and MARC on top of the same hole.

**Recipes and delivery** repaired on `fix2-rec`, merged by `4942146`. Named in `tests/test_recheck_live.py` and the rec commits: `caip` / chain id, `net_ip`, `recipe_invoice` (half-even where the till rule is half-up; negative `due_days`), `recipe_payment_run` (sign of the invoice), `recipe_clean_json` through the pipeline (missing `style` raised `AttributeError`). Delivery-layer caps and a 504 middleware were added and then reverted by `93773e4` ("revert 413 streamed-body cap + 504 timeout middleware to master").

**Kits** repaired on `fix2-kits`, pushed as `9d57bbb`. Named in the commit subjects and `tests/test_recheck_kits_*.py`: `path_normalize`, `json_patch`, `html_text`, `validate_url`, `redact`, `text_chunk`, `id_uuid`, `semver_sort`, `json_map`, `file_identify`, `text_punycode`, `pdf_provenance`, `intent_check`, `check_redlines`, `check_allowlist`, `gzip_roundtrip`, `agent_failchan`, `agent_contexttax`, `agent_costdiff`, `agent_mcplist`, `eth_selector`, `food_poultry`, `pkg_name`, `id_ulid`.

Those three lots are the names git will support after `38104201`. They are not a claim that the sum is 74. The 74-name roster remains **non prouvé** in-repo. Open PRs #1–#3 name an earlier, smaller set (`date_calc`, `cron_next`, `date_relative`, `date_edtf_interval`, `marc008`, Decimal-past-28, CUSIP, `euro_legacy`, `number_spell`, abi, base64, semver, provenance, slug, ReDoS) against base `ba569399`, which is before `38104201`. Some of that set was already rewritten inside `38104201` ("45 tests de preuve"). The 74 are what remained at `38104201`.

**Still open:** the 17 names in section 1.5. `seat_allocation` is also edited on `fix2-money` and is not in the 17; its example on master is the current handler (`docs/launch/INVENTORY.md:284`).

### 2.3 No malformed or extreme input, so a 500 or a hang ships

**Missing check:** a property test — hostile and huge inputs, status must be 400 or a documented 2xx, and the call must return before a fixed deadline.

`main.py:544-563` handles `RequestValidationError` and `StarletteHTTPException` only. There is no handler for a bare exception. An exception that is not the kit's named error becomes the server's plain-text 500. A JSON 500 envelope was tried on a repair branch and reverted (`46e3180` on the rec/kits history: money tools match master's plain-text 500 again).

`run_money_split` (`main.py:3264-3274`) catches `money.MoneyError` only. `money.money_split` (`money.py:275-294`) quantizes and then `format(amt, "f")`. An exponent the Decimal context cannot render is not a `MoneyError`. `fix2-money` records master returning 500 on a positive extreme (`1e999999999` class) and attempting a billion-character echo on a tiny exponent (`99a2fd6`, `a2b9ce7`). Section 3 has the request.

`seat_allocation` (`seatskit.py:51-53`) rejects non-positive `seats` and has no upper bound. `seatskit.py:83-84` builds one candidate per seat per list. `fix2-money` commit `a9e0f89` records a timeout on that shape. The bound exists only on the unmerged branch.

`context.regex_test` (`context.py:208-238`) caps text at 65536 characters and refuses two syntactic shapes, then runs `re.search` with no deadline. The comment says the guard is not a linear-time proof. `redlines.py:18-22` and `:172-174` removed the wall-clock timeout on purpose (a clock made a busy machine disagree with an idle one). The syntactic substitute is the same incomplete guard.

The 504 middleware that would have cut a long call was reverted (`93773e4`).

### 2.4 No required CI, and the one workflow certifies the bug

**Missing check:** branch protection, required status checks, no direct push. See section 1.1 and 1.6.

This pattern did not by itself compute a wrong number. It is why patterns 2.1–2.3 reached `master`. Count of commits that bypassed a pull request: 547 (548 minus the squash `85f4932`). The four git merge commits are all local merges; the PR #5 commit is a squash and is not one of them.

### 2.5 Python-version-dependent bytes

**Missing check:** pin the interpreter patch and the dependency hashes; generate pins on that interpreter; fail if the pin was written on another.

`Dockerfile:4` is `python:3.13-slim` (floating 3.13 tag, not a digest). The workflow pins `"3.13"` the same way. `requirements.txt` uses minimum versions, not hashes. `fix3-money` (`d1cb377`) says the crash bound they probed is the one of production runtime 3.13.12, not a constant in the source.

`chart.py:1-4` promises the same request yields the same bytes. `chart.py:305-306` writes a PNG with matplotlib. The golden hash is the hash of the JSON that contains that PNG's sha256 (`golden.py:45`). A different FreeType, libpng, or Python changes the pin. Corpus requests: `corpus/chart_bar_series.json`, `corpus/chart_pie_csv.json`. Gate measured the drift on Python 3.13.5: `golden.py check` prints `DRIFT: chart_bar_series, chart_pie_csv`. The mechanism is in the pin design.

`rates.py:67` performs an HTTP GET inside a transform. A network body cannot be a deterministic pin. That is a separate dependence (network, not Python).

### 2.6 Door, recipes, and scout accept a contract that was never executed

**Missing check:** before `ELIGIBLE`, run the proposed `expected` against the source oracle (section 4), not against the future implementation.

`proposekit.py:36-44` requires the keys `input` and `expected` and never evaluates them. Scout text is not a program in this repo (**non prouvé** as a cron). The admission that is proven is a person committing `docs/proposals/*.json` and then a bundle. `docs/proposals/semver_satisfies.json` records golds "repris verbatim" from a scout artifact. `rounded_figure_consistency` golds were retraced in-house at `9ac36fb` and still sit in the unmerged money set.

Recipe handlers call other handlers (`main.py:9694` onward, `_recipe_clean_json`). A wrong brick becomes a wrong recipe with no second oracle. `recipe_invoice` half-even versus half-up is the specimen in `tests/test_recheck_live.py:38-45`, fixed only after it had shipped, in the rec lot.

## 3. HTTP 500 and hangs

The rail totals (671 and 13) are Vince's, 2026-12-09, on master. They are not re-summed here. The groups are the code paths that produce those symptoms. Which of the 671 fall in which group is **non prouvé** without the sample log.

There is no request deadline on master (`93773e4` removed the 504 middleware). Uvicorn's default behaviour for an uncaught exception is HTTP 500 with a plain body, because `main.py` has no generic exception handler.

### 3.1 Uncaught exception in the kit (input the named error type does not cover)

`POST /api/v1/money/split`

```json
{"total": "1e999999999", "participants": ["a", "b"]}
```

`main.py:3269-3274` lets anything other than `MoneyError` escape. `money.py:275-280` quantizes that total toward cents; `money.py:294` formats it with `"f"`. `fix2-money` records this class as master HTTP 500, and the tiny-exponent twin (`1e-999999999`) as an enormous 200 body. Sibling: `POST /api/v1/money/split-basket` with `total_charged` set the same way (`main.py:3294-3306`, same catch).

`math_calc` used to 500 from 31 digits. The comment is still at `main.py:5727` and `main.py:17109`. `calckit.py:144-154` now raises `CalcError`, and `main.py:3682-3684` turns that into a 400. That particular 500 is closed on master. The comment in the ERC-20 description was not updated. Other kits that catch only their own error class remain in group 3.1.

### 3.2 Validation that never runs, so a later operation throws

Pydantic rejects a wrong JSON type before the handler, and many `run_*` functions catch `Exception` from the model and return 400. The hole is a value that is the right JSON type and still illegal for the arithmetic: an exponent, a `seats` count, a date the hand-rolled parser does not refuse.

`POST /api/v1/vote/seats` with a huge `seats` is the hang form of the same hole (3.3). A `seats` value that passes `seatskit.py:51` and then overflows while building `cand` is the 500 form. The split between "exception" and "never returns" depends on the size. **non prouvé** where the rail's 13 sit on that curve.

`recipe_clean_json` with `style` omitted, called through `POST /api/v1/pipeline`, used to raise `AttributeError` (500). That case is now a test (`tests/test_recheck_live.py:73-80`) and is fixed on master. It is the specimen of this group, already closed, which shows the group was real in production before `4942146`.

### 3.3 No deadline (hang)

1. Seats. `POST /api/v1/vote/seats` with `method` `dhondt`, `seats` `10000000`, and two vote keys. `seatskit.py:83-84` allocates `seats` candidates per list, then sorts them (`:85`). No cap on master. `a9e0f89` on `fix2-money` calls this a recorded timeout.

2. Regex that passes the syntactic guard. `POST /api/v1/regex/test` with a pattern the two detectors in `context.py:216-221` do not recognize, and a `text` up to 65536 characters that forces backtracking. `redlines` (`POST` the check-redlines route) does the same search and states that it will not use a clock (`redlines.py:172-174`). A pattern the detectors miss does not return until the match engine finishes.

3. Formatting a tiny Decimal as a fixed-point string (`money.py:294`) can run for as long as the digit string is large. The money branch calls that echo "billion-char". That is a hang that may eventually 500 on memory. Same request family as 3.1, opposite exponent.

`pdftext.py:59` loops on `find` and breaks when the marker is absent. It is not an open hang. `rates.py:67` can wait on the network up to its 10 second timeout; that wait is bounded.

The 13 rail hangs are **non prouvé** as an assignment onto (1) (2) (3). Those three are the unbounded spots on master after the 504 middleware was removed.

## 4. The gate ("le juge")

Text only. The gate is a deterministic checker with a frozen body. It is not a model, and it is not `scripts/golden.py`.

Source-first rule: every expected value is a quote, or an arithmetic line that starts from a quote, from the authoritative source. Where the source does not say, the vector says `silent` and the gate must not invent a number. A handler output is never a source. A previous pin is never a source. Master bytes are never a source.

### 4.1 Determinism

Same transform, same inputs, same gate version → the same verdict bytes, on any machine.

The gate contains no model call, no random choice, no clock read, no locale, no network, and no read of the system time zone. The property deadline is not a wall-clock read: it is a deterministic budget (for example a fixed operation/step count or a fixed input-size bound checked before execution), so a busy and an idle runner give the same verdict. Fuzzing uses a fixed seed stored in the vector file. The interpreter is the production image, pinned by digest to the 3.13 patch mechacut.studio runs (Vince: 3.13; `fix3-money` probed 3.13.12 — the digest is the pin, the tag `3.13-slim` is not). Dependency versions are hashes, not `>=` ranges.

Verification: the CI job runs the gate twice in two clean directories and compares the sha256 of the verdict file. A third run on a second runner repeats the hash. A mismatch is a failed check, even if every verdict says `ACCEPT`.

### 4.2 Verdict format

One JSON object per transform per run. UTF-8, keys sorted, separators `(',', ':')`. The file hash is the determinism check.

Fields:

| field | meaning |
|---|---|
| `verdict` | `ACCEPT` or `REFUSE` |
| `gate_version` | sha256 of the gate files listed in 4.5 (mechanism 1) |
| `transform` | catalogue name |
| `segment` | one of the 13 packs |
| `check` | `segment_accept` , `segment_reject` , `oracle_vector` , `property_status` , `property_deadline` , `pin_source` , `python_pin` |
| `vector_id` | stable id, `<segment>/<transform>/<slug>` |
| `input` | the request, no commentary |
| `expected` | the source value, or `{"class":"refuse"}` when the source requires a refusal |
| `actual` | the handler's status and the fields the vector names |
| `source.citation` | the document and the section |
| `source.quote` | the sentence or the arithmetic, short enough to re-read |
| `source.silent_on` | list of decisions the source does not make (empty when it speaks) |
| `reason_code` | stable token |
| `reason_human` | one sentence a person can read, naming the check, the vector, and the source |

`ACCEPT` uses the same fields. `expected` equals `actual` on the fields the vector names. Fields the source is silent on are absent from both, so they cannot "match" by accident.

Worked `REFUSE` (format specimen). The oracle is the Gregorian rule used by ISO 8601: a year divisible by 100 is not a leap year unless it is divisible by 400. 1900 is not a leap year, so 1900-02-29 is not a date. 2000-02-29 is a date. The transform is `date_parse` and the input is `{"text":"1900-02-29"}` (`date_calc` requires `base` and `op`, so that body is not this vector). Gate measured the live handler: that call is HTTP 400. `actual` below is not that live body. It is the candidate a self-pin would store if a lenient parser had accepted the day. The gate emits this object whenever `actual` disagrees with the rule. The block below is pretty-printed so a person can read it. A conformant verdict file is the same object re-serialized with sorted keys and separators `(',', ':')`, and with the real `gate_version` in place of the placeholder.

```json
{
  "actual": {"status": 200, "valid": true},
  "check": "oracle_vector",
  "expected": {"class": "refuse", "valid": false},
  "gate_version": "<sha256 of the frozen gate files>",
  "input": {"text": "1900-02-29"},
  "reason_code": "not_a_gregorian_date",
  "reason_human": "REFUSE oracle_vector: date parse of 1900-02-29: oracle vector dates/date_parse/1900-02-29 expects a refusal because a year divisible by 100 and not by 400 is not a leap year (Gregorian rule, ISO 8601 calendar). The candidate marked the day valid.",
  "segment": "dates",
  "source": {
    "citation": "Gregorian calendar rule, as adopted by ISO 8601",
    "quote": "A year divisible by 100 is a leap year only when it is also divisible by 400. 1900 is not; 2000 is. 1900-02-29 is not a date.",
    "silent_on": ["the wording of the error string"]
  },
  "transform": "date_parse",
  "vector_id": "dates/date_parse/1900-02-29",
  "verdict": "REFUSE"
}
```

The error wording is `silent_on` on purpose. The gate checks the class (refused, not a date). It does not pin a sentence the standard never wrote. A second independent control for this vector is `datetime.date(1900, 2, 29)` raising `ValueError` on the pinned interpreter. That control is not the source. It is the second green.

### 4.3 Acceptance by example, one pair per segment

These pairs live in `docs/gate/segments/<segment>.json` (proposed path; not created by this research). Each file is a gate input, covered by the freeze in 4.6.

How the gate uses them: every new or changed transform in that segment must pass the segment's accept vector and the segment's reject vector before its own extra vectors are considered. A change to a vector is a gate change (4.6), not a transform change. A transform whose source is silent on the value has no numeric accept vector. It may ship only with `source.silent_on` naming the hole, and it may not gain a golden.

The thirteen segments are `routing.py:20-21`. Design and extract each have one accepted example and one rejected example, and each example cites its source.

**core** — `validate_json`. Source for the parse step: RFC 8259 §2 (a JSON text is a serialized value). Accept: `{"payload": {}, "schema": {}}` → `{"valid":true}` (RFC 8259 §2: `{}` is a JSON text). Reject: a request body that is not a JSON text (empty body) → HTTP 400, refused before the handler; `validate_json` itself takes already-parsed JSON and cannot receive an empty text. Schema dialect beyond the parse is **silent** in the inventory (no draft named). The gate does not pin a schema error string until a draft is cited. A body `{"payload": ""}` is not this reject: the handler returns 200 `{"valid":true}` because the payload is already a JSON string.

**repair** — `json_patch`. Source: RFC 6902 Appendix A, the add-member example, and RFC 6901 §4 (array index, no leading zeros). Accept: document `{"foo":"bar"}`, patch `[{"op":"add","path":"/baz","value":"qux"}]` → JSON-equal to `{"baz":"qux","foo":"bar"}` (the RFC does not fix key order; the live bytes are `{"foo":"bar","baz":"qux"}`, and the gate compares parsed equality, not those bytes). Reject: document `["a","b"]`, patch `[{"op":"add","path":"/01","value":"x"}]` — an array index with a leading zero (RFC 6901 §4). On an object document `/01` is a legal member name and must not be refused. The error sentence is **silent**; the class is "refused". Live on master: the object case is 200 and adds `"01"`; the array case is 400 `invalid array index: 01`.

**code** — `semver_satisfies`. semver.org 2.0.0 defines precedence (§11) and the `X.Y.Z` grammar (§2). It is **silent** on caret ranges. The tool's purpose claims caret ranges (`routing.py:888-889`), whose grammar is the node-semver range specification: `^1.2.3` means `>=1.2.3 <2.0.0` for a major ≥ 1. Accept: version `1.2.3`, range `^1.2.3` → satisfies. Reject: version `2.0.0`, same range → does not satisfy. A second reject: version text `1.0` is not a semantic version (semver.org §2).

**dates** — Gregorian / ISO 8601, transform `date_parse`. Accept: `2000-02-29` is a date (divisible by 400). Reject: `{"text":"1900-02-29"}` is not (the worked verdict above). `crontab` names in the wrong field are the time-segment reject; they also protect `cron_*`, which the table files under `dates` (`routing.py:113`, `cron_next` is segment `dates`). The cron pair is filed under `dates` for that reason. Accept: `0 0 1 1 *` denotes minute 0, hour 0, day-of-month 1, month 1, any weekday (crontab(5) field order) — 00:00 on 1 January. "Next fire after T" exclusivity is **silent** in crontab(5); the gate does not pin a timestamp until the tool's contract states exclusive-after in its own cited note. Reject: `0 0 * * January` (a month name in the weekday field).

**numbers** — `euro_legacy_convert`. Source: Council Regulation (EC) No 2866/98, Article 1, French franc rate 6.55957 per euro, irrevocably fixed. The transform takes `amount` and `from`. It has no rate field. Accept: `{"amount":"6.55957","from":"FRF"}` → 1 euro exactly (`6.55957 / 6.55957 = 1`), no rounding step (`eur_exact` `"1"`, `eur_rounded` `"1.00"`, rate 6.55957). Reject: `{"amount":"6.55957","from":"XEU"}` (a currency outside the closed Regulation 2866/98 table) → named refusal, no quotient. Measured on master: HTTP 400, `'XEU' is not in the CLOSED table of irrevocably fixed EU conversion rates`. Article 1 is **silent** on the error sentence; the gate requires that named refusal and forbids a quotient. Zero is not a refusal: `0 / 6.55957 = 0` euro, and the regulation does not forbid a zero amount.

**identity** — `hash_digest`. Source: FIPS 180-4, SHA-256 of the three-byte string `abc` (the standard's published example). Accept: algorithm `sha256`, message `abc` → `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`. Reject: algorithm `sha256`, message `abc`, a result equal to the MD5 of `abc`. Wrong algorithm family is a refusal of the vector, not a second valid digest.

**checks** — `id_checkdigit`, ISBN-13. Source: ISO 2108 check digit, weights alternating 1 and 3, check = `(10 − (sum mod 10)) mod 10`. For the body `978030640615`: `9+21+8+0+3+0+6+12+0+18+1+15 = 93`, `93 mod 10 = 3`, check digit 7. Accept: `9780306406157` valid. Reject: `9780306406158` invalid.

**text** — Unicode Standard Annex #15 (Unicode Normalization Forms). The name "Unicode Standard Annex #15" is not on master; this citation is new. Accept, for a transform that claims NFC: `U+0065 U+0301` → `U+00E9`. Reject: the same transform, claiming NFC, mapping `U+FB01` (LATIN SMALL LIGATURE FI) to `U+0066 U+0069`. That mapping is a compatibility decomposition (NFKC), not NFC; NFC leaves U+FB01 unchanged. (`U+212B` ANGSTROM SIGN has a canonical decomposition to `U+00C5`, so NFC of U+212B is U+00C5 and is not this reject.) `text_fold_report` (`routing.py:290`, segment `text`) does not cite UAX #15. Its accent table is **silent**. The gate refuses a numeric pin for it until the table is quoted. Copying today's fold output is the rejected example for that tool.

**design** — `color_palette` (`routing.py:1127`). Accept: `{"color":"#ff0000","scheme":"complementary"}` → a swatch `#00ffff`.

CIE e-ILV 17-23-013, https://cie.co.at/eilvterm/17-23-013 : "two colour stimuli for which it is possible to reproduce the tristimulus values of a specified achromatic stimulus by a suitable additive mixture of these two stimuli". 17-23-009, https://cie.co.at/eilvterm/17-23-009 : "stimulus that, under the prevailing conditions of adaptation, gives rise to an achromatic colour". 17-23-030, https://cie.co.at/eilvterm/17-23-030 : "stimulation that combines on the retina the actions of various colour stimuli in such a manner that they cannot be perceived individually". CSS Color Module Level 4 §2, https://www.w3.org/TR/css-color-4/ : "Undoing this gamma encoding produces linear-light values, which are additive." and "the chromaticity of the white point (the color formed by all three primaries at full intensity)". §6.1: "The names resolve to colors in sRGB." The named-colour table row is `white`, `#ffffff`, `255 255 255`. §10.2: "The whitepoint is D65." The transfer function in that document sends `0` to `0` and `1` to `1` (`((1+0.055)/1.055)^2.4 = 1`). §11.2 converts linear-light values to CIE XYZ, and §11.3 gives the matrix from linear-light sRGB to XYZ D65; the same matrix applied to both sides makes the XYZ of the sum equal the XYZ of white. Arithmetic: linear `#ff0000` is `(1,0,0)`, linear `#00ffff` is `(0,1,1)`, and `(1,0,0)+(0,1,1)=(1,1,1)`, which is linear `#ffffff`. The specified achromatic stimulus is that sRGB white. `silent_on`: other proportions and other partners. The pair is not unique: `1×(1,0,0)+2×(0,0.5,0.5)=(1,1,1)`, and the second stimulus is not `#00ffff`.

Reject: `{"color":"#ff8000","scheme":"complementary"}`. The handler returns `swatches` `["#ff8000","#007fff"]` (`checkers.py:444` angles `[0, 180]`, `checkers.py:449` swatches). Linear light (CSS Color 4 §10.2) of `#ff8000` is `(1, 0.2158605001138991637618176474, 0)` and of `#007fff` is `(0, 0.2122307574140550955857369516, 1)`. For `a×(1, 0.2158…, 0) + b×(0, 0.2122…, 1)` to equal the linear sRGB white `(1,1,1)`, the first component forces `a = 1` and the third forces `b = 1`; the second is then `0.4280912575279542593475545990`, not `1`. No proportions work, so no additive mixture of these two stimuli reproduces sRGB white, and `#007fff` is refused as a complementary colour stimulus of `#ff8000`. No opened sentence gives a single replacement hex. This is a handler MISMATCH: the handler's HSL +180 rotation is not the CIE mixture. It is to be fixed in a later code lot.

**extract** — `pdf_provenance`. Source: ISO 32000-1 §7.5.5 (the trailer `/Info` entry is optional) and §14.3.3 (the document information dictionary is the one that entry references). Accept: the PDF whose trailer is `<< /Size 2 /Root 1 0 R >>` and which has no `/Info` key (153 bytes with a final LF, sha256 `91018b3b3f66cc2357b71266d46c830e8e7dafd8c93976d3e0f5534ec1819aad`):

```
%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Count 0 >>
endobj
trailer
<< /Size 2 /Root 1 0 R >>
startxref
0
%%EOF
```

Measured on this tree: `producer` null, `created` null, `info_location` `"none"`. Those three are the expected values. The standard is silent on the token `"none"` and on the other keys the handler also returns (`modified` null, `producer_count` 0, `info_resolution` `"fallback_global_scan"`, `encrypted` false). The gate pins the three named fields and does not pin the rest.

Reject: this PDF (236 bytes, sha256 `a97a655c0eae40117f05df645d4b2a2c20a96beb2a49dabe9969fb502a993770`, final LF):

```
%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Count 0 >>
endobj
3 0 obj
<< /Length 33 >>
stream
/CreationDate (D:19991231235959Z)
endstream
endobj
trailer
<< /Size 4 /Root 1 0 R >>
startxref
0
%%EOF
```

It has no `/Info` key in its trailer and a stream that contains the bytes `/CreationDate (D:19991231235959Z)`. Expected `created` is null. ISO 32000-1 §14.3.3, https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/PDF32000_2008.pdf : "The optional Info entry in the trailer of a PDF file (see 7.5.5, “File Trailer”) shall hold a document information dictionary containing metadata for the document; Table 317 shows its contents." Table 317: "CreationDate date (Optional) The date and time the document was created, in human-readable form (see 7.9.4, “Dates”)." This file has no Info entry, so it has no such CreationDate. `info_location` is not pinned: no opened norm defines that field. The handler today (`pdftext.py:693` `provenance`; no trailer `/Info`, so `:741` sets `fallback_global_scan` and `:748` takes every `/CreationDate` in the file) returns `created` `1999-12-31T23:59:59Z` via `fallback_global_scan`. That is a MISMATCH to be fixed in a later code lot. `2b35bc1` is the commit that records the earlier "last byte wins" behaviour.

**logic** — `seat_allocation`, D'Hondt. Source: the divisor method (quotient `votes / i` for seat index `i` starting at 1; seats go to the greatest quotients). Accept: votes A=100, B=80, C=30, seats=3 → quotients A: 100, 50, 33⅓; B: 80, 40, 26⅔; C: 30, 15, 10. The three greatest are 100 (A), 80 (B), 50 (A) → A 2, B 1, C 0. Reject: votes A=50, B=50, seats=1. Both quotients are 50. The method is **silent** on the tie-break. A response that awards the seat is a `REFUSE`. The expected class is a named tie and no winner.

**time** — `cron_validate` shares the crontab(5) pair filed under `dates` above, because `cron_next` is catalogued in `dates`. Segment `time` still needs its own pair. `ics_validate` is segment `time` in the inventory. Source: RFC 5545, a `VEVENT` `DTEND` must be later than `DTSTART`. Accept: `DTSTART:20260101T000000Z` and `DTEND:20260101T010000Z` → valid interval of one hour. Reject: `DTEND` equal to `DTSTART` → not a positive interval. The exact property-name case rules (capital `Z`, capital `T`) are the ones the rec/cal commits already started to cite; the gate vector quotes the RFC sentence rather than the module.

**web** — `web_cache`. Source: RFC 9111, `max-age` is the freshness lifetime in seconds. Accept: `Cache-Control: max-age=0` → freshness lifetime 0, stale. The JSON field names of this API are **silent** in the RFC; the gate compares the lifetime number and the stale/fresh class. Reject: the same header reported as fresh. Second web fact, `gzip_roundtrip`: RFC 1952 §2.3.1, compression method 8 is deflate. A member with CM ≠ 8 is rejected. The compressed bytes of a given library are **silent** in the RFC (mtime, OS, XFL). The gate pins the inflate identity (bytes out equal bytes in) and does not pin a compressor's framing, except the mtime-zero claim which is the tool's own purpose line (`routing.py:745-746`) and must be cited as a product contract, not as RFC text.

### 4.4 Checks and what each one blocks

| check | where | blocks | which known failures | cost |
|---|---|---|---|---|
| Segment accept + reject pair (4.3) | creation of a transform, and every edit of one | a new tool in a segment that already disagrees with the segment's cited example | the calendar, semver, patch, ISBN, hash, and D'Hondt classes, once the pair exists | one JSON file per segment; low |
| Per-transform oracle vectors, source-first | creation, before the bundle register's step 7 | a wrong value that happens to be stable | the 74, to the extent each had a citable source; the 17 money names; `rounded_figure_consistency` | high: one traced vector per tool; the 201 uncited by the CITE regex (inventory 202, the extra cited name being `cvss_base_score`) stay unpinned rather than fake-pinned |
| `silent_on` required when the source is quiet | creation | a golden written to fill the silence | `fix2-money` commits that copied master bytes (`65ddacf` and its siblings); design hex pins | low, once authors stop running `golden.py write` as the oracle |
| Property: status is never 5xx; deadline is the deterministic budget in 4.1 (a fixed step count or input-size bound checked before execution, not a clock); fuzz seed fixed | creation and merge | the rail class | 671 five-hundreds and 13 hangs, whichever inputs the fuzzer reaches; seats, regex, extreme Decimal are the seeds | medium: the fuzzer is code, the seed list starts from section 3 |
| Pinned Python digest + hashed requirements, pins generated only there | merge | chart and Decimal drift across machines | `chart_bar_series`, `chart_pie_csv` if the drift is the renderer; the 3.13.12 crash bound | medium: lockfile and image digest |
| Golden or catalogue re-pin refused unless the diff cites a new `source.quote` and a gate `ACCEPT` | merge | `85f4932`, `38104201` regen, `c67d17e` | every self-pin | low if the pin script is not the approver |
| Required CI status, no direct push (4.6) | merge | path 1.1 | all of the above reaching master | GitHub settings; the workflow must run the gate, not `test_catalogue_examples.py` alone |
| Propose and recipe intake call the gate on `expected` before `ELIGIBLE` or before a recipe commit | intake | a blob whose examples were never executed | scout-copied golds; `proposekit.py:36-44`; a recipe that wraps a wrong brick | medium: the door gains a read-only gate call; it still stores nothing |
| Production smoke on the image digest, canary, same verdict hash | after deploy | a master that is green on 3.12 and wrong on 3.13 | the chart pins and any 3.13-only 500 | one canary request set, the section 3 seeds plus the 13 segment pairs |

`test_catalogue_examples.py` stays as a drift alarm (the handler changed). It is not an acceptance test. `scripts/golden.py write` stops being a step that can turn red into green.

### 4.5 Freezing the gate

Once a lot in section 5 has two greens, the gate files do not move except by the procedure at the end of this section.

Mechanisms:

1. **Protected paths and CODEOWNERS.** `docs/gate/**`, the gate runner, `.github/workflows/` that invoke it, `Dockerfile`, `requirements.txt` (and any future lockfile) are CODEOWNERS paths. Vince is the only owner. A pull request that touches them needs his review. This blocks an agent, including one that is prompt-injected, from editing the oracle in the same commit as the transform.

2. **Branch protection.** `master` requires a pull request, requires the gate status check, dismisses a stale review, and allows no admin bypass. Direct push, which is how 547 of 548 commits arrived, stops. This blocks a golden re-pin commit pushed from a laptop.

3. **Pinned gate version.** CI hashes the gate files and refuses a verdict file whose `gate_version` is not that hash. Actions are pinned by commit SHA, not by tag. Dependencies are hashed. This blocks a workflow edit that swaps the job for `pytest tests/test_catalogue_examples.py`, and a dependency that changes Decimal or matplotlib.

4. **Oracle changes.** A change to `expected` without a new `source.quote`, or with a quote that does not entail the number, is `REFUSE` of the gate change itself. Vince's review is the second control. This blocks "update the golden to match the fix".

5. **Intake cannot write gate files.** `proposekit` keeps `stored: false`. The recipe portal and any cron commit only under `docs/proposals/` and kit files, never under `docs/gate/` or `.github/`. A server-side check of the commit path list is part of the gate. This blocks a malicious proposal whose blob path is `docs/gate/segments/numbers.json`.

6. **Tamper detection.** The production image bakes the gate hash. The canary recomputes it. A mismatch pages a person and does not promote the deploy. This blocks a built image that is not the reviewed tree.

Intentional change to the gate: its own lot, its own branch, the two independent greens of 4.6, plus the double-run hash and one historical vector that must still `REFUSE` exactly as in 4.2, and Vince's approval. A transform lot may not edit `docs/gate/`.

Threats:

| threat | mechanism that blocks it |
|---|---|
| Malicious proposal via `/agent/propose`, the recipe list, or a cron, aimed at the gate | (5), and (1) if the commit still opens a PR |
| Prompt-injected agent pushing to `master` | (2); the agent can open a PR and cannot satisfy (1) |
| Golden re-pin that hides a bug | (4) and the source-first rule; `golden.py write` is not an approver |
| CI config edit that disables the job | (1) and (3) |
| Dependency poisoning that changes a numeric result | (3), hashed requirements, image digest |
| Admin merging a red check | (2), no bypass |
| Time or locale making two runs disagree | 4.1, the double-run hash |

### 4.6 What "two independent greens" means

Green A and green B do not share an implementation. A is the gate runner. B is a second, smaller program (or a published table such as `datetime`, FIPS example values, or a hand arithmetic log) that recomputes the same vector. Both must accept, or both must refuse with the same `reason_code`. One of them calling the transform under test does not count as the second.

## 5. Lots

Each lot is its own branch. Merge only with the two greens of 4.6 and, once lot 2 has landed, with the freeze. No lot merges by pushing `master`.

1. **Verdict and determinism.** Add the runner and the worked `1900-02-29` vector only. Greens: two runs, identical hash; the specimen in 4.2, re-serialized with sorted keys and separators `(',', ':')` and with the real `gate_version`, matches byte for byte. Product handlers untouched.

2. **Freeze.** CODEOWNERS, branch protection, pinned workflow SHAs, gate-file hash check. Greens: a PR that edits `docs/gate/` without Vince stays blocked; a one-line comment in a kit still runs green A and green B. This lot is GitHub settings plus the files those settings name.

3. **Dates segment, then the cal names.** Vectors for the Gregorian pair, the cron field pair, and the tools named in section 2.2 under calendar. Greens: the gate, and an independent `datetime` / crontab grammar check. This is the lot that would have blocked the `4942146` class before it shipped.

4. **Numbers, including the 17.** Source vectors for Regulation 2866/98 and for each of the 17 whose standard actually speaks. Where it is silent, `silent_on` and no pin. `fix2-money` does not merge on the strength of master-byte equality. Greens: the gate, and a second arithmetic implementation (fractions or a published table). `rounded_figure_consistency` is in this lot because its pending status is the money branch, and because a judge that is wrong blesses other tools.

5. **Property and fuzz.** Seeds from section 3 (money exponents, seats, regex). Status never 5xx. The deadline is the deterministic budget in 4.1 (a fixed step count or a fixed input-size bound checked before execution), not a wall-clock read inside the subprocess. Greens: the fuzzer on the fixed seed, and a replay of the same seed list by a second runner. Python digest pinned here.

6. **Intake.** `ELIGIBLE` only if the gate has `ACCEPT` on the proposal's examples. Recipes run the same vectors as their bricks. Scout artifacts are attachments, not expected values. Greens: a proposal with a self-copied `expected` receives the 4.2-style `REFUSE`; a proposal whose example is the ISBN accept vector can be `ELIGIBLE`. The door still stores nothing.

7. **Production canary.** After deploy of the image digest, the segment pairs and the section 3 seeds run against the canary. Promotion only if the verdict hash matches CI. Greens: canary hash equals CI hash; a deliberately wrong canary (one edited pin) does not promote.

Lot 1 has no product risk. Lots 3 and 4 are where the 74 and the 17 actually get blocked. Lot 5 is where the 671 and the 13 get blocked. Lot 2 is what keeps a later agent from deleting lots 3–5.

## Index of non prouvé

- The 74 names, as a list, are not in the repository. Section 2.2 lists the names the later fix commits and the recheck tests actually contain.
- The partition of 671 fives and 13 hangs across section 3 is not in the repository.
- (resolved) The full suite at `85f4932` is 8 failures, as measured by the Gate control on Python 3.13.5 (named in the opening). The same run measured `DRIFT: chart_bar_series, chart_pie_csv`.
- (resolved) `GET /repos/mechacut/mechacut/branches/master` reports `protected: false`.
- Railway auto-deploy on push is not configured in this tree.
- A sister cron that commits is described in `docs/BUNDLE-REGISTER.md:77-78` and is not a file in the tree. Seven commits are authored `mechahermes`; tying each of them to that cron is **non prouvé**.
- Whether each of the 17 money results is numerically false, or merely unstable under a ruling, was not re-adjudicated. The branch that would change them also contains commits whose stated goal is to copy master bytes back.
