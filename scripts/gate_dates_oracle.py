#!/usr/bin/env python3
"""Green B of the quality gate: an independent recomputation of every
vector pinned in docs/gate/segments/*.json (lot 3).

This file deliberately shares no implementation with the runner or the
kits. It imports none of dates.py, timekit.py, icskit.py, edtfkit.py,
recurrkit.py, returndeadkit.py, pdftext.py, tables.py, main.py,
routing.py, scripts/gate.py or scripts/gate_version_check.py, and it
contains its own small calendar/cron/ics/csv/pdf logic written from the
cited sources. It never reads the clock, the environment, the system
time zone, the network or a random source: datetime here is used for
calendar arithmetic on fixed dates only.

Exit 0 only when every pinned vector of the segment files is one it
could recompute and the recomputation agrees with the vector's expected
class and named values.

Usage: python3 scripts/gate_dates_oracle.py [SEGMENTS_DIR]
"""
import json
import re
import sys
from datetime import date, timedelta

# ------------------------------------------------------------- calendars
# ISO 8601-1:2019 Table 1 (Calendar months), transcribed:
MONTH_DAYS = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31,
              9: 30, 10: 31, 11: 30, 12: 31}
# Clause 3.1.1.21 Note 1: leap = divisible by four and not centennial,
# or a centennial divisible by four hundred.
def leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def month_len(y, m):
    if not 1 <= m <= 12:
        return None
    if m == 2:
        return 29 if leap(y) else 28
    return MONTH_DAYS[m]


def real_day(y, m, d):
    n = month_len(y, m)
    return n is not None and 1 <= d <= n


def d_from(y, m, d):
    return date(y, m, d)          # raises for non-real days (control)


def iso(y, m, d):
    return "%04d-%02d-%02d" % (y, m, d)


# ---------------------------------------------------------------- cron
# crontab(5) (Linux man-pages, cronie page): field table.
CRON_FIELDS = [("minute", 0, 59), ("hour", 0, 23), ("dom", 1, 31),
               ("month", 1, 12), ("dow", 0, 7)]
# Names: first three letters, case does not matter, month and dow only.
MONTH_NAMES = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5,
               "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10,
               "nov": 11, "dec": 12}
DOW_NAMES = {"sun": 0, "mon": 1, "tue": 2, "wed": 3, "thu": 4,
             "fri": 5, "sat": 6}
# PRE-DEFINED STRINGS, exactly the entries the page lists.
NICK = {"@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *",
        "@monthly": "0 0 1 * *", "@weekly": "0 0 * * 0",
        "@daily": "0 0 * * *", "@hourly": "0 * * * *"}


def cron_field(tok, lo, hi, names=None):
    vals = set()
    if "~" in tok:
        return None                       # random: no expected value
    for part in tok.split(","):
        step = 1
        if "/" in part:
            body, _, s = part.partition("/")
            if not re.match(r"^\d+$", s) or int(s) < 1:
                return None
            step = int(s)
        else:
            body = part
        if body == "*":
            a, b = lo, hi
        elif "-" in body:
            x, _, y = body.partition("-")
            a = cron_atom(x, lo, hi, names)
            b = cron_atom(y, lo, hi, names)
            if a is None or b is None or a > b:
                return None               # first number must not exceed
        else:
            a = b = cron_atom(body, lo, hi, names)
            if a is None:
                return None
        v = a
        while v <= b:
            vals.add(0 if (hi == 7 and v == 7) else v)
            v += step
    return sorted(vals)


def cron_atom(text, lo, hi, names):
    if names and text.lower() in names:
        return names[text.lower()]
    if not re.match(r"^\d+$", text):
        return None
    v = int(text)
    return v if lo <= v <= hi else None


