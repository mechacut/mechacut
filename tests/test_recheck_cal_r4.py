# -*- coding: utf-8 -*-
"""Round 4 Lot 1 — L1-a and L1-b, oracle-backed (Vince 7429109172)."""
from datetime import date

import icskit
import pricedroprefundkit as P
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


# --- L1-a: lowercased DATE-TIME VALUE is refused (RFC 5545 3.3.5) ----------

def _codes(dtstart):
    body = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:%s\nEND:VEVENT\n"
            "END:VCALENDAR\n" % dtstart)
    return [e["code"] for e in icskit.ics_lint(body)["errors"]]


def test_l1a_lowercase_t_is_bad_dtstart():
    # RFC 5545 3.3.5: DATE-TIME uses a capital T. A lowercased t is a
    # non-enumerated value and is case-SENSITIVE (3.1) -> invalid, named.
    assert "bad_dtstart" in _codes("20240102t150000z")


def test_l1a_capital_t_is_clean():
    # the capital T is the only shape accepted; lowercase z is refused too
    # (RFC 5545 3.3.5: capital T AND Z), matching master's value-level rule.
    assert "bad_dtstart" not in _codes("20240102T150000Z")
    assert "bad_dtstart" in _codes("20240102T150000z")


def test_l1a_lowercase_property_and_enumerated_names_stay_accepted():
    # 3.1: property names and enumerated values are case-INSENSITIVE.
    low = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\ndtstart:20240102T150000Z\n"
           "END:VEVENT\nEND:VCALENDAR\n")
    assert "bad_dtstart" not in [e["code"] for e in
                                 icskit.ics_lint(low)["errors"]]


# --- L1-b: Apple FR end rolls off a weekend / French jour férié ------------

def test_l1b_roll_saturday():
    # Saturday 2026-01-24 -> Monday 2026-01-26.
    assert P._roll_fr(date(2026, 1, 24)) == date(2026, 1, 26)


def test_l1b_roll_sunday():
    # Sunday 2026-01-25 -> Monday 2026-01-26.
    assert P._roll_fr(date(2026, 1, 25)) == date(2026, 1, 26)


def test_l1b_roll_1_may_french_holiday():
    # 1 May 2026 is a Friday jour férié -> rolls through Sat -> Mon 05-04.
    assert P._roll_fr(date(2026, 5, 1)) == date(2026, 5, 4)


def test_l1b_roll_easter_monday():
    # Easter Monday 2026-04-06 -> Tuesday 2026-04-07.
    assert P._roll_fr(date(2026, 4, 6)) == date(2026, 4, 7)


def test_l1b_apple_claim_by_never_lands_weekend():
    # delivery Sun 2026-01-11 -> receipt_end Sat 01-24 (rolls to Mon 01-26);
    # drop 2026-01-20 -> claim 02-02. The gate is the rolled receipt end.
    out = P.pricedrop_refund("apple", "2026-01-01", "2026-01-20",
                             "100.00", "90.00", delivery_date="2026-01-11")
    assert out["claim_by"] == "2026-01-26"
    assert "CPC art. 642" in out["roll_rule"]
