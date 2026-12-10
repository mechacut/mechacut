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
import money
import spell
import dimkit
import units
import taxid
import ethabi
import standingskit as sk
import micro
import htmltext
import context
import checkers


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
    # month blanks are code e only (bd008a "e - Detailed date")
    with pytest.raises(edtfkit.DateKitError):
        edtfkit.marc008_range("s197705  ")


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


# ================================================================ lot 2
# rows 10-17: TSV 93, 98, 107, 109, 122, 144, 153, 158


# ---------------------------------------------------------------- row 10
def test_num_fx_caller_rate_half_even():
    """No law or standard states this operation; the citation is the
    computation itself. The ECB page states its rates are "published for
    information purposes only" and no conversion or rounding formula."""
    from money import num_fx
    r = num_fx("1", "0.0125", "USD")
    assert r["result"] == "0.01" and r["method"] == "half_even"
    assert num_fx("1", "0.005", "USD")["result"] == "0.00"   # tie -> even
    assert num_fx("1", "0.015", "USD")["result"] == "0.02"   # tie -> even
    assert num_fx("1", "0.025", "USD")["result"] == "0.02"   # tie -> even
    assert num_fx("100", "1.234567", "JPY")["result"] == "123"  # 0 dp


# ---------------------------------------------------------------- row 11
def test_words_pair_verdicts_are_computation():
    """No law or standard states this operation; the citation is the
    computation itself. (SI Brochure §5.4.4 governs the decimal marker and
    grouping only — silent on spelled-number equivalence.)"""
    r = spell.words_pair("deux (2) et vingt (19)")
    assert r["verdict"] == "MISMATCH"
    assert [p["agree"] for p in r["pairs"]] == [True, False]
    assert r["pairs"][1]["word_value"] == "20"
    assert spell.words_pair("deux 2")["verdict"] == "NO_PAIR"


# ---------------------------------------------------------------- row 12
def test_dimweight_divisor_is_caller_argument():
    """No law or standard states this operation; the citation is the
    computation itself. The opened UPS FAQ sentence is verbatim but the page
    is a carrier price sheet, not a standard (139/166 are its own values)."""
    d = dimkit.run_dimweight({"dims": {"l": 12, "w": 12, "h": 12,
                                       "unit": "in"},
                              "actual_weight": {"value": 1, "unit": "lb"},
                              "rules": [{"name": "r139", "divisor": "139",
                                         "divisor_unit": "in3_lb",
                                         "dim_round": "ceil",
                                         "weight_step": "1"}]})
    res = d["results"][0]
    assert res["billed_weight"] == "13"          # 1728/139 -> ceil
    assert res["governs"] == "dimensional"
    with pytest.raises(dimkit.DimError):
        dimkit.run_dimweight({"dims": {"l": 1, "w": 1, "h": 1, "unit": "in"},
                              "actual_weight": {"value": 1, "unit": "lb"},
                              "rules": [{"name": "x", "divisor": "139",
                                         "divisor_unit": "in3/lb",
                                         "dim_round": "ceil",
                                         "weight_step": "1"}]})


# ---------------------------------------------------------------- row 13
def test_units_convert_exact_sp811_factors():
    """NIST SP 811: "Factors in boldface are exact" — inch 2.54 cm,
    mile 1.609 344 km, nmi 1852 m, lb 4.535 923 7 E-01 kg. The text is
    silent on league (0 occurrences): league = 3 x exact mi is local."""
    c = units.units_convert
    assert c("1", "inch", "cm")["value"] == "2.54"
    assert c("1", "mile", "km")["value"] == "1.609344"
    assert c("1", "nmi", "km")["value"] == "1.852"
    assert c("1", "lb", "kg")["value"] == "0.45359237"
    assert c("1", "league", "km")["value"] == "4.828032"  # 3 x exact mile


