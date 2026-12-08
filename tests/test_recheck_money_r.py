# -*- coding: utf-8 -*-
"""Regressions R1-R4 found by Probe against master — the fixes must not
come back. Each case is traced by an INDEPENDENT oracle (Python int
semantics for floor-div/mod, a time bound for magnitude guard, half-even
for the split). Timeout tests assert < 1 s so a future hang fails fast.
"""
import time

import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def _post(path, body, budget=1.0):
    t0 = time.monotonic()
    r = client.post(path, json=body)
    dt = time.monotonic() - t0
    assert dt < budget, "took %.2fs, expected < %.1fs (hang regression)" % (dt, budget)
    return r.status_code, r.json()


# --------------------------------------------------------------- R1 math_calc
def test_r1_math_calc_big_integer_mod_follows_master():
    # A1d (7460877239 → 7460750563) : le calcul revient au master. Là où
    # la référence lève DivisionImpossible (quotient > 50 chiffres),
    # l'outil répond un 400 NOMMÉ — la porte R1 « valeur exacte » est
    # périmée, elle passe en v2.4 (étape B).
    for expr, expected in (("(10**60+3) % 7", "400"),
                           ("10**60 % 7", "400"),
                           ("(10**50+3) % 7", "2")):
        code, body = _post("/api/v1/math/calc", {"expr": expr})
        if expected == "400":
            assert code == 400, (expr, body)
            assert "cannot compute" in body["errors"][0]["message"], (expr, body)
        else:
            assert code == 200 and body["value"] == expected, (expr, body)


def test_r1_math_calc_negative_truncated_division_kept():
    # Tronqué = signe du dividende, comme la référence Decimal % ; // suit
    # le floor_divide Decimal (vers zéro), pas le // Python (A1d).
    code, body = _post("/api/v1/math/calc", {"expr": "(-7) // 2"})
    assert code == 200 and body["value"] == "-3", body
    code, body = _post("/api/v1/math/calc", {"expr": "(-7) % 4"})
    assert code == 200 and body["value"] == "-3", body


def test_r1_math_calc_negative_big_integers_follow_master():
    # A1d : -(10**60+3)%7 et -(10**60)%7 → DivisionImpossible chez la
    # référence → 400 nommé. (-(10**60+3))//10**59 : l'opérande arrondi à
    # prec-50 donne -1E+60 // 1E+59 = -10 — c'est le byte du master, il
    # passe ; la classe zéro-artefact (-0 vs -3) garde l'exact.
    for expr, expected in (("-(10**60+3)%7", "400"),
                           ("(-(10**60+3))//10**59", "-10"),
                           ("-(10**60)%7", "400")):
        code, body = _post("/api/v1/math/calc", {"expr": expr})
        if expected == "400":
            assert code == 400, (expr, body)
            assert "cannot compute" in body["errors"][0]["message"], (expr, body)
        else:
            assert code == 200 and body["value"] == expected, (expr, body)


def test_r1_math_calc_zero_pow_negative_and_uncomputable_are_400():
    # 0**-1 raised a raw ZeroDivisionError (500); round on an over-precise
    # value raised InvalidOperation (500). Both must be a named 400.
    code, body = _post("/api/v1/math/calc", {"expr": "0**-1"})
    assert code == 400, body
    code, body = _post("/api/v1/math/calc", {"expr": "round(10**60/7,5)"})
    assert code == 400, body


# --------------------------------------------------------------- R4 money_split
def test_r2_euro_legacy_tiny_exponent_clamps_to_zero():
    # 1e-999999999 rounds to 0.00 at 2dp (Reg 1103/97 art.5) — clamp, same as
    # master, not a 400 (master returns 0.00, correct).
    code, body = _post("/api/v1/money/euro-legacy",
                       {"amount": "1e-999999999", "from": "DEM"})
    assert code == 200, body
    assert body["eur_rounded"] == "0.00", body


def test_r2_euro_legacy_huge_exponent_is_fast_400():
    code, body = _post("/api/v1/money/euro-legacy",
                       {"amount": "1e999999999", "from": "DEM"})
    assert code == 400, body


def test_r2_euro_legacy_normal_amount_still_works():
    code, body = _post("/api/v1/money/euro-legacy",
                       {"amount": "1.95583", "from": "DEM"})
    assert code == 200 and body["eur_rounded"] == "1.00", body


# --------------------------------------------------------------- R3 num_human
def test_r3_num_human_extreme_exponent_is_fast_400():
    code, body = _post("/api/v1/num/human",
                       {"value": "1e999999999", "kind": "bytes"})
    assert code == 400, body


def test_r3_num_human_normal_bytes_still_work():
    code, body = _post("/api/v1/num/human",
                       {"value": str(2 ** 40), "kind": "bytes"})
    assert code == 200 and body["unit"] == "TiB", body


def test_r3_num_human_master_float_text():
    # Gate MONEY_A_FINAL 7464445811 pt 2: master text restored — the "%.2f"
    # rendering carries to the next unit at the boundary (1048575 B prints
    # "1024.00 KiB"; the exact quotient 1023.9990234375 stays in `value`).
    code, body = _post("/api/v1/num/human", {"value": "1048575", "kind": "bytes"})
    assert code == 200 and body["human"] == "1024.00 KiB", body
    assert body["value"] == 1023.9990234375, body
    code, body = _post("/api/v1/num/human",
                       {"value": "999999", "kind": "bytes", "style": "decimal"})
    assert code == 200 and body["human"] == "1000.00 kB", body
    assert body["value"] == 999.999, body


