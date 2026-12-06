# Calendar/dates regression suite (cal lot). One test per re-checked FAIL,
# anchored on an independent oracle (zoneinfo fold, RFC 5545, Vixie
# crontab(5), CPC art.641, calendar.monthrange) — never on the module's
# own output.
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def J(u, b):
    return client.post(u, json=b)


# ---------------------------------------------------------------- F1 date/tz
def test_tz_fall_back_fold_is_refused():
    # America/New_York 2026-11-01T01:30 happens TWICE (fold). tz_convert
    # must not silently pick fold=0 (05:30Z); same named refusal as the
    # spring-forward gap.
    r = J("/api/v1/date/tz", {"datetime": "2026-11-01T01:30:00",
                              "source": "America/New_York",
                              "targets": ["UTC"]})
    assert r.status_code == 400
    assert "fold" in r.text and "TWICE" in r.text


def test_tz_plain_wall_survives():
    # a non-ambiguous NY wall still converts (guard did not over-reach).
    r = J("/api/v1/date/tz", {"datetime": "2026-01-15T12:00:00",
                              "source": "America/New_York",
                              "targets": ["UTC"]})
    assert r.status_code == 200
    assert r.json()["zones"][0]["iso"] == "2026-01-15T17:00:00+00:00"


# ---------------------------------------------------------------- F2 date/window
def test_window_huge_max_days_refused_not_500():
    for md in (1000000000, 3000000, 2920000):
        r = J("/api/v1/date/window", {"event": "2026-01-01",
                                      "direction": "after", "min_days": 0,
                                      "max_days": md})
        assert r.status_code == 400, md
        assert "max_days" in r.text


def test_window_large_but_valid_bound():
    r = J("/api/v1/date/window", {"event": "2026-01-01", "direction": "after",
                                  "min_days": 0, "max_days": 1000000})
    assert r.status_code == 200
    b = r.json()
    assert b["earliest"] == "2026-01-01"
    assert b["latest"] == "4763-11-29"   # 2026-01-01 + 1_000_000 days


# ---------------------------------------------------------------- F3 date/parse
def test_parse_day_zero_not_ambiguous():
    # 00/01/2024: BOTH readings (2024-01-00 and 2024-00-01) are invalid
    # calendar days — a refusal must not call them "valid calendar days".
    r = J("/api/v1/date/parse", {"text": "00/01/2024"})
    assert r.status_code == 400
    msg = r.json()["errors"][0]["message"]
    assert "invalid calendar date" in msg
    assert "both are valid" not in msg


def test_parse_leap_day_real_calendar():
    assert J("/api/v1/date/parse", {"text": "2024-02-29"}).json()["iso"] \
        == "2024-02-29T00:00:00"
    # 1900 is not a leap year (divisible by 100, not by 400).
    assert J("/api/v1/date/parse", {"text": "1900-02-29"}).status_code == 400


def test_parse_still_ambiguous_when_both_valid():
    r = J("/api/v1/date/parse", {"text": "03/04/05"})
    assert r.status_code == 400
    assert "slash_ambiguous" in r.text


# ---------------------------------------------------------------- F4 cron/validate
def test_cron_month_name_in_dow_field_refused():
    # Vixie crontab(5): "JAN" is a month, not a day-of-week.
    r = J("/api/v1/cron/validate", {"expr": "0 12 * * JAN"})
    assert r.status_code == 400


def test_cron_dow_name_in_month_field_refused():
    # "MON" is a day-of-week, not a month.
    r = J("/api/v1/cron/validate", {"expr": "0 0 1 MON *"})
    assert r.status_code == 400


def test_cron_names_in_right_fields_still_work():
    assert J("/api/v1/cron/validate",
             {"expr": "0 0 1 JAN *"}).json()["fields"]["month"] == [1]
    assert J("/api/v1/cron/validate",
             {"expr": "0 0 * * MON"}).json()["fields"]["dow"] == [1]


def test_cron_leap_horizon_1900():
    # 1904-02-29 is 1519 days after 1900-01-01 (oracle) — the scan horizon
    # must reach it, not give up at 1500 days.
    r = J("/api/v1/cron/validate", {"expr": "0 0 29 2 *",
                                    "at": "1900-01-01T00:00:00"})
    assert r.status_code == 200
    assert r.json()["runs"] == ["1904-02-29T00:00:00"]


# ---------------------------------------------------------------- F5 ics/validate
def _ics(body):
    return ("\r\n".join(body) + "\r\n")


def test_ics_numeric_offset_is_not_floating_and_dtend_before_start():
    # 12:00-0500 == 17:00Z, strictly after DTEND 13:00Z -> dtend before
    # start; a numeric offset is NOT floating (no floating_time warning).
    t = _ics(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//x//EN",
              "BEGIN:VEVENT", "UID:a", "DTSTAMP:20240101T000000Z",
              "DTSTART:20240101T120000-0500", "DTEND:20240101T130000Z",
              "END:VEVENT", "END:VCALENDAR"])
    b = J("/api/v1/ics/validate", {"text": t}).json()
    assert b["valid"] is False
    assert any(e["code"] == "dtend_before_start" for e in b["errors"])
    assert not any(w["code"] == "floating_time" for w in b["warnings"])


