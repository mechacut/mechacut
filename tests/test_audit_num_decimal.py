# -*- coding: utf-8 -*-
"""Fixes F06/F07/F08/F09 — exactitude Decimal au-delà de 28 chiffres.

Chaque régression est jugée contre une référence INDÉPENDANTE (Decimal à
précision relevée), jamais contre le module testé. Une entrée malformée
répond 4xx, jamais 5xx.
"""
import sys

sys.path.insert(0, ".")

from decimal import Decimal, ROUND_HALF_EVEN, localcontext as _lc

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


# ---- F06 num_round : exact au-delà du contexte Decimal 28 ---------------
def test_f06_num_round_exact_beyond_28_digits():
    body = {"value": "123456789012345678.123456789", "places": 18,
            "mode": "half_even"}
    r = client.post("/api/v1/num/round", json=body)
    assert r.status_code == 200, r.text
    with _lc() as ctx:
        ctx.prec = 40                       # référence indépendante
        ref = format(Decimal(body["value"]).quantize(
            Decimal(1).scaleb(-18), rounding=ROUND_HALF_EVEN), "f")
    assert r.json()["result"] == ref == "123456789012345678.123456789000000000"


def test_f06_num_round_malformed_400():
    for bad in ("abc", "NaN", "Infinity", "-Infinity"):
        r = client.post("/api/v1/num/round", json={"value": bad, "places": 2})
        assert r.status_code == 400, (bad, r.text)


# ---- F07 units_convert : exact + malformé -------------------------------
def test_f07_units_convert_exact_decimal_places():
    r = client.post("/api/v1/units/convert", json={
        "value": "1000000000000000000000000000000", "from": "m", "to": "mm",
        "places": 12})
    assert r.status_code == 200, r.text
    # 1e30 m = 1e33 mm, rendu à l'échelle déclarée de 12 décimales
    assert r.json()["value"] == "1" + "0" * 33 + "." + "0" * 12


def test_f07_units_convert_malformed_400():
    for bad in ("abc", "NaN", "Infinity"):
        r = client.post("/api/v1/units/convert",
                        json={"value": bad, "from": "m", "to": "mm"})
        assert r.status_code == 400, (bad, r.text)


# ---- F08 math_calc : 50 chiffres déclarés survivent ---------------------
def test_f08_math_calc_declared_50_digits():
    r = client.post("/api/v1/math/calc", json={"expr": "10/3"})
    assert r.status_code == 200, r.text
    assert r.json()["value"] == "3." + "3" * 49        # 50 chiffres signif.


def test_f08_math_calc_malformed_400():
    for expr in ("1/0", "sqrt(-4)", "len(2)"):
        r = client.post("/api/v1/math/calc", json={"expr": expr})
        assert r.status_code == 400, (expr, r.text)


# ---- F09 eth_units : wei exact jusqu'à 2^256-1 et ether 18 déc ----------
def test_f09_eth_units_exact_wei_33_digits():
    v = "123456789012345678901234567890123"
    r = client.post("/api/v1/eth/units", json={"value": v, "unit": "wei"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["wei"] == v                                # rien n'est arrondi
    assert d["gwei"] == "123456789012345678901234.567890123"
    assert d["ether"] == "123456789012345.678901234567890123"


def test_f09_eth_units_exact_uint256_max():
    m = str(2 ** 256 - 1)
    r = client.post("/api/v1/eth/units", json={"value": m, "unit": "wei"})
    assert r.status_code == 200
    assert r.json()["wei"] == m


def test_f09_eth_units_malformed_400():
    for bad in ("abc", "Infinity", "NaN"):
        r = client.post("/api/v1/eth/units",
                        json={"value": bad, "unit": "wei"})
        assert r.status_code == 400, (bad, r.text)
