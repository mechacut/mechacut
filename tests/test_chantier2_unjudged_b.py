"""Chantier 2 — the 33 unjudged B rows of SOURCES_TABLE.tsv.

One test per row pins the verdict recorded on the row. Every docstring is the
verbatim sentence from the official text opened for that row (or the rule-3
sentence where no law or standard states the operation). Lot 1 = rows 1-9.
Base: master 5bc85b51; branch lot/chantier2-unjudged-b.
"""
import pytest

import dates
import edtfkit
import serieskit
import shipdeadkit
import densitykit
import retentionkit
import rates
import pricedroprefundkit as prk
import main


# ---------------------------------------------------------------- row 1
def test_ics_parse_tz_forms():
    """RFC 5545 §3.2.19: "The parameter MUST be specified on properties with a
    DATE-TIME value if the DATE-TIME is not either a UTC or a "floating" time."
    """
    def ev(props):
        return ("BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\n" + props +
                "\r\nEND:VEVENT\r\nEND:VCALENDAR")
    tzid = dates.ics_parse(ev("DTSTART;TZID=Europe/Paris:20261209T080000"))
    assert tzid["events"][0]["start"] == "2026-12-09T08:00:00+01:00"
    z = dates.ics_parse(ev("DTSTART:20261209T120000Z\r\n"
                           "DTEND;VALUE=DATE:20261225"))
    assert z["events"][0]["start"] == "2026-12-09T12:00:00+00:00"
    assert z["events"][0]["end"] == "2026-12-25"  # DATE, no TZID (§3.2.19)
    flo = dates.ics_parse(ev("DTSTART:20261209T080000"))
    assert flo["events"][0]["start"] == "2026-12-09T08:00:00"  # floating


# ---------------------------------------------------------------- row 2
def test_marc008_month_only_blanks():
    """LOC MARC21 bd008a, 008/06 code e: "If the day is unknown, uu is used;
    if the detail on the item indicates only the month, blanks are used."
    """
    r = edtfkit.marc008_range("e197705  ")  # real records: month + 2 spaces
    assert r["earliest"] == "1977-05-01"
    assert r["latest"] == "1977-05-31"
    assert "month_only" in r["flags"]
    # the documentation's # form must give the same answer
    assert r == edtfkit.marc008_range("e197705##")
    # fill mixed with other characters stays illegal both sides
    with pytest.raises(edtfkit.DateKitError):
        edtfkit.marc008_range("e19 705##")
    with pytest.raises(edtfkit.DateKitError):
        edtfkit.marc008_range("e19770 5#")


# ---------------------------------------------------------------- row 3
def test_recipe_iso_bundle_week_is_computation():
    """No law or standard states this operation; the citation is the
    computation itself. (RFC 3339 governs the timestamp form, not the ISO
    week date; verified silent on the week half, Abstract and §5.1.)"""
    out, err = main.run_recipe_iso_bundle({"text": "2026-12-09"})
    assert err is None
    iso = out["week"]["iso"]
    assert iso["week_date"] == "2026-W50-3"      # isocalendar, Monday start
    assert iso["week_start"] == "2026-12-07"     # date - (weekday - 1)
    assert iso["week_end"] == "2026-12-13"       # week_start + 6
    assert iso["weeks_in_iso_year"] == 53


# ---------------------------------------------------------------- row 4
def test_series_date_order_cadence_formula():
    """No law or standard states this operation; the citation is the
    computation itself. gap = t[i] - t[i-1]; RFC 3339 §5.1 licenses only the
    lexicographic sort of same-zone strings, not cadence analysis."""
    r = serieskit.series_order([100, 160, 220, 300], 60)
    assert r["gaps"] == [60, 60, 80]
    assert r["on_step"] == 2
    assert r["off_step"] == [{"at": 3, "seconds": 80, "ratio": "4/3"}]
    assert r["strictly_increasing"] is True


