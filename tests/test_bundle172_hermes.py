# -*- coding: utf-8 -*-
"""recipe_number_clean — messy localized number -> exact decimal -> rounded
(significant figure) -> target locale rendering, in ONE POST.

Composition de TROIS transforms déjà shipped, rejouées en interne, jamais
par HTTP : num_parse (refuse l'ambiguïté, ne devine jamais le séparateur)
-> num_round (Decimal exact, jamais binaire64) -> num_format (table de
locales fermée). Le caller ne transcrit jamais le float intermédiaire.

Les golds ci-dessous sont ancrés sur les réponses LIVE rejouées ce run
(2026-12-04), pas recalculés de mémoire :

- num/parse {"text":"1 234,56","locale":"fr-FR"} -> decimal_string "1234.56"
- num/round {"value":"1234.56","places":3,"significant":true} -> "1230"
- num/format {"value":"1230","locale":"en-US"} -> "1,230"
- num/format {"value":"0.456","style":"percent","locale":"de-DE"} -> "45,60%"
- num/parse {"text":"1,234"} -> 400 unparsable_number (ambiguïté nommée)
"""
from fastapi.testclient import TestClient

import main
import routing


client = TestClient(main.app)


def test_gold_fr_messy_to_sigfig_en():
    # "1 234,56" (fr-FR, espace + virgule) -> 1234.56 -> 3 sig figs "1230"
    # -> "1,230" (en-US). Un seul POST, zéro transcription du float.
    r = client.post("/api/v1/recipe/number-clean", json={
        "text": "1 234,56", "places": 3, "significant": True,
        "locale": "en-US"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["parsed"] == {"decimal_string": "1234.56", "is_integer": False}
    assert j["rounded"]["result"] == "1230"
    assert j["rounded"]["significant"] is True
    assert j["formatted"] == "1,230"
    assert j["style"] == "number"
    assert len(j["sha256"]) == 64


def test_gold_ambiguity_refused_not_guessed():
    # "1,234" : la virgule peut être un séparateur de groupe OU une
    # décimale. num_parse refuse PAR LE NOM ; la recette propage le refus,
    # elle ne devine jamais.
    r = client.post("/api/v1/recipe/number-clean", json={"text": "1,234"})
    assert r.status_code == 400
    j = r.json()
    assert j["error"] == "unparsable_number"
    assert "ambiguous number" in j["errors"][0]["message"]


def test_gold_ambiguity_resolved_by_prefer():
    # préférence explicite -> le même texte devient 1.234 (décimal).
    r = client.post("/api/v1/recipe/number-clean", json={
        "text": "1,234", "prefer": "decimal"})
    assert r.status_code == 200, r.text
    assert r.json()["parsed"]["decimal_string"] == "1.234"


def test_gold_percent_de():
    # 0.456 -> "45,60%" (de-DE), decimals borné côté format.
    r = client.post("/api/v1/recipe/number-clean", json={
        "text": "0.456", "prefer": "decimal", "style": "percent",
        "locale": "de-DE", "decimals": 2})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["formatted"] == "45,60%"
    assert j["style"] == "percent"
    assert j["locale"] == "de-DE"


def test_gold_currency_eur_fr():
    r = client.post("/api/v1/recipe/number-clean", json={
        "text": "1234.5", "prefer": "decimal", "style": "currency",
        "currency": "EUR", "locale": "fr-FR"})
    assert r.status_code == 200, r.text
    assert r.json()["formatted"] == "1\u00a0234,50\u00a0\u20ac"


def test_missing_text_refused():
    r = client.post("/api/v1/recipe/number-clean", json={})
    assert r.status_code == 400
    assert "text" in r.text


def test_cle_inconnue_refusee_par_le_nom():
    r = client.post("/api/v1/recipe/number-clean", json={
        "text": "1.0", "prefer": "decimal", "pays": "FR"})
    assert r.status_code == 400
    assert "Extra inputs are not permitted" in r.text


def test_places_hors_table_refusee():
    r = client.post("/api/v1/recipe/number-clean", json={
        "text": "1.0", "prefer": "decimal", "places": 31})
    assert r.status_code == 400


def test_determinisme_par_le_sha():
    payload = {"text": "1 234,56", "places": 3, "significant": True,
               "locale": "en-US"}
    r1 = client.post("/api/v1/recipe/number-clean", json=payload)
    r2 = client.post("/api/v1/recipe/number-clean", json=payload)
    assert r1.content == r2.content


def test_ne_vole_pas_la_phrase_de_num_parse():
    # le vocabulaire de douleur de chaque brique composée doit continuer
    # de router vers la BRIQUE d'abord — la recette ne doit pas les capter.
    q_parse = routing.route("ambiguous amount decimal separator", top=3)
    assert q_parse[0]["tool"] == "num_parse", q_parse
    q_round = routing.route("round to two places banker", top=3)
    assert q_round[0]["tool"] == "num_round", q_round
    q_format = routing.route("format currency en_us display", top=3)
    assert q_format[0]["tool"] == "num_format", q_format


def test_la_recette_route_sur_ses_propres_mots():
    # la grammaire composite de la recette la fait matcher en tête, sans
    # emprunter le vocabulaire des briques.
    q = routing.route("clean significant figure localised", top=3)
    assert q[0]["tool"] == "recipe_number_clean", q
