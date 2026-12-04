# -*- coding: utf-8 -*-
"""Fixes F11/F14/F15 — identifiants et taux du Conseil UE.

Références indépendantes : trace CUSIP ANSI X9.6 à la main, taux publiés
par le Règlement (CE) n° 1135/2007 (CYP 0.585274) et le règlement de
fixation 1999/2008 (LUF 40.3399, MTL 0.429300).
"""
import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


# ---- F11 id_checkdigit cusip : lettres ----------------------------------
def _cusip_ref(payload):
    """ANSI X9.6 tracé à la main : positions paires (1-based) doublées,
    chaque valeur réduite par somme de ses chiffres, complément mod-10."""
    def cval(c):
        if c.isdigit():
            return int(c)
        if c in "*@#":
            return 36 + "*@#".index(c)
        return ord(c) - 55

    total = 0
    for i, c in enumerate(payload):
        v = cval(c)
        if i % 2:
            v *= 2
        total += v // 10 + v % 10
    return str((10 - total % 10) % 10)


def test_f11_cusip_letters_pass():
    for cusip in ("G0450A105", "H1467J104", "037833100"):
        assert _cusip_ref(cusip[:8]) == cusip[8], cusip   # trace indépendante
        r = client.post("/api/v1/id/checkdigit",
                        json={"mode": "check", "scheme": "cusip",
                              "value": cusip})
        assert r.status_code == 200, cusip
        assert r.json()["checksum_valid"] is True, cusip


# ---- F14 / F15 euro_legacy_convert --------------------------------------
def test_f14_cyp_rate_council_2008():
    # Règlement (CE) n° 1135/2007 : CYP 0.585274
    r = client.post("/api/v1/money/euro-legacy",
                    json={"amount": "100", "from": "CYP"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["rate"] == "0.585274"
    assert d["eur_rounded"] == "170.86"          # 100/0.585274, half-up 2dp


def test_f15_luf_and_mtl_added():
    for code, rate, rounded in (("LUF", "40.3399", "2.48"),
                                ("MTL", "0.429300", "232.94")):
        r = client.post("/api/v1/money/euro-legacy",
                        json={"amount": "100", "from": code})
        assert r.status_code == 200, (code, r.text)
        d = r.json()
        assert d["rate"] == rate, code
        assert d["eur_rounded"] == rounded, code
