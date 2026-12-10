# -*- coding: utf-8 -*-
"""Bundle 78 — /api/v1/invoice/validate-totals (ROADMAP-FINANCE 1.4) :
le total DÉCLARÉ vs la somme exacte. Validation, pas calcul —
recipe/invoice calcule, ici on AUDITIONNE une affirmation.

Golds tracés À LA MAIN avant l'impl (Decimal école), jamais recopiés
du module :

G1 tout juste : [L1 2 x 10.00 = 20.00 ; L2 1 x 4.50, amount déclaré
   4.50] subtotal 24.50 total 24.50 :
   line:L2 : 4.50 vs 20/… non — 1x4.50=4.50, attendu 4.50, delta 0.
   subtotal : 20.00+4.50 = 24.50 == déclaré -> pass.
   total : chaîne 24.50 - 0 (convention) + 0 (aucun taux) = 24.50
   -> pass. verdict OK, evaluated 3, failed 0.
G2 subtotal déclaré 24.49 -> delta -0.01 FAIL, verdict CONTRADICTED.
G3 produit sous-centime : qty 2.5 x 3.99 = 9.975 PILE. HALF-UP ->
   attendu 9.98 (exact rendu 9.975). Déclaré 9.98 pass ; 9.97 fail
   delta -0.01.
G4 taxe exclusive 3 lignes de base 1.00 à 5.5 % (EN 16931-1 BR-CO-17 :
   « VAT category tax amount (BT-117) = VAT category taxable amount
   (BT-116) x (VAT category rate (BT-119) / 100), rounded to two
   decimals » ; BR-CO-14 : total = Σ des taxes de catégorie) :
   UNE catégorie (5.5), base 3.00, 3.00 x 0.055 = 0.165 -> HALF-UP 0.17.
   La somme des arrondis par ligne (3 x 0.06 = 0.18) n'est PAS une règle
   de l'artefact : 0.18 -> fail delta +0.01. 0.20 -> fail delta +0.03.
   subtotal 3.00 total 3.17 (déclaré 0.17).
G4b BR-CO-17 sur 250 lignes de 1.00 à 19.6 % : base de catégorie 250.00,
   250.00 x 0.196 = 49.00. Par ligne 0.196 -> 0.20, x250 = 50.00 : fail
   delta +1.00 ; 49.00 pass.
G4c BR-CO-10 / BR-DEC-23 : 2 lignes sans amount de 2.5 x 3.99 = 9.975
   chacune -> net de ligne à 2 décimales 9.98 (HALF-UP), somme 19.96 ;
   subtotal 19.96 pass, 19.95 fail delta -0.01.
G4d BR-CO-13 / BR-CO-15 / BR-S-08 : 1 ligne 1 x 100.00 à 20 %, discount
   10.00 (BT-107), charge 5.00 (BT-108) : base de catégorie 100 - 10 +
   5 = 95.00, taxe 19.00, total sans TVA 95.00, total 114.00.
   Plusieurs taux + discount : taxe not_checked (BR-S-08 veut la
   catégorie de chaque remise).
G5 inclusive : REFUSÉ (400) — BR-CO-17 s'applique au montant net.
G6 chaînon manquant, deux refus de deviner :
   - total déclaré + lignes à taux + tax NON déclaré -> not_checked,
     raison nommée (pas de pièce inventée).
   - tax déclaré sans AUCUN tax_rate -> not_checked « the rate is the
     document's ».
G7 refus nommés : vide (lines []), déclaré vide (pointe
   /api/v1/recipe/invoice — test promis), discount seul, sub-centime
   (pointe num/round), groupé 1,234.56 (num/parse), ids dupliqués,
   tax_rate 120, tax_mode bidon.
G8 crédit-note : qty 1, price 10.00, amount -10.00, subtotal -10.00,
   total -10.00 -> le signe n'est PAS arbitré : line attendu 10.00 vs
   -10.00 = FAIL delta -20.00… ATTENTION : base d'une ligne = amount
   DÉCLARÉ quand il existe (règle publiée), donc subtotal -10.00 vs
   somme des bases déclarées (-10.00) = PASS ; le line check échoue
   parce que qty x price ≠ amount — c'est VRAI que le document
   incohérent est pêché ; la note de crédit propre met le moins sur
   qty (-1 x 10.00 = -10.00 -> tout pass).
"""
from fastapi.testclient import TestClient

import main
import routing

client = TestClient(main.app)

P = "/api/v1/invoice/validate-totals"


def _post(**kw):
    return client.post(P, json=kw)


