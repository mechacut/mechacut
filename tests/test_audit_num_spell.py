# -*- coding: utf-8 -*-
"""Fixes F16/F17/F28 — grammaire FR/PT et échelle fermée de number_spell.

Référence indépendante : les règles grammaticales publiées (FR : pas de
« et » dans 81/91 ; PT : « e » devant la centaine ronde après mil ; EN :
quadrillion pour 10^15).
"""
import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def test_f16_number_spell_fr_91():
    r = client.post("/api/v1/number/spell",
                    json={"value": "91", "lang": "fr"})
    assert r.status_code == 200
    assert r.json()["words"] == "quatre-vingt-onze"      # pas de « et »


def test_f17_number_spell_pt_round_hundreds():
    for value, expected in (("1100", "mil e cem"),
                            ("1200", "mil e duzentos"),
                            ("2100", "dois mil e cem")):
        r = client.post("/api/v1/number/spell",
                        json={"value": value, "lang": "pt"})
        assert r.status_code == 200, value
        assert r.json()["words"] == expected, value


def test_f28_number_spell_en_quadrillion_and_beyond_400():
    r = client.post("/api/v1/number/spell",
                    json={"value": "1000000000000000", "lang": "en"})
    assert r.status_code == 200
    assert r.json()["words"] == "one quadrillion"
    # au-delà de l'échelle fermée -> 4xx nommé, jamais 5xx
    r2 = client.post("/api/v1/number/spell",
                     json={"value": str(10 ** 18), "lang": "en"})
    assert r2.status_code == 400
    assert "scale" in r2.text
