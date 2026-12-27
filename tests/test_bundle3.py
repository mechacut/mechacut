"""Bundle 3 — dates & scheduling: DST, calendar math, cron, deterministic ICS."""

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def _deterministic(url, payload):
    r1 = client.post(url, json=payload)
    r2 = client.post(url, json=payload)
    assert r1.status_code == r2.status_code
    assert r1.content == r2.content  # same request, same bytes
    return r1


# ------------------------------------------------------------- date/parse

def test_parse_all_sources():
    r = _deterministic("/api/v1/date/parse",
                       {"text": "2026-03-29T02:30:00+01:00"})
    b = r.json()
    assert b["utc"] == "2026-03-29T01:30:00+00:00"
    assert b["weekday"] == "Sun" and b["naive"] is False
    r = client.post("/api/v1/date/parse", json={"text": "12/03/2026"})
    # bundle 93 : l'ancien « dmy default » était justement le devinette
    # que l'audit du 24-11 a prise en flagrant délit. 12/03 a DEUX
    # lectures valides -> refus nommé, plus de réponse silencieuse.
    assert r.status_code == 400 and "slash_ambiguous" in str(r.json())
    assert r.json()["errors"][0]["expected"]
    r = client.post("/api/v1/date/parse",
                    json={"text": "12/03/2026", "prefer": "dmy"})
    assert r.json()["date"] == "2026-03-12"
    assert r.json()["ambiguity"] == "RESOLVED-BY-PREFER"
    r = client.post("/api/v1/date/parse",
                    json={"text": "03/12/2026", "prefer": "mdy"})
    assert r.json()["date"] == "2026-03-12"
    r = client.post("/api/v1/date/parse", json={"text": "12 Mar 2026"})
    assert r.json()["source"] == "month_name"
    r = client.post("/api/v1/date/parse",
                    json={"text": "Sun, 29 Mar 2026 02:30:00 GMT"})
    assert r.json()["source"] == "rfc2822"
    r = client.post("/api/v1/date/parse", json={"text": "1774000000"})
    assert r.json()["epoch"] == 1774000000
    r = client.post("/api/v1/date/parse",
                    json={"text": "2026-07-01 08:00", "tz": "Europe/Paris"})
    assert r.json()["utc"] == "2026-07-01T06:00:00+00:00"


def test_parse_refuses_ambiguity_and_garbage():
    r = client.post("/api/v1/date/parse", json={"text": "hello {["})
    assert r.status_code == 400
    assert r.json()["error"] == "unparsable_date"
    assert "expected" in r.json()["errors"][0]
    r = client.post("/api/v1/date/parse", json={"text": "2026-02-30"})
    assert r.status_code == 400


# ---------------------------------------------------------------- date/tz

def test_tz_dst_correct():
    r = _deterministic("/api/v1/date/tz", {
        "datetime": "2026-03-29", "source": "UTC", "at": "02:30",
        "targets": ["Europe/Paris", "America/New_York"]})
    zones = {z["tz"]: z for z in r.json()["zones"]}
    assert zones["Europe/Paris"]["iso"] == "2026-03-29T04:30:00+02:00"
    assert zones["Europe/Paris"]["dst"] is True
    assert zones["America/New_York"]["iso"] == "2026-03-28T22:30:00-04:00"
    r = client.post("/api/v1/date/tz",
                    json={"datetime": "2026-01-15T12:00:00Z",
                          "targets": ["Asia/Tokyo"]})
    assert r.json()["zones"][0]["iso"] == "2026-01-15T21:00:00+09:00"


def test_tz_unknown_zone_400():
    r = client.post("/api/v1/date/tz",
                    json={"datetime": "2026-01-01", "targets": ["Mars/Olympus"]})
    assert r.status_code == 400
    assert "Olympus" in r.text


# -------------------------------------------------------------- date/calc

def test_calc_add_month_clamp():
    r = _deterministic("/api/v1/date/calc",
                       {"base": "2026-01-31", "op": "add",
                        "params": {"duration": "1m"}})
    assert r.json()["result"] == "2026-02-28T00:00:00"
    r = client.post("/api/v1/date/calc",
                    json={"base": "2024-01-31", "op": "add",
                          "params": {"duration": "1m"}})
    assert r.json()["result"] == "2024-02-29T00:00:00"  # leap