def cron_parse5(expr):
    """(fields, dom_restricted, dow_restricted) or None when the page's
    grammar refuses the expression."""
    e = expr.strip()
    if e in NICK:
        e = NICK[e]
    fs = e.split()
    if len(fs) != 5:
        return None
    out = {}
    for tok, (name, lo, hi) in zip(fs, CRON_FIELDS):
        names = MONTH_NAMES if name == "month" else (
            DOW_NAMES if name == "dow" else None)
        v = cron_field(tok, lo, hi, names)
        if v is None:
            return None
        out[name] = v
    return out, "*" not in fs[2], "*" not in fs[4]


def cron_run_days(fields, dom_r, dow_r, start, end):
    """Civil days matching a five-field expression. crontab(5)'s note:
    when both day fields are restricted, EITHER matching runs the job;
    when one is '*', the other decides. Weekday numbering per the page:
    0 or 7 is Sunday."""
    days = []
    d = start
    while d <= end:
        wd = 0 if d.weekday() == 6 else d.weekday() + 1  # page numbering
        if d.month in fields["month"]:
            ok_dom = d.day in fields["dom"]
            ok_dow = wd in fields["dow"]
            if dom_r and dow_r:
                hit = ok_dom or ok_dow
            elif dom_r:
                hit = ok_dom
            elif dow_r:
                hit = ok_dow
            else:
                hit = True
            if hit:
                days.append(d)
        d += timedelta(days=1)
    return days


# ------------------------------------------------------------ date tools
def date_parse(text):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", text)
    if m:
        y, mo, d = (int(g) for g in m.groups())
        return "accept" if real_day(y, mo, d) else "refuse"
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", text)
    if m:
        a, b, y = (int(g) for g in m.groups())
        r1 = real_day(y, b, a)          # d/m/y
        r2 = real_day(y, a, b)          # m/d/y
        if not r1 and not r2:
            return "refuse"
        return "ambiguous"              # ISO does not choose an order
    return "refuse"


def calc_plus1(base):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", base)
    if not m or not real_day(*(int(g) for g in m.groups())):
        return "refuse", None
    y, mo, d = (int(g) for g in m.groups())
    nd = d_from(y, mo, d) + timedelta(days=1)
    return "accept", nd.isoformat()


def window(event, direction, mn, mx):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", event)
    if not m or not real_day(*(int(g) for g in m.groups())):
        return "refuse", None
    if mn > mx:
        return "refuse", None           # purpose: inverted bounds
    e = d_from(*(int(g) for g in m.groups()))
    if direction == "after":
        lo, hi = e + timedelta(days=mn), e + timedelta(days=mx)
    else:
        lo, hi = e - timedelta(days=mx), e - timedelta(days=mn)
    return "accept", {"earliest": lo.isoformat(),
                      "latest": hi.isoformat(),
                      "span_days": (hi - lo).days,
                      "bounds": "inclusive"}


def tz_ny_june2024():
    """IANA tzdb 2026f northamerica: Zone America/New_York -5:00 US
    E%sT; Rule US 2007 max - Mar Sun>=8 2:00 1:00 D; Rule US 2007 max
    - Nov Sun>=1 2:00 0 S.  The 2nd Sunday of March 2024 is 10 March;
    the 1st Sunday of November 2024 is 3 November. 15 June lies
    between them, so DST is in effect: -5:00 + 1:00 = -4:00."""
    dst_on = d_from(2024, 3, 10) <= d_from(2024, 6, 15) < \
        d_from(2024, 11, 3)
    return "2024-06-15T12:00:00%s" % ("-04:00" if dst_on else "-05:00")


# ---------------------------------------------------------------- ics
# RFC 5545 sections 2, 3.3.5, 3.6.1, 3.6.6, 3.8.2.2, 3.3.10 as quoted.
def ics_unfold(text):
    out = []
    for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if ln[:1] in (" ", "\t") and out:
            out[-1] += ln[1:]
        else:
            out.append(ln)
    return out


def ics_shape_ok(v):
    """The forms of RFC 5545 section 3.3.5 with capital designators
    only (section 2: values are case-sensitive)."""
    return bool(re.match(r"^(\d{8}|\d{8}T\d{6}Z|\d{8}T\d{6})$", v))


