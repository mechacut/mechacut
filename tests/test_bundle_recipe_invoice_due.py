# -*- coding: utf-8 -*-
"""recipe_invoice_due — invoice amounts + real due date in one POST.

Composition de DEUX transforms déjà shipped (recipe_invoice ->
invoice_payment_due), rejouées en interne, jamais par HTTP : les montants
(lignes -> subtotal/vat/total + mots) puis l'échéance nommée par
juridiction (weekend roll par statute). Les deux golds du contrat
(~/.hermes/cache/scratch/contract-recipe_invoice_due.json) sont LOI —
rejoués mot pour mot, y compris la forme fermée du bloc due :

- FR (aucun report statutaire) -> due = {terms, calendar_due, jurisdiction}
- DE (§ 193 BGB, report par la LOI) -> due = {terms, jurisdiction, note}

Exact decimal arithmetic, never stores the document.
"""
from fastapi.testclient import TestClient

import main


client = TestClient(main.app)


def test_gold_fr_calendar_due():
    r = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "a", "qty": 2, "unit_price": "10.00"}],
        "vat_percent": "20",
        "invoice_date": "2026-12-01",
        "terms": "net 30",
        "jurisdiction": "FR"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["currency"] == "EUR"
    assert j["subtotal"] == "20.00"
    assert j["vat"] == "4.00"
    assert j["total"] == "24.00"
    assert j["total_words"] == "vingt-quatre euros"
    # F15 (audit Cursor 04-12) : la recipe rend DESORMAIS legal_due
    # partout — le pin bouge avec le champ corrige.
    assert j["due"] == {"terms": "net 30",
                        "calendar_due": "2026-12-31",
                        "legal_due": "2026-12-31",
                        "jurisdiction": "FR"}


def test_gold_de_statutory_note():
    r = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "b", "qty": 1, "unit_price": "100.00"}],
        "vat_percent": "0",
        "invoice_date": "2026-03-01",
        "terms": "net 30",
        "jurisdiction": "DE"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["subtotal"] == "100.00"
    assert j["vat"] == "0.00"
    assert j["total"] == "100.00"
    assert j["due"] == {"terms": "net 30",
                        "jurisdiction": "DE",
                        "legal_due": "2026-03-31",
                        "shift_days": 0,
                        "note": "weekend rolls forward per BGB 193"}


def test_tout_le_determinisme_vient_du_sha():
    r1 = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "a", "qty": 2, "unit_price": "10.00"}],
        "vat_percent": "20", "invoice_date": "2026-12-01",
        "terms": "net 30", "jurisdiction": "FR"})
    r2 = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "a", "qty": 2, "unit_price": "10.00"}],
        "vat_percent": "20", "invoice_date": "2026-12-01",
        "terms": "net 30", "jurisdiction": "FR"})
    assert r1.content == r2.content
    assert len(r1.json()["sha256"]) == 64


def test_cle_inconnue_refusee_par_le_nom():
    r = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "a", "qty": 2, "unit_price": "10.00"}],
        "vat_percent": "20", "invoice_date": "2026-12-01",
        "terms": "net 30", "jurisdiction": "FR", "pays": "FR"})
    assert r.status_code == 400
    assert "Extra inputs are not permitted" in r.text


def test_juridiction_hors_table_refusee():
    r = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "a", "qty": 2, "unit_price": "10.00"}],
        "vat_percent": "20", "invoice_date": "2026-12-01",
        "terms": "net 30", "jurisdiction": "JP"})
    assert r.status_code == 400
