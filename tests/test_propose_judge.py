# -*- coding: utf-8 -*-
"""Chantier 5, lot 5.1 — the door with an executing judge (spec
7681905490 §6, answers 7682956517 and 7688949246).

Functions are named check_* on purpose: the frozen gate workflow lists
test files by path and may not be edited (§1.5), so these behaviours are
collected through the single import line in tests/test_catalogue_examples.py
(the `examples` job), which binds them as test_* names (7688949246).
Each test runs in-process through the ASGI app (TestClient) or the
kit directly — never over the network.
"""
import json

import main
from fastapi.testclient import TestClient

client = TestClient(main.app)

P_MONEY = "cent exact split of a shared bill with closed remainder rules"
ISBN_EX = [{"input": {"value": "9780306406157", "scheme": "isbn13"},
            "expected": {"checksum_valid": True}}]
TIP_EX = [{"input": {"subtotal": "57.30", "tip_rate": 15},
           "expected": {"tip_amount": "8.60", "total": "65.90"}}]
# hand-traced before code: 57.30 x 15% = 8.595, half-up cent round is
# 8.60, total = 57.30 + 8.60 = 65.90 — the tipkit stated rule; primary
# source arithmetic, not handler output.


def _p(body):
    r = client.post("/api/v1/agent/propose", json=body)
    return r.status_code, r.json()


# §6.1 --------------------------------------------------------------------
def check_needs_examples_zero():
    s, b = _p({"name": "zz_judge_zero", "purpose": P_MONEY,
               "examples": []})
    assert s == 200
    assert b["verdict"] == "NEEDS_EXAMPLES"
    assert b["blob"] is None and b["stored"] is False
    assert "gate" not in b
    assert "differences" not in b
    assert any("1..10" in x for x in b["next_steps"])


def check_needs_examples_empty_expected():
    s, b = _p({"name": "zz_judge_empty", "purpose": P_MONEY,
               "examples": [{"input": {"a": 1}, "expected": {}}]})
    assert s == 200 and b["verdict"] == "NEEDS_EXAMPLES"
    assert b["blob"] is None and b["stored"] is False
    assert "gate" not in b


def check_needs_examples_executes_nothing(monkeypatch):
    calls = []
    spy = {k: (lambda a, k=k: calls.append(k)) for k in main.TOOL_RUN}
    monkeypatch.setattr(main, "TOOL_RUN", spy)
    s, b = _p({"name": "zz_judge_spy", "purpose": P_MONEY, "examples": []})
    assert s == 200 and b["verdict"] == "NEEDS_EXAMPLES"
    assert calls == []


# §6.2 --------------------------------------------------------------------
def check_duplicate_by_execution():
    s, b = _p({"name": "zz_gratuity_probe",
               "purpose": "compute the gratuity to add on a restaurant "
                          "subtotal at a given tip rate",
               "examples": TIP_EX})
    assert s == 200
    assert b["verdict"] == "DUPLICATE-OF"
    m0 = b["matches"][0]
    assert m0["tool"] == "money_tip"
    assert all(x["reproduced"] is True for x in m0["agreement"])
    assert b["blob"] is None and "gate" not in b
    assert b["stored"] is False


# §6.3 --------------------------------------------------------------------
def check_same_name_different_behaviour():
    s, b = _p({"name": "money_split", "purpose": P_MONEY,
               "examples": [{"input": {"subtotal": "57.30",
                                       "tip_rate": 15},
                             "expected": {"tip_amount": "9.99"}}]})
    assert s == 200
    assert b["verdict"] == "GATE-REFUSE"   # unbacked gold, gate decides
    cands = {c["tool"]: c for c in b["differences"]["candidates"]}
    c0 = cands["money_split"]
    assert c0["name_in_catalogue"] is True
    # the exact-name tool answers its own 400: key missing -> observed
    # null, named token, still not DUPLICATE-OF
    assert c0["examples"][0]["disagreements"] == [
        {"key": "tip_amount", "expected": "9.99", "observed": None}]
    assert c0["examples"][0]["error_token"] == \
        "tool_error:invalid_input:total"
    # the routed candidate money_tip answers: expected 9.99, observed
    # the tool's real gold 8.60 — the difference is written down
    dis = cands["money_tip"]["examples"][0]["disagreements"]
    assert {"key": "tip_amount", "expected": "9.99",
            "observed": "8.60"} in dis
    assert b["stored"] is False and b["blob"] is None


# §6.4 --------------------------------------------------------------------
def check_suspect_not_reproduced_then_gate():
    s, b = _p({"name": "expense_split_daily", "purpose": "split a "
               "restaurant bill evenly among people",
               "examples": ISBN_EX})
    assert s == 200
    assert b["verdict"] == "ELIGIBLE"      # backed gold, nothing matched
    cands = {c["tool"] for c in b["differences"]["candidates"]}
    assert "money_split" in cands          # the router suspect is named
    assert b["blob"]["name"] == "expense_split_daily"
    assert all(not c["reproduces_all"] for c in b["differences"]
               ["candidates"])


def check_no_candidates_recorded_as_such():
    s, b = _p({"name": "zz_probe_qux_gap", "purpose": "compute pot odds "
               "from bet size and chips already in the pot",
               "examples": ISBN_EX,
               "why": "players hand-calculate odds and models drop "
                      "decimals"})
    assert s == 200 and b["verdict"] == "ELIGIBLE"
    d = b["differences"]
    assert d["candidates"] == [] or all(
        not c["reproduces_all"] for c in d["candidates"])
    if d["candidates"] == []:
        assert d["note"] == "no existing tool was triggered"


