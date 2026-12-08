# -*- coding: utf-8 -*-
"""Recheck lot MONEY — regressions for the 13 money/number FAILs.

Each case below is traced by an INDEPENDENT oracle (Fraction, Decimal,
divmod, the half-up rule, Python's own integer semantics) — never copied
from the module it judges. HTTP golds go through the real FastAPI door.
"""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def _post(path, body):
    r = client.post(path, json=body)
    return r.status_code, r.json()


# ------------------------------------------------------- 1. basis points
def test_basispoints_permyriad_maps_to_basis_point():
    from basispointskit import basis_points_convert
    out = basis_points_convert("1", "permyriad")
    # 1 permyriad = 10**-4 = 1 bp = 0.01 %.
    assert out["unit"] == "basis_point"
    assert out["percent"] == "0.01"
    assert out["basis_points"] == "1"


def test_basispoints_permyriad_glyph():
    from basispointskit import basis_points_convert
    assert basis_points_convert("1", "\u2031")["basis_points"] == "1"


# ------------------------------------------------------- 2. money interest
def test_interest_zero_compounds_refused_http():
    code, body = _post("/api/v1/money/interest",
                       {"principal": "1000", "annual_rate_pct": "5",
                        "years": "1", "compounds_per_year": 0})
    assert code == 400, body


def test_interest_absent_compounds_defaults_12():
    code, body = _post("/api/v1/money/interest",
                       {"principal": "1000", "annual_rate_pct": "5",
                        "years": "1"})
    assert code == 200, body
    assert body["inputs"]["compounds"] == 12


# ------------------------------------------------------- 3. prorate clamp
def test_prorate_clamp_false_follows_master_raw_window():
    from money import money_prorate
    # A7 re-measure 06-12 vs 9d57bbb: clamp:false keeps the RAW service
    # window — days outside the cycle count (this test asserted the
    # withdrawn always-intersect rule, see test_recheck_money_r4).
    out = money_prorate("1000", "2024-01-01", "2024-01-31",
                        "2024-01-20", "2024-02-05", clamp=False)
    assert out["covered_days"] == 17  # 20 jan .. 5 feb inclusive
    exact = Fraction(1000) * 17 / 31
    want = (Decimal(exact.numerator) / Decimal(exact.denominator)
            ).quantize(Decimal("0.01"), ROUND_HALF_UP)
    assert out["prorated"] == format(want, "f") == "548.39"
    # clamp omitted still intersects: 12 days inside January.
    out = money_prorate("1000", "2024-01-01", "2024-01-31",
                        "2024-01-20", "2024-02-05")
    assert out["covered_days"] == 12


def test_prorate_window_fully_outside_cycle_is_zero():
    from money import money_prorate
    out = money_prorate("1000", "2024-03-01", "2024-03-31",
                        "2024-01-01", "2024-01-31")
    assert out["covered_days"] == 0
    assert out["prorated"] == "0.00"


# ------------------------------------------------------- 4. money split
def test_split_nan_and_empty_are_400_not_500():
    from money import MoneyError, money_split
    for bad in (float("nan"), ""):
        with pytest.raises(MoneyError):
            money_split(bad, ["a"])


def test_split_empty_total_http_400():
    code, body = _post("/api/v1/money/split",
                       {"total": "", "participants": ["a"]})
    assert code == 400, body


def test_split_sub_cent_total_master_floor_plus_unassigned():
    # Gate MONEY_A_FINAL pt 4: master shape. 1001.5 cents floor to 1001,
    # leftover int(0.50) = 0, the half cent shows in `unassigned` so
    # assigned + unassigned == total on every 200 line.
    from money import money_split
    out = money_split("10.015", ["a"])
    assert out["shares"][0]["share"] == "10.01"
    assert out["unassigned"] == "0.005"
    assert out["total"] == "10.015"
    assert out["remainder_cents"] == 0


def test_split_weighted_largest_remainder():
    from money import money_split
    out = money_split("10.00", [{"name": "a", "weight": 1},
                                {"name": "b", "weight": 2}])
    assert [s["share"] for s in out["shares"]] == ["3.33", "6.67"]


# ------------------------------------------------------- 5. basket split
def test_split_basket_grouped_total_is_400():
    code, body = _post("/api/v1/money/split-basket",
                       {"total_charged": "10,00",
                        "baskets": [{"id": "A", "subtotal": "10.00"}]})
    assert code == 400, body


# ------------------------------------------------------- 6. vat net gross
def test_vat_non_finite_amount_rate_refused():
    from vatnetkit import VatNetError, vat_net_gross
    with pytest.raises(VatNetError):
        vat_net_gross(float("nan"), "20", "gross_to_net")
    with pytest.raises(VatNetError):
        vat_net_gross("100", float("inf"), "net_to_gross")


def test_vat_nan_string_http_400():
    code, body = _post("/api/v1/money/vat-net-gross",
                       {"amount": "NaN", "rate": "20",
                        "direction": "gross_to_net"})
    assert code == 400, body


