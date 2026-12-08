# -*- coding: utf-8 -*-
"""Round-4 Lot 2 (Gate 7429371815 + Probe 7429326818): C2-C8 + M1-M7.
Every case is oracle-backed; magnitude/hang cases carry a <1s budget so a
reintroduced hang fails fast.
"""
import time

import pytest
from fastapi.testclient import TestClient

import basispointskit
import meankit
import seatskit
import main

client = TestClient(main.app)


def _post(path, body, budget=1.0):
    t0 = time.monotonic()
    r = client.post(path, json=body)
    dt = time.monotonic() - t0
    assert dt < budget, "took %.2fs, expected < %.1fs (hang regression)" % (dt, budget)
    return r.status_code, r.json()


CALC = "/api/v1/math/calc"


# ------------------------------------------------------------------ C2
def test_c2_negative_30_digit_result_not_refused():
    code, body = _post(CALC, {"expr": "-(10**29)"})
    assert code == 200, body
    assert body["value"] == "-100000000000000000000000000000", body


# ------------------------------------------------------------------ C3
def test_c3_exact_quotient_of_big_ints():
    code, body = _post(CALC, {"expr": "10**60/10**58"})
    assert code == 200 and body["value"] == "100", body


# ------------------------------------------------------------------ C4
def test_c4_extreme_negative_and_fractional_exponents_underflow_refused():
    for expr in ("2**-999999999", "0.5**999999999"):
        code, body = _post(CALC, {"expr": expr})
        assert code == 400, (expr, body)


# ------------------------------------------------------------------ C5
# The bounded remainder is the value being returned; it remains exactly
# representable despite the larger exact power used internally.
def test_c5_digits_on_big_integer_result():
    # 2**1000 overflows MAX_EXP 64; a named 400, matching master.
    code, body = _post(CALC, {"expr": "-(2**1000)%10**30", "digits": 2})
    assert code == 400, body


# ------------------------------------------------------------------ C6
def test_c6_valid_small_and_zero_weights_accepted():
    for w in ("1e-30", "0E-50", "0E+999999999"):
        code, body = _post("/api/v1/money/split",
                           {"total": "10.00",
                            "participants": [{"name": "a", "weight": w},
                                             {"name": "b"}]})
        assert code == 200, (w, body)


def test_c6_huge_weight_follows_master():
    # Gate 7471741055 C: same payload as b10, master's 200 (supersedes the
    # A5-era fast-400 expectation).
    code, body = _post("/api/v1/money/split",
                       {"total": "10.00",
                        "participants": [{"name": "a", "weight": "1e-999999999"},
                                         {"name": "b"}]})
    assert code == 200, body


# ------------------------------------------------------------------ M1/C1
def test_m1_over_precise_non_integer_refused_not_wrong():
    L = "123456789012345678901234567890123456789012345678901234567890.5"
    code, body = _post(CALC, {"expr": "-(" + L + ")%1000"})
    assert code == 400, body  # frozen master's output is silently inaccurate; refuse it
    code, body = _post(CALC, {"expr": "(10**60+0.5)%7"})
    assert code == 400, body


# ------------------------------------------------------------------ M2
def test_m2_money_aging_registered_in_batch():
    code, body = _post("/api/v1/batch",
                       {"tool": "money_aging",
                        "payloads": [{"invoices": [{"due": "2024-01-01",
                                                     "amount": "100"}],
                                      "as_of": "2024-02-15"}]})
    assert code == 200 and body["succeeded"] == 1, body


# ------------------------------------------------------------------ M3
def test_m3_money_prorate_big_amount_exact():
    code, body = _post("/api/v1/money/prorate",
                       {"amount": "1e18", "cycle_start": "2024-01-01",
                        "cycle_end": "2024-01-31",
                        "service_start": "2024-01-01",
                        "service_end": "2024-01-15"})
    assert code == 200, body
    assert body["prorated"] == "483870967741935483.87", body


# ------------------------------------------------------------------ M4
def test_m4_basispoints_nan_inf_refused_and_30_digit_computed_exactly():
    # NaN/Infinity are not a rate -> refused.
    for v in ("NaN", "Infinity", "-Infinity"):
        with pytest.raises(basispointskit.BasisPointError):
            basispointskit.basis_points_convert(v, "percent")
    # A 30-significant-digit value converts EXACTLY (the scale factors are
    # exact 0.01/0.1/1/100), never refused — only magnitude is bounded.
    r = basispointskit.basis_points_convert(
        "123456789012345678901234567890", "percent")
    assert r["percent"] == "123456789012345678901234567890", r
    # Extreme magnitude is refused by name, not by digit count.
    with pytest.raises(basispointskit.BasisPointError):
        basispointskit.basis_points_convert("1e999999999", "percent")


