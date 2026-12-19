"""Every published example is recomputed from the live handler.

A mismatch fails the run. Pending money transforms (fix2-money is not
in master) have no example. The agent reminder stays out of the human
catalogue. landing.html and calculator.html stay the bytes recorded
on master 9d57bbb.
"""

import hashlib
import html
import json
from pathlib import Path

from fastapi.testclient import TestClient

import catalogue_examples as cat
import main
import routing
# lot 5.1 (instruction 7688949246): the gate workflow lists test files
# by path and must not be touched (§1.5); this single import line brings
# the executing-judge behaviour tests into THIS module's namespace so
# the `examples` job — one of the four required check names — collects
# and runs them in CI. Functions live in tests/test_propose_judge.py
# named check_* so they are never collected twice. No line below this
# one changes.
from test_propose_judge import (  # noqa: E402
    check_needs_examples_zero as test_needs_examples_zero,
    check_needs_examples_empty_expected as test_needs_examples_empty_expected,
    check_needs_examples_executes_nothing as test_needs_examples_executes_nothing,
    check_duplicate_by_execution as test_duplicate_by_execution,
    check_same_name_different_behaviour as test_same_name_different_behaviour,
    check_suspect_not_reproduced_then_gate as test_suspect_not_reproduced_then_gate,
    check_no_candidates_recorded_as_such as test_no_candidates_recorded_as_such,
    check_error_and_exception_tokens as test_error_and_exception_tokens,
    check_http_error_is_a_named_token as test_http_error_is_a_named_token,
    check_execution_never_touches_network as test_execution_never_touches_network,
    check_network_tools_are_never_executed as test_network_tools_are_never_executed,
    check_determinism_bytes as test_determinism_bytes,
    check_recursion_and_recipes_never_executed as test_recursion_and_recipes_never_executed,
    check_stored_false_every_path as test_stored_false_every_path,
    check_self_copied_still_refused_by_gate as test_self_copied_still_refused_by_gate,
)
# lot 5.2 (instruction 7695060887 §1.3): second and last import block,
# added below the lot 5.1 one — no existing line changes. It brings the
# proposal-store behaviour tests into THIS module's namespace so the
# `examples` job collects them; the functions live in
# tests/test_propose_store.py named check_*, never collected twice.
from test_propose_store import (  # noqa: E402
    check_stores_only_on_accept as test_stores_only_on_accept,
    check_no_store_other_verdicts as test_no_store_other_verdicts,
    check_door_unchanged_and_read_only as test_door_unchanged_and_read_only,
    check_path_check_table as test_path_check_table,
    check_pr_only_never_master as test_pr_only_never_master,
    check_pr_text_has_no_free_text_or_ip as test_pr_text_has_no_free_text_or_ip,
    check_token_fail_closed as test_token_fail_closed,
    check_writer_needs_no_sockets as test_writer_needs_no_sockets,
    check_daily_caps as test_daily_caps,
    check_ip_never_persisted as test_ip_never_persisted,
    check_clock_only_for_arrival as test_clock_only_for_arrival,
    check_record_is_rerunnable as test_record_is_rerunnable,
    check_append_only_idempotent as test_append_only_idempotent,
    check_nothing_written_locally as test_nothing_written_locally,
    check_writer_unreachable_from_tools as test_writer_unreachable_from_tools,
    check_not_cached_and_free as test_not_cached_and_free,
    check_record_path_depth as test_record_path_depth,
)

client = TestClient(main.app)
ROOT = Path(__file__).resolve().parent.parent

# sha256 of the files on master 9d57bbb; re-baked for the C3 redesign
# (12-14): landing/tools/calculator/catalogue restyle, markup contracts kept.
# re-baked lot/free-all (7800871132): brandmark = transparent mark +
# "Mechacut" wordmark; only those lines moved from the 6d48eff pins.
LANDING_SHA = "c570d78a5aeab4313ae11dbcbeda009eed18508deb7c10532e50f6e83e46c373"  # og/twitter card -> og-home-v2.png (Vince order 19/12 via #650)
CALCULATOR_SHA = "5e315722dc90b53285a3ffb804ec9db4a176ab52db6988be3da5c24aad1da2e6"  # OG/Twitter preview meta added (Vince order 19/12 via #650)


