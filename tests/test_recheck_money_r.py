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
def test_r1_math_calc_big_integer_mod_is_exact():
    # (10**60+3) % 7 == 4, 10**60 % 7 == 1, (10**50+3) % 7 == 5.
    # These are Python-int ground truth; a Decimal prec=50 division gave
    # 20000000000 / 20000000000 / 2 (silent wrong values).
    for expr, expected in (("(10**60+3) % 7", "4"),
                           ("10**60 % 7", "1"),
                           ("(10**50+3) % 7", "5")):
        code, body = _post("/api/v1/math/calc", {"expr": expr})
        assert code == 200, (expr, body)
        assert body["value"] == expected, (expr, body)


def test_r1_math_calc_negative_floor_division_kept():
    # The exact-int path must not regress the original fix that R1 was for.
    code, body = _post("/api/v1/math/calc", {"expr": "(-7) // 2"})
    assert code == 200 and body["value"] == "-4", body
    code, body = _post("/api/v1/math/calc", {"expr": "(-7) % 4"})
    assert code == 200 and body["value"] == "1", body


def test_r1_math_calc_negative_big_integers_are_exact():
    # Python-int ground truth: -(10**60+3)%7 == 3, (-(10**60+3))//10**59 == -11.
    # The unary minus and abs must NOT round at ctx.prec=50.
    for expr, expected in (("-(10**60+3)%7", "3"),
                           ("(-(10**60+3))//10**59", "-11"),
                           ("-(10**60)%7", "6")):
        code, body = _post("/api/v1/math/calc", {"expr": expr})
        assert code == 200, (expr, body)
        assert body["value"] == expected, (expr, body)


def test_r1_math_calc_zero_pow_negative_and_uncomputable_are_400():
    # 0**-1 raised a raw ZeroDivisionError (500); round on an over-precise
    # value raised InvalidOperation (500). Both must be a named 400.
    code, body = _post("/api/v1/math/calc", {"expr": "0**-1"})
    assert code == 400, body
    code, body = _post("/api/v1/math/calc", {"expr": "round(10**60/7,5)"})
    assert code == 400, body


# --------------------------------------------------------------- R4 money_split
def test_r2_euro_legacy_tiny_exponent_is_fast_400():
    code, body = _post("/api/v1/money/euro-legacy",
                       {"amount": "1e-999999999", "from": "DEM"})
    assert code == 400, body
    assert any(e.get("field") == "amount" for e in body["errors"]), body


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


# --------------------------------------------------------------- R4 money_split
def test_r4_money_split_half_even_tie_rounds_to_even_cent():
    code, body = _post("/api/v1/money/split",
                       {"total": "10.025", "participants": [{"name": "a", "weight": 1}]})
    assert code == 200, body
    assert body["shares"][0]["share"] == "10.02", body  # half-even, not 10.03
    assert body["total"] == "10.025", body  # input echoed unchanged
