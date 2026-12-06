# -*- coding: utf-8 -*-
"""Round 4 Lot 4 — regressions K3/K5/K10/N9 + regex pin, oracle-backed.

Goldens traced from Rail 7429814283 (each is a named 400, never a 500, and
the failure names the right field).
"""
import base64 as _b64

import contexttaxkit
import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def _gz(payload_b64, **kw):
    return client.post("/api/v1/gzip/roundtrip",
                       json={"payload_b64": payload_b64, **kw})


PAYLOAD = _b64.b64encode(b"mechacut" * 40).decode()


@pytest.mark.parametrize("bad", [True, False, 1.0, "9"])
def test_k3_http_refuses_nonint_level(bad):
    # K3: the HTTP route must refuse true/false/1.0 (and the string form)
    # the kit already refused them — the wire must not coerce them back.
    r = _gz(PAYLOAD, level=bad)
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_input"


def test_k3_http_accepts_int_levels():
    # 0 (store) and 9 are valid levels, still working after StrictInt.
    assert _gz(PAYLOAD, level=0).status_code == 200
    assert _gz(PAYLOAD, level=9).status_code == 200


TOOL = [{"name": "t", "description": "desc"}]


def test_k10_contexttax_turns_huge_is_named_400():
    r = client.post("/api/v1/agent/context-tax",
                    json={"tools": TOOL, "turns": 10 ** 30 + 1,
                          "input_per_mtok": "2"})
    assert r.status_code == 400
    e = r.json()["errors"][0]
    assert e["field"] == "turns"
    assert "1000000" in e["message"]


def test_k10_costdiff_turns_huge_is_named_400():
    r = client.post("/api/v1/agent/cost-diff",
                    json={"tools_before": TOOL, "tools_after": TOOL,
                          "turns": 10 ** 30 + 1, "input_per_mtok": "2"})
    assert r.status_code == 400
    e = r.json()["errors"][0]
    assert e["field"] == "turns"
    assert "1000000" in e["message"]


def test_k10_normal_turns_still_exact():
    c = contexttaxkit.context_tax(TOOL, turns=3, input_per_mtok="2")
    assert c["per_turn"]["tokens_charged"] == c["token_estimate"] * 3


def test_n9_v7_at_error_names_at():
    r = client.post("/api/v1/id/uuid", json={"op": "v7", "at": -1})
    assert r.status_code == 400
    e = r.json()["errors"][0]
    assert e["field"] == "at"


def test_n9_non_at_error_still_names_op():
    # non-'at' id_uuid errors keep the blanket 'op' (unchanged behaviour).
    r = client.post("/api/v1/id/uuid",
                    json={"op": "v5", "name": "x", "namespace": "bogus"})
    assert r.status_code == 400
    assert r.json()["errors"][0]["field"] == "op"


def test_regex_declared_in_requirements():
    # determinism: the regex package is a first-class dependency, not a
    # tiktoken transitive.
    with open("requirements.txt", encoding="utf-8") as f:
        assert any(line.startswith("regex") for line in f)


# --- P1/P2 (7434549612): no clock, exact-duplicate-only, re2-shaped --------

def _redlines(pat, text="Mr Mrs Mr api"):
    import redlines
    try:
        out = redlines.check_redlines(text, {"forbid_regex": [pat]})
        return ("ok", out["clean"])
    except ValueError as e:
        return ("refuse", str(e))


def test_p1_backreference_is_refused_by_name():
    # (a)\1 is not linear-time and re2 cannot run it -> named 400.
    kind, msg = _redlines(r"(a)\1")
    assert kind == "refuse"
    assert "backreferences" in msg


def test_p1_lookaround_is_refused_by_name():
    kind, msg = _redlines("a(?=b)")
    assert kind == "refuse"
    assert "lookarounds" in msg


def test_p2_prefix_alternatives_are_accepted():
    # (Mr|Mrs)+ and (api|apikey)+_ overlap only as a PREFIX — linear, accepted.
    assert _redlines("(Mr|Mrs)+")[0] == "ok"
    assert _redlines("(api|apikey)+_")[0] == "ok"


def test_p2_exact_duplicate_alternative_still_refused():
    # (?:a|a)+$ is the exponential split — still refused (no prefix involved).
    kind, _ = _redlines("(?:a|a)+$", "a" * 26 + "b")
    assert kind == "refuse"


# --- P7 (7434549612): null required field counts as missing ----------------
def test_p7_intent_check_null_required_field_is_missing():
    # data is a required string on hash_digest; null is not allowed -> missing.
    r = client.post("/api/v1/intent/check",
                    json={"tool": "hash_digest", "args": {"data": None}})
    d = r.json()
    assert r.status_code == 200, d
    assert d["ok"] is False
    assert d["problems"][0]["field"] == "data", d
    assert "missing" in d["problems"][0]["message"], d


def test_p7_intent_check_null_optional_field_is_a_problem():
    # algo is optional, but null is still not its (string) type -> problem.
    r = client.post("/api/v1/intent/check",
                    json={"tool": "hash_digest",
                          "args": {"data": "x", "algo": None}})
    d = r.json()
    assert d["ok"] is False
    assert any(p["field"] == "algo" for p in d["problems"]), d


# --- D6 (7437288879): path_normalize keeps a leading .. -------------------
def test_d6_path_normalize_keeps_leading_dotdot():
    r = client.post("/api/v1/path/normalize", json={"path": "../sibling/a.txt"})
    assert r.json()["path"] == "../sibling/a.txt", r.json()
    r = client.post("/api/v1/path/normalize", json={"path": "/.."})
    assert r.json()["path"] == "/", r.json()
