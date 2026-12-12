"""Bundle 29 lot 3 — ICS lint (RFC 5545).

The rules implemented are the MUST-level ones a calendar client will
actually enforce: unfolding (line folding = CRLF + horizontal whitespace),
component BEGIN/END pairing and nesting, the required properties per
component type, iana-token;PARAM=VALUE property syntax, DTSTART present
with a legal value type, DTEND same type as DTSTART (date vs
date-time) and never before it, VERSION on VCALENDAR.

Anything the spec leaves as MAY is reported as a warning, never an
error — a lint that invents rules is worse than no lint.
"""
import re
from datetime import date, datetime, timedelta, timezone

_REQ = {
    "VCALENDAR": ["VERSION", "PRODID"],
    "VEVENT": ["UID", "DTSTAMP", "DTSTART"],
    "VTODO": ["UID", "DTSTAMP"],
    "VJOURNAL": ["UID", "DTSTAMP"],
    "VALARM": ["ACTION", "TRIGGER"],
    "VTIMEZONE": ["TZID"],
    "STANDARD": ["TZOFFSETTO", "TZNAME", "DTSTART"],
    "DAYLIGHT": ["TZOFFSETTO", "TZNAME", "DTSTART"],
}
_ALLOWED_TOP = {"VCALENDAR"}
_NEST = {"VCALENDAR": {"VEVENT", "VTODO", "VJOURNAL", "VFREEBUSY",
                       "VTIMEZONE"},
          "VTIMEZONE": {"STANDARD", "DAYLIGHT"},
          "VEVENT": {"VALARM"},
          "VTODO": {"VALARM"},
          "VJOURNAL": {"VALARM"}}
_DATE_RE = re.compile(r"^\d{8}$")
_DT_RE = re.compile(r"^\d{8}T\d{6}(Z|[+-]\d{4})?$")
_PROP_RE = re.compile(r"^([A-Za-z0-9-]+)((;[^\s:].*)?):(.*)$", re.S)


def _moment(v):
    """Parse an ICS DATE or DATE-TIME VALUE into a comparable datetime.
    DATE -> naive midnight; DATE-TIME with Z/offset -> aware; DATE-TIME
    without either -> floating (naive). A numeric offset is NOT floating.
    Returns None when the value is neither (caller falls back safely)."""
    if _DATE_RE.match(v):
        return datetime(int(v[0:4]), int(v[4:6]), int(v[6:8]))
    m = re.match(r"^(\d{8})T(\d{6})(Z|[+-]\d{4})?$", v)
    if not m:
        return None
    dts, tm, off = m.group(1), m.group(2), m.group(3)
    dt = datetime(int(dts[0:4]), int(dts[4:6]), int(dts[6:8]),
                  int(tm[0:2]), int(tm[2:4]), int(tm[4:6]))
    if off == "Z":
        dt = dt.replace(tzinfo=timezone.utc)
    elif off:
        sign = 1 if off[0] == "+" else -1
        dt = dt.replace(tzinfo=timezone(timedelta(
            hours=sign * int(off[1:3]), minutes=sign * int(off[3:5]))))
    return dt


def _unfold(text):
    lines = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        elif raw:
            lines.append(raw)
    return lines


