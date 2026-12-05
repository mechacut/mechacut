# -*- coding: utf-8 -*-
"""Lot REC — regression for the 10 recipe/delivery fixes on fix2-rec.

Oracles live OUTSIDE this file (chainlist.org for CAIP, BFDA 1971 + RFC
5545 for due dates, the DOI Handbook for bibliography) — the tests below
replay those facts, they never trust the module's own tables.
"""
import asyncio
import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

import main
import routing

client = TestClient(main.app)


# --------------------------------------------------------------- 1. caip
def test_caip_fantom_opera_chain_250():
    r = client.post("/api/v1/caip/parse", json={"value": "eip155:250"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["chain"] == "Fantom Opera"          # chainlist.org/chain/250
    assert b["chain_known"] is True


# --------------------------------------------------------------- 2. net_ip
def test_net_ip_cidr_points_at_the_cidr_route():
    r = client.post("/api/v1/net/ip", json={"value": "10.0.0.0/8"})
    assert r.status_code == 400
    expected = r.json()["errors"][0]["expected"]
    assert "IPv4 or IPv6 address" in expected
    assert "/api/v1/net/cidr" in expected


# --------------------------------------------------------------- 3. invoice
def test_recipe_invoice_rounds_half_up_not_half_even():
    # 0.025 quantized to 2 dp: HALF_UP -> 0.03 (a till rounds up, not to
    # the even neighbour). The buggy ROUND_HALF_EVEN gave 0.02.
    r = client.post("/api/v1/recipe/invoice", json={
        "line_items": [{"desc": "x", "qty": 1, "unit_price": "0.025"}]})
    assert r.status_code == 200
    assert r.json()["subtotal"] == "0.03"


def test_recipe_invoice_negative_due_days_shifts_backward():
    r = client.post("/api/v1/recipe/invoice", json={
        "line_items": [{"desc": "x", "qty": 1, "unit_price": "10"}],
        "date": "2026-06-15", "due_days": -5})
    assert r.status_code == 200
    # R3-6: due is an ISO datetime (midnight) for negative days too, the same
    # shape as due_days >= 0 — never a bare date, never clamped to 2026-06-15.
    assert r.json()["due"] == "2026-06-10T00:00:00"


# --------------------------------------------------------------- 4. payment run
def test_recipe_payment_run_posts_invoices_with_opposite_sign():
    r = client.post("/api/v1/recipe/payment-run", json={
        "invoices": [{"id": "F1", "amount": "100.00", "due": "2026-01-15"}],
        "payments": [{"id": "P1", "amount": "40.00", "date": "2026-02-03"}]})
    assert r.status_code == 200
    b = r.json()
    assert b["allocation"]["invoices"][0]["outstanding"] == "60.00"
    months = b["summary"]["months"]
    jan = [m for m in months if m["month"] == "2026-01"][0]
    assert jan["inflow"] == "100.00"              # the invoice side enters
    assert months[-1]["closing_balance"] == "60.00"   # 100 - 40, not 40


# --------------------------------------------------------------- 5. clean-json
def test_recipe_clean_json_via_pipeline_defaults_to_minified():
    # style omitted through the pipeline used to AttributeError -> 500.
    r = client.post("/api/v1/pipeline", json={
        "steps": [{"tool": "recipe_clean_json",
                   "args": {"text": "{a:1}"}}]})
    assert r.status_code == 200, r.text
    out = r.json()["output"]
    assert out["text"] == '{"a":1}'               # minified default
    assert out["bytes"] == 7


# --------------------------------------------------------------- 6. data-trio
def test_recipe_data_trio_keeps_an_off_calendar_date():
    # 31/04/2024 is not on the calendar (calendar.monthrange(2024,4)[1]==30)
    r = client.post("/api/v1/recipe/data-trio", json={
        "csv": "date\n31/04/2024", "json_text": "{}",
        "urls": ["http://a.com"]})
    assert r.status_code == 200
    yaml_out = r.json()["output"]
    assert "31/04/2024" in yaml_out               # kept, never re-invented
    assert "2024-04-31" not in yaml_out


def test_recipe_clean_table_counts_invalid_kept_dates():
    r = client.post("/api/v1/recipe/clean-table", json={
        "csv": "date\n31/04/2024"})
    assert r.status_code == 200
    b = r.json()
    assert b["rows"][0]["date"] == "31/04/2024"
    assert any(n.startswith("dates_invalid_kept:1") for n in b["fix_notes"])


# --------------------------------------------------------------- 7. schedule
def test_recipe_schedule_pipeline_without_cron_names_it():
    r = client.post("/api/v1/pipeline", json={
        "steps": [{"tool": "recipe_schedule",
                   "args": {"start": "2026-01-01T00:00:00"}}]})
    assert r.status_code == 400
    b = r.json()
    assert b["errors"][0]["field"] == "cron"
    assert b["step"] == 0 and b["tool"] == "recipe_schedule"


# --------------------------------------------------------------- 8. invoice-due
def test_recipe_invoice_due_gb_good_friday_path():
    # 2026-03-04 + 30d = 2026-04-03 (Good Friday, common-law holiday, ABSENT
    # de la Schedule 1 BFDA 1971). Aucun décalage (Vince 7435178794) :
    # safe_pay_by 2026-04-02, not_compellable_on 2026-04-03.
    r = client.post("/api/v1/recipe/invoice-due", json={
        "line_items": [{"desc": "a", "qty": 2, "unit_price": "10.50"}],
        "vat_percent": "20", "invoice_date": "2026-03-04",
        "terms": "net 30", "jurisdiction": "GB"})
    assert r.status_code == 200
    due = r.json()["due"]
    assert "legal_due" not in due
    assert due["safe_pay_by"] == "2026-04-02"
    assert due["not_compellable_on"] == "2026-04-03"
    assert due["statute_fixes_substitute_date"] is False
    assert due["shift_days"] == 0


# --------------------------------------------------------------- 9. biblio
def test_recipe_biblio_verify_syntax_never_existence():
    r = client.post("/api/v1/recipe/biblio-verify", json={
        "refs": ["Smith J. Nature. 2020. doi:10.1038/nature12373."]})
    assert r.status_code == 200
    d = r.json()
    doi = d["results"][0]["dois"][0]
    assert doi["normalized"] == "10.1038/nature12373"
    assert doi["valid"] is True
    assert d["results"][0]["status"] == "syntax_only"


def test_biblio_catalogue_stops_claiming_existence():
    spec = next(s for s in main.RECIPE_SPECS
                if s["name"] == "recipe_biblio_verify")
    assert "existence flags" not in spec["description"]
    purpose = next(t[3] for t in routing.TABLE
                   if t[0] == "recipe_biblio_verify")
    assert "existence flags" not in purpose


# --------------------------------------------------------------- 10. normalize
def test_text_normalize_empty_body_is_a_named_400():
    r = client.post("/api/v1/pipeline", json={
        "steps": [{"tool": "text_normalize", "args": {}}]})
    assert r.status_code == 400
    assert r.json()["errors"][0]["field"] == "text"


def test_text_normalize_nfd_keeps_five_code_points():
    r = client.post("/api/v1/text/normalize",
                    json={"text": "caf\u00e9", "form": "NFD"})
    assert r.status_code == 200
    assert r.json()["codepoints"] == 5


# ------------------------------------------- delivery layer
def test_delivery_money_aging_wired_into_tool_run():
    assert "money_aging" in main.TOOL_RUN


def test_delivery_pipeline_names_the_live_tool_count():
    r = client.post("/api/v1/pipeline", json={
        "steps": [{"tool": "nope", "args": {}}]})
    assert r.status_code == 400
    expected = r.json()["errors"][0]["expected"]
    assert ("%d" % len(routing.TABLE)) in expected     # not the literal 53


def test_delivery_manifest_within_live_ceiling():
    body = client.get("/agent/manifest").text
    # The 8.8 KB "fold-budget" in routing.py's docstring is stale: the
    # manifest contract — one full name+path+tier line per TABLE entry
    # (pinned by 13+ bundle tests) plus the head pointers (pins b90 /
    # b0:154) — cannot be expressed in 8800 bytes. The live test ceiling
    # was relaxed to 10240 on 01-12 (documented in test_bundle0). We
    # assert the tightest honest bound: the body stays under that.
    assert len(body.encode("utf-8")) < 10240


def test_delivery_proposals_registry_in_table():
    names = {t[0] for t in routing.TABLE}
    assert "proposals_registry" in names


def test_delivery_mcp_tool_run_table_aligned():
    mcp = {t["name"] for t in main.MCP_TOOLS}
    assert mcp == set(main.TOOL_RUN) == {t[0] for t in routing.TABLE}


def test_delivery_413_carries_security_headers():
    r = client.post("/api/v1/json/repair", json={"text": "x" * 6_000_000})
    assert r.status_code == 413
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "no-referrer"


def test_delivery_streamed_body_cap():
    class _Req:
        def __init__(self, chunks):
            self._chunks = chunks
            self._body = None

        async def stream(self):
            for c in self._chunks:
                yield c

    over = asyncio.run(main._read_body_capped(
        _Req([b"x" * (main.MAX_BODY_BYTES + 100)])))
    assert over is None                             # capped on the raw stream
    tiny = asyncio.run(main._read_body_capped(_Req([b"hello"])))
    assert tiny == b"hello"


def test_delivery_timeout_cuts_an_async_hang():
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
    assert resp.status_code == 504
    assert json.loads(resp.body)["error"] == "timeout"


def test_delivery_redlines_refuses_catastrophic_regex_fast():
    import time
    t0 = time.time()
    r = client.post("/api/v1/check/redlines", json={
        "text": "a" * 30 + "!", "rules": {"forbid_regex": ["(a+)+$"]}})
    assert r.status_code == 400                       # never hangs forever
    assert time.time() - t0 < 5
    assert "forbid_regex" in r.json()["errors"][0]["field"]


def test_delivery_uncaught_exception_is_a_json_envelope():
    scope = {"type": "http", "method": "POST", "path": "/api/v1/x",
             "headers": [], "query_string": b"", "client": ("t", 1)}
    req = main.Request(scope)
    resp = asyncio.run(main._uncaught_handler(req, ValueError("boom")))
    assert resp.status_code == 500
    b = json.loads(resp.body)
    assert b["error"] == "internal_error"
    assert isinstance(b["message"], str)
    # the 500 envelope now carries the same security headers as success
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["referrer-policy"] == "no-referrer"


def test_redlines_max_bytes_must_be_integer_not_list():
    r = client.post("/api/v1/check/redlines",
                    json={"text": "hello", "rules": {"max_bytes": [1]}})
    assert r.status_code == 400                          # named, never 500
    assert "max_bytes" in r.json()["errors"][0]["message"]


def test_redlines_forbid_words_must_be_list_not_string():
    r = client.post("/api/v1/check/redlines",
                    json={"text": "a secret", "rules": {"forbid_words": "secret"}})
    assert r.status_code == 400
    assert "forbid_words" in r.json()["errors"][0]["message"]


def test_recipe_schedule_huge_duration_is_400():
    r = client.post("/api/v1/recipe/schedule", json={
        "cron": "0 0 * * 1", "start": "2026-01-01T00:00:00Z",
        "duration_minutes": 10 ** 18})
    assert r.status_code == 400                          # OverflowError -> 400


def test_contexttax_quote_key_is_consistent_not_500():
    r = client.post("/api/v1/agent/context-tax",
                    json={"tools": [{"name": "a\"b", "description": "x"}]})
    assert r.status_code == 200
    assert r.json()["tools"] == 1


def test_proposals_registry_mcp_and_pipeline_call():
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1,
                                  "method": "tools/call",
                                  "params": {"name": "proposals_registry",
                                             "arguments": {}}})
    assert r.status_code == 200
    assert r.json()["result"]["content"][0]["type"] == "text"
    r = client.post("/api/v1/pipeline",
                    json={"steps": [{"tool": "proposals_registry",
                                     "args": {}}]})
    assert r.status_code == 200