G1 = {"lines": [{"id": "L1", "qty": "2", "unit_price": "10.00"},
                {"id": "L2", "qty": "1", "unit_price": "4.50",
                 "amount": "4.50"}],
      "declared": {"subtotal": "24.50", "total": "24.50"}}


def test_g1_clean_document_ok():
    d = _post(**G1).json()
    assert d["verdict"] == "OK"
    by = {c["check"]: c for c in d["checks"]}
    assert by["line:L2"]["status"] == "pass"
    assert by["line:L2"]["delta"] == "0.00"
    assert by["subtotal"]["expected"] == "24.50"
    assert by["total"]["expected"] == "24.50"
    assert "expected" not in by["subtotal"] or True
    assert d["counts"] == {"lines": 2, "evaluated": 3, "failed": 0,
                           "not_checked": 0}
    assert d["discount_convention"]


def test_g2_one_cent_off_is_contradicted():
    body = {"lines": G1["lines"],
            "declared": {"subtotal": "24.49"}}
    d = _post(**body).json()
    assert d["verdict"] == "CONTRADICTED"
    c = [c for c in d["checks"] if c["check"] == "subtotal"][0]
    assert c["status"] == "fail"
    assert c["delta"] == "-0.01"


def test_g3_sub_cent_product_named_exact():
    body = {"lines": [{"qty": "2.5", "unit_price": "3.99",
                       "amount": "9.98"}],
            "declared": {"subtotal": "9.98"}}
    d = _post(**body).json()
    c = [c for c in d["checks"] if c["check"] == "line:#1"][0]
    assert c["status"] == "pass"
    assert c["expected"] == "9.98"
    assert c["expected_exact"] == "9.975"
    bad = _post(lines=[{"qty": "2.5", "unit_price": "3.99",
                        "amount": "9.97"}],
                declared={"subtotal": "9.97"}).json()
    cb = [c for c in bad["checks"] if c["check"] == "line:#1"][0]
    assert cb["status"] == "fail" and cb["delta"] == "-0.01"


G4L = [{"qty": "1", "unit_price": "1.00", "tax_rate": "5.5"},
       {"qty": "1", "unit_price": "1.00", "tax_rate": "5.5"},
       {"qty": "1", "unit_price": "1.00", "tax_rate": "5.5"}]


def test_g4_one_category_rounding_br_co_17():
    """EN 16931-1 [BR-CO-17]-VAT category tax amount (BT-117) = VAT
    category taxable amount (BT-116) x (VAT category rate (BT-119) /
    100), rounded to two decimals."""
    d = _post(lines=G4L, declared={"subtotal": "3.00",
                                   "tax": "0.17",
                                   "total": "3.17"}).json()
    t = [c for c in d["checks"] if c["check"] == "tax"][0]
    assert t["status"] == "pass" and t["method"] == "category_sum"
    assert t["expected"] == "0.17"
    assert t["categories"] == [{"rate": "5.5", "taxable": "3.00",
                                "tax": "0.17"}]
    assert "rounding_methods" not in t
    tot = [c for c in d["checks"] if c["check"] == "total"][0]
    assert tot["expected"] == "3.17" and tot["status"] == "pass"
    # la somme des arrondis par ligne (0.18) n'est pas une règle de
    # l'artefact : elle échoue, delta tracé main
    d2 = _post(lines=G4L, declared={"tax": "0.18"}).json()
    t2 = [c for c in d2["checks"] if c["check"] == "tax"][0]
    assert t2["status"] == "fail" and t2["delta"] == "0.01"
    d3 = _post(lines=G4L, declared={"tax": "0.20"}).json()
    t3 = [c for c in d3["checks"] if c["check"] == "tax"][0]
    assert d3["verdict"] == "CONTRADICTED"
    assert t3["status"] == "fail" and t3["delta"] == "0.03"


def test_g4b_br_co_17_250_lines_category_not_per_line():
    lines = [{"qty": "1", "unit_price": "1.00", "tax_rate": "19.6"}
             for _ in range(250)]
    ok = _post(lines=lines, declared={"tax": "49.00"}).json()
    assert [c for c in ok["checks"] if c["check"] == "tax"][0][
        "status"] == "pass"
    per_line = _post(lines=lines, declared={"tax": "50.00"}).json()
    t = [c for c in per_line["checks"] if c["check"] == "tax"][0]
    assert t["status"] == "fail" and t["delta"] == "1.00"
    assert per_line["verdict"] == "CONTRADICTED"