def test_calc_business_days():
    r = client.post("/api/v1/date/calc",
                    json={"base": "2026-12-23", "op": "business_days",
                          "params": {"n": 5}})
    assert r.json()["result"] == "2026-12-30T00:00:00"
    r = client.post("/api/v1/date/calc",
                    json={"base": "2026-12-23", "op": "business_days",
                          "params": {"n": 5, "holidays": ["2026-12-25"]}})
    assert r.json()["result"] == "2026-12-31T00:00:00"
    r = client.post("/api/v1/date/calc",
                    json={"base": "2026-12-23", "op": "diff",
                          "params": {"unit": "business_days",
                                     "until": "2027-01-04"}})
    assert r.json()["business_days"] == 8


def test_calc_diff_human_boundary_age():
    r = client.post("/api/v1/date/calc",
                    json={"base": "2026-01-01", "op": "diff",
                          "params": {"unit": "human",
                                     "until": "2026-01-03 04:05:06"}})
    assert r.json()["human"] == "2 days 4 hours 5 minutes 6 seconds"
    r = client.post("/api/v1/date/calc",
                    json={"base": "2026-05-17", "op": "boundary",
                          "params": {"unit": "quarter", "edge": "end"}})
    assert r.json()["result"] == "2026-06-30T23:59:59"
    r = client.post("/api/v1/date/calc",
                    json={"base": "1977-06-15", "op": "age",
                          "params": {"on": "2026-11-20"}})
    b = r.json()
    assert (b["years"], b["months_extra"], b["days_extra"]) == (49, 5, 5)


def test_age_end_of_month_days_extra_never_breaks():
    """Régression age (04-12) : l'ancien découpage `(diff_mois*100 +
    diff_jours)` sortait des days_extra absurdes (99, 70, 85) dès que le
    jour sautait une fin de mois. Chaque cas doit rendre un âge calendaire
    juste, toujours >= 0, jamais un artefact d'encodage compacté."""
    cases = [
        # (base, on, years, months_extra, days_extra)
        ("1990-12-31", "2026-11-30", 35, 11, 0),   # était 35y10m99d
        ("2000-12-31", "2001-01-01", 0, 0, 1),     # était 0y0m70d
        ("2000-11-30", "2026-12-15", 26, 0, 15),   # était 26y0m85d
        ("2000-01-31", "2000-02-29", 0, 1, 0),     # 31 jan -> 29 fév = 1 mois
        ("2000-01-31", "2000-03-01", 0, 1, 1),     # clamp fin de mois
        ("1999-03-01", "2000-02-29", 0, 11, 28),   # dernier jour d'un bissextile
        ("2000-02-29", "2001-02-28", 1, 0, 0),     # anniversaire 29 fév en année non-bissextile (convention clampée)
        ("1990-06-15", "2026-12-04", 36, 5, 19),   # le cas qui a révélé le bug
    ]
    for base, on, y, m, d in cases:
        r = client.post("/api/v1/date/calc",
                        json={"base": base, "op": "age",
                              "params": {"on": on}})
        assert r.status_code == 200, r.text
        b = r.json()
        got = (b["years"], b["months_extra"], b["days_extra"])
        assert got == (y, m, d), f"{base}->{on}: {got} != {(y, m, d)}"
        assert b["days_extra"] < 32 and b["days_extra"] >= 0


# ------------------------------------------------------------------- cron

def test_cron_next_wallclock_pinned():
    r = _deterministic("/api/v1/cron/next", {
        "expression": "0 9 * * 1-5", "count": 3,
        "after": "2026-11-20T12:00:00Z", "tz": "Europe/Paris"})
    runs = r.json()["runs"]
    assert runs[0]["iso"] == "2026-11-23T09:00:00+01:00"
    assert runs[0]["weekday"] == "Mon" and len(runs) == 3


def test_cron_vixie_or_rule():
    r = client.post("/api/v1/cron/next", json={
        "expression": "0 0 13 * fri", "count": 3,
        "after": "2026-01-01T00:00:00Z"})
    days = [(x["iso"], x["weekday"]) for x in r.json()["runs"]]
    assert ("2026-01-13T00:00:00+00:00", "Tue") in days  # 13th wins by OR
    assert any(w == "Fri" for _, w in days)              # Fridays too


def test_cron_macro_and_names():
    r = client.post("/api/v1/cron/next",
                    json={"expression": "@weekly", "count": 1,
                          "after": "2026-11-20T00:00:00Z"})
    assert r.json()["runs"][0]["weekday"] == "Sun"
    r = client.post("/api/v1/cron/next",
                    json={"expression": "0 9 * jan-mar mon-fri", "count": 1,
                          "after": "2026-04-01T00:00:00Z"})
    run = r.json()["runs"][0]
    assert run["iso"].startswith("2027-01-01")  # first Jan weekday after Apr
    assert run["weekday"] in ("Mon", "Tue", "Wed", "Thu", "Fri")


