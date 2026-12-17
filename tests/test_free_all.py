"""lot/free-all — MECHACUT_PAYMENTS_DISABLED. Spec Klicky 7799536070 pt 5:
with the flag set every online tool answers free; with it unset the
payment behaviour of a3e9ca09 is byte-faithful (covered by
test_payments/test_tiers/test_pipeline, re-asserted minimally here)."""
import json
import os

import pytest
from fastapi.testclient import TestClient

import main
import payments
import routing

client = TestClient(main.app)

PAY_TO = "0x1234000000000000000000000000000000000006"
ROWS = [
    {"month": "Jan", "revenue": 1200, "product": "moovicut"},
    {"month": "Feb", "revenue": 1810, "product": "moovicut"},
]
CHART = {"kind": "bar", "x": "month", "y": "revenue", "data": ROWS}
# representative bodies for the other 9 paid routes: the assertion is
# "the paywall never fires" (status != 402); 400s are always free and
# prove the request reached validation, which is the point.
PAID_BODIES = {
    "/api/v1/chart": CHART,
    "/api/v1/csv/join": {"a": [], "b": []},
    "/api/v1/html/text": {"html": "<p>x</p>"},
    "/api/v1/integrity/verify": {"pins": []},
    "/api/v1/money/prorate": {"amount": "1000", "cycle_start": "2018-11-01",
                                    "cycle_end": "2018-11-30",
                                    "service_start": "2018-11-01",
                                    "service_end": "2018-11-18"},
    "/api/v1/reshape": {"data": ROWS, "ops": []},
    "/api/v1/table/pivot": {"data": ROWS},
    "/api/v1/text/apply-diff": {"text": "a", "diff": "u"},
    "/api/v1/text/chunk": {"text": "hello"},
    "/api/v1/text/patch": {"text": "a", "patch": []},
}
CAPPED_BIG = {"payload": {"a": 1, "pad": "x" * 40000}, "schema": {}}


@pytest.fixture
def freeall(monkeypatch):
    monkeypatch.setenv("MECHACUT_PAY_TO", PAY_TO)
    monkeypatch.setenv("MECHACUT_NETWORK", "base-sepolia")
    monkeypatch.setenv("MECHACUT_PAYMENTS_DISABLED", "1")
    monkeypatch.setattr(main, "RATE_LIMIT", 10_000)
    main.HITS.clear()
    payments._seen.clear()
    yield
    main.HITS.clear()


def test_ten_paid_routes_answer_without_402(freeall):
    for path, body in PAID_BODIES.items():
        r = client.post(path, json=body)
        assert r.status_code != 402, (path, r.status_code)
    # the two routes with known-valid payloads must actually WORK
    assert client.post("/api/v1/chart", json=CHART).status_code == 200
    assert client.post("/api/v1/money/prorate",
                       json=PAID_BODIES["/api/v1/money/prorate"]
                       ).status_code == 200


def test_capped_route_over_32k_is_free(freeall):
    r = client.post("/api/v1/validate", json=CAPPED_BIG)
    assert r.status_code != 402, r.text


def test_pipeline_paid_tool_not_refused(freeall):
    steps = [{"tool": "money_prorate", "args": PAID_BODIES["/api/v1/money/prorate"]}]
    r = client.post("/api/v1/pipeline", json={"steps": steps})
    assert r.status_code != 402, r.text
    assert not (isinstance(r.json(), dict)
                and r.json().get("error") == "payment_required"), r.text


def test_tier_free_for_every_served_path(freeall):
    tiers = {routing.tier(p) for p in routing.PATHS.values()}
    assert tiers == {"free"}, sorted(tiers)[:4]
    assert len(routing.TOOL_NAMES) == 263


def test_manifest_has_no_paid_or_cap_tags(freeall):
    r = client.get("/agent/manifest")
    assert r.status_code == 200
    # at this size the manifest renders its dense fold: header says
    # "line=free" and tool lines are `name path` pairs
    lines = [l for l in r.text.splitlines() if l.strip()]
    tool_lines = [l for l in lines if l.split()[-1].startswith("/api/")]
    assert len(tool_lines) == 263, len(tool_lines)
    assert "line=free" in lines[0]
    assert "paid" not in r.text.lower()
    assert " cap" not in r.text


def test_flag_unset_restores_paywall(monkeypatch):
    monkeypatch.setenv("MECHACUT_PAY_TO", PAY_TO)
    monkeypatch.setenv("MECHACUT_NETWORK", "base-sepolia")
    monkeypatch.delenv("MECHACUT_PAYMENTS_DISABLED", raising=False)
    monkeypatch.setattr(main, "RATE_LIMIT", 10_000)
    main.HITS.clear()
    payments._seen.clear()
    r = client.post("/api/v1/chart", json=CHART)
    assert r.status_code == 402          # today's behaviour, unchanged
    assert routing.tier("/api/v1/chart").startswith("paid")