# ---------------------------------------------------------------- row 14
def test_taxid_branches_per_opened_texts():
    """INSEE: "Les numéros SIREN, NIC et SIRET intègrent le mécanisme de
    contrôle de parité connu sous le nom de formule (ou clé) de Luhn."
    Guia de validação M19.2.1.ii ponto 1.2: « Se o resto for 0 ou 1, o dígito de controle será
    0 / Se for outro algarismo x, o dígito de controle será o resultado de
    11 - x » ; gamme 8 « deixou de ser utilizado, já não é válido ».
    VIES: "The European Commission cannot divulge these algorithms."
    """
    v = taxid.tax_validate
    assert v("120 027 016")["valid"] is True            # INSEE's own SIREN
    assert v("123 456 789")["valid"] is False           # INSEE example
    assert v("12002701600563", "siret")["valid"] is True  # SIRENE siege
    assert v("18.781.203/0001-28", "cnpj")["valid"] is True  # manual ex.
    # NIF gamas + plain mod-11 (VIES SOAP cross-checked 2026-12-09):
    assert v("509706703", "nif_pt")["valid"] is True    # registered in VIES
    assert v("509706708", "nif_pt")["valid"] is False   # VIES: false
    assert v("800000005", "nif_pt")["valid"] is False   # gama 8 périmée,
    # refusée même avec une clef mod-11 exacte
    assert v("900000007", "nif_pt")["valid"] is True    # gama 90 ok
    assert v("450000001", "nif_pt")["valid"] is True    # gama 45 ok


# ---------------------------------------------------------------- row 15
def test_receipt_match_follows_abi_events_spec():
    """Solidity ABI spec: "Log entries provide the contract's address, a
    series of up to four topics..." and "topics[0] :
    keccak(EVENT_NAME+"("+EVENT_ARGS.map(canonical_type_of).join(",")+")")"."""
    log = {"address": "0x" + "ab" * 20,
           "topics": ["0x" + ethabi.TRANSFER_TOPIC,
                      "0x" + "0" * 24 + "11" * 20,
                      "0x" + "0" * 24 + "22" * 20],
           "data": "0x" + "{:064x}".format(1000)}
    m = ethabi.receipt_match([log], {"topic": "Transfer",
                                     "from": "0x" + "11" * 20,
                                     "to": "0x" + "22" * 20,
                                     "value": 1000})
    assert m["pass"] is True and m["matched"] == 1
    assert m["matches"][0]["value"] == "1000"
    assert ethabi.receipt_match([log], {"topic": "Approval"})["matched"] == 0


# ---------------------------------------------------------------- row 16
def test_h2h_goal_diff_is_gf_minus_ga_within_tied_group():
    """RFEF Reglamento General CD 24.04.2025, Art. 224.3 b): "Por la mayor
    diferencia de goles a favor y en contra, considerando únicamente, los
    partidos jugados entre sí por los clubs empatados." """
    teams = [{"name": "X", "won": 1, "drawn": 0, "lost": 1, "gf": 7, "ga": 3},
             {"name": "Y", "won": 1, "drawn": 0, "lost": 1, "gf": 2, "ga": 7},
             {"name": "Z", "won": 1, "drawn": 0, "lost": 1, "gf": 3, "ga": 2}]
    results = [{"home": "X", "away": "Y", "hg": 7, "ag": 0},
               {"home": "Y", "away": "Z", "hg": 2, "ag": 0},
               {"home": "Z", "away": "X", "hg": 3, "ag": 0}]
    r = sk.rank("laliga_rfef_2019", teams, results)
    assert r["order"] == ["X", "Z", "Y"]          # h2h diffs +4 / +1 / -5
    assert r["decided_by"]["X"] == "head_to_head_goal_diff"
    # the pre-fix expression p-ga ranked Z (+1) ahead of X (0) — pinned out
    # season totals must not enter Art. 224.3 b (únicamente los partidos
    # jugados entre sí). Pure h2h gd is X +2, Z 0, Y -2.
    dirty = [{"name": "X", "won": 1, "drawn": 0, "lost": 1, "gf": 3, "ga": 100},
             {"name": "Y", "won": 1, "drawn": 0, "lost": 1, "gf": 1, "ga": 3},
             {"name": "Z", "won": 1, "drawn": 0, "lost": 1, "gf": 50, "ga": 1}]
    dirty_res = [{"home": "X", "away": "Y", "hg": 3, "ag": 0},
                 {"home": "Y", "away": "Z", "hg": 1, "ag": 0},
                 {"home": "Z", "away": "X", "hg": 1, "ag": 0}]
    assert sk.rank("laliga_rfef_2019", dirty, dirty_res)["order"] == ["X", "Z", "Y"]


# ---------------------------------------------------------------- row 17
def test_postal_patterns_are_locally_authored():
    """No law or standard states this operation; the citation is the
    computation itself. The opened UPU page describes S42 parts A/B but
    publishes no postcode patterns; the S42 text itself is not free."""
    p = units.validate_postal("1011 NX", "NL")
    assert p["valid"] is True and p["canonical"] == "1011 NX"
    bad = units.validate_postal("XXXX", "NL")
    assert bad["valid"] is False and "expected" in bad
    with pytest.raises(Exception):
        units.validate_postal("1011", "XX")   # closed country subset


