# -*- coding: utf-8 -*-
"""Round 4 Lot 3 — R3-1..R3-6, oracle-backed (Rail 7429300724)."""
import json

import pytest
from fastapi.testclient import TestClient

import main
import routing

client = TestClient(main.app)


# --- R3-1: company/Good Friday ne roulent pas (Schedule 1) -----------------

def test_recipe_gb_good_friday_no_roll():
    # Vince 7435178794: Good Friday is common-law (absent from the BFDA
    # Schedule 1) — no roll, safe_pay_by + not_compellable_on.
    r = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "x", "qty": 1, "unit_price": "100"}],
        "invoice_date": "2026-03-04", "terms": "net 30", "jurisdiction": "gb"})
    assert r.status_code == 200
    due = r.json()["due"]
    assert "legal_due" not in due
    assert due["safe_pay_by"] == "2026-04-02"
    assert due["not_compellable_on"] == "2026-04-03"
    assert due["statute_fixes_substitute_date"] is False
    assert due["legal_source"] == "BFDA 1971 s.1(4)"
    assert due["shift_days"] == 0


def test_recipe_gb_easter_monday_roll_no_note():
    # Easter Monday 2026-04-06 is a real Schedule 1 bank holiday -> rolls to
    # Tuesday 2026-04-07, no note.
    r = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "x", "qty": 1, "unit_price": "100"}],
        "invoice_date": "2026-04-06", "terms": "net 0", "jurisdiction": "gb"})
    assert r.status_code == 200
    due = r.json()["due"]
    assert due["legal_due"] == "2026-04-07"
    assert "note" not in due


# --- R3-2: a huge add overflows the calendar -> named 400 -----------------

def test_date_calc_huge_minutes_is_named_400():
    r = client.post("/api/v1/date/calc", json={
        "base": "2026-01-01", "op": "add",
        "params": {"duration": "T5270400000M"}})
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_input"
    assert "beyond the calendar scale" in r.json()["errors"][0]["message"]


# --- R3-3: the timeout reports the real elapsed ---------------------------

def test_timeout_body_carries_elapsed():
    import asyncio
    from types import SimpleNamespace
    old = main.REQUEST_TIMEOUT_S
    main.REQUEST_TIMEOUT_S = 0.1
    try:
        async def call_next(request):
            await asyncio.sleep(10)
            from fastapi.responses import JSONResponse
            return JSONResponse({"ok": True})
        req = SimpleNamespace(method="GET", headers={},
                              url=SimpleNamespace(path="/api/v1/x"))
        resp = asyncio.run(main.hardening(req, call_next))
    finally:
        main.REQUEST_TIMEOUT_S = old
    b = json.loads(resp.body)
    assert b["error"] == "timeout"
    assert "elapsed_s" in b and b["elapsed_s"] >= 0.1


# --- R3-4: named manifest byte bounds ------------------------------------

def test_manifest_bounds_are_named_and_documented():
    assert routing.MANIFEST_BYTE_CEILING == 10240
    assert routing.MANIFEST_FOLD_BUDGET == 8800
    body = routing.manifest_text("x")
    assert len(body.encode()) <= routing.MANIFEST_BYTE_CEILING + 512


# --- R3-5: data-trio carries the invalid-date flag ------------------------

def test_data_trio_carries_dates_invalid_kept():
    r = client.post("/api/v1/recipe/data-trio", json={
        "csv": "date,name\n2026-02-30,ghost\n", "json_text": "{}",
        "urls": ["https://a.b/c", "https://a.b/c"]})
    assert r.status_code == 200
    b = r.json()
    assert any("dates_invalid_kept" in n for n in b["fix_notes"])


# --- R3-6: due format is ISO datetime for non-negative days ----------------

@pytest.mark.parametrize("days", [0, 30])
def test_recipe_invoice_due_format_is_consistent(days):
    r = client.post("/api/v1/recipe/invoice", json={
        "line_items": [{"desc": "x", "qty": 1, "unit_price": "100"}],
        "date": "2026-01-01", "due_days": days})
    assert r.status_code == 200
    due = r.json()["due"]
    # R3-6: an ISO datetime (midnight) for non-negative days.
    assert "T00:00:00" in due


# ------------------------------------------------------------------ D9
def test_d9_gb_saturday_legal_due_not_fixed_by_source():
    # 7437288879: New Year's Day Fri 2027-01-01 rolls to Sat 2027-01-02;
    # BFDA 1971 is silent on Saturday (BEA 1882 s.92 = bills of exchange) ->
    # say so, no invented substitute, no note.
    r = client.post("/api/v1/invoice/payment-due",
                    json={"invoice_date": "2026-12-02", "terms": "net 30",
                          "jurisdiction": "gb"})
    assert r.status_code == 200, r.json()
    b = r.json()
    assert b["applied"]["legal_due"] == "2027-01-02", b
    assert b["applied"]["saturday_compellable_fixed_by_source"] is False, b
    # recipe fuse carries the same field
    r2 = client.post("/api/v1/recipe/invoice-due",
                     json={"line_items": [{"desc": "x", "qty": 2,
                                           "unit_price": "10.50"}],
                           "vat_percent": "20", "invoice_date": "2026-12-02",
                           "terms": "net 30", "jurisdiction": "GB"})
    assert r2.json()["due"]["saturday_compellable_fixed_by_source"] is False, \
        r2.json()
