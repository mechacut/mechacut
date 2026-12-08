# -*- coding: utf-8 -*-
"""Round-3 Lot 2 items B1-B13 + clamp/SKILL, from Gate (7427927014) and
Probe (7428001375). Each case carries an INDEPENDENT oracle: Python int
semantics for the big/negative powers and modulo, a time bound for the
magnitude guards (a hang fails fast), and the served JSON for the contract
item (B12). The two B1/B3 regressions MechaHermes introduced in 447bea12
are pinned so they can never come back.
"""
import time

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def _post(path, body, budget=1.0):
    t0 = time.monotonic()
    r = client.post(path, json=body)
    dt = time.monotonic() - t0
    assert dt < budget, "took %.2fs, expected < %.1fs (hang regression)" % (dt, budget)
    return r.status_code, r.json()


# ------------------------------------------------------------------ B1
def test_b1_num_human_keeps_sign_on_negative_bytes():
    # 447bea12 dropped the sign: -1 -> "1 B", -1024 -> "1 KiB" (7 cases).
    code, body = _post("/api/v1/num/human", {"value": "-1", "kind": "bytes"})
    assert code == 200 and body["human"] == "-1 B", body
    code, body = _post("/api/v1/num/human", {"value": "-1024", "kind": "bytes"})
    assert code == 200 and body["human"] == "-1 KiB", body


# ------------------------------------------------------------------ B2
def test_b2_math_calc_negative_exponent_is_exact():
    # master gave 0.5 / -0.5; 447bea12 500'd on .bit_length() of a float.
    for expr, expected in (("2**-1", "0.5"), ("(-2)**-1", "-0.5")):
        code, body = _post("/api/v1/math/calc", {"expr": expr})
        assert code == 200, (expr, body)
        assert body["value"] == expected, (expr, body)


def test_b2_math_calc_zero_pow_negative_is_clean_400():
    # 0.0**-1 / 0**-1 must be a named 400, never a 500 (master same).
    for expr in ("0.0**-1", "0**-1"):
        code, body = _post("/api/v1/math/calc", {"expr": expr})
        assert code == 400, (expr, body)


# ------------------------------------------------------------------ B3
def test_b3_euro_legacy_zero_huge_exponent_is_zero():
    # 447bea12 hung at Fraction("0E+999999999") ~ 10^999999999 denominators.
    for amt in ("0E+999999999", "0e-999999999"):
        code, body = _post("/api/v1/money/euro-legacy",
                           {"amount": amt, "from": "DEM"})
        assert code == 200, (amt, body)
        assert body["eur_rounded"] == "0.00", (amt, body)


# ------------------------------------------------------------------ B4
def test_b4_math_calc_over_precise_literal_is_refused_not_wrong():
    # Python ground truth: ...890.5 % 1000 == 890.5. A prec=50 Decimal
    # division returned 1234567890.5 (silently wrong, 200). Exact or named
    # 400, never a wrong 200.
    expr = "123456789012345678901234567890123456789012345678901234567890.5 % 1000"
    code, body = _post("/api/v1/math/calc", {"expr": expr})
    assert code == 400, body
    assert "error" in body or "errors" in body, body


# ------------------------------------------------------------------ B5
def test_b5_euro_legacy_locale_forms_follow_master():
    # Gate 7471741055 C: the master parses Decimal(text.replace(",", ".")),
    # so "1,5" and "1_000" compute (200); only double separators refuse.
    for amt in ("1,5", "1_000", "1_0", "1e1_0"):
        code, body = _post("/api/v1/money/euro-legacy",
                           {"amount": amt, "from": "DEM"})
        assert code == 200, (amt, body)
    for amt in ("1,000.50", "1.000,50"):
        code, body = _post("/api/v1/money/euro-legacy",
                           {"amount": amt, "from": "DEM"})
        assert code == 400, (amt, body)


# ------------------------------------------------------------------ B6
def test_b6_roman_ordinal_truncate_like_master():
    # Gate 7473451943 §3: master truncates (roman 3999.9 -> MMMCMXCIX,
    # ordinal 1.5 -> 1st). The domain refusal 1..3999 stays the master's.
    code, body = _post("/api/v1/num/human", {"value": "2.5", "kind": "roman"})
    assert code == 200 and body["human"] == "II", body
    code, body = _post("/api/v1/num/human", {"value": "1.5", "kind": "ordinal"})
    assert code == 200 and body["human"] == "1st", body
    code, body = _post("/api/v1/num/human", {"value": "4000", "kind": "roman"})
    assert code == 400, body


