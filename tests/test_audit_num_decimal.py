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


# ---- quantize à digits= : jamais de 500 (crash pilote #4, math_calc) --
def test_quantize_big_magnitude_rounds_200():
    # 10**28 : passe la garde des 30 chiffres, mais quantize à digits=30
    # demande 61 chiffres > contexte 50 -> l'InvalidOperation échappait
    # en 500 (8x au pilote #4). Dorénavant 200, valeur jugée en Decimal
    # de référence indépendant, pas en string recopiée.
    r = client.post("/api/v1/math/calc",
                    json={"expr": "10**28", "digits": 30})
    assert r.status_code == 200, r.text
    assert Decimal(r.json()["value"]) == Decimal(10) ** 28
    assert r.json()["rounded_to"] == 30


def test_quantize_carry_keeps_extra_integer_digit():
    r = client.post("/api/v1/math/calc",
                    json={"expr": "9.999", "digits": 2})
    assert r.status_code == 200, r.text
    assert r.json()["value"] == "10.00"        # HALF_UP: 4 chiffres rendus


def test_quantize_tiny_value_rounds_to_scale():
    r = client.post("/api/v1/math/calc",
                    json={"expr": "1/(10**64)", "digits": 30})
    assert r.status_code == 200, r.text
    v = r.json()["value"]
    assert Decimal(v) == Decimal(0) and Decimal(v).as_tuple().exponent == -30


def test_quantize_refusals_stay_400_never_500():
    # Le cap nommé QUANT_MAX_DIGITS est ATTEIGNABLE : (10**64)**64 nu est
    # un résultat exact à 1 chiffre significatif (200 légitime, "1E+4096")
    # mais son arrondi à digits=30 demanderait 4128 chiffres > 4096 ->
    # refus nommé en 400, jamais 500.
    r = client.post("/api/v1/math/calc", json={"expr": "(10**64)**64"})
    assert r.status_code == 200, r.text
    assert r.json()["value"] == "1E+4096"
    for body in ({"expr": "10**64", "digits": 30},
                 {"expr": "(10**64)**64", "digits": 30},
                 {"expr": "10**28", "digits": 31}):
        r = client.post("/api/v1/math/calc", json=body)
        assert r.status_code == 400, (body, r.text)
        assert "error" in r.json() and "errors" in r.json()


def test_quantize_repeatable_receipt():
    a = client.post("/api/v1/math/calc",
                    json={"expr": "10**28", "digits": 30}).json()
    b = client.post("/api/v1/math/calc",
                    json={"expr": "10**28", "digits": 30}).json()
    assert a["sha256"] == b["sha256"]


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
