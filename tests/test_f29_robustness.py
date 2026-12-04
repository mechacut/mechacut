"""F29 regression — malformed input must be a named 4xx, never a 500/hang.

Before this fix, ~20 tools let a Python exception (TypeError, decimal.
InvalidOperation, ValueError, OverflowError…) escape the handler and turn
into an HTTP 500 (or hang) on hostile input. Each tool is now guarded with a
catch-all that refuses the input BY NAME. The bodies below are the exact
classes that reproduced the 500 (pre-fix) / must now 400.
"""
import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)

# (tool, url, malformed body) — every body reproduced a 500/hang before the
# guard; each must now answer 400.
CONFIRMED = [
    ("agent_contexttax", "/api/v1/agent/context-tax",
     {"tools": [{"name": "x", "description": "d",
                 "inputSchema": {"type": "object"}}],
      "window": 3, "turns": 2, "input_per_mtok": "9" * 50}),
    ("agent_costdiff", "/api/v1/agent/cost-diff",
     {"tools_before": [{"name": "a", "description": "d"}],
      "tools_after": [{"name": "b"}],
      "window": 3, "input_per_mtok": "9" * 50}),
    ("check_format", "/api/v1/check/format",
     {"formats": {"a": {"b": [1, 2, {}]}},
      "payload": {"due": "2026-02-30", "sent": "2026-11-21T10:00:00Z",
                  "total": "1,234.5"}}),
    ("csv_diff", "/api/v1/csv/diff",
     {"key": 123, "left": [{"id": "1", "v": "a"}],
      "right": [{"id": "2", "v": "B"}]}),
    ("csv_excel_display", "/api/v1/csv/excel_display",
     {"format": "#.0,,", "value": "9" * 90}),
    ("csv_money_columns", "/api/v1/csv/money_columns",
     {"csv": "a,b\n1,2", "delimiter": "\u00e9\U0001f600\u00e9"}),
    ("display_eei_eu", "/api/v1/display/eei",
     {"area_dm2": "82.3", "declared": "F", "kind": "television",
      "power_w": "9" * 50}),
    ("doc_text", "/api/v1/doc/text", {"pdf_b64": "\u0000"}),
    ("json_map", "/api/v1/json/map",
     {"items": [None], "ops": [{"op": "str"}, {"op": "round",
                                               "places": 2}]}),
    ("ledger_summary", "/api/v1/ledger/summary",
     {"entries": [{"amount": "10.00", "date": "2026-12-31"},
                  {"amount": "-10.00", "date": "2027-01-01"}],
      "opening_balance": "9" * 90}),
    ("money_points", "/api/v1/money/points",
     {"currency": "USD",
      "routes": [{"name": "cash", "cash_price": "9" * 60,
                  "points": "60000"}]}),
    ("recipe_invoice", "/api/v1/recipe/invoice",
     {"line_items": [{"desc": "d", "qty": "9" * 60,
                      "unit_price": "1"}]}),
    ("recipe_payment_run", "/api/v1/recipe/payment-run",
     {"invoices": [{"amount": "100.00", "due": "2026-01-15",
                    "id": "F1"}],
      "payments": [{"amount": "9" * 60, "date": "2026-02-01",
                    "id": "P1"}]}),
    ("recipe_schedule", "/api/v1/recipe/schedule",
     {"count": 3, "cron": "0 10 * * 1", "duration_minutes": 10 ** 40,
      "start": "2026-11-23T00:00:00Z"}),
    ("units_shoe_size", "/api/v1/units/shoe_size", {"foot_mm": "abc"}),
]

# The remaining F29 tools are guarded the same way; bodies below are the
# report's hostile shapes (their exact 500 needed the full fuzz corpus, the
# catch-all covers them regardless). Assert never-5xx.
NEVER_500 = [
    ("foia_sheet_audit", "/api/v1/foia/sheet-audit",
     {"kind": "foia_log",
      "lines": ["000 All Documents, Reports, and Findings Provided by "
                "CrowdStrike in Relation to the DNC"]}),
    ("image_rightsize", "/api/v1/image/rightsize",
     {"data_b64": "iVBORw0KGgoAAAANSUhEUgAAABAAAAAMCAYAAABr5z2B"}),  # noqa
    ("shop_discount_audit", "/api/v1/shop/discount-audit",
     {"as_of": "2026-11-27", "campaign_start": "2026-11-20",
      "claimed_percent": "9" * 60,
      "history": [{"date": "2026-09-15", "price": "30"}]}),
    ("shop_pricedrop_refund", "/api/v1/shop/pricedrop-refund",
     {"purchase_date": "2026-11-20", "drop_date": "2026-12-10",
      "purchase_price": "9" * 60, "new_price": "80"}),
    ("table_pivot", "/api/v1/table/pivot",
     {"agg": "sum", "index": ["month"], "columns": ["region"],
      "values": [None], "data": []}),
]


@pytest.mark.parametrize("tool,url,body", CONFIRMED,
                         ids=[c[0] for c in CONFIRMED])
def test_f29_malformed_body_is_400(tool, url, body):
    r = client.post(url, json=body)
    assert r.status_code == 400, \
        f"{tool}: expected 400, got {r.status_code}: {r.text[:200]}"
    j = r.json()
    assert j["error"] == "invalid_input"


@pytest.mark.parametrize("tool,url,body", NEVER_500,
                         ids=[c[0] for c in NEVER_500])
def test_f29_never_500(tool, url, body):
    r = client.post(url, json=body)
    assert r.status_code != 500, \
        f"{tool}: got 500 {r.text[:200]}"
    assert r.status_code in (200, 400)


def test_f29_real_internal_error_is_still_500(monkeypatch):
    """Garde inverse : la correction ne doit JAMAIS déguiser un vrai bug
    serveur en « malformed input ». On force une erreur interne (RuntimeError,
    hors TypeError/ValueError/ArithmeticError) dans le traitement d'un des
    outils F29 — l'endpoint doit rendre 500, preuve que rien n'est avalé."""
    import pdftext

    def _boom(*a, **k):
        raise RuntimeError("genuine internal fault")

    monkeypatch.setattr(pdftext, "extract_text", _boom)
    # raise_server_exceptions=False : un vrai 500 serveur, pas une re-raise
    # dans le thread de test — c'est précisément ce qu'on veut prouver.
    strict = TestClient(main.app, raise_server_exceptions=False)
    r = strict.post("/api/v1/doc/text", json={"pdf_b64": "aGVsbG8="})
    assert r.status_code == 500, \
        f"true internal error was masked as {r.status_code}: {r.text[:200]}"
