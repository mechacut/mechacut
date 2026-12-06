# Bundle 167_hermes — série recettes (4). recipe_iban_ci EST RESTÉ :
# le probe a démontré que validate_iban fait déjà casse+espaces+
# structure nationale+mod-97 en un seul appel et que check_format ne
# connait pas « iban » (jeu ferme vérifié live 03-12) : la composition
# n'ajoutait rien. Recommandation refuse (DUPLICATE-OF validate_iban)
# consignée au registre.
#
# Chaque recette compose des briques existantes SANS refaire leur
# mathématique ; les golds sont ancrés sur les réponses live des
# briques, relevées le 03-12 dans cet arbre.
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


# ---------- recipe_consistency_check ----------

def test_rc1_totals_contredit():
    # live ancre : 100.00 a 4% -> tax 4.00; declared tax 3.33 =
    # CONTRADICTED nomme par la brique totals.
    r = client.post("/api/v1/recipe/consistency-check", json={
        "lines": [{"qty": "1", "unit_price": "100.00", "tax_rate": "4"}],
        "declared": {"subtotal": "100.00", "tax": "3.33",
                     "total": "103.33"}}).json()
    assert r["totals"]["verdict"] == "CONTRADICTED"
    assert r["verdict"] == "CONTRADICTED"


def test_rc2_consistant_sans_claims():
    r = client.post("/api/v1/recipe/consistency-check", json={
        "lines": [{"qty": "1", "unit_price": "100.00", "tax_rate": "20"}],
        "declared": {"subtotal": "100.00", "tax": "20.00",
                     "total": "120.00"}}).json()
    assert r["verdict"] == "CONSISTENT"
    assert r["checks_run"] == 1


def test_rc3_claims_ajoutes():
    # la meme facture + une assertion prose « 120 au dixieme »
    # (pas 10 = [115,125]) -> claim consistent, checks_run 2.
    r = client.post("/api/v1/recipe/consistency-check", json={
        "lines": [{"qty": "1", "unit_price": "100.00", "tax_rate": "20"}],
        "declared": {"subtotal": "100.00", "tax": "20.00",
                     "total": "120.00"},
        "claims": [{"claim": "120", "op": "identity",
                    "inputs": [{"value": "120.00", "step": "10"}]}]}).json()
    assert r["checks_run"] == 2
    assert r["claims"][0]["verdict"] == "consistent"
    assert r["verdict"] == "CONSISTENT"


def test_rc4_claim_contredit_global():
    r = client.post("/api/v1/recipe/consistency-check", json={
        "lines": [{"qty": "1", "unit_price": "100.00", "tax_rate": "20"}],
        "declared": {"subtotal": "100.00", "tax": "20.00",
                     "total": "120.00"},
        "claims": [{"claim": "150", "op": "identity",
                    "inputs": [{"value": "120.00", "step": "1"}]}]}).json()
    assert r["verdict"] == "CONTRADICTED"
    assert r["claims"][0]["verdict"] == "contradicted"


def test_rc5_claims_seuls_admissibles():
    # les deux bras sont optionnels séparément, jamais tous les deux
    # vides.
    r = client.post("/api/v1/recipe/consistency-check", json={
        "claims": [{"claim": "5", "op": "identity",
                    "inputs": [{"value": "5", "step": "1"}]}]})
    assert r.status_code == 200 and r.json()["checks_run"] == 1
    r0 = client.post("/api/v1/recipe/consistency-check", json={})
    assert r0.status_code == 400


# ---------- recipe_payment_run ----------

def test_pr1_allocation_plus_bilan():
    # ancrages live 03-12 : partial 40.00 / outstanding 60.00 ;
    # summary: mois 2026-02 inflow 40.00 net 40.00.
    r = client.post("/api/v1/recipe/payment-run", json={
        "invoices": [{"id": "F1", "amount": "100.00", "due": "2026-01-15"}],
        "payments": [{"id": "P1", "amount": "40.00",
                      "date": "2026-02-03"}]}).json()
    assert r["allocation"]["invoices"][0]["status"] == "partial"
    assert r["allocation"]["invoices"][0]["outstanding"] == "60.00"
    feb = [m for m in r["summary"]["months"] if m["month"] == "2026-02"][0]
    assert feb["outflow"] == "40.00" and feb["net"] == "-40.00"
    jan = [m for m in r["summary"]["months"] if m["month"] == "2026-01"][0]
    assert jan["inflow"] == "100.00"  # the invoice side now enters the ledger
    assert r["summary"]["months"][-1]["closing_balance"] == "60.00"