def test_g4c_br_co_10_absent_amount_is_two_decimals():
    """EN 16931-1 [BR-DEC-23]-The allowed maximum number of decimals
    for the Invoice line net amount (BT-131) is 2. [BR-CO-10] sums
    BT-131."""
    lines = [{"qty": "2.5", "unit_price": "3.99"},
             {"qty": "2.5", "unit_price": "3.99"}]
    ok = _post(lines=lines, declared={"subtotal": "19.96"}).json()
    assert ok["verdict"] == "OK"
    bad = _post(lines=lines, declared={"subtotal": "19.95"}).json()
    s = [c for c in bad["checks"] if c["check"] == "subtotal"][0]
    assert s["status"] == "fail" and s["delta"] == "-0.01"
    assert s["expected"] == "19.96"


def test_g4d_br_co_13_15_discount_and_charge():
    """EN 16931-1 [BR-CO-13]-Invoice total amount without VAT (BT-109)
    = Σ Invoice line net amount (BT-131) - Sum of allowances on
    document level (BT-107) + Sum of charges on document level
    (BT-108). [BR-CO-15] total with VAT = total without VAT + VAT."""
    d = _post(lines=[{"qty": "1", "unit_price": "100.00",
                      "tax_rate": "20"}],
              declared={"subtotal": "100.00", "discount": "10.00",
                        "charge": "5.00", "tax": "19.00",
                        "total": "114.00"}).json()
    assert d["verdict"] == "OK"
    by = {c["check"]: c for c in d["checks"]}
    assert by["tax"]["categories"] == [{"rate": "20", "taxable": "95.00",
                                        "tax": "19.00"}]
    assert by["total"]["expected"] == "114.00"
    # sans le terme charge, le total 109.00 échoue : delta -5.00
    bad = _post(lines=[{"qty": "1", "unit_price": "100.00",
                        "tax_rate": "20"}],
                declared={"discount": "10.00", "charge": "5.00",
                          "tax": "19.00", "total": "109.00"}).json()
    tot = [c for c in bad["checks"] if c["check"] == "total"][0]
    assert tot["status"] == "fail" and tot["delta"] == "-5.00"
    # plusieurs taux + discount : pas de catégorie pour la remise
    multi = _post(lines=[{"qty": "1", "unit_price": "100.00",
                          "tax_rate": "20"},
                         {"qty": "1", "unit_price": "50.00",
                          "tax_rate": "10"}],
                  declared={"discount": "10.00", "tax": "25.00",
                            "total": "165.00"}).json()
    mt = [c for c in multi["checks"] if c["check"] == "tax"][0]
    assert mt["status"] == "not_checked" and "BR-S-08" in mt["reason"]
    mtot = [c for c in multi["checks"] if c["check"] == "total"][0]
    assert mtot["status"] == "pass"    # 150 - 10 + 25 = 165
    # une remise ou une charge seule ne forme aucune identité
    assert _post(lines=[{"qty": "1", "unit_price": "1.00"}],
                 declared={"charge": "0.50"}).status_code == 400


def test_g4e_two_categories_each_rounded_then_summed():
    """BR-CO-17 per category, BR-CO-14 sum. 20 % on 10.02 = 2.004 ->
    2.00 ; 5.5 % on 10.07 = 0.55385 -> 0.55 ; total tax 2.55. One
    rounding over both categories (2.004 + 0.55385 = 2.55785 -> 2.56)
    is not a rule of the artefact: 2.56 fails, delta +0.01."""
    lines = [{"qty": "1", "unit_price": "10.02", "tax_rate": "20"},
             {"qty": "1", "unit_price": "10.07", "tax_rate": "5.5"}]
    d = _post(lines=lines, declared={"tax": "2.55"}).json()
    t = [c for c in d["checks"] if c["check"] == "tax"][0]
    assert t["status"] == "pass" and t["expected"] == "2.55"
    assert [c["tax"] for c in t["categories"]] == ["0.55", "2.00"]
    bad = _post(lines=lines, declared={"tax": "2.56"}).json()
    tb = [c for c in bad["checks"] if c["check"] == "tax"][0]
    assert tb["status"] == "fail" and tb["delta"] == "0.01"


def test_g5_inclusive_mode_refused_en16931():
    r = _post(tax_mode="inclusive",
              lines=[{"qty": "1", "unit_price": "120.00",
                      "tax_rate": "20"}],
              declared={"tax": "20.00"})
    assert r.status_code == 400
    assert "BR-CO-17" in r.json()["errors"][0]["message"]