def _sha_file(name):
    data = (ROOT / name).read_bytes()
    return hashlib.sha256(data).hexdigest()


def _replay(ex):
    if ex["method"] == "GET":
        return client.get(ex["path"], params=ex.get("query") or None)
    return client.post(ex["path"], json=ex["body"])


def test_landing_and_calculator_unchanged():
    assert _sha_file("static/landing.html") == LANDING_SHA
    assert _sha_file("static/calculator.html") == CALCULATOR_SHA


def test_manifest_instruction_fits_the_budget():
    body = client.get("/agent/manifest").text
    assert "read /tools/<name>.json description and example before every call" in body
    assert "dense fold" in body
    assert len(body.encode("utf-8")) < 10240
    assert len(body.splitlines()) == len(routing.TABLE) + 1
    # the per-call reminder is on each description, not repeated on the
    # folded line (the 10 KiB manifest cannot hold 257 of them)
    assert cat.REMINDER not in body


def test_every_example_matches_live_output():
    examples = cat.load()
    names = [row[0] for row in routing.TABLE]
    assert set(examples) == set(names)
    for name in names:
        ex = examples[name]
        r = _replay(ex)
        assert r.status_code == ex["status"], (name, r.status_code, r.text[:200])
        assert r.content.decode("utf-8") == ex["result"], name


def test_descriptions_carry_the_example_the_source_and_the_reminder():
    examples = cat.load()
    for name, ex in examples.items():
        spec = client.get("/tools/%s.json" % name).json()
        marker = "<<out:%d>>%s" % (len(ex["result"]), ex["result"])
        assert marker in spec["purpose"], name
        assert ex["source"] in spec["purpose"], name
        assert cat.REMINDER in spec["purpose"], name
        assert marker in spec["schema"]["description"], name
        assert cat.REMINDER in spec["schema"]["description"], name


def test_every_route_in_the_table_has_an_example():
    # The guard. No exemption list: a transform ships with its captured
    # example or this job fails. If an example cannot be published,
    # the route must not be in routing.TABLE either.
    examples = cat.load()
    missing = [row[0] for row in routing.TABLE if row[0] not in examples]
    assert not missing, "transforms without a catalogue example: %s" % (
        missing,)


def test_every_example_names_its_official_source():
    import csv
    root = Path(__file__).resolve().parent.parent
    with open(root / "SOURCES_TABLE.tsv", encoding="utf-8", newline="") as fh:
        named = {r["transform"] for r in csv.DictReader(fh, delimiter="\t")
                 if (r.get("short_cite") or "").strip()}
    examples = json.loads(cat.EXAMPLES_PATH.read_text(encoding="utf-8"))["examples"]
    missing = sorted(set(examples) - named)
    assert not missing, "not named in SOURCES_TABLE.tsv: %s" % missing
    bad = sorted(n for n, ex in examples.items()
                 if ex["source_kind"] != "sources_table")
    assert not bad, "example source not taken from SOURCES_TABLE.tsv: %s" % bad


def test_catalogue_shows_examples_without_the_agent_reminder():
    index = client.get("/catalogue").text
    assert html.escape(cat.TIP) in index
    assert cat.REMINDER not in index
    for pack in routing.PACKS:
        assert 'href="/catalogue/%s"' % pack in index
        page = client.get("/catalogue/%s" % pack).text
        assert page.startswith("<!DOCTYPE html>")
        assert html.escape(cat.TIP) in page
        assert cat.REMINDER not in page
        for name, _path, pk, _purpose, _tags in routing.TABLE:
            if pk != pack:
                continue
            assert name in page
            ex = cat.load().get(name)
            assert html.escape(ex["result"]) in page, name
            assert html.escape(ex["source"]) in page, name


def test_unknown_segment_is_404():
    r = client.get("/catalogue/nope")
    assert r.status_code == 404