# ================================================================ lot 3
# rows 18-25: TSV 160, 162, 168, 169, 171, 175, 176, 177


# ---------------------------------------------------------------- row 18
def test_html_text_is_local_markup_normalizer():
    """No law or standard states this operation; the citation is the
    computation itself. WHATWG §3.2.7 keys every step on rendering/CSS, or
    returns raw descendant text — neither branch applies to a layout-free
    string tool; recorded FORMULA per rule 3."""
    r = htmltext.html_text(
        'a<div>b</div><script>var x=1;</script><svg>t</svg>&amp;amp;'
        '<img src=x alt="pic">')
    assert r["text"] == "a\nb\n&amp;[pic]"
    j = htmltext.html_text('<a href="javascript:x()">clic</a>',
                           keep_links=True)
    assert j["text"] == "clic" and j["links_refused"] == 1


# ---------------------------------------------------------------- row 19
def test_regex_test_policy_steps_are_tool_own():
    """No law or standard states this operation; the citation is the
    computation itself. The re docs contain no security section (silence,
    not prohibition — no code fix under rule 4) and define no $n template
    syntax; matching itself is delegated to re verbatim."""
    with pytest.raises(context.ContextError) as ei:
        context.regex_test("(a+)+$", "aaaaaaaaaaaaaaaaaaaaab")
    assert "syntactic guard" in str(ei.value)
    r = context.regex_test(r"(\w+)\s(\w+)", "John Smith",
                           mode="replace", template="$2, $1")
    assert r["result"] == "Smith, John"           # the $n->\g<n> rewrite


# ---------------------------------------------------------------- row 20
def test_text_decode_repair_is_computation():
    """No law or standard states this operation; the citation is the
    computation itself. RFC 3629 §3 defines UTF-8 octets; it never speaks
    of repairing latin-1/CP1252 misdecodings."""
    r = micro.text_decode("CafÃ© enÃ§ais")
    assert r["text"] == "Café ençais"
    assert r["repaired"] is True and r["repairs"] == 2


# ---------------------------------------------------------------- row 21
def test_text_escape_dialects_per_own_texts():
    """No law or standard states this operation for the whole tool; each
    dialect follows its own text (RFC 8259 §7 json, HTML character
    references, RFC 4180 csv, RFC 3986 §2.1 url). ECMA-262 Table 38 governs
    ECMAScript string literals only — silent here (rule 5: citation
    fixed, code kept)."""
    e = micro.text_escape("a\"b<c>d'e", ["json", "html", "csv", "url"])
    assert e["escaped"]["json"] == "a\\\"b<c>d'e"
    assert e["escaped"]["html"] == "a&quot;b&lt;c&gt;d&#39;e"
    assert e["escaped"]["csv"] == "\"a\"\"b<c>d'e\""
    assert e["escaped"]["url"] == "a%22b%3Cc%3Ed%27e"


# ---------------------------------------------------------------- row 22
def test_mojibake_scan_ladder_is_computation():
    """No law or standard states this operation; the citation is the
    computation itself. Families latin1_accents + needles serã/estã with
    word-end guards; verdict ladder BOTH/ENCODING/NEEDLES/CLEAN."""
    r = micro.mojibake_scan("serÃ©e estÃ©")
    assert r["verdict"] == "BOTH"
    assert r["families"]["latin1_accents"] == 2
    assert r["needle_hits"] == {"serã": 1, "estã": 1}
    assert micro.mojibake_scan("propre")["verdict"] == "CLEAN"


# ---------------------------------------------------------------- row 23
def test_text_sanitize_follows_windows_text():
    """MS naming-a-file: "Do not end a file or directory name with a space
    or a period. ... However, it is acceptable to specify a period as the
    first character of a name. For example, ".temp"." Reserved list per the
    page includes COM¹ COM² COM³ LPT¹ LPT² LPT³ ("the 8-bit ISO/IEC 8859-1
    superscript digits ... are ... reserved")."""
    a = micro.text_sanitize(".temp")
    assert a["safe"] == ".temp" and a["changed"] is False  # leading OK
    b = micro.text_sanitize("file. ")
    assert b["safe"] == "file" and "trailing" in b["warnings"][0]
    c = micro.text_sanitize("COM\u00b9.txt")
    assert c["safe"] == "_COM\u00b9.txt"
    assert any("reserved" in w for w in c["warnings"])