# ------------------------------------------------------- 7. flight comp
def test_flight_comp_distance_master_echo():
    # Gate 7471741055 B9 supersedes the A7 exact echo: the master's
    # distance_km rendering ("%.2f" of the float product) is the contract.
    from compkit import decide
    d = decide({"regime": "EU", "flight_date": "2026-11-05",
                "event": "delay", "distance_km": "1500.004",
                "intra_eu": "yes", "delay_min": "200",
                "extraordinary": "no"})
    assert d["distance_km"] == "1500.00"
    assert "1500.00 km band b" in d["verdict"]
    assert d["band"]["letter"] == "b"
    assert d["owed"]["display"] == "€400"


# ------------------------------------------------------- 8. euro legacy
def test_euro_legacy_dem_long_amount_half_up_via_fraction():
    from archikit import euro_legacy_convert
    # true quotient 1.005 - 1e-40: 3rd decimal is 4 -> half-up 1.00.
    out = euro_legacy_convert(
        "1.965609149999999999999999999999999999999804417", "DEM")
    assert out["eur_rounded"] == "1.00"


def test_euro_legacy_nan_refused():
    from archikit import ArchError, euro_legacy_convert
    with pytest.raises(ArchError):
        euro_legacy_convert(float("nan"), "FRF")


def test_euro_legacy_dem_bgn_unit_control():
    from archikit import euro_legacy_convert
    assert euro_legacy_convert("1.95583", "DEM")["eur_rounded"] == "1.00"
    assert euro_legacy_convert("1.95583", "BGN")["eur_rounded"] == "1.00"


# ------------------------------------------------------- 9. fx cross
def test_fx_cross_near_tie_half_up_exact():
    from fxkit import fx_cross
    rate_leg = "1." + "0" * 13 + "4" + "9" * 46  # 1 + 5e-14 - 1e-60
    out = fx_cross([{"pair": "EUR/USD", "rate": rate_leg},
                    {"pair": "USD/CHF", "rate": "1"}],
                   "EUR/CHF", 13)
    assert out["rate"] == "1.0000000000000"


def test_fx_cross_huge_rate_no_invalid_operation():
    from fxkit import fx_cross
    out = fx_cross([{"pair": "EUR/USD", "rate": "1" + "0" * 40},
                    {"pair": "USD/CHF", "rate": "1"}],
                   "EUR/CHF", 13)
    assert out["rate"] == "1" + "0" * 40 + "." + "0" * 13


# ------------------------------------------------------- 10. math calc
def test_calc_floor_div_follows_master():
    # A1d (enveloppe master, 7460750563) : // est le floor_divide Decimal
    # de la référence (arrondi vers zéro avec signe du dividende, -0 rendu
    # « -0 »), pas le // Python. Le calcul ET le rendu sont ceux du master.
    from calckit import calc
    assert calc("(-7)//2")["value"] == "-3"
    assert calc("1 // (-7)")["value"] == "-0"


def test_calc_modulo_defined_from_truncated_quotient():
    from calckit import calc
    assert calc("(-7)%4")["value"] == "-3"


def test_calc_float_free_and_bigint_exact():
    from calckit import calc
    assert calc("0.1+0.2")["value"] == "0.3"
    assert calc("2**53+1")["value"] == "9007199254740993"


# ------------------------------------------------------- 11. weighted mean
def test_weighted_mean_big_exact_and_decimal_keeps_exponent():
    from meankit import weighted_mean
    out = weighted_mean(["1" + "0" * 20, "0"], [1, 2])
    assert out["exact"] == "100000000000000000000/3"
    assert out["decimal_exact"] is False
    assert out["decimal"].startswith("3.333333333333")
    assert "e+19" in out["decimal"]


# ------------------------------------------------------- 12. seat allocation
def test_seat_allocation_hare_zero_total_refused():
    from seatskit import SeatError, allocate
    with pytest.raises(SeatError):
        allocate("hare_lr", 5, {"A": 0, "B": 0, "C": 0})


def test_seat_allocation_hare_zero_http_400():
    code, body = _post("/api/v1/vote/seats",
                       {"method": "hare_lr", "seats": 5,
                        "votes": {"A": 0, "B": 0, "C": 0}})
    assert code == 400, body


def test_seat_allocation_dhondt_control_unchanged():
    code, body = _post("/api/v1/vote/seats",
                       {"method": "dhondt", "seats": 5,
                        "votes": {"A": 100, "B": 80, "C": 20}})
    assert code == 200, body
    assert body["seats"] == {"A": 3, "B": 2, "C": 0}


# ------------------------------------------------------- 13. num human
def test_num_human_bytes_master_float():
    # Gate MONEY_A_FINAL 7464445811 pt 2: the master's float scale is the
    # contract again. The 2**53+1 collapse (renders exactly like 2**53) is
    # the master-proven-wrong case filed to the thread, not a code divergence.
    from micro import num_human
    assert num_human(2 ** 53, "bytes")["human"] == "8 PiB"
    r = num_human(2 ** 53 + 1, "bytes")
    assert r["value"] == 8.0 and isinstance(r["value"], float), r
    assert r["human"] == "8 PiB", r


def test_num_human_invalid_decimal_refused():
    from micro import MicroError, num_human
    for bad in ("", "\u2460"):
        with pytest.raises(MicroError):
            num_human(bad, "duration")


def test_num_human_big_bytes_http_200():
    code, body = _post("/api/v1/num/human",
                       {"value": 2 ** 53 + 1, "kind": "bytes"})
    assert code == 200 and body["value"] == 8.0, body