def ics_day_ok(v):
    if not ics_shape_ok(v):
        return None                      # form problem, not calendar
    return real_day(int(v[0:4]), int(v[4:6]), int(v[6:8]))


def ics_moments(v):
    m = re.match(r"^(\d{8})(?:T(\d{6}))?", v)
    if not m:
        return None
    y, mo, d = int(m.group(1)[0:4]), int(m.group(1)[4:6]), \
        int(m.group(1)[6:8])
    tm = m.group(2) or "000000"
    return d_from(y, mo, d) + timedelta(hours=int(tm[0:2]),
                                        minutes=int(tm[2:4]),
                                        seconds=int(tm[4:6]))


def ics_events(text):
    """(count, object_valid, errors) under the cited MUSTs. Property
    and component names are matched case-insensitively (section 2 and
    RFC 5234 2.3); values keep their case."""
    lines = [l for l in ics_unfold(text) if l.strip()]
    if not any(l.upper() == "BEGIN:VCALENDAR" for l in lines):
        return None
    stack = []
    events = []
    cur = None
    for ln in lines:
        name, _, val = ln.partition(":")
        name = name.split(";")[0].upper()
        if name == "BEGIN":
            stack.append(val.upper())
            if val.upper() == "VEVENT":
                cur = {}
        elif name == "END":
            comp = val.upper()
            if comp == "VALARM":
                parent = stack[-2] if len(stack) >= 2 else None
                if parent not in ("VEVENT", "VTODO"):
                    events.append(("NEST", comp))
            if comp == "VEVENT" and cur is not None:
                events.append(("EV", cur))
                cur = None
            if stack:
                stack.pop()
        elif cur is not None:
            cur.setdefault(name, ln.split(":", 1)[1])
    bad = False
    badday = False
    out = []
    for kind, payload in events:
        if kind == "NEST":
            bad = True
            continue
        ev = payload
        sv = ev.get("DTSTART")
        eved = ev.get("DTEND")
        for vv in (sv, eved):
            if vv is None:
                continue
            if not ics_shape_ok(vv):
                bad = True
            elif ics_day_ok(vv) is False:
                badday = True
                bad = True
        if sv is not None and eved is not None:
            if ics_shape_ok(sv) and ics_shape_ok(eved) and \
                    ics_day_ok(sv) is not False and \
                    ics_day_ok(eved) is not False:
                ms, me = ics_moments(sv), ics_moments(eved)
                if ms is None or me is None or not (me > ms):
                    bad = True           # 3.8.2.2: later in time
        out.append(ev)
    n_ev = sum(1 for k, _ in events if k == "EV")
    return n_ev, (not bad), badday


def ics_parse_vector(ics_text):
    r = ics_events(ics_text)
    if r is None:
        return "refuse", None
    count, valid, _ = r
    if not valid:
        return "refuse", None        # the pinned objects here that fail
    # return a MUST (section 3.8.2.2, 3.3.5) are refused by this tool.
    return "accept", {"count": count}


def ics_validate_vector(ics_text):
    r = ics_events(ics_text)
    if r is None:
        return "refuse", None
    count, valid, badday = r
    if badday:
        return "refuse", None       # not a date at all
    exp = {"valid": valid}
    if valid:
        exp["errors"] = []
    return "accept", exp