# ---------------------------------------------------------------- row 24
def test_text_truncate_units_are_computation():
    """No law or standard states this operation; the citation is the
    computation itself. RFC 3629 §3 binds octet decoders; slicing a Python
    str at code points cannot create invalid UTF-8. Sentence unit delegates
    to split_sentences (UAX #29) — silent RFC per rule 3."""
    r = context.text_truncate("Un deux trois quatre. Cinq six sept.",
                              1, unit="sentences")
    assert r["truncated"] is True
    assert r["output"] == "Un deux trois quatre.\u2026"
    assert r["removed_units"] == 1
    w = context.text_truncate("aaa bbb ccc", 2, unit="words")
    assert w["output"].startswith("aaa bbb")


# ---------------------------------------------------------------- row 25
def test_color_palette_conversion_is_css4():
    """CSS Color 4 §7.1/§7.2 sample algorithms, verbatim §5.1:
    "Implementations should honor the precision of the component as
    authored or calculated wherever possible. If this is not possible, the
    component should be rounded towards +∞." The scheme angles are a local
    formula, named as such in the module."""
    p = checkers.color_palette("#ff0000")
    assert p["swatches"] == ["#ff0000", "#00ffff"]   # hue +180 (local)
    assert len(p["shades"]) == 5
    q = checkers.color_palette("#1e90ff", scheme="triad")
    assert len(q["swatches"]) == 3


# ================================================================ lot 4
# rows 26-33: TSV 178, 179, 180, 188, 189, 191, 198, 204
import base64
import os
import subprocess
import tempfile
import addparsekit
import celestekit
import provenancekit
import rules
import certkit
from fastapi.testclient import TestClient

_client = TestClient(main.app)


def client_post(path, **kw):
    return _client.post(path, **kw)


