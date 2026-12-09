"""lot/law-align: each handler against the text that governs it.

number_spell is not in this lot. The 1990 Rapport says the old spellings
remain tolerated, and spell.py is left unchanged.
"""
from decimal import Decimal

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def post(path, body):
    return client.post(path, json=body)


def test_maya_584285_is_refused_with_the_sentence():
    r = post("/api/v1/date/long-count",
             {"long_count": "13.0.0.0.0", "correlation": "gmt-584285"})
    assert r.status_code == 400
    msg = r.json()["errors"][0]["message"]
    assert "584,285 must be reduced to 584,283" in msg
    ok = post("/api/v1/date/long-count",
              {"long_count": "13.0.0.0.0", "correlation": "gmt-584283"})
    assert ok.status_code == 200
    assert ok.json()["gregorian"] == "2012-12-21"


def test_p03_identity_and_equation_37():
    r = post("/api/v1/astro/precess",
             {"ra": "0:00:00", "dec": "0:00",
              "from_epoch": "2000", "to_epoch": "2000", "digits": 6})
    assert r.status_code == 200, r.text
    assert r.json()["output"]["ra_dms"] == "00:00:00.000000"
    r = post("/api/v1/astro/precess",
             {"ra": "0:00:00", "dec": "0:00",
              "from_epoch": "2000", "to_epoch": "2100"})
    psi = Decimal(r.json()["p03_arcsec"]["to"]["psi_A"])
    assert psi == Decimal("5037.4014924059")


def test_eu_aprc_includes_charges_and_refuses_when_omitted():
    missing = post("/api/v1/money/interest-eu", {
        "drawdowns": [{"amount": "1000", "t_years": "0"}],
        "repayments": [{"amount": "1120", "t_years": "1"}],
        "interval_basis": "12_equal_months"})
    assert missing.status_code == 400
    assert "charges" in missing.text
    bare = post("/api/v1/money/interest-eu", {
        "drawdowns": [{"amount": "1000", "t_years": "0"}],
        "repayments": [{"amount": "1120", "t_years": "1"}],
        "charges": [],
        "interval_basis": "12_equal_months"})
    assert bare.status_code == 200, bare.text
    assert bare.json()["apr_percent"] == "12.0"
    charged = post("/api/v1/money/amortize-eu", {
        "drawdowns": [{"amount": "1000", "t_years": "0"}],
        "repayments": [{"amount": "1120", "t_years": "1"}],
        "charges": [{"amount": "10", "t_years": "0"}],
        "interval_basis": "12_equal_months"})
    assert charged.status_code == 200, charged.text
    body = charged.json()
    assert body["charge_count"] == 1
    # 1000 = 10 + 1120/(1+X) => X = 1120/990 - 1 = 13.1313...% -> 13.1
    assert body["apr_percent"] == "13.1"
    assert "installment" in body["schedule_note"]