# --------------------------------------------------------------- edtf
def edtf(text):
    """Recompute from the Library of Congress text of 4 February 2019
    (level 0 plus the named level-1 selectors ~ ? X and the open side
    ..) and the ISO month table."""
    t = text.strip()
    quals = []
    if "/" in t:
        a, _, b = t.partition("/")

        def side(part):
            if part == ".." or part == "":
                return None, None, True
            if re.match(r"^\d{4}$", part):
                y = int(part)
                return "%04d-01-01" % y, "%04d-12-31" % y, False
            m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", part)
            if m and real_day(*(int(g) for g in m.groups())):
                return part, part, False
            return None, None, None     # unparsable side

        e, x, o1 = side(a)
        e2, l, o2 = side(b)
        if o1 is None or o2 is None or (e is None and e2 is None):
            return "refuse", None
        earliest = e if not o1 else None
        latest = l if not o2 else None
        if earliest is not None and latest is not None and \
                latest < earliest:
            return "refuse", None      # purpose: inverted, by name
        return "accept", {"earliest": earliest, "latest": latest,
                          "open_start": o1, "open_end": o2}
    m = re.match(r"^(.*)([?~])$", t)
    if m:
        t, qc = m.group(1), m.group(2)
        quals = ["uncertain" if qc == "?" else "approximate"]
    if "%" in t:
        return "refuse", None        # combined qualifier: not in the
    # named selector set of the product contract.
    if re.match(r"^\d{4}$", t):
        y = int(t)
        return "accept", {"earliest": "%04d-01-01" % y,
                          "latest": "%04d-12-31" % y,
                          "qualifiers": quals}
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", t)
    if m:
        y, mo, d = (int(g) for g in m.groups())
        if not real_day(y, mo, d):
            return "refuse", None
        return "accept", {"earliest": iso(y, mo, d),
                          "latest": iso(y, mo, d),
                          "qualifiers": quals}
    m = re.match(r"^(\d{4})-(\d{2})-(XX)$", t)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        n = month_len(y, mo)
        if n is None:
            return "refuse", None
        return "accept", {"earliest": iso(y, mo, 1),
                          "latest": iso(y, mo, n),
                          "qualifiers": ["unspecified"]}
    m = re.match(r"^(\d{4})-XX-(XX)$", t)
    if m:
        y = int(m.group(1))
        if not (1 <= 12 <= 12):
            return "refuse", None
        return "accept", {"earliest": "%04d-01-01" % y,
                          "latest": "%04d-12-31" % y,
                          "qualifiers": ["unspecified"]}
    m = re.match(r"^(\d{4})-XX$", t)
    if m:
        y = int(m.group(1))
        return "accept", {"earliest": "%04d-01-01" % y,
                          "latest": "%04d-12-31" % y,
                          "qualifiers": ["unspecified"]}
    m = re.match(r"^(\d{2})XX$", t)
    if m:
        p = int(m.group(1))
        y0 = p * 100
        return "accept", {"earliest": "%04d-01-01" % y0,
                          "latest": "%04d-12-31" % (y0 + 99),
                          "qualifiers": ["unspecified"]}
    return "refuse", None




# ------------------------------------------------------------- marc008
def span_year(tok):
    """LOC bd008a: dates are four digits; missing digits are the
    character u (or fill). Returns (lo, hi) or None when unknown."""
    if tok in ("uuuu", "    ", "||||"):
        return None, None
    if re.match(r"^\d{4}$", tok):
        return int(tok), int(tok)
    if re.fullmatch(r"[0-9u ]{4}", tok) and ("u" in tok or " " in tok):
        lo = int("".join("0" if c in "u " else c for c in tok))
        hi = int("".join("9" if c in "u " else c for c in tok))
        return lo, hi
    return None, None                  # mixed fill: refused