# ------------------------------------------------------------------ B7
def test_b7_money_split_zero_huge_exponent_is_zero():
    code, body = _post("/api/v1/money/split",
                       {"total": "0E+999999999", "participants": ["a", "b"]})
    assert code == 200, body
    assert all(s["share"] == "0.00" for s in body["shares"]), body


# ------------------------------------------------------------------ B8
def test_b8_money_split_negative_sub_cent_unassigned():
    # Gate pt 4 (master shape): -0.005 floors to [-1,-1] cents, leftover
    # int(1.50)=1 handed to the first remainder -> [0.00, -0.01], assigned
    # -0.01, unassigned +0.005 so assigned + unassigned == total.
    code, body = _post("/api/v1/money/split",
                       {"total": "-0.005", "participants": ["a", "b"]})
    assert code == 200, body
    assert [s["share"] for s in body["shares"]] == ["0.00", "-0.01"], body
    assert body["assigned"] == "-0.01", body
    assert body["unassigned"] == "0.005", body


# ------------------------------------------------------------------ B9
def test_b9_math_calc_negative_big_power_modulo_is_refused():
    # 2**1000 exceeds MAX_EXP 64, so the whole expression is refused by name
    # (master's "exponent over 64" rule), never a silent wrong remainder.
    code, body = _post("/api/v1/math/calc", {"expr": "-(2**1000)%10**30"})
    assert code == 400, body
    assert "64" in body["errors"][0]["message"], body


# ------------------------------------------------------------------ B10
def test_b10_money_split_weight_extreme_follows_master():
    # Gate 7471741055 C: master answers 200 here (decimal underflow of the
    # tiny weight), no Fraction is ever built (extreme weights take the
    # master's decimal pipeline).
    code, body = _post("/api/v1/money/split",
                       {"total": "10.00",
                        "participants": [{"name": "a", "weight": "1e-999999999"},
                                         {"name": "b"}]})
    assert code == 200, body
    assert [x["share"] for x in body["shares"]] == ["0.00", "10.00"], body


# ------------------------------------------------------------------ B11
def test_b11_money_split_large_totals_follow_master_except_ruled():
    # 7499633999 (Vince 00:31) « reviens au master sur les 98 lignes split »:
    # hors table de regle 7499077437, un total dont les cents debordent le
    # prec-28 ambant crash COMME le maitre (InvalidOperation -> 500).
    # Les entrees reglees (p0/p1/p2, 1e28 et la famille 1e28-1e41) restent
    # calculees exactement (verifiees separement, cf. test_r4_*).
    for total, parts in (("1e26", ["a", "b"]),
                         ("1e28", ["a"]),
                         ("1234567890123456789012345678.91", ["a", "b"])):
        try:
            r = client.post("/api/v1/money/split",
                            json={"total": total, "participants": parts})
            code = r.status_code
        except Exception:
            code = 500
        assert code == 500, (total, code)
    # entree reglee : 1e28 / ('p0:1') calculee exacte.
    code, body = _post("/api/v1/money/split",
                       {"total": "1e28", "participants": ["p0"]})
    assert code == 200, body
    assert body["shares"][0]["share"] == "10000000000000000000000000000.00", body


# ------------------------------------------------------------------ B12
def test_b12_served_math_calc_contract_names_floor_semantics():
    # The MCP/tools description must state // and % use Python floor
    # semantics; it must not live only in a source comment.
    r = client.get("/tools/math_calc.json")
    assert r.status_code == 200, r.text
    desc = r.json()["schema"]["description"]
    assert "FLOOR" in desc and "floor" in desc.lower(), desc


# --------------------------------------------------- clamp/SKILL (side effect)
def test_p3_prorate_clamp_false_follows_master():
    # P3 (7434549612) named-400 refusal WITHDRAWN by the A7 re-measure
    # 06-12: master computes clamp:false rows; the branch matches it.
    # December window on a November cycle, clamp:false -> raw 31 days.
    code, body = _post("/api/v1/money/prorate",
                       {"amount": "100", "cycle_start": "2024-11-01",
                        "cycle_end": "2024-11-30",
                        "service_start": "2024-12-01",
                        "service_end": "2024-12-31",
                        "clamp": False})
    assert code == 200, body
    assert body["prorated"] == "103.33", body   # 100 * 31/30
    assert body["covered_days"] == 31, body
    # default (clamp omitted) still intersects the window -> 0.00.
    code, body = _post("/api/v1/money/prorate",
                       {"amount": "100", "cycle_start": "2024-11-01",
                        "cycle_end": "2024-11-30",
                        "service_start": "2024-12-01",
                        "service_end": "2024-12-31"})
    assert code == 200 and body["prorated"] == "0.00", body