def test_ics_dtend_must_be_strictly_after():
    t = _ics(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//x//EN",
              "BEGIN:VEVENT", "UID:a", "DTSTAMP:20240101T000000Z",
              "DTSTART:20240101T120000Z", "DTEND:20240101T120000Z",
              "END:VEVENT", "END:VCALENDAR"])
    b = J("/api/v1/ics/validate", {"text": t}).json()
    assert b["valid"] is False
    assert any(e["code"] == "dtend_before_start" for e in b["errors"])


def test_ics_valarm_not_allowed_under_vcalendar():
    t = _ics(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//x//EN",
              "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT15M",
              "END:VALARM", "END:VCALENDAR"])
    b = J("/api/v1/ics/validate", {"text": t}).json()
    assert b["valid"] is False
    assert any(e["code"] == "bad_nesting" for e in b["errors"])


def test_ics_component_names_case_insensitive():
    t = _ics(["begin:vcalendar", "version:2.0", "prodid:-//x//en",
              "begin:vevent", "uid:a", "dtstamp:20240101T000000Z",
              "dtstart:20240101T120000Z", "dtend:20240101T130000Z",
              "end:vevent", "end:vcalendar"])
    b = J("/api/v1/ics/validate", {"text": t}).json()
    assert b["valid"] is True and b["errors"] == []


# ---------------------------------------------------------------- F6 csv/types
def test_csv_types_invalid_datetime_is_string_not_datetime():
    # datetime(2023,2,29) raises and 99:99:99 is not a time — the regex
    # alone is not enough; the type must fall back to string.
    b = J("/api/v1/csv/types",
          {"csv": "t\n2023-02-29T99:99:99Z\n"}).json()
    assert b["columns"][0]["type"] == "string"
    assert b["output"][0]["t"] == "2023-02-29T99:99:99Z"


def test_csv_types_valid_datetime_still_detected():
    b = J("/api/v1/csv/types",
          {"csv": "t\n2024-02-29T12:00:00Z\n"}).json()
    assert b["columns"][0]["type"] == "datetime"


def test_csv_types_leap_second_is_datetime():
    # P12 (7434549612): RFC 3339 §5.6 ss=60 is a legal leap second.
    b = J("/api/v1/csv/types",
          {"csv": "t\n2016-12-31T23:59:60Z\n"
                  "2023-06-30T23:59:60+00:00\n"}).json()
    assert b["columns"][0]["type"] == "datetime", b


def test_csv_types_24h_stays_string():
    b = J("/api/v1/csv/types",
          {"csv": "t\n2023-01-01T24:00:00Z\n"}).json()
    assert b["columns"][0]["type"] == "string", b


# ---------------------------------------------------------------- F7 date/edtf
def test_edtf_day_selector_beyond_last_day_refused():
    # "3X" in Feb 2023 starts at day 30 but the month ends at 28 — no such
    # calendar day in range: refuse, never return inverted bounds.
    r = J("/api/v1/date/edtf-interval", {"text": "2023-02-3X"})
    assert r.status_code == 400


def test_edtf_day_xx_selector_supported():
    # the XX selector is in scope; a fully-unspecified day spans 1..last.
    b = J("/api/v1/date/edtf-interval", {"text": "1985-04-XX"}).json()
    assert (b["earliest"], b["latest"]) == ("1985-04-01", "1985-04-30")


def test_edtf_X_month_XX_day_latest_is_real_calendar_day():
    # C7c: month range 0X resolves latest to September (30 days), never the
    # impossible 2023-09-31; leap years keep their real last day.
    for year in ("2023", "2024", "1900", "2000", "2100"):
        b = J("/api/v1/date/edtf-interval", {"text": f"{year}-0X-XX"}).json()
        assert b["latest"] == f"{year}-09-30", b
    # leap year: Feb XX ends on the 29th, not 28
    b = J("/api/v1/date/edtf-interval", {"text": "2024-02-XX"}).json()
    assert b["latest"] == "2024-02-29", b
    # non-leap stays 28
    b = J("/api/v1/date/edtf-interval", {"text": "2023-02-XX"}).json()
    assert b["latest"] == "2023-02-28", b


def test_edtf_fully_unspecified_month_is_level_1():
    # LoC EDTF Level 1, Example 5: YYYY-XX-XX (year + unspecified month and
    # day) spans the whole year; the fully-specified year gates it.
    for year in ("1900", "2000", "2023", "2024", "2099"):
        b = J("/api/v1/date/edtf-interval", {"text": f"{year}-XX-XX"}).json()
        assert (b["earliest"], b["latest"]) == \
            (f"{year}-01-01", f"{year}-12-31"), b
    # month precision (Example 3): YYYY-XX spans Jan..Dec
    b = J("/api/v1/date/edtf-interval", {"text": "2004-XX"}).json()
    assert (b["earliest"], b["latest"]) == ("2004-01-01", "2004-12-31"), b