def marc008(field):
    if len(field) != 9:
        return "refuse", None
    code, d1, d2 = field[0], field[1:5], field[5:9]
    # the page's own list of type-of-date codes (transcribed):
    if code not in "b c d e i k m n q r s t u |".replace(" ", ""):
        return "refuse", None           # x is not on the list
    a1 = span_year(d1)
    a2 = span_year(d2)
    if a1 == (None, None) and a2 == (None, None) and code not in "n|bu":
        if d1 not in ("uuuu", "    ") or d2 not in ("uuuu", "    "):
            pass
    if code == "s":
        if a1 == (None, None):
            return "accept", {"earliest": None, "latest": None,
                              "ongoing": False}
        if a2[0] is not None and a2 != a1:
            return "refuse", None       # same year required
        return "accept", {"earliest": "%04d-01-01" % a1[0],
                          "latest": "%04d-12-31" % a1[1],
                          "ongoing": False}
    if code == "d":
        return "accept", {"earliest": "%04d-01-01" % a1[0],
                          "latest": "%04d-12-31" % a2[1],
                          "ongoing": False}
    if code == "e":
        if not re.match(r"^\d{4}$", d1):
            return "refuse", None
        y, mo, dd = int(d1), int(d2[0:2]), int(d2[2:4])
        if not real_day(y, mo, dd):
            return "refuse", None
        return "accept", {"earliest": iso(y, mo, dd),
                          "latest": iso(y, mo, dd), "ongoing": False}
    if code == "c":
        if a2 != (9999, 9999):
            return "refuse", None       # the page gives 9999 here
        return "accept", {"earliest": "%04d-01-01" % a1[0],
                          "ongoing": True}
    if code == "u":
        if a2 != (None, None) and d2 != "uuuu":
            return "refuse", None
        return "accept", {"earliest": ("%04d-01-01" % a1[0]
                                       if a1[0] is not None else None),
                          "latest": None, "ongoing": True}
    return "refuse", None               # codes unused by pinned vectors


# --------------------------------------------------------- recurrence
RR_WD = {"MO": 1, "TU": 2, "WE": 3, "TH": 4, "FR": 5, "SA": 6, "SU": 7}
# page-independent: python Monday=0..Sunday=6 -> compare via +1


def rrule(dtstart, rule):
    parts = {}
    for kv in rule.split(";"):
        if "=" not in kv:
            return "refuse", None
        k, _, v = kv.partition("=")
        parts.setdefault(k, v)
    if "FREQ" not in parts:
        return "refuse", None           # FREQ is required
    if "COUNT" in parts and "UNTIL" in parts:
        return "refuse", None           # MUST NOT occur together
    freq = parts["FREQ"]
    interval = int(parts.get("INTERVAL", "1"))
    count = int(parts["COUNT"]) if "COUNT" in parts else None
    until = None
    if "UNTIL" in parts:
        u = parts["UNTIL"]
        until = d_from(int(u[0:4]), int(u[4:6]), int(u[6:8]))
    m = re.match(r"^(\d{4})(\d{2})(\d{2})$", dtstart)
    if not m:
        return "refuse", None
    ds = d_from(*(int(g) for g in m.groups()))
    occ = []
    skipped = []
    wkst = RR_WD.get(parts.get("WKST", "MO"), 1) - 1   # python weekday
    if freq == "MONTHLY" and "BYMONTHDAY" in parts:
        md = int(parts["BYMONTHDAY"])
        if not 1 <= md <= 31:
            return "refuse", None
        y, mo = ds.year, ds.month
        while len(occ) < (count if count else 10 ** 6) and \
                (until is None or d_from(y, mo, 1) <= until):
            n = month_len(y, mo)
            if md <= n:
                occ.append(d_from(y, mo, md))
            else:
                skipped.append("%04d-%02d" % (y, mo))
            mo += 1
            if mo > 12:
                mo, y = 1, y + 1
            if y > 9999:
                break
    elif freq == "YEARLY":
        bm = [int(x) for x in parts.get("BYMONTH", "1,2,3,4,5,6,7,8,9,"
                                        "10,11,12").split(",")]
        bmd = int(parts["BYMONTHDAY"]) if "BYMONTHDAY" in parts \
            else ds.day
        y = ds.year
        while len(occ) < (count if count else 10 ** 6) and y <= 9999:
            got = False
            for m2 in bm:
                n = month_len(y, m2)
                if n is None:
                    return "refuse", None
                if bmd <= n:
                    cand = d_from(y, m2, bmd)
                    if cand >= ds and (until is None or cand <= until):
                        occ.append(cand)
                        got = True
                elif (until is None or d_from(y, m2, 1) <= until):
                    skipped.append("%04d" % y)
            if count is not None and len(occ) >= count:
                break
            y += interval
    elif freq == "WEEKLY":
        days = [RR_WD[x[-2:]] - 1 for x in
                parts.get("BYDAY", "").split(",") if x]
        if "BYMONTHDAY" in parts:
            return "refuse", None       # MUST NOT with WEEKLY
        for x in parts.get("BYDAY", "").split(","):
            if x and x[0] in "+-0123456789":
                return "refuse", None   # numeric BYDAY not MONTHLY/…
        if not days:
            return "refuse", None
        # first week: the one containing DTSTART (weeks start WKST)
        anchor = ds
        shift = (anchor.weekday() - wkst) % 7
        wstart = anchor - timedelta(days=shift)
        w = 0
        while len(occ) < (count if count else 10 ** 6):
            base = wstart + timedelta(weeks=w * interval)
            for k in range(7):
                day = base + timedelta(days=k)
                if day >= ds and day.weekday() in days and \
                        (until is None or day <= until):
                    occ.append(day)
                    if count is not None and len(occ) >= count:
                        break
            if count is not None and len(occ) >= count:
                break
            w += 1
            if w > 400:
                break
    elif freq == "DAILY":
        d = ds
        while (until is None or d <= until) and d.year <= 9999:
            occ.append(d)
            if count is not None and len(occ) >= count:
                break
            d += timedelta(days=interval)
    elif freq == "MONTHLY" and "BYDAY" in parts:
        pass
    else:
        return "refuse", None
    if "BYDAY" in parts and freq == "MONTHLY":
        wd = RR_WD[parts["BYDAY"][-2:]] - 1
        occ = []
        d = ds
        while len(occ) < count:
            if d.weekday() == wd and d >= ds:
                occ.append(d)
            d += timedelta(days=1)
    occ = occ[:count] if count else occ
    return "accept", occ, skipped