def test_cron_bad_expression_400():
    r = client.post("/api/v1/cron/next", json={"expression": "85 * * * *"})
    assert r.status_code == 400
    assert "out of range" in r.text


def test_cron_humanize():
    r = _deterministic("/api/v1/cron/humanize",
                       {"expression": "*/15 9-17 * * 1-5"})
    b = r.json()
    assert b["human"].startswith("Runs at minute 0,15,30,45; at hour 09")
    assert b["fields"]["day of week"] == [1, 2, 3, 4, 5]


# -------------------------------------------------------------------- ics

ICS_EVENTS = [
    {"summary": "Réunion; planning", "start": "2026-12-01T09:00:00Z",
     "duration": "PT1H30M"},
    {"summary": "Noël", "start": "2026-12-24", "end": "2026-12-26"},
]


def test_ics_generate_deterministic_and_folded():
    r = _deterministic("/api/v1/ics/generate", {"events": ICS_EVENTS})
    body = r.json()["output"]
    assert body.startswith("BEGIN:VCALENDAR") and "\r\n" in body
    assert all(len(l.encode("utf-8")) <= 75 for l in body.split("\r\n"))
    assert "DTSTAMP:20261224T000000Z" in body  # mirrors DTSTART, no drift


def test_ics_roundtrip():
    gen = client.post("/api/v1/ics/generate", json={"events": ICS_EVENTS})
    text = gen.json()["output"]
    par = client.post("/api/v1/ics/parse", json={"ics": text})
    assert par.status_code == 200, par.text
    b = par.json()
    assert b["count"] == 2
    e0 = b["events"][0]
    assert e0["summary"] == "Réunion; planning"  # unescaped round-trip
    assert e0["duration_seconds"] == 5400
    assert e0["start"] == "2026-12-01T09:00:00+00:00"
    assert e0["uid"].endswith("@mechacut")


def test_ics_long_text_folded_roundtrip():
    ev = [{"summary": "S", "description": "long word " * 20,
           "start": "2026-01-01T00:00:00Z"}]
    gen = client.post("/api/v1/ics/generate", json={"events": ev})
    text = gen.json()["output"]
    assert all(len(l.encode("utf-8")) <= 75 for l in text.split("\r\n"))
    par = client.post("/api/v1/ics/parse", json={"ics": text})
    assert par.json()["events"][0]["description"] == "long word " * 20


def test_ics_garbage_400():
    r = client.post("/api/v1/ics/parse", json={"ics": "not a calendar"})
    assert r.status_code == 400


# ---------------------------------------------------------------- surfaces

def test_mcp_dates_tools():
    r = client.post("/mcp/full", json={"jsonrpc": "2.0", "id": 1,
                                  "method": "tools/list"})
    names = [t["name"] for t in r.json()["result"]["tools"]]
    assert len(names) == 263  # +seat_allocation_es +seat_allocation_be  # +money_tip bundle170  # +pdf_provenance_audit bundle169  # +money_vatnetgross bundle168  # +4 recettes 167_hermes  # +money_basispoints bundle166 ; +money_copycheck bundle165 ; +check_partial bundle164 ; +agent_toolcallboundary 161_hermes ; +3 pack verification bundle146_hermes ; +3 pack celeste bundle145_hermes ; +3 pack geodesie bundle137_hermes ; +easter_computus +maya_long_count bundle133_hermes ; +2 bundle136_hermes ; +2 bundle135_hermes ; +2 bundle134_hermes ; +3 bundle132_hermes ; +text_claimsweep bundle127_hermes ; +text_mojibake bundle125_hermes ; +pdf_provenance bundle124_hermes ; +stats_rate_ci bundle123 ; +money_payscale bundle120 ; +agent_resultcliff bundle116 ; +money_settle bundle115 ; +json_bigint bundle114 ; +agent_mcplist bundle113 ; +agent_tooloverlap bundle111 ; +shop_soldes_lu bundle110 ; +shop_withdrawal bundle107 ; +agent_tooltrim bundle106 ; +shop_soldes_be bundle105 ; +agent_costdiff bundle104 ; # +4 money eu/us
    # 178 avec shop_soldes_window bundle103 ;
    # 177 avec shop_gift_voucher bundle102 ;
    # 176 avec agent_contexttax bundle101 ;
    # 175 avec money_keep_records_uk bundle100 ;
    # 174 avec shop_legal_guarantee bundle99 ;
    # 173 avec agent_mcpsurface bundle97 ;
    # 172 avec shop_pricedrop_refund bundle96 ;
    # 171 depuis agent_mcpaudit bundle92
    for t in ("date_parse", "date_tz", "date_calc", "cron_next",
              "cron_humanize", "ics_generate", "ics_parse"):
        assert t in names
    r = client.post("/mcp/full", json={"jsonrpc": "2.0", "id": 2,
                                  "method": "tools/call",
                                  "params": {"name": "date_parse",
                                             "arguments":
                                                 {"text": "2026-01-01"}}})
    assert "2026-01-01" in r.json()["result"]["content"][0]["text"]


