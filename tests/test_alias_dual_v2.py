"""Klicky 7946606923 §5 — parameter aliases (expr->expression,
precision->digits, payloads->items) normalized deterministically,
canonical name wins, and loud actionable 400s on missing/unknown params.
§6 — exact+decimal dual output already in the contract: tests pin it
(including sha256 determinism across two calls)."""
import json

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
MATH = "/api/v1/math/calc"
SCI = "/api/v1/mecha/scientific-calc"
BATCH = "/api/v1/batch"


def test_math_alias_expression():
    r = client.post(MATH, json={"expression": "12*12"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert "144" in (str(j.get("decimal", "")) + str(j.get("value", ""))), j


def test_math_alias_precision_and_canonical_wins():
    a = client.post(MATH, json={"expr": "1/3", "precision": 4})
    d = client.post(MATH, json={"expr": "1/3", "digits": 4})
    assert a.status_code == 200, a.text
    assert a.json()["sha256"] == d.json()["sha256"], (a.json(), d.json())
    # donner l'alias ET le nom canonique est LOURDement refuse (400 nomme) :
    # pas de precedence silencieure, pas de double verite.
    both = client.post(MATH, json={"expr": "1/3", "digits": 4,
                                   "precision": 9})
    assert both.status_code == 400, both.text
    assert "precision" in json.dumps(both.json()), both.text


def test_sci_alias_expression_and_digits():
    r = client.post(SCI, json={"expression": "1.6e-19*2", "digits": 20})
    assert r.status_code == 200, r.text
    assert r.json()["decimal"] == "3.2000000000000000000e-19", r.json()


def test_batch_alias_items_and_name():
    r = client.post(BATCH, json={"name": "math_calc",
                                 "items": [{"expr": "1+1"},
                                           {"expr": "2+2"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    results = body.get("results") or body.get("outputs") or []
    assert len(results) == 2, body


def test_400_names_expected_params_when_missing():
    r = client.post(SCI, json={"digits": 4})  # no expr at all
    assert r.status_code == 400, r.text
    body = r.json()
    assert body.get("error") == "invalid_input", body
    flat = json.dumps(body)
    assert "expr" in flat, flat  # the expected parameter is named


def test_unknown_extra_param_is_loud():
    r = client.post(MATH, json={"expr": "1+1", "nonsense_arg": 7})
    assert r.status_code == 400, r.status_code
    assert "nonsense_arg" in json.dumps(r.json()) or \
        "expected" in json.dumps(r.json())


# --------- §5 addendum Klicky: la DISPATCH normalise, pas la porte --------
def test_batch_items_validated_by_helpers():
    # batch passe par run_calc/run_sci avec des dicts bruts: un item au
    # paramètre inconnu est refusé, un item alias est normalisé.
    r = client.post(BATCH, json={
        "tool": "math_calc",
        "payloads": [{"expr": "1+1", "junk": 1},
                     {"expression": "2+2"}]})
    assert r.status_code == 200, r.text
    results = r.json()["results"]
    assert results[0]["ok"] is False, results[0]
    assert results[0]["error"]["error"] == "invalid_input", results[0]
    assert "junk" in json.dumps(results[0]), results[0]
    assert results[1]["ok"] is True, results[1]
    assert results[1]["result"]["value"] == "4", results[1]


def test_batch_level_extra_key_rejected():
    r = client.post(BATCH, json={"tool": "math_calc",
                                 "payloads": [{"expr": "1+1"}],
                                 "bogus_top_key": True})
    assert r.status_code == 400, r.text
    assert "bogus_top_key" in json.dumps(r.json())


def test_decimal_places_zero_is_real_zero():
    # l'ancien `or 20` transformait 0 en 20; le modèle normalise -> 0
    r = client.post(SCI, json={"expr": "2.7", "decimal_places": 0})
    assert r.status_code == 200, r.text
    assert r.json()["decimal"] == "3", r.json()


# ---------------- §6 : double sortie exact + decimal (contrat) ----------
def test_exact_and_decimal_dual_output():
    r = client.post(SCI, json={"expr": "sqrt(2)/2",
                               "decimal_places": 8})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["value"] == "sqrt(2)/2", j          # exact form kept
    assert j["decimal"] == "0.70710678", j      # numeric magnitude
    assert j["exact"] is True and j["sha256"], j


def test_dual_output_sha_deterministic():
    j1 = client.post(SCI, json={"expr": "3/7",
                                "decimal_places": 8}).json()
    j2 = client.post(SCI, json={"expr": "3/7",
                                "decimal_places": 8}).json()
    assert j1["sha256"] == j2["sha256"], (j1, j2)
    assert j1["value"] == "3/7" and j1["decimal"] == "0.42857143", j1