def test_single_payto_no_splitter_when_payments_on(monkeypatch):
    """Klicky 7799590875 reduced bundle91: with payments ON (flag unset),
    every priced route's challenge carries payTo == MECHACUT_PAY_TO —
    no splitter lookup exists in the running code anymore."""
    monkeypatch.setenv("MECHACUT_PAY_TO", PAY_TO)
    monkeypatch.setenv("MECHACUT_NETWORK", "base-sepolia")
    monkeypatch.delenv("MECHACUT_PAYMENTS_DISABLED", raising=False)
    monkeypatch.setattr(main, "RATE_LIMIT", 10_000)
    main.HITS.clear()
    payments._seen.clear()
    assert not hasattr(payments, "pay_to_for")
    assert not hasattr(payments, "splitter_note")
    for path in payments.PRICES:
        r = client.post(path, json={})
        assert r.status_code == 402, (path, r.status_code)
        assert r.json()["accepts"][0]["payTo"] == PAY_TO, path


def test_machine_surfaces_have_no_tier_labels():
    """fix/tier-endpoints (Vince 7811500941): /agent/manifest lines are
    bare name+path (no paid/cap column); the JSON index descriptions
    carry no '(paid)' suffix. Code/flags/comments stay dormant-intact."""
    r = client.get("/agent/manifest")
    assert r.status_code == 200
    lines = [l for l in r.text.splitlines() if l.strip()][1:]
    assert len(lines) == 263, len(lines)
    for l in lines:
        assert not l.endswith(" paid"), l
        assert not l.endswith(" cap"), l
        assert l.split()[-1].startswith("/api/"), l
    j = client.get("/", headers={"Accept": "application/json"})
    assert j.status_code == 200
    assert "(paid)" not in j.text
    assert " paid" not in json.dumps(j.json())


def test_agent_docs_free_only_when_payments_off():
    """fix/agent-docs-freeall (Klicky 7812236840): with the kill-switch
    ON, every agent-facing surface reads free-only — pack SKILLs, SKILL.md,
    the /tools spec, the marketplace listing. With it OFF the pricing text
    returns verbatim (the code is dormant, not deleted)."""
    import routing
    packs = sorted({pk for (_n, _pa, pk, _pu, _t) in routing.TABLE})
    assert len(packs) == 13, len(packs)
    monkey_on = __import__("unittest.mock", fromlist=["mock"]).patch.object(
        payments, "disabled", lambda: True)
    monkey_on.start()
    try:
        for pk in packs:
            r = client.get("/SKILL-%s.md" % pk)
            assert r.status_code == 200
            assert "Tiers:" not in r.text and "x402" not in r.text, pk
            assert "All tools free, keyless." in r.text, pk
        s = client.get("/SKILL.md").text
        assert "paid steps" not in s and "(paid)" not in s
        assert "Every 402 (unpaid" not in s
        tp = client.get("/tools/money_prorate.json").json()
        assert "Paid route" not in json.dumps(tp)
        li = client.get("/agent/listing.txt").text
        for claim in ("PRICING (x402", "paid calls from", "USDC on Base"):
            assert claim not in li, claim
        assert "every endpoint free and keyless" in li
        for u in ("/SKILL-MINI.md", "/openapi.json", "/tools/caip.json"):
            s = client.get(u).text
            for claim in ("x402", "paid pins", "requires_payment",
                          "price_atomic", "paid mirror"):
                assert claim not in s, (u, claim)
        # /integrity.json: claims are gone from how_to_verify and every pin's
        # fields; the receipt NAME json_bigint_x402_pin stays — pin ids are
        # the additions-only history (and the name cites the allowed
        # json_bigint audit, same class as README:127).
        ig = client.get("/integrity.json").json()
        assert "x402" not in ig["how_to_verify"]
        assert "paid pins" not in ig["how_to_verify"]
        for pin in ig["pins"]:
            assert "requires_payment" not in pin and "price_atomic" not in pin
            body = json.dumps({k: v for k, v in pin.items() if k != "name"})
            assert "x402" not in body, pin["name"]
    finally:
        monkey_on.stop()
    # flag OFF: the dormant wording is intact, byte for byte
    monkey_off = __import__("unittest.mock", fromlist=["mock"]).patch.object(
        payments, "disabled", lambda: False)
    monkey_off.start()
    try:
        li_off = client.get("/agent/listing.txt").text
        assert "PRICING (x402 v1, USDC on Base" in li_off
        mp_off = client.get("/tools/money_prorate.json").json()
        assert "Paid route (x402 from first call)." in json.dumps(mp_off)
    finally:
        monkey_off.stop()