def _mini_pdf():
    body = ("BT /F1 12 Tf "
            + " T* ".join("(%s) Tj" % l
                          for l in ["Hello World", "Second line"]) + " ET")
    content = body.encode("latin-1") + b"\n"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /Resources << /Font "
            b"<< /F1 4 0 R >> >> /Contents 5 0 R >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            b"<< /Length %d >>\nstream\n" % len(content) + content
            + b"\nendstream",
            b"<< /Producer (LibreOffice) /CreationDate "
            b"(D:20260101120000Z) >>"]
    out = [b"%PDF-1.4\n"]
    for i, o in enumerate(objs, 1):
        out.append(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    out.append(b"trailer << /Root 1 0 R /Info 6 0 R >>\n%%EOF\n")
    return b"".join(out)


# ---------------------------------------------------------------- row 26
def test_address_parse_is_local_computation():
    """No law or standard states this operation; the citation is the
    computation itself. UPU publishes no free grammar for parsing free
    text; components come from the module's closed split + POSTAL
    grammars."""
    r = addparsekit.parse("136 rue de Muehlenbach, 2168 Luxembourg")
    assert r["verdict"] == "PARSED"
    assert r["components"]["lines"] and "warnings" in r
    assert "grammar" in r


# ---------------------------------------------------------------- row 27
def test_bigear_steps45_ladder():
    """Big Ear 30th anniversary report, Step 5: "an integer value of zero
    was "printed" out as a blank, the integer values from 1 through 9 were
    printed directly, and integer values from 10 through 35 were printed
    out as the upper case letters A through Z, respectively"."""
    d = celestekit.bigear_decode("6EQUJ5")
    digs = d["digits"]
    assert [x["char"] for x in digs] == ["6", "E", "Q", "U", "J", "5"]
    assert digs[1]["snr_truncated"] == 14        # E = 10 + 4
    assert digs[2]["snr_truncated"] == 26        # Q = 10 + 16
    assert digs[3]["snr_truncated"] == 30        # U = 10 + 20
    assert digs[0]["interval"]["closed_form"] == "[6,7)"   # step 4 truncation


# ---------------------------------------------------------------- row 28
def test_doc_text_follows_table109():
    """ISO 32000-1 Table 109: "string Tj — Show a text string." — operands
    of text-showing operators are character codes to paint."""
    r = _client.post("/api/v1/doc/text",
                     json={"pdf_b64": base64.b64encode(_mini_pdf()).decode()})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["page_count"] == 1 and d["verdict"] == "ok"
    assert "Hello World" in d["pages"][0]["text"]


# ---------------------------------------------------------------- row 29
def test_provenance_audit_verdicts_are_computation():
    """No law or standard states this audit; Table 317 names the fields
    ("If the document was converted to PDF from another format, the name
    of the conforming product...") but no verdict rule."""
    r = provenancekit.provenance_audit({
        "producer": "Chrome 131", "creator": "Microsoft Word",
        "creation_date": "D:20260101120000Z"})
    assert r["verdict"] == "MISMATCH"
    assert r["issues"][0]["kind"] == "renderer_vs_editor"
    with pytest.raises(provenancekit.ProvAuditError):
        provenancekit.provenance_audit({"fields": "no"})   # closed keys


# ---------------------------------------------------------------- row 30
def test_biblio_verify_keeps_named_identifier_kinds():
    """DOI Handbook §4.3.2: "The registrant code consists of sequences of
    digits between 0 and 9, separated by U+002E FULL STOP." Example 2 is
    10.500.100 — the old 10.\d{2,9} cap dropped it."""
    out, err = main.run_recipe_biblio_verify({"refs": [
        "Smith (2020) Title. Nature 123:45. doi:10.500.100/abc, "
        "ISBN 978-3-16-148410-0, ISSN 1932-6203, arXiv:2103.12345v2"]})
    assert err is None
    res = out["results"][0]
    kinds = sorted(i["kind"] for i in res["identifiers"])
    assert kinds == ["arxiv", "doi", "isbn", "issn"]   # nothing dropped
    doi = [i for i in res["identifiers"] if i["kind"] == "doi"][0]
    assert doi["normalized"] == "10.500.100/abc" and doi["valid"] is True
    isbn = [i for i in res["identifiers"] if i["kind"] == "isbn"][0]
    assert isbn["normalized"] == "9783161484100"
    assert "Modulus 10" in isbn["grammar"]


# ---------------------------------------------------------------- row 31
def test_provenance_report_magic_and_dict():
    """ISO 32000-1 §7.5.2: "The first line of a PDF file shall be a header
    consisting of the 5 characters %PDF- followed by a version number";
    Table 317 names Producer/CreationDate/ModDate. The composition report
    itself is the computation."""
    out, err = main.run_recipe_provenance_report(
        {"blob": base64.b64encode(_mini_pdf()).decode()})
    assert err is None
    assert out["detected"] == "application/pdf"
    assert out["signature_hex"] == "255044462d"
    assert out["provenance"]["producer"] == "LibreOffice"
    assert out["provenance"]["created"] == "2026-01-01T12:00:00Z"


# ---------------------------------------------------------------- row 32
def test_sort_multi_tie_keeps_input_order():
    """No law or standard states this operation; the citation is the
    computation itself. UTS #10 disclaims ('Collation order is not a
    stable sort.') and its Appendix A.1.1 index-tie technique is described,
    not imposed; this sort does not collate."""
    r = rules.sort_multi([{"a": 1, "n": "x"}, {"a": 1, "n": "y"},
                          {"a": 0, "n": "z"}], [{"key": "a"}])
    assert [row["n"] for row in r["sorted"]] == ["z", "x", "y"]


# ---------------------------------------------------------------- row 33
def test_cert_serial_signed_and_time_profile():
    """RFC 5280 §4.1.2.2: "CAs MUST force the serialNumber to be a
    non-negative integer" (Note: handle negative/zero gracefully).
    §4.1.2.5.1/.5.2: UTCTime/GeneralizedTime "MUST include seconds",
    "MUST be expressed in Greenwich Mean Time (Zulu)", GeneralizedTime
    "MUST NOT include fractional seconds"."""
    assert certkit._parse_time(0x17, b"251209120000Z").year == 2025
    with pytest.raises(certkit.CertError):
        certkit._parse_time(0x17, b"2512091200Z")       # no seconds
    with pytest.raises(certkit.CertError):
        certkit._parse_time(0x18, b"20251209120000.5Z")  # fraction
    with pytest.raises(certkit.CertError):
        certkit._parse_time(0x18, b"20251209120000+0100")  # not Zulu
    with tempfile.TemporaryDirectory() as td:
        pem = os.path.join(td, "neg3.pem")
        subprocess.run(
            ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-keyout",
             "/dev/null", "-nodes", "-subj", "/CN=t", "-days", "2",
             "-set_serial", "-3", "-out", pem], check=True,
            capture_output=True)
        der = subprocess.run(
            ["openssl", "x509", "-in", pem, "-outform", "DER"],
            check=True, capture_output=True).stdout
    c = certkit.parse_cert(der)
    assert c["serial"] == "-3"
    assert c["serial_nonconforming"] is True
    assert c["serial_hex"] == "fd"           # DER octet, not the lie "253"