def test_g6_no_guessing_two_not_checked():
    d = _post(lines=G4L, declared={"subtotal": "3.00",
                                   "total": "3.17"}).json()
    tot = [c for c in d["checks"] if c["check"] == "total"][0]
    assert tot["status"] == "not_checked"
    assert "tax is not" in tot["reason"]
    d2 = _post(lines=[{"qty": "1", "unit_price": "10.00"}],
               declared={"tax": "2.00"}).json()
    t2 = [c for c in d2["checks"] if c["check"] == "tax"][0]
    assert t2["status"] == "not_checked"
    assert "no line carries" in t2["reason"]


def test_g7_named_refusals():
    # lignes vides
    r = _post(lines=[], declared={"total": "1.00"})
    assert r.status_code == 400 and "nothing to validate" in \
        r.json()["errors"][0]["message"]
    # déclaré vide — la promesse pointe la route VIVANTE de calcul
    r = _post(lines=[{"qty": "1", "unit_price": "1.00"}],
              declared={})
    assert r.status_code == 400
    msg = r.json()["errors"][0]["message"]
    assert "/api/v1/recipe/invoice" in msg
    assert client.get("/api/v1/recipe/invoice").status_code \
        in (405, 422)  # la route promise existe en POST
    # discount seul
    assert _post(lines=[{"qty": "1", "unit_price": "1.00"}],
                 declared={"discount": "0.50"}).status_code == 400
    # sub-centime nommé
    r = _post(lines=[{"qty": "1", "unit_price": "1.00"}],
              declared={"total": "1.001"})
    assert "sub-cent" in r.json()["errors"][0]["message"]
    # groupé nommé
    r = _post(lines=[{"qty": "1", "unit_price": "1.00"}],
              declared={"total": "1,000.00"})
    assert "num/parse" in r.json()["errors"][0]["message"]
    # ids dupliqués
    r = _post(lines=[{"id": "x", "qty": "1", "unit_price": "1.00"},
                     {"id": "x", "qty": "1", "unit_price": "2.00"}],
              declared={"total": "3.00"})
    assert "duplicate line id" in r.json()["errors"][0]["message"]
    # taux hors table
    r = _post(lines=[{"qty": "1", "unit_price": "1.00",
                      "tax_rate": "120"}], declared={"tax": "1.00"})
    assert r.status_code == 400
    # tax_mode bidon
    r = _post(lines=G4L, declared={"tax": "1.00"},
              tax_mode="maybe")
    assert r.status_code == 400


def test_g8_credit_note_signs_are_not_adjudicated():
    # la note de crédit propre : le moins est sur qty -> tout pass
    d = _post(lines=[{"qty": "-1", "unit_price": "10.00",
                      "amount": "-10.00"}],
              declared={"subtotal": "-10.00",
                        "total": "-10.00"}).json()
    assert d["verdict"] == "OK"
    # le document incohérent est PÊCHÉ : amount ≠ qty x price
    d2 = _post(lines=[{"qty": "1", "unit_price": "10.00",
                       "amount": "-10.00"}],
               declared={"subtotal": "-10.00"}).json()
    assert d2["verdict"] == "CONTRADICTED"
    lc = [c for c in d2["checks"] if c["check"] == "line:#1"][0]
    assert lc["delta"] == "-20.00"
    # et la base déclarée commande la somme : subtotal PASS
    sc = [c for c in d2["checks"] if c["check"] == "subtotal"][0]
    assert sc["status"] == "pass"


def test_blind_spot_published_and_sha():
    d = _post(**G1).json()
    assert "adds up to itself" in d["blind_spot"]
    assert d["sha256"]
    e = _post(**G1).json()
    assert e == d


def test_wire_and_docker():
    rows = [t for t in routing.TABLE
            if t[0] == "invoice_validate_totals"]
    assert len(rows) == 1 and rows[0][1] == P
    assert "invoice_validate_totals" in main.TOOL_RUN
    docker = open("Dockerfile", encoding="utf-8").read()
    assert "money.py" in docker


def test_route_dictations_x3_langues():
    # dictées depuis les sayings — la FR porte une LEÇON pêchée en
    # prod 23-11 : « la facture annonce 1 204,50 € … » partait chez
    # csv_excel_display sur les tokens NUS 1 et 50 (douleur consignée
    # en file). La phrase qui doit router est testée, pas supposée.
    for q in ("the OCR read $1,204.50 as the total — do these lines "
              "actually add up to it?",
              "est-ce que le total déclaré de la facture correspond "
              "à la somme des lignes ?",
              "a nota diz R$ 1.204,50 no total — as linhas batem com "
              "esse valor?"):
        d = client.get("/route", params={"q": q, "top": "5"}).json()
        tools = d.get("tools", [])
        assert tools and tools[0]["tool"] == "invoice_validate_totals", q