def test_gb_xmas_not_compellable_no_roll():
    # Vince 7435178794: Christmas Day (common-law) is ABSENT from the BFDA
    # Schedule 1, so s.1(4) does not roll it — safe_pay_by 12-24,
    # not_compellable_on 12-25, no invented legal_due.
    r = client.post("/api/v1/invoice/payment-due", json={
        "invoice_date": "2026-11-25", "terms": "net 30", "jurisdiction": "gb"})
    b = r.json()
    gb = b["jurisdictions"]["gb"]
    assert "legal_due" not in gb
    assert gb["safe_pay_by"] == "2026-12-24"
    assert gb["not_compellable_on"] == "2026-12-25"
    assert gb["statute_fixes_substitute_date"] is False
    assert gb["shift_days"] == 0


def test_gb_good_friday_not_compellable_no_roll():
    # Vince 7435178794: Good Friday (common-law) is not a bank holiday under
    # BFDA 1971 Schedule 1 — no roll, safe_pay_by 2026-04-02,
    # not_compellable_on 2026-04-03, no note.
    r = client.post("/api/v1/invoice/payment-due", json={
        "invoice_date": "2026-03-04", "terms": "net 30", "jurisdiction": "gb"})
    b = r.json()
    gb = b["jurisdictions"]["gb"]
    assert "legal_due" not in gb
    assert gb["safe_pay_by"] == "2026-04-02"
    assert gb["not_compellable_on"] == "2026-04-03"
    assert gb["statute_fixes_substitute_date"] is False
    assert "note" not in b.get("applied", {})


def test_gb_saturday_note_absent_on_monday_bank_holiday():
    # R3-1: Easter Monday 2026-04-06 (a TRUE bank holiday) rolls to Tuesday
    # 2026-04-07 — the Saturday-stop note must NOT appear there.
    r = client.post("/api/v1/invoice/payment-due", json={
        "invoice_date": "2026-04-06", "terms": "net 0", "jurisdiction": "gb"})
    b = r.json()
    assert b["applied"]["legal_due"] == "2026-04-07"
    assert "note" not in b["applied"]


def test_delivery_strict_coercion_rejects_bool_and_truthy_strings():
    # a JSON bool must not coerce into an int field (window), and a
    # truthy string must not coerce into a bool field (allow).
    r = client.post("/api/v1/agent/context-tax",
                    json={"tools": [{"name": "a"}], "window": True})
    assert r.status_code == 400
    r = client.post("/api/v1/check/allowlist", json={
        "rules": [{"subject": "a", "action": "b", "allow": "yes"}],
        "requests": [{"subject": "a", "action": "b"}]})
    assert r.status_code == 400