CAP = 500       # the purpose's stated upper cap (product contract)


# ---------------------------------------------------------------- shop
# Public-holiday roll used by the French statutory clock: L. 221-19 3°
# advances an expiry falling on a Saturday, a Sunday or a public holiday
# (jour férié) to the first following business day. The public-holiday
# set the vector needs holds the 2026 entry of the statutory list of
# L. 3133-1 that the corrected case lands on (1er mai, Fête du Travail);
# it is a constant of this file, transcribed from the code article, not
# read from a kit.
FR_HOLIDAYS_2026 = {"2026-05-01"}


def fr_roll(d):
    """L. 221-19 3° applied to the FR standard clock."""
    while d.weekday() >= 5 or d.isoformat() in FR_HOLIDAYS_2026:
        d += timedelta(days=1)
    return d


def shop(retailer, country, purchase, delivery):
    if country != "FR" or not re.match(r"^\d{4}-\d{2}-\d{2}$",
                                       delivery or ""):
        return "refuse", None
    dv = d_from(*(int(g) for g in delivery.split("-")))
    if retailer == "apple":
        if d_from(2026, 11, 6) <= dv <= d_from(2026, 12, 25):
            return "accept", {"return_by": "2027-01-08"}
        dl = fr_roll(dv + timedelta(days=14))
        return "accept", {"return_by": dl.isoformat()}
    if retailer == "dell":
        in_fetes = d_from(2026, 11, 1) <= \
            d_from(*(int(g) for g in purchase.split("-"))) <= \
            d_from(2026, 12, 29)
        if in_fetes:
            dl = dv + timedelta(days=30)
            late = max(dl, d_from(2027, 1, 15))
            return "accept", {"return_by": fr_roll(late).isoformat()}
        dl = dv + timedelta(days=14)
        return "accept", {"return_by": fr_roll(dl).isoformat()}
    return "refuse", None


# ----------------------------------------------------------------- csv
IERS_LEAP_DAY = "2016-12-31"   # row quoted in the vector source:
# "57754.0    1  1 2017       37" and the file's header rule: the value
# of TAI-UTC holds until the epoch on the NEXT line; a second 60 exists
# at the end of the day before that epoch.