# §6.5 --------------------------------------------------------------------
def check_error_and_exception_tokens(monkeypatch):
    def boom(args):
        raise RuntimeError("judge me")
    monkeypatch.setitem(main.TOOL_RUN, "money_tip", boom)
    s, b = _p({"name": "zz_gratuity_probe",
               "purpose": "compute the gratuity to add on a restaurant "
                          "subtotal at a given tip rate",
               "examples": TIP_EX})
    assert s == 200, b            # never a 500 from the door
    c = [c for c in b["differences"]["candidates"]
         if c["tool"] == "money_tip"][0]
    assert c["examples"][0]["error_token"] == \
        "tool_exception:RuntimeError"


def check_http_error_is_a_named_token():
    s, b = _p({"name": "money_split", "purpose": P_MONEY,
               "examples": [{"input": {"bill": "57.30", "pct": 15},
                             "expected": {"tip": "8.60"}}]})
    assert s == 200
    c = b["differences"]["candidates"][0]
    assert c["examples"][0]["error_token"].startswith("tool_error:")
    assert c["examples"][0]["error_token"] == \
        "tool_error:invalid_input:total"


# §6.6 --------------------------------------------------------------------
def check_execution_never_touches_network(monkeypatch):
    def denied(*a, **k):
        raise AssertionError("network attempted from the judge")
    import httpx
    import socket
    # surgical: everything that opens a wire, nothing the in-process
    # ASGI TestClient itself needs (its portal sockets stay real)
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(httpx, "get", denied)
    monkeypatch.setattr(httpx, "post", denied)
    s, b = _p({"name": "money_split", "purpose": P_MONEY,
               "examples": ISBN_EX})
    assert s == 200                      # executed candidates, no socket
    assert b["verdict"] in ("ELIGIBLE", "GATE-REFUSE")


def check_network_tools_are_never_executed(monkeypatch):
    calls = []
    for t in ("integrity_verify", "money_rates"):
        monkeypatch.setitem(main.TOOL_RUN, t,
                            (lambda a, t=t: calls.append(t)))
    s, b = _p({"name": "zz_net_gap_probe",
               "purpose": "verify integrity of fetched manifests and "
                          "pull live fx rates for conversion",
               "examples": ISBN_EX})
    assert s == 200
    assert calls == []
    for c in b["differences"]["candidates"]:
        if c["tool"] in ("integrity_verify", "money_rates"):
            assert c["examples"][0]["reason"] == "network_tool"


# §6.7 --------------------------------------------------------------------
def check_determinism_bytes():
    body = {"name": "zz_gratuity_probe",
            "purpose": "compute the gratuity to add on a restaurant "
                       "subtotal at a given tip rate",
            "examples": TIP_EX}
    r1 = client.post("/api/v1/agent/propose", json=body)
    r2 = client.post("/api/v1/agent/propose", json=body)
    assert r1.content == r2.content
    assert json.loads(r1.content)["sha256"] == \
        json.loads(r2.content)["sha256"]


# §6.8 --------------------------------------------------------------------
def check_recursion_and_recipes_never_executed():
    s, b = _p({"name": "agent_propose", "purpose": P_MONEY,
               "examples": ISBN_EX})
    assert s == 200
    c = [x for x in b["differences"]["candidates"]
         if x["tool"] == "agent_propose"]
    assert c and c[0]["examples"][0]["reason"] == "recursion_guard"
    s, b = _p({"name": "zz_batch_gap", "purpose": "run many payloads of "
               "the same transform in one batch pipeline call",
               "examples": ISBN_EX})
    assert s == 200
    for x in b["differences"]["candidates"]:
        if x["tool"] in ("batch", "pipeline"):
            assert x["examples"][0]["reason"] == "recipe_forbidden"


# §6.9 --------------------------------------------------------------------
def check_stored_false_every_path():
    bodies = [
        {"name": "zz_judge_zero", "purpose": P_MONEY, "examples": []},
        {"name": "zz_gratuity_probe", "purpose": "compute the gratuity "
         "to add on a restaurant subtotal at a given tip rate",
         "examples": TIP_EX},
        {"name": "money_split", "purpose": P_MONEY, "examples": ISBN_EX},
        {"name": "zz_probe_gap2", "purpose": "compute pot odds from bet "
         "size and chips already in the pot", "examples": ISBN_EX},
    ]
    for body in bodies:
        r = client.post("/api/v1/agent/propose", json=body)
        assert r.json()["stored"] is False, body["name"]


# §6.10 -------------------------------------------------------------------
def check_self_copied_still_refused_by_gate():
    fx = json.load(open("docs/gate/intake/checks.json"))["vectors"]
    selfcopy = [x for x in fx if "self-copied" in x["vector_id"]][0]
    s, b = _p(selfcopy["input"])
    assert s == 200
    assert b["verdict"] == "GATE-REFUSE"
    assert b["gate"]["available"] is True
    assert b["blob"] is None
    assert any(l["reason_code"] == "door_answered_a_self_copied_expected"
               or l["verdict"] == "REFUSE" for l in b["gate"]["lines"])
    assert b["stored"] is False