def test_edtf_X_in_year_and_month_is_level_2_refused():
    # 20XX-XX-XX has X in a non-rightmost position (year, while a month
    # follows) -> Level 2, refused under the closed scope.
    r = J("/api/v1/date/edtf-interval", {"text": "20XX-XX-XX"})
    assert r.status_code == 400
    assert "level 2" in r.json()["errors"][0]["message"], r.json()


def test_edtf_unspecified_month_with_present_day_is_level_2_refused():
    # month XX + a partially/fully specified day puts X in a non-rightmost
    # position -> Level 2. Only an absent day or an all-XX day is allowed.
    for text in ("2023-XX-15", "2023-XX-1X", "2023-XX-3X"):
        r = J("/api/v1/date/edtf-interval", {"text": text})
        assert r.status_code == 400, (text, r.json())


# ---------------------------------------------------------------- F8 date/recurrence
def test_recurrence_april_31_is_never():
    # April has at most 30 days: BYMONTH=4;BYMONTHDAY=31 can NEVER fire.
    b = J("/api/v1/date/recurrence",
          {"dtstart": "2026-01-01",
           "rrule": "FREQ=MONTHLY;BYMONTH=4;BYMONTHDAY=31;COUNT=3"}).json()
    assert b["bound_by"] == "never"
    assert b["returned"] == 0


def test_recurrence_max_count_bounds_before_count():
    # COUNT=10 with max_count=3 stops at 3 DATES, not a scan-budget
    # "exhausted": the caller's cap is what ended the loop.
    b = J("/api/v1/date/recurrence",
          {"dtstart": "2026-01-01", "rrule": "FREQ=DAILY;COUNT=10",
           "max_count": 3}).json()
    assert b["bound_by"] == "max_count"
    assert b["returned"] == 3
    assert "20000 windows" not in b.get("cap_note", "")


# ---------------------------------------------------------------- F9 shop/return-deadline
def test_dell_fr_30_days_from_delivery_counts_day_after():
    # « 30 jours à compter de la date de livraison » (CPC art.641: the
    # starting day does not count) -> 2026-12-20 + 30 = 2027-01-19.
    b = J("/api/v1/shop/return-deadline",
          {"retailer": "dell", "purchase_date": "2026-12-01",
           "country": "FR", "delivery_date": "2026-12-20"}).json()
    assert b["return_by"] == "2027-01-19"
    assert b["later_of"]["delivery_plus_30"] == "2027-01-19"


def test_apple_fr_14_days_from_delivery_counts_day_after():
    # « 14 jours à compter de la date de livraison » -> counted_end
    # 2026-12-26 + 14 = 2027-01-09 (samedi), puis L221-19 3° -> lun. 2027-01-11.
    b = J("/api/v1/shop/return-deadline",
          {"retailer": "apple", "purchase_date": "2026-12-10",
           "country": "FR", "delivery_date": "2026-12-26"}).json()
    assert b["counted_end"] == "2027-01-09"
    assert b["return_by"] == "2027-01-11"
    # C9c: the convention text must say +14 (art.641), never "Day-1 +13".
    assert "arts" in (b.get("counting_convention") or "").lower() \
        or "+14" in (b.get("counting_convention") or "") \
        or "+ 14" in (b.get("counting_convention") or ""), \
        b.get("counting_convention")
    assert "+13" not in (b.get("counting_convention") or "")


def test_naegle_leap_lmp_alternative_is_named_not_verified():
    # LMP 2024-02-29: +280 -> 2024-12-05; Naegele (+7d,-3m,+1y) -> 2024-12-07.
    b = J("/api/v1/formula",
          {"formula": "naegle_due_date", "args": {"lmp": "2024-02-29"}}).json()
    assert b["result"] == "2024-12-05"
    assert b["alternative_result"] == "2024-12-07", b


def test_retry_after_ms_rounds_up():
    b = J("/api/v1/net/ratelimit",
          {"headers": {"Retry-After-Ms": "1500"},
           "now": "2026-12-01T00:00:00Z", "status": 429}).json()
    assert b["retry_after_seconds"] == "2", b


def test_ics_lowercase_datetime_accepted():
    # RFC 5545 values are case-insensitive.
    t = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "BEGIN:VEVENT",
                     "DTSTART:20240102t150000z", "END:VEVENT",
                     "END:VCALENDAR"])
    b = J("/api/v1/ics/parse", {"ics": t}).json()
    assert not any(e.get("code") == "bad_dtstart" for e in b.get("errors", [])), b


def test_pdf_date_impossible_day_refused():
    import pdftext
    assert pdftext._pdf_date("D:20230229000000") is None
    assert pdftext._pdf_date("D:20240229000000") == "2024-02-29T00:00:00"