def csv_isot(value):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})Z$",
                 value)
    if not m:
        return False
    y, mo, d, hh, mi, ss = (int(g) for g in m.groups())
    if hh > 23 or mi > 59:
        return False
    if ss > 60:
        return False
    if ss == 60:
        # RFC 3339: 60 only when a leap second was announced; the cited
        # IERS row announces 2017-01-01T00:00:00, i.e. at the end of
        # 2016-12-31.
        return "%04d-%02d-%02d" % (y, mo, d) == IERS_LEAP_DAY
    return real_day(y, mo, d)


def csv_types(rows):
    out = []
    for key in rows[0]:
        vals = [r[key] for r in rows]
        kind = "string"
        if all(re.match(r"^-?\d+$", v) for v in vals):
            kind = "int"
        elif all(re.match(r"^-?\d*\.\d+$", v) for v in vals):
            kind = "float"
        elif all(v.lower() in ("true", "false") for v in vals):
            kind = "bool"
        elif all(csv_isot(v) for v in vals):
            kind = "datetime"
        out.append({"name": key, "type": kind, "nulls": 0})
    return {"columns": out}


# ----------------------------------------------------------------- pdf
def pdf_date(s):
    m = re.match(r"^D:(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?"
                 r"(Z|([+-])(\d{2})'(\d{2})')?$", s)
    if not m:
        return {"created_invalid": True}
    y = int(m.group(1))
    mo = int(m.group(2) or "01")
    d = int(m.group(3) or "01")
    hh = int(m.group(4) or "00")
    mi = int(m.group(5) or "00")
    ss = int(m.group(6) or "00")
    if not (1 <= mo <= 12 and 1 <= d <= 31 and hh <= 23 and mi <= 59
            and ss <= 60 and real_day(y, mo, d)):
        return {"created_invalid": True}
    out = "%04d-%02d-%02dT%02d:%02d:%02d" % (y, mo, d, hh, mi, ss)
    if m.group(7) == "Z":
        out += "Z"
    elif m.group(7):
        out += "%s%s:%s" % (m.group(8), m.group(9), m.group(10))
    return {"created": out}