def test_zero_with_any_exponent_is_zero_not_400():
    # round-2 item 4: 0E-50 used to be refused as "magnitude out of range" in
    # num_human and euro_legacy; zero with any exponent is just zero.
    code, body = _post("/api/v1/num/human", {"value": "0E-50", "kind": "bytes"})
    assert code == 200 and "0" in body["human"], body
    code, body = _post("/api/v1/money/euro-legacy",
                       {"amount": "0E-50", "from": "DEM"})
    assert code == 200 and body["eur_rounded"] == "0.00", body


# --------------------------------------------------------------- R4 money_split
def test_r4_money_split_half_even_tie_rounds_to_even_cent():
    code, body = _post("/api/v1/money/split",
                       {"total": "10.025", "participants": [{"name": "a", "weight": 1}]})
    assert code == 200, body
    assert body["shares"][0]["share"] == "10.02", body  # half-even, not 10.03
    assert body["total"] == "10.025", body  # input echoed unchanged


def test_r4_money_split_extreme_magnitude_follows_master():
    # 7499015327 §4: the master answers 200 on total=1e-999999999 with a
    # materialised 1,000,000,001-char echo — parity restored. 1e28 computes
    # exactly (master 500s; Vince decision 7499077437 keeps the branch);
    # 1e999999999 stays named (master 500).
    code, body = _post("/api/v1/money/split",
                       {"total": "1e28", "participants": ["p0"]})
    assert code == 200, body
    assert body["shares"][0]["share"] == "10000000000000000000000000000.00", body
    # byte-level: json-parsing a 1 GB echo would eat the suite budget.
    r = client.post("/api/v1/money/split", json={
        "total": "1e-999999999", "participants": ["a", "b"]})
    assert r.status_code == 200, r.status_code
    raw = r.content
    s0 = raw.find(b'"total":"') + len(b'"total":"')
    s1 = raw.find(b'","', s0)
    assert s0 > 9 and s1 - s0 == 1000000001, s1 - s0
    assert raw.count(b'"share":"0.00"') == 2
    code, body = _post("/api/v1/money/split",
                       {"total": "1e999999999", "participants": ["a"]})
    assert code == 400, code


def test_r4_money_split_exact_remainder_ties_break_by_position():
    # 1.00 across weights 1,7,7: three exact 0.666... remainders, two leftover
    # cents -> first two by position get them: 0.07 / 0.47 / 0.46.
    code, body = _post("/api/v1/money/split",
                       {"total": "1.00",
                        "participants": [{"name": "a", "weight": 1},
                                         {"name": "b", "weight": 7},
                                         {"name": "c", "weight": 7}]})
    assert code == 200, body
    assert [s["share"] for s in body["shares"]] == ["0.07", "0.47", "0.46"], body


# ------------------------------------------------------- round-2 Lot 2 remaining
def test_seats_no_cap():
    # D4: no 1000-seat cap — any count computes exactly, never a 400 cap.
    code, body = _post("/api/v1/vote/seats",
                       {"method": "dhondt", "seats": 20000,
                        "votes": {"A": 100, "B": 80, "C": 20}})
    assert code == 200, body
    assert body["total_seats"] == 20000


def test_money_aging_51_digit_amount_is_exact():
    big = "123456789012345678901234567890123456789012345678901"
    code, body = _post("/api/v1/money/aging",
                       {"invoices": [{"due": "2024-01-01", "amount": big}],
                        "as_of": "2024-02-15"})
    assert code == 200, body
    # open_total carries the same integer at two places, not a 500
    assert body["open_total"] == big + ".00", body


def test_rounded_figure_negative_base_four_corners():
    # claim -200 over base [-35,-25] and [15,25]: the image of the ratio is
    # [-200, -1000/7] (four corners, exact) -> consistent at the corner.
    code, body = _post("/api/v1/num/rounded-consistency",
                       {"claim": "-200", "op": "percent_change",
                        "inputs": [{"value": "-30", "step": "10"},
                                   {"value": "20", "step": "10"}]})
    assert code == 200, body
    assert body["interval"] == ["-200", "-1000/7"], body
    assert body["verdict"] == "consistent", body


def test_intent_reflect_percent_direction_follows_master():
    # Gate 7473451943 §3 / 7473423879 §2: master default 'up'; any value
    # != "up" (missing, "sideways", "UP") takes the down branch, 200.
    code, body = _post("/api/v1/intent/reflect",
                       {"formula": "percent_up_down",
                        "args": {"base": "80", "percent": "25"}})
    assert code == 200 and body["result"] == "100.00", body
    for d in ("sideways", "UP"):
        code, body = _post("/api/v1/intent/reflect",
                           {"formula": "percent_up_down",
                            "args": {"base": "80", "percent": "25",
                                     "direction": d}})
        assert code == 200 and body["result"] == "60.00", (d, body)
    code, body = _post("/api/v1/intent/reflect",
                       {"formula": "percent_up_down",
                        "args": {"base": "80", "percent": "25",
                                 "direction": "up"}})
    assert code == 200 and body["result"] == "100.00"


def test_intent_reflect_naegle_leap_is_name_not_verified():
    code, body = _post("/api/v1/intent/reflect",
                       {"formula": "naegle_due_date",
                        "args": {"lmp": "2024-02-29"}})
    assert code == 200, body
    assert body["alternative_result"] == "2024-12-07", body