def test_pr2_solde_reglé():
    r = client.post("/api/v1/recipe/payment-run", json={
        "invoices": [{"id": "F1", "amount": "100.00", "due": "2026-01-15"}],
        "payments": [{"id": "P1", "amount": "100.00",
                      "date": "2026-02-03"}]}).json()
    assert r["allocation"]["invoices"][0]["status"] == "paid"  # mot de la brique
    assert r["summary"]["months"][-1]["closing_balance"] == "0.00"


def test_pr3_trop_payé_leftover():
    # un paiement trop grand laisse un leftover rendu par la brique,
    # pas re-interprete par la recette.
    r = client.post("/api/v1/recipe/payment-run", json={
        "invoices": [{"id": "F1", "amount": "10.00", "due": "2026-01-15"}],
        "payments": [{"id": "P1", "amount": "40.00",
                      "date": "2026-02-03"}]}).json()
    assert r["allocation"]["payments"][0]["leftover"] == "30.00"


def test_pr4_sans_paiements_refuse():
    r = client.post("/api/v1/recipe/payment-run",
                    json={"invoices": [{"amount": "10.00",
                                        "due": "2026-01-15"}]})
    assert r.status_code == 400 and "payments" in str(r.json())


# ---------- recipe_contact_verify ----------

def test_cv1_trio_valide_nomme():
    r = client.post("/api/v1/recipe/contact-verify", json={
        "email": "a.b+c@mechacut.studio",
        "phone": "+33 6 12 34 56 78",
        "postal": "75001", "country": "FR"}).json()
    assert r["email"]["valid"] is True
    assert r["phone"]["e164"] == "+33612345678"
    assert r["postal"]["valid"] is True
    assert r["verdict"] == "ALL-VALID"


def test_cv2_champ_invalide_ne_tue_pas_l_appel():
    # le postal invalide ne fait PAS mourir l'appel : verdict par
    # champ, la faute est nommee par la regle nationale.
    r = client.post("/api/v1/recipe/contact-verify", json={
        "email": "x@y.fr", "phone": "+33612345678",
        "postal": "1234", "country": "FR"})
    j = r.json()
    assert r.status_code == 200
    assert j["postal"]["valid"] is False
    assert j["email"]["valid"] is True
    assert j["verdict"] == "INVALID-FIELDS"


def test_cv3_postal_sans_pays_refuse():
    r = client.post("/api/v1/recipe/contact-verify",
                    json={"postal": "75001"})
    assert r.status_code == 400 and "country" in str(r.json())


def test_cv4_vide_refuse():
    r = client.post("/api/v1/recipe/contact-verify", json={})
    assert r.status_code == 400


# ---------- recipe_iso_bundle ----------

def test_ib1_date_semaine_ancrees():
    # ancrage live 03-12 : 13 July 2026 -> 2026-07-13 ; la brique
    # date_week rend la semaine de cette date.
    r = client.post("/api/v1/recipe/iso-bundle",
                    json={"text": "13 July 2026"}).json()
    assert r["date"] == "2026-07-13"
    assert r["week"]["iso"]["week_date"] == "2026-W29-1"
    assert r["source_parse"]["ambiguity"] in ("NONE", "SINGLE-READING")


def test_ib2_ancre_ajoutee():
    r = client.post("/api/v1/recipe/iso-bundle", json={
        "text": "2026-06-30 23:30", "meant_in": "Europe/Paris",
        "run_in": "UTC"}).json()
    assert r["date"] == "2026-06-30"
    assert r["anchor"]["meant_in"]["instants"] == \
        ["2026-06-30T21:30:00+00:00"]


def test_ib3_ambiguite_propagee():
    # une date ambigue ne devient pas une semaine inventee : la brique
    # date_parse refuse deja par nom (slash_ambiguous), la recette
    # PROPAGE le 400 nomme, elle n'ajoute pas de semaine par-dessus.
    r = client.post("/api/v1/recipe/iso-bundle",
                    json={"text": "01/02/2026"})
    assert r.status_code == 400
    assert "slash_ambiguous" in str(r.json()) or "ambig" in str(r.json()).lower()


def test_ib4_non_date_refusee():
    r = client.post("/api/v1/recipe/iso-bundle", json={"text": "lundi"})
    assert r.status_code == 400