# ------------------------------------------------- régressions calendaires (04-12)
# F01..F05 rendues rouges par l'audit indépendant, fixées en TDD.
# Références indépendantes : zoneinfo (stdlib) et dateutil.relativedelta.

def test_calc_age_ignores_time_of_day():
    # F01 : 18 j 15 h -> 18 jours pleins, pas 19 — l'ancien days_extra
    # comptait la fraction d'heure comme un jour écoulé.
    r = client.post("/api/v1/date/calc", json={
        "base": "1990-06-15T18:00", "op": "age",
        "params": {"on": "2026-12-04T09:00"}})
    assert r.status_code == 200, r.text
    b = r.json()
    assert (b["years"], b["months_extra"], b["days_extra"]) == (36, 5, 18)


def test_calc_diff_calendar_follows_relativedelta():
    # F02 : décision Vince — suivre dateutil.relativedelta. 31 jan + 1 mois
    # clamps à 29 fév = 1m0d (l'ancien rendait 0m29d).
    from datetime import date as _date
    from dateutil.relativedelta import relativedelta
    for base, until in (("2024-01-31", "2024-02-29"),
                        ("2000-02-29", "2001-02-28"),
                        ("2020-03-31", "2020-04-30"),
                        ("1999-03-01", "2000-02-29")):
        r = client.post("/api/v1/date/calc", json={
            "base": base, "op": "diff",
            "params": {"unit": "calendar", "until": until}})
        assert r.status_code == 200, r.text
        b = r.json()
        rd = relativedelta(_date.fromisoformat(until),
                           _date.fromisoformat(base))
        assert b["months"] == rd.years * 12 + rd.months, (base, until, b)
        assert b["days"] == rd.days, (base, until, b)


def test_calc_add_keeps_zone_across_dst():
    # F03 : +1j à travers le DST de Paris garde l'heure MURALE et re-dérive
    # +02:00 — l'offset +01:00 était figé par _parse_instant.
    r = client.post("/api/v1/date/calc", json={
        "base": "2026-03-28T12:00", "op": "add", "tz": "Europe/Paris",
        "params": {"duration": "1d"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"] == "2026-03-29T12:00:00+02:00"


def test_calc_boundary_uses_day_offset():
    # F04 : l'offset du 31 mars (+02:00) ne colle pas au 1er mars (+01:00).
    r = client.post("/api/v1/date/calc", json={
        "base": "2026-03-31T12:00", "op": "boundary", "tz": "Europe/Paris",
        "params": {"unit": "month", "edge": "start"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"] == "2026-03-01T00:00:00+01:00"


def test_calc_malformed_base_never_500():
    # malformed -> 4xx, jamais 5xx (outil date_calc)
    r = client.post("/api/v1/date/calc", json={
        "base": "2026-02-30", "op": "add", "params": {"duration": "1d"}})
    assert r.status_code == 400


def test_cron_next_sparse_leap_day_horizon_widened():
    # F05 : « 0 0 29 2 * » ne rendait qu'UN run (horizon 366*5 jours) — les 4
    # prochains 29 février attendus, horizon élargi, pas de troncature.
    r = client.post("/api/v1/cron/next", json={
        "expression": "0 0 29 2 *", "count": 4,
        "after": "2026-01-01T00:00:00Z", "tz": "UTC"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert [x["iso"][:10] for x in b["runs"]] == [
        "2028-02-29", "2032-02-29", "2036-02-29", "2040-02-29"]
    assert "never_fires" not in b
    assert "truncated" not in b


def test_cron_next_signals_truncation():
    # la troncature au plafond de l'an 9999 est SIGNÉE (clé truncated),
    # jamais une liste muette.
    r = client.post("/api/v1/cron/next", json={
        "expression": "0 0 29 2 *", "count": 3,
        "after": "9996-01-01T00:00:00Z", "tz": "UTC"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["truncated"] is True
    assert len(b["runs"]) < 3
