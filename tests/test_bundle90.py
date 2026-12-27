# -*- coding: utf-8 -*-
"""Bundle 90 — le registre public des propositions.

Demande humaine (24-11) : page SÉPARÉE des arrivées avec le résultat du
banc — approuvé / doublon / refusé et POURQUOI. Visibles : les dix
dernières arrivées (dès qu'il y en a dix), statut de chacune
interrogeable par bots et humains — même principe que le catalogue.
Monétisation : compte Base OBLIGATOIRE pour devenir payante ; format
vérifié (EIP-55), responsabilité au proposeur si mal renseigné — écrit
dans le contrat lui-même, pas en note de bas de page.

Semences du registre (docs/proposals/registry.jsonl, append-only, 10
entrées, toutes traçables à une origine nommée) :
  shipped  ×6 : http_ratelimit, number_words_pair, date_window,
             date_deemed, text_fold_report, text_novel_words
  accepted ×2 : address_parse, date_civil  (banc dit POURQUOI)
  en-banc  ×1 : money_tip                  (jugée ELIGIBLE, non codée)
  refuse   ×1 : money_split                (DUPLICATE-OF argent, sha dit)

Golds tracés main :
  L1 liste sans filtre : ordre d'arrivée du fichier, counts d'états
     exacts, arrival = date DITE par la ligne (jamais l'horloge).
  L2 latest=3 -> les 3 dernières lignes du fichier ; latest=10 -> 10 ;
     latest=12 -> TOUTES les 10, window "up to", pas une erreur.
  L3 name=date_window -> 1 entrée, bundle 86 nommé, handle source.
  L4 status=refuse -> 1 entrée = money_split, reason = sha DUPLICATE-OF ;
     status=en-banc -> money_tip. Un filtre vide n'est pas une erreur.
  L5 grammaires : latest=0 -> 400 latest_grammar ; status=bogus ->
     400 status_grammar avec les cinq valeurs énumérées.
  L6 gate : propose sans compte -> monetizable false + next_step nommé ;
     compte EIP-55 valide -> monetizable true + accountability dite ;
     checksum cassé -> 400 base_account_grammar. On ne juge pas un
     contrat avec une adresse qui enverrait l'argent nulle part.
"""
import json

from fastapi.testclient import TestClient
import main

client = TestClient(main.app)

VALID = "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"
BROKEN = "0x5aaeb6053F3E94C9b9A09f33669435E7Ef1BeAed"  # casse fautive


def _q(params):
    r = client.get("/api/v1/agent/proposals", params=params)
    return r.status_code, r.json()


def _p(body):
    r = client.post("/api/v1/agent/propose", json=body)
    return r.status_code, r.json()


ORDER = ['http_ratelimit', 'number_words_pair', 'date_window', 'date_deemed', 'text_fold_report', 'text_novel_words', 'address_parse', 'date_civil', 'money_tip', 'money_split', 'date_slash_ambiguity', 'stats_rate_ci', 'pdf_provenance', 'text_mojibake', 'text_claimsweep', 'doi_name_equivalence', 'xbrl_decimals_calc_consistency', 'fx_cross_named_direction', 'fx_quote_cross', 'seat_allocation', 'erc20_raw_units', 'eu_vat_rate_table', 'json_canonical_rfc8785', 'date_julian_gregorian', 'sec_due_date_rule_0_3', 'standings_tiebreak_named', 'cvss_base_score', 'ecb_target_reference_day', 'ecb_rates_history', 'pep440_sort', 'spdx_expression', 'display_eei_eu', 'energy_class_eu', 'series_date_order', 'weighted_mean_exact', 'sec_13f_value_unit', 'marc008_date_range', 'lcc_main_class', 'wayback_timestamp', 'warc_payload_digest', 'pdf_pdfa_claim', 'scholarly_preprint_id', 'date_edtf_interval', 'date_interval_within', 'date_partial', 'rounded_figure_consistency', 'theory_fit_sigma', 'els_scan_expected', 'benford_digit_test', 'stats_chi2_critical', 'eu_ccd_apr_annex', 'stats_chi2_gof', 'swhid_compute', 'forge_repo_url_equivalence', 'utc_tt_offset_named_table', 'shadow_length_sun_elevation', 'euro_legacy_convert', 'price_index_adjust', 'public_domain_status', 'geodesic_wgs84_inverse', 'horizon_hidden_height', 'median_time_past', 'easter_computus', 'maya_long_count', 'astro_precess_equatorial', 'units_freq_wavelength', 'bigear_snr_decode', 'refs_biblio_scan', 'foia_sheet_audit', 'money_split_basket', 'semver_satisfies', 'pdf_provenance_audit', 'recipe_biblio_verify', 'recipe_invoice_due', 'recipe_provenance_report', 'recipe_consistency_check', 'recipe_payment_run', 'recipe_verify_roundtrip', 'recipe_contact_verify', 'recipe_deadline_stack', 'recipe_iso_bundle', 'recipe_iban_ci', 'recipe_json_repair_canonical', 'recipe_loan_timeline', 'recipe_settle_round', 'recipe_web_audit', 'recipe_csv_repair', 'recipe_ics_roundtrip', 'mecha_scientific_calc']