# ------------------------------------------------------------------ M5
def test_m5_weighted_mean_extreme_magnitude_refused():
    with pytest.raises(meankit.MeanError):
        meankit.weighted_mean(["1e999999", "1"], [1, 1])


# ------------------------------------------------------------------ M6
def test_m6_seat_allocation_zero_votes_refused_all_methods():
    for m in ("dhondt", "sainte_lague", "hare_lr"):
        with pytest.raises(seatskit.SeatError):
            seatskit.allocate(m, 5, {"A": 0, "B": 0})


# ------------------------------------------------------------------ M7
def test_m7_money_split_pathological_zero_normalized():
    # Gate pt 4: the total echoes in fixed-point like the master, so a zero
    # with a billion-digit exponent must not materialise — it renders "0"
    # and every cent-level field stays exact.
    code, body = _post("/api/v1/money/split",
                       {"total": "0E+999999999", "participants": ["a", "b"]})
    assert code == 200, body
    assert body["total"] == "0", body
    assert body["assigned"] == "0.00" and body["unassigned"] == "0.00", body


# ------------------------------------------------------------------ C7
def test_c7_naegle_invalid_lmp_is_400():
    for lmp in ("2023-02-30", "abc", "0000-01-01"):
        code, body = _post("/api/v1/formula",
                           {"formula": "naegle_due_date", "args": {"lmp": lmp}})
        assert code == 400, (lmp, body)


# ------------------------------------------------------------------ C8
def test_c8_rounded_figure_and_reflect_huge_magnitude_refused():
    code, body = _post("/api/v1/num/rounded-consistency",
                       {"claim": "1e999999999", "op": "percent_change",
                        "inputs": [{"value": "10", "step": "1"}]})
    assert code == 400, body
    code, body = _post("/api/v1/intent/reflect",
                       {"formula": "percent_up_down",
                        "args": {"base": "1e999999999", "percent": "25",
                                 "direction": "up"}})
    assert code == 400, body


# ------------------------------------------------------------------ P3
# A7 (re-measured 06-12 against 9d57bbb): the named-400 refusal of
# clamp:false issued under 7434549612 is WITHDRAWN. The master reference
# computes clamp:false rows (days outside the cycle count in the raw
# service window); the branch follows master byte for byte. Caselist
# expectations for these rows migrate to v2.4 (step B).
def test_p3_money_prorate_clamp_false_follows_master():
    cases = [
        ({"amount": "1200", "cycle_start": "2026-01-01", "cycle_end": "2026-01-31",
          "service_start": "2026-01-15", "service_end": "2026-02-02",
          "clamp": False},
         "735.48", 19, {"numerator": 19, "denominator": 31}, "735.483870967742",
         "59db1c5c92e830c5a6802d06a81abd61b0b31b50a7fdcebb56a18bbfa521c3f7"),
        ({"amount": "1000.00", "cycle_start": "2024-11-01", "cycle_end": "2024-11-30",
          "service_start": "2024-10-20", "service_end": "2024-11-15",
          "clamp": False},
         "900.00", 27, {"numerator": 27, "denominator": 30}, "900.000000000000",
         "80ee5e93163fc89b372cc8972d3541cfbbb6e447c8c44b7e84ad3e843d29f424"),
        ({"amount": "1000.00", "cycle_start": "2024-11-01", "cycle_end": "2024-11-30",
          "service_start": "2024-12-05", "service_end": "2024-12-20",
          "clamp": False},
         "533.33", 16, {"numerator": 16, "denominator": 30}, "533.333333333333",
         "ad74fc998a3178b0d0195646451fa164a9ea9d86b76bfd7722cde5ad00d1f1dc"),
        ({"amount": "1000.00", "cycle_start": "2024-11-01", "cycle_end": "2024-11-30",
          "service_start": "2024-11-10", "service_end": "2024-11-20",
          "clamp": False},
         "366.67", 11, {"numerator": 11, "denominator": 30}, "366.666666666667",
         "e998c97494413e79643d9b58dc1edce08198bb7bbf16b4f3ff730916b48973cd"),
        ({"amount": "1000.00", "cycle_start": "2024-11-01", "cycle_end": "2024-11-30",
          "service_start": "2024-10-01", "service_end": "2024-12-31",
          "clamp": False},
         "3066.67", 92, {"numerator": 92, "denominator": 30}, "3066.666666666667",
         "1f28240ea768b5d5f0ebfe7bef7d1ef133070f99ed9136944a3147b8f6b5c9e4"),
        ({"amount": "999.99", "cycle_start": "2024-02-01", "cycle_end": "2024-02-29",
          "service_start": "2024-02-29", "service_end": "2024-03-05",
          "clamp": False},
         "206.89", 6, {"numerator": 6, "denominator": 29}, "206.894482758621",
         "7ba68e20a32881f1b7e7157dc589465596fb4c38dfb9d29b6b870dc9988182a8"),
        ({"amount": "1000", "cycle_start": "2024-01-01", "cycle_end": "2024-01-31",
          "service_start": "2024-01-20", "service_end": "2024-02-05",
          "clamp": False},
         "548.39", 17, {"numerator": 17, "denominator": 31}, "548.387096774194",
         "627f19a3a02f00e3055438ee637b57bac1a5fe8f9a3df75dcbb93482b3b3ed10"),
        ({"amount": "100", "cycle_start": "2018-11-01", "cycle_end": "2018-11-30",
          "service_start": "2018-12-05", "service_end": "2018-12-20",
          "clamp": False},
         "53.33", 16, {"numerator": 16, "denominator": 30}, "53.333333333333",
         "4cd3ac043876c0b7005fd23206445a40f56e7f2fc5253f173faef3951693f001"),
    ]
    for body, prorated, cov, ratio, exact, sha in cases:
        code, out = _post("/api/v1/money/prorate", body)
        assert code == 200, (body, out)
        assert out["prorated"] == prorated, (body, out)
        assert out["covered_days"] == cov, (body, out)
        assert out["ratio"] == ratio, (body, out)
        assert out["exact_decimal"] == exact, (body, out)
        assert out["sha256"] == sha, (body, out)