def test_us_appendix_j_nominal_apr():
    # i = 0.01, 12 unit-periods, payment the exact annuity of 1000.
    i = Decimal("0.01")
    growth = (1 + i) ** 12
    pay = (Decimal(1000) * i * growth / (growth - 1))
    r = post("/api/v1/money/interest-us", {
        "amount_financed": "1000",
        "unit_periods_per_year": 12,
        "method": "actuarial",
        "payments": [{"amount": format(pay, "f"),
                      "unit_periods": str(k)} for k in range(1, 13)]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert Decimal(body["annual_percentage_rate_percent"]).quantize(
        Decimal("0.0001")) == Decimal("12.0000")
    assert "(b)(1)" in body["nominal"]
    sched = post("/api/v1/money/amortize-us", {
        "amount_financed": "1000",
        "unit_periods_per_year": 12,
        "method": "united_states_rule",
        "unit_period_rate": "0.01",
        "payments": [{"amount": "5.00", "unit_periods": "1"},
                     {"amount": "20.00", "unit_periods": "2"}]})
    assert sched.status_code == 200, sched.text
    assert sched.json()["schedule"][0]["postponed"] is True


def test_prior_price_missing_and_lowest_and_successive():
    r = post("/api/v1/money/discount",
             {"price": "100", "steps": [{"type": "percent", "value": "30"}]})
    assert r.status_code == 200, r.text
    assert r.json()["prior_price"]["legal_reference_price_status"] == "missing"
    assert "legal reference price is missing" in r.json()["prior_price"]["legal_note"]
    r = post("/api/v1/money/discount", {
        "price": "80",
        "steps": [{"type": "percent", "value": "10"}],
        "prior_prices": ["100", "90", "95"]})
    assert r.json()["prior_price"]["legal_reference_price"] == "90"
    r = post("/api/v1/fiche/soldes2", {"slots": {
        "price": "100", "pct1": "30%", "pct2": "20%",
        "successive_determined_period": True}})
    assert r.status_code == 200, r.text
    assert r.json()["prior_price"]["legal_reference_price"] == "100"
    assert r.json()["prior_price"]["legal_reference_price_status"] == (
        "price_before_first_reduction")
    r = post("/api/v1/money/bogo",
             {"offer": "bogo_free", "pairs": [["40.00", "40.00"]]})
    assert r.json()["prior_price"]["legal_reference_price"] is None


def test_bowditch_nm_and_horizon_default():
    # §1208 example 1 prints 78.23° = 4,693.8 nm from cos D = 0.204.
    # The cosine with full precision is 78.2256°, which the text's own
    # sentence allows: rounding generates differences.
    r = post("/api/v1/geo/distance",
             {"a": {"lat": -22, "lon": 116}, "b": {"lat": -20, "lon": 31}})
    assert r.status_code == 200, r.text
    deg = Decimal(r.json()["central_angle_deg"])
    assert abs(deg - Decimal("78.23")) < Decimal("0.01")
    assert "60" in r.json()["units"]["nautical_miles"]
    assert "Not stated by §1208" in r.json()["units"]["meters"]
    h = post("/api/v1/geo/horizon",
             {"mode": "horizon", "observer_height_m": "45.72", "digits": 1})
    assert h.status_code == 200, h.text
    assert h.json()["horizon"]["nautical_miles"] == "14.3"
    assert h.json()["refraction"]["value"] == "0.8279"
    drop = post("/api/v1/geo/horizon",
                {"mode": "drop", "distance_m": "1000", "digits": 1})
    assert drop.json()["result"] is None
    assert "do not state a curvature drop" in drop.json()["silent"]


def test_lower_interest_untouched_and_not_yet_due_left():
    r = post("/api/v1/ledger/apply-payments", {
        "invoices": [
            {"id": "A", "due": "2026-01-01", "amount": "100.00",
             "interest": "5"},
            {"id": "B", "due": "2026-01-01", "amount": "200.00",
             "interest": "5"},
            {"id": "C", "due": "2026-01-01", "amount": "100.00",
             "interest": "1"}],
        "payments": [{"id": "P", "date": "2026-01-02", "amount": "100.00"}]})
    assert r.status_code == 200, r.text
    inv = {x["id"]: x for x in r.json()["invoices"]}
    assert inv["C"]["applied"] == "0.00"
    assert inv["A"]["applied"] != "0.00"
    later = post("/api/v1/ledger/apply-payments", {
        "invoices": [
            {"id": "D", "due": "2026-02-01", "amount": "100.00"}],
        "payments": [{"id": "P", "date": "2026-01-02", "amount": "40.00"}]})
    note = later.json()["payments"][0]["allocations"][-1]["note"]
    assert "not yet due" in note
    assert later.json()["payments"][0]["leftover"] == "40.00"


def test_proportional_non_cent_is_applied():
    r = post("/api/v1/ledger/apply-payments", {
        "invoices": [
            {"id": "A", "due": "2026-01-01", "amount": "100.00"},
            {"id": "B", "due": "2026-01-01", "amount": "200.00"}],
        "payments": [{"id": "P", "date": "2026-01-02", "amount": "100.00"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["payments"][0]["leftover"] == "0.00"
    amounts = {a["invoice"]: a["amount"]
               for a in body["payments"][0]["allocations"]}
    assert amounts["A"] == "100/3"
    assert "shares are exact" in body["payments"][0]["allocations"][0]["note"]


def test_indicated_payment_covers_the_debt():
    # Art. 1342-10 al.1. A payment at least the open amount is 200,
    # and the surplus stays leftover.
    r = post("/api/v1/ledger/apply-payments", {
        "invoices": [
            {"id": "A", "due": "2026-01-01", "amount": "100.00"},
            {"id": "B", "due": "2026-06-01", "amount": "200.00"}],
        "payments": [{"id": "P", "date": "2026-01-02", "amount": "160.00",
                      "impute": "A"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["payments"][0]["leftover"] == "60.00"
    assert body["invoices"][0]["applied"] == "100.00"
    assert body["invoices"][1]["applied"] == "0.00"
    assert "surplus" in body["payments"][0]["allocations"][-1]["note"]


def test_fractional_surplus_reaches_the_lower_cent_group():
    # Higher interest 9 takes 2.00 as 2/3 and 4/3. The next 5.00
    # closes that group with an exact Fraction surplus of 4.00, which the
    # lower interest group then splits in whole cents.
    r = post("/api/v1/ledger/apply-payments", {
        "invoices": [
            {"id": "H1", "due": "2026-01-01", "amount": "1.00",
             "interest": "9"},
            {"id": "H2", "due": "2026-01-01", "amount": "2.00",
             "interest": "9"},
            {"id": "L1", "due": "2026-01-01", "amount": "2.00",
             "interest": "1"},
            {"id": "L2", "due": "2026-01-01", "amount": "3.00",
             "interest": "1"}],
        "payments": [
            {"id": "P1", "date": "2026-01-02", "amount": "2.00"},
            {"id": "P2", "date": "2026-01-03", "amount": "5.00"}]})
    assert r.status_code == 200, r.text
    inv = {x["id"]: x for x in r.json()["invoices"]}
    assert inv["H1"]["applied"] == "1.00"
    assert inv["H2"]["applied"] == "2.00"
    assert inv["L1"]["applied"] == "1.60"
    assert inv["L2"]["applied"] == "2.40"
    assert r.json()["payments"][1]["leftover"] == "0.00"


def _fr(text):
    from fractions import Fraction
    if text is None:
        return Fraction(0)
    if "/" in text:
        n, d = text.split("/")
        return Fraction(int(n), int(d))
    return Fraction(text)


def _conserves(body):
    paid = sum(_fr(p["amount"]) for p in body["payments"])
    applied = sum(_fr(i["applied"]) for i in body["invoices"])
    unapplied = _fr(body["unapplied_total"])
    left = sum(_fr(p["leftover"]) for p in body["payments"])
    assert applied + unapplied == paid
    assert left == unapplied


def test_fraction_then_later_date_conserves():
    # A and B share a day, so the first 100 is 100/3 and 200/3.
    # The next 400, on a later due date, must stay exact and add up.
    invoices = [
        {"id": "A", "due": "2026-01-01", "amount": "100.00"},
        {"id": "B", "due": "2026-01-01", "amount": "200.00"},
        {"id": "C", "due": "2026-01-15", "amount": "50.00"}]
    payments = [
        {"id": "P1", "date": "2026-02-01", "amount": "100.00"},
        {"id": "P2", "date": "2026-02-01", "amount": "400.00"}]
    r = post("/api/v1/ledger/apply-payments",
             {"invoices": invoices, "payments": payments})
    assert r.status_code == 200, r.text
    _conserves(r.json())
    invoices.append({"id": "D", "due": "2026-01-15", "amount": "50.00"})
    r2 = post("/api/v1/ledger/apply-payments",
              {"invoices": invoices, "payments": payments})
    assert r2.status_code == 200, r2.text
    _conserves(r2.json())


def test_indicated_on_a_fractional_open_conserves():
    r = post("/api/v1/ledger/apply-payments", {
        "invoices": [
            {"id": "A", "due": "2026-01-01", "amount": "100.00"},
            {"id": "B", "due": "2026-01-01", "amount": "200.00"}],
        "payments": [
            {"id": "P1", "date": "2026-02-01", "amount": "100.00"},
            {"id": "P2", "date": "2026-02-02", "amount": "150.00",
             "impute": "A"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["payments"][1]["leftover"] == body["unapplied_total"]
    assert body["payments"][1]["leftover"] == "250/3"
    assert "83.33" not in body["payments"][1]["leftover"]
    _conserves(body)


def test_proportional_surplus_stays_on_the_payment():
    r = post("/api/v1/ledger/apply-payments", {
        "invoices": [
            {"id": "A", "due": "2026-01-01", "amount": "100.00"},
            {"id": "B", "due": "2026-01-01", "amount": "200.00"}],
        "payments": [
            {"id": "P1", "date": "2026-01-02", "amount": "100.00"},
            {"id": "P2", "date": "2026-01-03", "amount": "250.00"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["payments"][1]["leftover"] == "50.00"
    assert body["unapplied_total"] == "50.00"


def test_payment_tie_is_proportional():
    r = post("/api/v1/ledger/apply-payments", {
        "invoices": [
            {"id": "A", "due": "2026-01-01", "amount": "100.00"},
            {"id": "B", "due": "2026-01-01", "amount": "100.00"}],
        "payments": [{"id": "P", "date": "2026-01-02", "amount": "100.00"}]})
    assert r.status_code == 200, r.text
    alloc = {a["invoice"]: a["amount"]
             for a in r.json()["payments"][0]["allocations"]}
    assert alloc == {"A": "50.00", "B": "50.00"}
    run = post("/api/v1/recipe/payment-run", {
        "invoices": [
            {"id": "A", "due": "2026-01-01", "amount": "100.00"},
            {"id": "B", "due": "2026-01-01", "amount": "100.00"}],
        "payments": [{"id": "P", "date": "2026-01-02", "amount": "100.00"}]})
    assert run.status_code == 200, run.text
    alloc = {a["invoice"]: a["amount"]
             for a in run.json()["allocation"]["payments"][0]["allocations"]}
    assert alloc == {"A": "50.00", "B": "50.00"}


def test_instance_equality_rejects_number_versus_string():
    r = post("/api/v1/check/agreement",
             {"payloads": [{"x": 2.5}, {"x": "2.5"}]})
    assert r.json()["agree"] is False
    assert r.json()["divergences"][0]["kind"] == "type"
    r = post("/api/v1/check/agreement",
             {"payloads": [{"x": 2.5}, {"x": 2.50}]})
    assert r.json()["agree"] is True
    r = post("/api/v1/eval/compare", {"expected": 2.5, "got": "2.5"})
    assert r.json()["verdict"] == "WRONG"
    r = post("/api/v1/eval/compare", {"expected": 2.5, "got": 2.50})
    assert r.json()["verdict"] == "OK"
    assert "§4.2.2" in r.json()["note"]