def ics_lint(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text: non-empty VCALENDAR required")
    if len(text.encode("utf-8")) > 2 * 1024 * 1024:
        raise ValueError("ics exceeds the 2 MB lint cap")
    lines = _unfold(text)
    errors = []
    warnings = []
    stack = []
    props = []          # (component_path, NAME, value)
    counts = {}
    started = ended = 0
    # raw-line length warning uses the SOURCE lines (folding exists
    # precisely to keep them under 75 octets — RFC 5545 §3.1)
    for i, raw in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        if len(raw.encode("utf-8")) > 75:
            warnings.append({"line": i, "code": "long_physical_line",
                             "message": "physical line exceeds 75 octets "
                                        "(SHOULD be folded, §3.1)"})
    for i, line in enumerate(lines, 1):
        m2 = re.match(r"^(BEGIN|END):([A-Za-z0-9-]+)$", line, re.I)
        m = None
        if m2:
            kind = m2.group(1).upper()
            comp = m2.group(2).upper()
            if kind == "BEGIN":
                started += 1
                counts[comp] = counts.get(comp, 0) + 1
                if not stack and comp not in _ALLOWED_TOP:
                    errors.append({"line": i, "code": "top_component",
                                   "message": "file must start inside "
                                              "VCALENDAR, got %s" % comp})
                elif stack and comp not in _NEST.get(stack[-1], set()):
                    errors.append({"line": i, "code": "bad_nesting",
                                   "message": "%s cannot live inside %s"
                                              % (comp, stack[-1])})
                stack.append(comp)
            else:
                ended += 1
                if not stack:
                    errors.append({"line": i, "code": "unmatched_end",
                                   "message": "END:%s without BEGIN" % comp})
                elif stack[-1] != comp:
                    errors.append({"line": i, "code": "mismatched_end",
                                   "message": "END:%s closes open %s"
                                              % (comp, stack[-1])})
                    stack.pop()
                else:
                    stack.pop()
        else:
            m = _PROP_RE.match(line)
            if not m:
                errors.append({"line": i, "code": "invalid_content_line",
                               "message": "not name[:params]value"})
                continue
            name, params, value = (m.group(1).upper(), m.group(2),
                                   m.group(4))
            if stack:
                props.append(("/".join(stack), name, value, i, params))
            else:
                errors.append({"line": i, "code": "property_outside",
                               "message": "content property outside any "
                                          "component"})
    if stack:
        for comp in stack:
            errors.append({"line": 0, "code": "unclosed_component",
                           "message": "BEGIN:%s never closed" % comp})
    if started == 0:
        errors.append({"line": 1, "code": "no_calendar",
                       "message": "no BEGIN:VCALENDAR found"})

    # required properties
    by_comp = {}
    for path, name, value, ln, params in props:
        by_comp.setdefault(path, []).append((name, value, ln, params))
    for path, plist in by_comp.items():
        comp = path.split("/")[-1]
        need = _REQ.get(comp, [])
        have = {n for n, _v, _l, _p in plist}
        for req in need:
            if req not in have:
                errors.append({"line": plist[0][2],
                               "code": "missing_required",
                               "message": "%s requires %s (RFC 5545 §3.6)"
                                          % (comp, req)})
    # value-type rules for events
    for path, plist in by_comp.items():
        if not path.endswith("VEVENT"):
            continue
        start = next((p for p in plist if p[0] == "DTSTART"), None)
        end = next((p for p in plist if p[0] == "DTEND"), None)
        if start:
            v = start[1]
            if not (_DATE_RE.match(v) or _DT_RE.match(v)):
                errors.append({"line": start[2], "code": "bad_dtstart",
                               "message": "DTSTART %r is neither DATE nor "
                                          "DATE-TIME" % v})
                continue
            if re.search(r"[+-]\d{4}$", v):
                # RFC 5545 section 3.3.5: "The form of date and time with
                # UTC offset MUST NOT be used."
                errors.append({"line": start[2],
                               "code": "forbidden_offset_form",
                               "message": "DTSTART %r uses the UTC-offset "
                                          "form, which RFC 5545 section "
                                          "3.3.5 forbids" % v})
            if _DT_RE.match(v) and "TZID=" not in start[3].upper() \
                    and not v.endswith("Z") \
                    and not re.search(r"[+-]\d{4}$", v):
                warnings.append({"line": start[2],
                                 "code": "floating_time",
                                 "message": "DTSTART date-time without TZID "
                                            "or Z is 'floating' — legal but "
                                            "the #1 DST bug source"})
        if start and end:
            sv, ev = start[1], end[1]
            if re.search(r"[+-]\d{4}$", ev):
                errors.append({"line": end[2],
                               "code": "forbidden_offset_form",
                               "message": "DTEND %r uses the UTC-offset "
                                          "form, which RFC 5545 section "
                                          "3.3.5 forbids" % ev})
            if not (_DATE_RE.match(ev) or _DT_RE.match(ev)):
                # The value type rules are symmetric: a DTEND that is
                # neither DATE nor DATE-TIME violates section 3.8.2.2.
                # Lower-case z is not the capital UTC designator of
                # section 3.3.5 and section 2 keeps values case-sensitive.
                errors.append({"line": end[2], "code": "bad_dtend",
                               "message": "DTEND %r is neither DATE nor "
                                          "DATE-TIME" % ev})
            s_is_date = bool(_DATE_RE.match(sv))
            e_is_date = bool(_DATE_RE.match(ev))
            if s_is_date != e_is_date:
                errors.append({"line": end[2], "code": "dtstart_dtend_mixed",
                               "message": "all-day (DATE) event cannot have "
                                          "a DATE-TIME DTEND or vice versa"})
            else:
                sm = _moment(sv)
                em = _moment(ev)
                if sm is None or em is None:
                    bad = ev <= sv       # unparseable side: string fallback
                else:
                    sc, ec = sm, em
                    if (sc.tzinfo is None) != (ec.tzinfo is None):
                        # a floating time next to a fixed one: compare wall
                        # clocks, never crash.
                        sc = sc.replace(tzinfo=None)
                        ec = ec.replace(tzinfo=None)
                    bad = ec <= sc
                if bad:
                    errors.append({
                        "line": end[2], "code": "dtend_before_start",
                        "message": "DTEND %r is not strictly after DTSTART %r"
                                   " (RFC 5545 §3.8.2.2)" % (ev, sv)})
    # VERSION check
    ver = [p for p in props if p[1] == "VERSION"]
    for path, name, value, ln, params in ver:
        if value != "2.0":
            errors.append({"line": ln, "code": "version",
                           "message": "VERSION must be 2.0, got %r" % value})

    sev = [e for e in errors]
    return {"valid": not sev, "errors": sev, "warnings": warnings,
            "components": counts, "content_lines": len(lines),
            "rfc": "5545 §3 (syntax), §3.6 (components)"}