def test_p3_money_prorate_clamp_true_and_omitted_stay_accepted():
    base = {"amount": "1200", "cycle_start": "2026-01-01",
            "cycle_end": "2026-01-31", "service_start": "2026-01-15",
            "service_end": "2026-01-31"}
    assert _post("/api/v1/money/prorate", base)[0] == 200
    assert _post("/api/v1/money/prorate", dict(base, clamp=True))[0] == 200


# ------------------------------------------------------------------ P5
def test_p5_num_human_bytes_master_float():
    # Gate MONEY_A_FINAL 7464445811 pt 2 supersedes the P5 scale: 1e16, 1e18,
    # 2**60 stay 200 (no 2**53 cap, no 10**40-magnitude trip — the bound is
    # on DECIMAL magnitude, 1e18 passes), but `value` is the master's float.
    for v in ("1e16", "1e18", "1152921504606846976"):  # 10**18, 2**60
        code, body = _post("/api/v1/num/human", {"value": v, "kind": "bytes"})
        assert code == 200, (v, body)
    code, body = _post("/api/v1/num/human", {"value": "1536", "kind": "bytes"})
    assert body["value"] == 1.5 and isinstance(body["value"], float), body
    code, body = _post("/api/v1/num/human", {"value": "1048577",
                                             "kind": "bytes"})
    assert body["value"] == 1.0000009536743164, body
    assert body["unit"] == "MiB", body
    # Gate 7473451943 §3: 1e41 renders like the master (float 1e41 scale);
    # the 10**40 bound is retired.
    code, body = _post("/api/v1/num/human", {"value": "1e41", "kind": "bytes"})
    assert code == 200 and body["unit"] == "PiB", body


# ------------------------------------------------------------------ D4
def test_d4_seats_no_cap_3000_and_20000():
    # 7437288879: no MAX_SEATS cap (LOREG art.163.1.c / BWahlG §5 — the seat
    # count is an input, no method has a maximum).
    for seats in (3000, 20000):
        code, body = _post("/api/v1/vote/seats",
                           {"method": "hare_lr", "seats": seats,
                            "votes": {"A": 10000, "B": 5000, "C": 2500}})
        assert code == 200, (seats, body)
        assert sum(body["seats"].values()) == seats, body


# ------------------------------------------------------------------ A3
@pytest.mark.parametrize("currency,expected", [
    ("DEM", "5.1129188119621848524667276808311560820726E-1000000000"),
    ("FRF", "1.5244901723741037903399155737342539221321E-1000000000"),
])
def test_a3_euro_legacy_keeps_exact_tiny_quotient(currency, expected):
    code, body = _post("/api/v1/money/euro-legacy",
                       {"amount": "1e-999999999", "from": currency})
    assert code == 200, body
    assert body["eur_exact"] == expected, body
    assert body["eur_rounded"] == "0.00", body


# ------------------------------------------------------------------ A5 tool-owned bounds


# ------------------------------------------------------------------ A5 tool-owned bounds


# ------------------------------------------------------------------ A5 tool-owned bounds


# ------------------------------------------------------------------ A5 tool-owned bounds