# ---------------------------------------------------------------- row 5
def test_pricedrop_darty_window_ean_giftcard():
    """No law or standard states this operation; the citation is the
    computation itself. (Campaign clause 2026-11-02..2026-11-30 could not be
    opened as official text on 2026-12-09 — recorded NO NORM, behaviour kept
    as coded.)"""
    inside = prk.pricedrop_refund("darty", "2026-11-10", "2026-11-20",
                                  100.0, 80.0)
    outside = prk.pricedrop_refund("darty", "2026-11-01", "2026-11-20",
                                   100.0, 80.0)
    assert inside["eligible"] is True
    assert inside["refund_amount"] == "20.00"
    assert inside["claim_by"] == "2026-11-30"
    assert "carte cadeau" in inside["mode"]      # store credit, not cash
    assert outside["eligible"] is False
    assert outside["refund_amount"] == "0.00"


# ---------------------------------------------------------------- row 6
def test_ship_deadline_official_pages_only():
    """USPS: "Recommended send-by dates for expected delivery before
    December 25" — each carrier cited to its own official page; FedEx's
    official 2026 schedule does not list Ground Economy."""
    with pytest.raises(shipdeadkit.ShipDeadError) as ei:
        shipdeadkit.ship_deadline("fedex", "ground-economy")
    assert "does not list FedEx Ground Economy" in str(ei.value)
    assert shipdeadkit.ship_deadline("usps", "ground")["ship_by"] == "2026-12-17"
    assert shipdeadkit.ship_deadline("usps", "priority")["ship_by"] == "2026-12-18"
    assert shipdeadkit.ship_deadline("usps", "priority-express")["ship_by"] == "2026-12-19"
    assert shipdeadkit.ship_deadline("fedex", "overnight")["ship_by"] == "2026-12-23"
    with pytest.raises(shipdeadkit.ShipDeadError):
        shipdeadkit.ship_deadline("ups", "ground")  # zone map, no single day


# ---------------------------------------------------------------- row 7
def test_kitchen_density_is_commercial_chart():
    """No law or standard states this operation; the citation is the
    computation itself. NIST SP 811 Table B.8 states cup -> millilitre only
    (2.365 882 E+02); grams per cup come from the King Arthur chart."""
    d = densitykit.density({"ingredient": "all-purpose flour",
                            "amount": "2", "from": "cup", "to": "g"})
    assert d["density"]["grams_per_cup"] == {"min": "120", "max": "120"}
    assert "King Arthur" in d["source"]
    assert d["result"] == {"min": "240", "max": "240", "unit": "g"}


# ---------------------------------------------------------------- row 8
def test_keep_records_uk_branches():
    """HMRC CH15200: "Records such as invoices should be retained for 6 years
    from the date of issue." — with the OSS 10-year rule, CA 2006 s.388(4)
    3y private / 6y public."""
    v = retentionkit.keep_records("vat_invoice", issued_on="2026-01-15")
    assert v["retain_until"] == "2032-01-15"
    o = retentionkit.keep_records("vat_invoice", issued_on="2026-01-15",
                                  scheme="oss")
    assert o["retain_until"] == "2036-01-15"
    p = retentionkit.keep_records("companies_act_accounting",
                                  made_on="2026-01-15", entity="private")
    assert p["retain_until"] == "2029-01-15"
    q = retentionkit.keep_records("companies_act_accounting",
                                  made_on="2026-01-15", entity="public")
    assert q["retain_until"] == "2032-01-15"


# ---------------------------------------------------------------- row 9
def test_money_rates_inverse_cross_is_computation():
    """No law or standard states this operation; the citation is the
    computation itself. The ECB page publishes daily EUR-based quotes "for
    information purposes only" and states no inverse/cross formula."""
    inv = rates.money_rates(currency_from="USD", currency_to="EUR",
                            date="2026-11-20")
    assert inv["rate"] == "0.9099181074"          # S_EUR / S_USD = 1 / 1.099
    x = rates.money_rates(currency_from="USD", currency_to="JPY",
                          amount="10", date="2026-11-20")
    assert x["rate"] == "158.64422202"            # S_JPY / S_USD
    assert x["converted"] == "1586.44"            # half-even 2dp
    assert x["crossed_through"] == "EUR"