def test_l1_listed_in_file_order_with_said_dates():
    s, b = _q({})
    assert s == 200 and b["verdict"] == "LISTED"
    assert [e["name"] for e in b["entries"]] == ORDER
    # 24-11 soir : 11e arrivée — premier proposeur EXTERNE nommé
    # (l'audit adversarial Hermes), shipped 6->7. La garde des comptes
    # exacts EST le test du registre : quand il casse, c'est la
    # collection qui a grandi, et le pin s'incline devant le fichier.
    # 27-11: vague 2 Grok (28 propositions SUSPECT-DUPLICATE consignees) —
    # 64 rangees, proposed 49. Pin aligne sur le fichier (lit de la source).
    # 26-11 soir : le registre porte desormais AUSSI les candidates
    # maison (dogfood passe par la meme porte) — stats_rate_ci,
    # pdf_provenance, text_mojibake shipped + text_claimsweep d'abord en-banc puis SHIPPED 27-11 (127_hermes). Pin aligne sur le fichier ;
    # date_civil/address_parse flips accepted->shipped (outils reels
    # dans le manifest, le statut mentait). Pin aligne sur le fichier.
    assert b["counts"]["status"] == {'proposed': 0, 'shipped': 61, 'accepted': 0, 'en-banc': 0, 'refuse': 28}  # money_tip + pdf_provenance_audit shipped (04-12)
    assert b["counts"]["total"] == 89  # +4 shipped +1 refuse flips 167 (03-12)
    for e in b["entries"]:
        assert len(e["arrival"]) == 10 and e["arrival"][4] == "-"
    assert b["registry"] == "docs/proposals/registry.jsonl"


def test_l2_latest_is_a_window_not_a_promise():
    s, b = _q({"latest": 3})
    assert [e["name"] for e in b["entries"]] == ['recipe_csv_repair', 'recipe_ics_roundtrip', 'mecha_scientific_calc']
    assert b["counts"] == {"shown": 3, "total": 89}
    s, b = _q({"latest": 64})
    assert [e["name"] for e in b["entries"]] == ORDER[-64:]  # clamp 64 = les 64 derniers
    s, b = _q({"latest": 65})
    assert b["counts"]["shown"] == 65  # cap 100 atteint seulement a 100; 65>taille demandee=65 rendue


def test_l3_search_one_named_proposal():
    s, b = _q({"name": "date_window"})
    assert s == 200 and b["verdict"] == "FOUND"
    e = b["entries"][0]
    assert e["status"] == "shipped" and e["bundle"] == 86
    assert "@prismdeadlines" in e["source"]


def test_l4_refused_carries_the_why_and_the_empty_is_a_fact():
    s, b = _q({"status": "refuse"})
    assert s == 200 and b["verdict"] == "FILTERED"
    assert [e["name"] for e in b["entries"]] == ['money_split', 'fx_quote_cross', 'json_canonical_rfc8785', 'sec_due_date_rule_0_3', 'ecb_target_reference_day', 'ecb_rates_history', 'sec_13f_value_unit', 'lcc_main_class', 'wayback_timestamp', 'pdf_pdfa_claim', 'scholarly_preprint_id', 'date_partial', 'theory_fit_sigma', 'els_scan_expected', 'eu_ccd_apr_annex', 'forge_repo_url_equivalence', 'price_index_adjust', 'public_domain_status', 'median_time_past', 'recipe_verify_roundtrip', 'recipe_deadline_stack', 'recipe_iban_ci', 'recipe_json_repair_canonical', 'recipe_loan_timeline', 'recipe_settle_round', 'recipe_web_audit', 'recipe_csv_repair', 'recipe_ics_roundtrip']
    assert "sha256" in next(e["reason"] for e in b["entries"] if e["name"]=='money_split')
    s, b = _q({"status": "en-banc"})
    assert [e["name"] for e in b["entries"]] == []  # money_tip shipped (flip 04-12)
    s, b = _q({"status": "proposed"})
    assert [e["name"] for e in b["entries"]] == []  # les 2 gaps 28-11 sont passes accepted (bundle 148 en construction)
    assert b["counts"]["shown"] == 0

def test_l5_grammars_are_named():
    s, b = _q({"latest": 0})
    assert s == 400 and "latest_grammar" in str(b)
    s, b = _q({"status": "bogus"})
    assert s == 400 and "status_grammar" in str(b)
    for v in ("shipped", "accepted", "en-banc", "refuse", "proposed"):
        assert v in str(b)


def test_l6_monetization_gate_on_propose():
    base = {"name": "calendar_lunar",
            "purpose": "lunar phase for a named civil date and zone",
            # lot 6 §5.6: backed example (checks/id_checkdigit/
            # isbn13-accept); the assertions below are unchanged.
            "examples": [{"input": {"value": "9780306406157",
                                    "scheme": "isbn13"},
                          "expected": {"checksum_valid": True}}],
            "why": "holidays drift, models guess"}
    s, b = _p(dict(base))
    assert s == 200
    assert b["monetizable"] is False
    assert "base_account" in json.dumps(b["next_steps"])
    s, b = _p(dict(base, base_account=VALID))
    assert s == 200 and b["monetizable"] is True
    assert "proposer" in b["accountability"]
    s, b = _p(dict(base, base_account=BROKEN))
    assert s == 400 and "base_account_grammar" in str(b)


def test_b90_surfaces():
    names = [x["name"] for x in client.post(
        "/mcp/full", json={"jsonrpc": "2.0", "id": 1,
                      "method": "tools/list"}).json()["result"]["tools"]]
    assert "proposals_registry" in names
    m = client.get("/agent/manifest").text
    assert "/api/v1/agent/proposals" in m
    page = client.get("/proposals", headers={
        "Accept": "text/html"}).text
    # 01-12 intake recettes (9 accepted + 9 refuse) : la fenetre des 10
    # derniers montre desormais les recettes recentes (recipe_*), les
    # anciens noms (foia_sheet_audit, money_split_basket) sont sortis de la
    # fenetre — le fenetrage est une fenetre, pas une promesse.
    assert all(n in page for n in ['recipe_web_audit', 'recipe_ics_roundtrip', 'recipe_iso_bundle'])
    assert "foia_sheet_audit" not in page
    assert "Dernières arrivées" in page or "Latest arrivals" in page