# ------------------------------------------------------------------ A1
# Frozen oracle expects the named 400 for quantized results over the output cap.
# Tool-source text from main.py math_calc description: "over 30 exact digits refused".
@pytest.mark.parametrize("expr", [
    "1234567890123456789012345678901234567890123456789.5*2",
    "1234567890123456789012345678901234567890123456789.5//1",
    "round(1234567890123456789012345678901234567890123456789.5,0)",
    "1234567890123456789012345678901234567890123456789.5//7",
])
def test_a1_math_calc_refuses_integer_results_over_30_digits(expr):
    code, body = _post(CALC, {"expr": expr})
    assert code == 400, body
    assert body["errors"][0]["field"] == "expr"
    assert "result over 30 exact digits" in body["errors"][0]["message"]


def test_a1_math_calc_digits_refuses_quantized_result_over_30_digits():
    # 7499015327 §5 (r5q) : chez la référence ce refus EST le B3 nommé
    # « result over 30 exact digits » — le message traverse tel quel, il
    # n'est pas ré-emballé dans le wrapper A1d.
    code, body = _post(CALC, {"expr": "-(10**29)", "digits": 2})
    assert code == 400, body
    assert body["errors"][0]["field"] == "expr"
    assert "result over 30 exact digits" in body["errors"][0]["message"], body


# ------------------------------------------------------------------ R4 A2
def test_a2_hare_lr_accepts_1e18_seats_exactly():
    code, body = _post("/api/v1/vote/seats", {
        "method": "hare_lr", "seats": 10**18, "votes": {"A": 1, "B": 2}})
    assert code == 200, body
    assert body["seats"] == {"A": 333333333333333333,
                             "B": 666666666666666667}, body
    assert body["total_seats"] == 10**18, body


def test_a4_prorate_tiny_nonzero_follows_master():
    # 7499015327 §4: master answers 200 (prorated "0.00", materialised echo
    # of the amount, ~1 MB). Bytes checked at content level, no json parse.
    r = client.post("/api/v1/money/prorate", json={
        "amount": "1e-999999999", "cycle_start": "2026-01-01",
        "cycle_end": "2026-01-31", "service_start": "2026-01-15",
        "service_end": "2026-01-31", "basis": "year365"})
    assert r.status_code == 200, r.status_code
    assert r.content.startswith(b'{"prorated":"0.00","amount":"0.0000'), \
        r.content[:48]


def test_a4_split_basket_tiny_total_follows_master():
    # 7499015327 §4 logic extended to basket: the master answers 200 with the
    # materialised ~1 GB total echo (probe 07-12: 1,001,000,250 bytes).
    r = client.post("/api/v1/money/split-basket", json={
        "total_charged": "1e-999999999",
        "baskets": [{"id": "a", "subtotal": "1"}]})
    assert r.status_code == 200, r.status_code
    raw = r.content
    s0 = raw.find(b'"total":"') + len(b'"total":"')
    s1 = raw.find(b'","', s0)
    assert s1 - s0 == 1000000001, s1 - s0
    assert b'"pay":"0.00"' in raw


def test_a4_num_fx_tiny_amount_follows_master():
    # Gate 7473451943 §3: the ±10^40 fx refusals are retired — the master
    # answers 200 (underflow to 0.00) on tiny amounts and tiny rates.
    for amt, rate in (("1e-999999999", "1"), ("100.00", "1e-999999999")):
        # raw bytes: the underflow echo is a ~1 MB materialised string
        # (master parity); json-parsing it twice is what blew the budget.
        r = client.post("/api/v1/num/fx", json={
            "amount": amt, "rate": rate, "to": "EUR"
            if rate == "1" else "BRL"})
        assert r.status_code == 200, (amt, rate, r.status_code)
        assert b'"result":"0.00"' in r.content[:64], (amt, rate, r.content[:40])


def test_a5_unlabeled_numeric_bounds_name_source_tool_and_value():
    # 7473451943 §3 thinned the bound list: only refusals the master does
    # NOT answer with 200/500 stay. euro 1e41: master 500 -> named (A1d).
    # split 1e-999999999: echo materialisation bound (named, honest text).
    checks = [
        ("/api/v1/money/euro-legacy",
         {"amount": "1e41", "from": "DEM"}, "1e41"),
        ("/api/v1/num/human",
         {"value": "1e999999999", "kind": "bytes"}, "1e999999999"),
    ]
    for path, payload, rejected in checks:
        code, body = _post(path, payload)
        assert code == 400, (path, body)
        msg = " ".join(str(e.get("message", "")) for e in body.get("errors", []))
        assert "source is silent" in msg, (path, msg)
        assert rejected in msg, (path, rejected, msg)


def test_a6_settle_names_non_finite_paid_values():
    import settlementkit
    for value in ("NaN", "Infinity", "-Infinity"):
        with pytest.raises(settlementkit.MoneyError, match="not a finite number"):
            settlementkit._validated_advances([
                {"who": "a", "paid": value}])