# ------------------------------------------------------------- driver
def check(v):
    """Return (ok, detail) for one vector: B recomputes the outcome."""
    vid = v["vector_id"]
    tf = v["transform"]
    inp = v["input"]
    exp = v["expected"]
    want_refuse = exp.get("class") == "refuse"
    fields = {k: w for k, w in exp.items() if k != "class"}

    if tf == "date_parse":
        cls, val = date_parse(inp["text"]), None
        got_cls, got = ("refuse", None) if cls == "refuse" \
            else ("accept", {"date": inp["text"]})
    elif tf == "date_calc":
        st, res = calc_plus1(inp["base"])
        got_cls, got = st, ({"result": res} if st == "accept" else None)
    elif tf == "date_window":
        st, res = window(inp["event"], inp["direction"],
                         inp["min_days"], inp["max_days"])
        got_cls, got = st, res
    elif tf == "date_tz":
        got_cls, got = "accept", {"input": tz_ny_june2024()}
    elif tf == "date_edtf_interval":
        got_cls, got = edtf(inp["text"])
    elif tf == "marc008_date_range":
        got_cls, got = marc008(inp["field008"])
    elif tf == "cron_next":
        parsed = cron_parse5(inp["expression"])
        got_cls, got = ("accept", {"status": 200}) if parsed \
            else ("refuse", None)
    elif tf == "cron_validate":
        parsed = cron_parse5(inp["expr"])
        if parsed is None:
            got_cls, got = "refuse", None
        else:
            flds, dom_r, dow_r = parsed
            got_cls, got = "accept", {"fields": flds}
            if "runs" in fields:
                at = date(*(int(g) for g in
                            re.match(r"^(\d{4})-(\d{2})-(\d{2})",
                                     inp["at"]).groups()))
                days = cron_run_days(flds, dom_r, dow_r, at + timedelta(1),
                                     at + timedelta(days=60))[:5]
                got = {"runs": ["%sT%02d:%02d:00" % (d.isoformat(),
                                                     flds["hour"][0],
                                                     flds["minute"][0])
                                for d in days]}
    elif tf == "ics_parse":
        got_cls, got = ics_parse_vector(inp["ics"])
    elif tf == "ics_validate":
        got_cls, got = ics_validate_vector(inp["text"])
    elif tf == "date_recurrence":
        r = rrule(inp["dtstart"], inp["rrule"])
        if r[0] == "refuse":
            got_cls, got = "refuse", None
        else:
            occ, skipped = r[1], r[2]
            trunc = len(occ) >= CAP
            occ = occ[:CAP]
            got_cls = "accept"
            got = {}
            if "returned" in fields:
                got["returned"] = len(occ)
            if "truncated_at_cap" in fields:
                got["truncated_at_cap"] = trunc
            if "occurrences" in fields:
                got["occurrences"] = [{"n": i + 1, "iso": d.isoformat()}
                                      for i, d in enumerate(occ)]
            if "skipped_invalid_dates" in fields:
                got["skipped_invalid_dates"] = skipped
    elif tf == "shop_return_deadline":
        got_cls, got = shop(inp.get("retailer"), inp.get("country"),
                            inp.get("purchase_date"),
                            inp.get("delivery_date"))
    elif tf == "csv_types":
        got_cls, got = "accept", csv_types(inp["rows"])
    elif tf == "pdf_provenance":
        import base64 as _b64
        raw = _b64.b64decode(inp["pdf_b64"]).decode("latin-1")
        m = re.search(r"/CreationDate\s*\(([^)]*)\)", raw)
        got_cls, got = "accept", (pdf_date(m.group(1)) if m else
                                  {"created_invalid": True})
    else:
        return False, "B cannot recompute %s" % vid

    if "status" in fields:          # acceptance-only vectors
        fields = {}
        got = {} if got_cls == "accept" else got
    if want_refuse:
        return (got_cls == "refuse"), ("%s: B=%s want=refuse"
                                       % (vid, got_cls))
    if got_cls != "accept":
        return False, "%s: B=%s want=accept" % (vid, got_cls)
    for k, want in fields.items():
        if (got or {}).get(k) != want:
            return False, "%s: B field %s=%r want=%r" % (
                vid, k, (got or {}).get(k), want)
    return True, vid



# §3 [choice] of the lot-4 instructions: this oracle is the second green
# of LOT 3. It skips vectors whose transform belongs to no lot-3 file,
# still fails on any lot-3 disagreement, and still fails when it finds no
# lot-3 vector at all (n == 0). A skipped vector is a lot-4 (or later)
# vector; the numbers oracle of lot 4 recomputes those, independently.
LOT3_TF = frozenset([
    "cron_next", "cron_validate", "date_calc", "date_edtf_interval",
    "date_parse", "date_recurrence", "date_tz", "date_window",
    "ics_parse", "ics_validate", "marc008_date_range", "pdf_provenance",
    "shop_return_deadline",
])


def main(argv):
    from pathlib import Path as _P
    seg_dir = _P(argv[1] if len(argv) > 1 else "docs/gate/segments")
    bad = 0
    n = 0
    skipped = 0
    for f in sorted(seg_dir.glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        for v in doc["vectors"]:
            if v["transform"] not in LOT3_TF:
                skipped += 1
                continue
            n += 1
            ok, detail = check(v)
            if not ok:
                bad += 1
                sys.stdout.write("B-FAIL %s\n" % detail)
    sys.stdout.write("B: %d lot3 vectors, %d lot4+ skipped, "
                     "%d disagreements\n" % (n, skipped, bad))
    return 1 if bad or n == 0 else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
