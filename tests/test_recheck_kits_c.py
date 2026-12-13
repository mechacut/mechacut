# -*- coding: utf-8 -*-
"""Re-check lot KITS-C — oracles independants (traces MAIN), un par FAIL.

Chaque test juge le VRAI contrat (via l'API), jamais le module ; l'attendu
est calcule a la main, pas copie de l'impl.
"""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


# ---------------------------------------------------------- address_parse
def test_c1_address_parse_gb_whole_token():
    # «SW1A 1AA» matche la grammaire GB en ENTIER : _POSTALISH exige un
    # chiffre en tete, donc la table ne devait jamais etre essayee.
    r = client.post("/api/v1/address/parse", json={"text": "SW1A 1AA"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["verdict"] == "PARSED"
    assert b["components"]["country"] == "GB"
    assert b["components"]["postal"] == "SW1A 1AA"
    assert b["components"]["postal_country"] == "GB"


def test_c2_address_parse_nl_full_postal():
    # «1234 AB» : seul \d{4} ?[A-Z]{2} (NL) matche le composant entier ;
    # le prefiltre chiffre coupait en postal «1234» + ligne «AB» (15 pays).
    r = client.post("/api/v1/address/parse", json={"text": "1234 AB"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["verdict"] == "PARSED"
    assert b["components"]["country"] == "NL"
    assert b["components"]["postal"] == "1234 AB"
    assert b["components"]["postal_country"] == "NL"
    assert b["components"]["lines"] == []


# ----------------------------------------------------------- agent_propose
def test_c3_agent_propose_cites_the_really_applied_name_grammar():
    # NAME_RE appliquee = ^[a-z][a-z0-9_]{2,39}$ ; l'erreur citait la
    # grammaire SANS le underscore.
    r = client.post("/api/v1/agent/propose", json={
        "name": "ab",
        "purpose": "p" * 30,
        "examples": [{"input": {"x": 1}, "expected": {"x": 2}}],
    })
    assert r.status_code == 400, r.text
    assert "^[a-z][a-z0-9_]{2,39}$" in str(r.json())


def test_c4_agent_propose_underscore_name_eligible():
    # Un nom snake_case 3..40 est accepte (pas refuse par la grammaire).
    r = client.post("/api/v1/agent/propose", json={
        "name": "zz_probe_toolname",
        "purpose": ("measure the exact conformance of a closed probe name "
                    "against the documented snake_case grammar"),
        # lot 6 §5.6: the frozen accept vector's example backs this
        # path; the 200/verdict assertions below are unchanged.
        "examples": [{"input": {"value": "9780306406157",
                                "scheme": "isbn13"},
                      "expected": {"checksum_valid": True}}],
    })
    assert r.status_code == 200, r.text
    assert r.json()["verdict"] in ("ELIGIBLE", "SUSPECT-DUPLICATE",
                                   "DUPLICATE-OF")


# ---------------------------------------------------- benford_digit_test
def test_c5_benford_nan_min_is_400_not_500():
    r = client.post("/api/v1/stats/benford", json={
        "test": "first_digit", "counts": [1] * 9,
        "min": "NaN", "max": "10"})
    assert r.status_code == 400, r.text


# --------------------------------------------------------- check_agreement
def test_c6_agreement_no_currency_symbol_stripping():
    r = client.post("/api/v1/check/agreement", json={
        "payloads": [{"n": "$100"}, {"n": "100%"}, {"n": 100}]})
    assert r.status_code == 200, r.text
    assert r.json()["agree"] is False


def test_c7_agreement_presence_divergence():
    r = client.post("/api/v1/check/agreement", json={
        "payloads": [{"a": 1}, {"a": 1, "k": "«absent»"}]})
    b = r.json()
    assert b["agree"] is False
    divs = {d["pointer"]: d for d in b["divergences"]}
    assert "/k" in divs and divs["/k"]["kind"] == "presence"


def test_c8_agreement_absent_marker_is_identity_not_string():
    # La meme chaine des deux cotes EST une valeur presente, pas un absent.
    r = client.post("/api/v1/check/agreement", json={
        "payloads": [{"a": "«absent»"}, {"a": "«absent»"}]})
    assert r.json()["agree"] is True


def test_c9_agreement_number_and_string_differ():
    # §4.2.2: "1255.00" is a string, 1255 is a number.
    r = client.post("/api/v1/check/agreement", json={
        "payloads": [{"a": "1255.00"}, {"a": 1255}]})
    body = r.json()
    assert body["agree"] is False
    assert body["divergences"][0]["kind"] == "type"
    r = client.post("/api/v1/check/agreement", json={
        "payloads": [{"a": 1255}, {"a": 1255.0}]})
    assert r.json()["agree"] is True


# ----------------------------------------------------------- eth_abi_decode
def test_c10_ethabi_int8_range_checked():
    # int8 = -128..127 ; un mot 200 (0xc8) n'y est pas.
    r = client.post("/api/v1/eth/abi-decode",
                    json={"types": ["int8"], "data": "0x" + "00" * 31 + "c8"})
    assert r.status_code == 400, r.text


def test_c11_ethabi_address_padding_enforced():
    r = client.post("/api/v1/eth/abi-decode",
                    json={"types": ["address"], "data": "0x" + "01" + "00" * 31})
    assert r.status_code == 400, r.text


def test_c12_ethabi_bytes4_right_padding_enforced():
    r = client.post("/api/v1/eth/abi-decode", json={
        "types": ["bytes4"], "data": "0x" + "aabbccdd" + "01" + "00" * 27})
    assert r.status_code == 400, r.text


def test_c13_ethabi_valid_static_values_still_decode():
    r = client.post("/api/v1/eth/abi-decode", json={
        "types": ["int8", "address"],
        "data": "0x" + "00" * 31 + "7f" + "00" * 12 + "aa" * 20})
    assert r.status_code == 200, r.text
    assert r.json()["values"] == ["127", "0x" + "aa" * 20]


# ------------------------------------------------------------ intent_check
def test_c14_intent_check_empty_list_is_present_not_missing():
    # list_dedupe([]) rend {output:[], removed:0} ; required = cle presente.
    r = client.post("/api/v1/intent/check",
                    json={"tool": "list_dedupe", "args": {"items": []}})
    b = r.json()
    assert b["ok"] is True and b["problems"] == []


def test_c15_intent_check_absent_key_still_missing():
    r = client.post("/api/v1/intent/check",
                    json={"tool": "hash_digest", "args": {}})
    b = r.json()
    assert b["ok"] is False
    assert b["problems"][0]["field"] == "data"


# ------------------------------------------------------------ reshape_json
def test_c16_reshape_bracket_right_after_identifier():
    payload = {"input": {"a": {"b": [{"c": "3.9"}]}},
               "mapping": {"fields": {"n": {"path": "a.b[0].c",
                                            "cast": "int"}}}}
    r = client.post("/api/v1/reshape", json=payload)
    assert r.status_code == 200, r.text
    assert r.json()["output"] == {"n": 3}


def test_c17_reshape_dot_bracket_control_still_works():
    payload = {"input": {"a": {"b": [{"c": "3.9"}]}},
               "mapping": {"fields": {"n": {"path": "a.b.[0].c",
                                            "cast": "int"}}}}
    r = client.post("/api/v1/reshape", json=payload)
    assert r.status_code == 200, r.text
    assert r.json()["output"] == {"n": 3}


# ---------------------------------------------------------- spdx_expression
def test_c18_spdx_plus_on_user_ref_refused():
    # '+' est un operateur, jamais une queue de LicenseRef (Annexe D).
    r = client.post("/api/v1/license/spdx-expression",
                    json={"expression": "LicenseRef-Mine+"})
    assert r.status_code == 400, r.text
    assert "plus_on_user_ref" in str(r.json())


# ---------------------------------------------- rounded_figure_consistency
def test_c19_rounded_percent_change_negative_base_corner():
    # quatre coins de (b-a)/a*100 avec a=[-35,-25] b=[15,25] :
    # -1000/7, -1200/7, -160, -200 -> image [-200, -1000/7], claim = coin.
    r = client.post("/api/v1/num/rounded-consistency", json={
        "claim": "-200", "op": "percent_change",
        "inputs": [{"value": "-30", "step": "10"},
                   {"value": "20", "step": "10"}]})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["verdict"] == "consistent"
    assert b["interval"] == ["-200", "-1000/7"]


def test_c20_rounded_percent_change_positive_control():
    r = client.post("/api/v1/num/rounded-consistency", json={
        "claim": "100", "op": "percent_change",
        "inputs": [{"value": "10", "step": "1"},
                   {"value": "20", "step": "1"}]})
    assert r.status_code == 200, r.text
    assert r.json()["verdict"] == "consistent"
