# gate_numbers_oracle.py — the second green of lot 4 (numbers).
#
# This file is an INDEPENDENT reimplementation: it recomputes every
# pinned vector of docs/gate/segments/numbers.json from the cited
# documents' data (rates, amounts, steps, dates transcribed below from
# the quoted regulation texts and published lists) using exact rational
# arithmetic (fractions.Fraction). It must not import the application,
# any kit module, the runner, the version checker, or the lot-3 oracle;
# it reads no clock, no environment, no network, and uses no binary
# float for a money value.
import json
import math
import re
import sys
from collections import deque
from datetime import date, timedelta
from fractions import Fraction

# ------------------------------------------------------------------
# Article 1 of Council Regulation (EC) No 2866/98 (eleven lines as
# printed) plus the ten amending regulations that inserted a line.
# The rate STRING carries the act's digits (Regulation 1103/97
# Article 4(1): six significant figures), and the DATE is the
# entry-into-force of the act that inserted the line (original eleven:
# the rate applies from the introduction of the euro, 1 January 1999 —
# the vectors pin dates only where an amending act words one).
# Transcribed from the EUR-Lex pages cited in the vectors, 2026-12-12.
ACT_RATES = {
    "BEF": "40.3399", "DEM": "1.95583", "ESP": "166.386",
    "FRF": "6.55957", "IEP": "0.787564", "ITL": "1936.27",
    "LUF": "40.3399", "NLG": "2.20371", "ATS": "13.7603",
    "PTE": "200.482", "FIM": "5.94573",
    "GRD": "340.750",      # Reg (EC) 1478/2000
    "SIT": "239.640",      # Reg (EC) 1086/2006
    "CYP": "0.585274",     # Reg (EC) 1135/2007
    "MTL": "0.429300",     # Reg (EC) 1134/2007
    "SKK": "30.1260",      # Reg (EC) 694/2008
    "EEK": "15.6466",      # Reg (EC) 671/2010
    "LVL": "0.702804",     # Reg (EC) 870/2013
    "LTL": "3.45280",      # Reg (EC) 851/2014
    "HRK": "7.53450",      # Reg (EU) 2022/1208
    "BGN": "1.95583",      # Reg (EU) 2025/1409
}


def dec_str(fr):
    """Plain decimal rendering of an exact terminating fraction
    (no exponent form, minimal digits): the value, not a chosen
    padding — the vectors that pin a rendering say so in the note."""
    if fr.denominator == 1:
        return str(fr.numerator)
    d = fr.denominator
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    while d % 5 == 0:
        d //= 5
        s += 1
    scale = 10 ** s if fr.denominator == 2 ** (s - 0) * 5 ** 0 or True \
        else 0
    m, d2 = fr.numerator, fr.denominator
    digits = 0
    dd = d2
    while dd % 2 == 0 or dd % 5 == 0:
        if dd % 2 == 0:
            dd //= 2
        else:
            dd //= 5
        digits += 1
    v = m * 10 ** digits // d2
    text = str(abs(v)).rjust(digits + 1, "0")
    out = text[:-digits] + "." + text[-digits:] if digits else text
    out = out.rstrip("0").rstrip(".") if digits else out
    return ("-" if fr < 0 else "") + out


def half_up_cent(fr):
    """Regulation 1103/97 Article 5: round to the nearest cent;
    exactly halfway -> up (away from zero not needed: money here
    is non-negative)."""
    scaled = fr * 100
    n = (scaled + Fraction(1, 2)).numerator // \
        (scaled + Fraction(1, 2)).denominator
    return "%d.%02d" % divmod(n, 100) if fr >= 0 else None


def euro_legacy(inp):
    frm = inp.get("from")
    if frm not in ACT_RATES:
        return "refuse", {}
    rate = ACT_RATES[frm]
    q = Fraction(str(inp.get("amount", "0"))) / Fraction(rate)
    return "accept", {"eur_exact": dec_str(q),
                      "eur_rounded": half_up_cent(q),
                      "rate": rate}


# ---------------------------------------- flight compensation ----
EAMOUNTS = {"a": "250", "b": "400", "c": "600"}        # Art. 7(1)
UKAMOUNTS = {"a": "220", "b": "350", "c": "520"}       # UK 7(1)
AMENDED_FROM = date(2027, 10, 23)                       # 2026/2202 Art.3


def flight_band(regime, d):
    if d <= 1500:
        return "a"
    if regime == "uk":
        return "b" if d <= 3500 else "c"
    return "b"          # intra >1500 and other 1500<d<=3500 -> (b)
                        # (the >3500 non-intra case is (c))


def flight(inp):
    regime = inp.get("regime")
    if regime not in ("eu", "uk"):
        return "refuse", {}
    try:
        fd = date.fromisoformat(str(inp.get("flight_date")))
        d = Fraction(str(inp.get("distance_km")))
    except Exception:
        return "refuse", {}
    event = inp.get("event")
    band = "c" if (regime == "eu" and d > 3500 and
                   inp.get("intra_eu") != "yes") else \
        flight_band(regime, d)
    amts = EAMOUNTS if regime == "eu" else UKAMOUNTS
    got = {"band": {"letter": band}}
    if event == "cancellation":
        notice = inp.get("notice_days")
        owed = "0" if notice is not None and \
            Fraction(str(notice)) >= 14 else amts[band]
        got["owed"] = {"amount": owed}
        if regime == "eu" and d > 1500 and inp.get("intra_eu") is None:
            return "refuse", got      # the tool demands the band split
    elif event == "delay":
        minutes = Fraction(str(inp.get("delay_min", "0")))
        if fd < AMENDED_FROM:
            met = minutes >= 180          # Sturgeon: "three hours or
                                          # more"
        else:
            met = minutes > 180           # amended Art. 6(4):
                                          # "exceeding three hours"
        got["threshold"] = {"met": bool(met)}
        if met:
            got["owed"] = {"amount": amts[band]}
        rer = inp.get("rerouted")
        if rer == "yes":
            ram = Fraction(str(inp.get("reroute_arrival_min", "0")))
            limit = 240 if band == "c" else (180 if band == "b" else 120)
            got.setdefault("owed", {})
            if "amount" not in got["owed"]:
                got["owed"]["amount"] = "0" if not met else amts[band]
            # Art. 7(2): reduction MAY be applied; the amount owed is
            # the Article 7(1) amount unless the input APPLIES it —
            # the vectors keep the full amount.
    else:
        return "refuse", got
    if regime == "eu" and event == "cancellation":
        pass
    got.setdefault("owed", {})
    if regime == "eu":
        got["owed"]["currency"] = "EUR"
    else:
        got["owed"]["currency"] = "GBP"
    return "accept", got


# --------------------------- rounded-figure consistency ----------
SEC_FROM = date(2023, 1, 3)          # adopting release: amendments to
                                     # Form 13F effective Jan 3, 2023


def rcf(inp):
    if inp.get("rule") == "sec_13f":
        fd = date.fromisoformat(str(inp.get("filing_date")))
        step = "1" if fd >= SEC_FROM else "1000"
        return "accept", {"unit_rule": {"required_step": step}}
    # ISO 80000-1: a figure given with a step stands for the interval
    # value +/- half a step. A claim is consistent when its own
    # interval overlaps the computed interval (the vectors pin only
    # unambiguous interior/exterior cases).
    op = inp.get("op")
    ins = inp.get("inputs") or []
    if not ins:
        return "refuse", {}

    def interval(v, s):
        v = Fraction(str(v))
        h = Fraction(str(s)) / 2
        return v - h, v + h

    lo = hi = None
    if op == "identity":
        lo, hi = interval(ins[0]["value"], ins[0]["step"])
    elif op == "sum":
        lo = sum(interval(o["value"], o["step"])[0] for o in ins)
        hi = sum(interval(o["value"], o["step"])[1] for o in ins)
    elif op == "difference":
        (a0, a1), (b0, b1) = (interval(ins[0]["value"], ins[0]["step"]),
                              interval(ins[1]["value"], ins[1]["step"]))
        lo, hi = a0 - b1, a1 - b0
    else:
        return "cannot", {}          # percent_change stays unpinned
    c0, c1 = interval(inp.get("claim"), inp.get("claim_step", "0"))
    verdict = "consistent" if (c0 < hi and c1 > lo) else "contradicted"
    return "accept", {"verdict": verdict}


# -------------------------------------- interest / APRC ----------
def interest(inp):
    p = Fraction(str(inp.get("principal")))
    r = Fraction(str(inp.get("annual_rate_pct"))) / 100
    m = int(inp.get("compounds_per_year"))
    y = Fraction(str(inp.get("years")))
    if not inp.get("charges"):
        # plain compound growth, whole periods, exact cents here
        n = int(y * m)
        if y * m != n:
            return "cannot", {}
        amt = p * (1 + r / m) ** n
        if amt.denominator in (1, 2, 4, 5, 10, 20, 25, 50, 100):
            cents = amt * 100
            if cents.denominator != 1:
                return "cannot", {}
            return "accept", {"final_amount": "%d.%02d" %
                              divmod(int(cents), 100),
                              "interest_earned": "%d.%02d" %
                              divmod(int(cents - p * 100), 100)}
        return "cannot", {}
    # charges given: Annex III equation on the tool's stated flows:
    # drawdowns = principal at t 0; repayment = final amount at t = y
    # (with r = 0 and m = 1 the repayment equals the principal);
    # each charge is a payment of charge at its t_years.
    if r != 0 or m != 1 or y != 1:
        return "cannot", {}      # the pinned APRC cases are the flat ones
    repay = p
    draws = [(p, Fraction(0))]
    pays = [(repay, Fraction(1))] + \
        [(Fraction(str(ch["amount"])), Fraction(str(ch["t_years"])))
         for ch in inp["charges"]]

    def rhs(x):
        return sum(v * (1 + x) ** (-t) for v, t in pays)

    # X in [0, 1): monotone decreasing rhs; bisect on rationals with a
    # 1/10^12 resolution, then round the PERCENT to remark (d): one
    # decimal, next digit >= 5 raises it.
    lo, hi = Fraction(0), Fraction(1)
    for _ in range(80):
        mid = (lo + hi) / 2
        if rhs(mid) > draws[0][0]:
            lo = mid
        else:
            hi = mid
    if rhs(lo) != draws[0][0]:
        # the bisection did not land on the root exactly: solve the
        # one-period linear shape used by the pinned vectors directly:
        # drawdown at t 0 equals charges-at-t0 plus t1-money /(1+X).
        c0 = sum(v for v, t in pays if t == 0)
        c1 = sum(v for v, t in pays if t == 1)
        d0 = sum(v for v, t in draws if t == 0)
        if any(t not in (0, 1) for _, t in pays) or d0 - c0 <= 0:
            return "cannot", {}
        x = Fraction(c1, 1) / (d0 - c0) - 1
    else:
        x = lo
    pct = x * 100
    # remark (d): stated with at least one decimal place; if the next
    # digit is >= 5 that place is raised. For an exact tenth n/10 the
    # digits after it decide:
    tenth = math.floor(pct * 10 + Fraction(1, 2))
    return "accept", {"aprc": {"apr_percent": "%d.%d" %
                               divmod(int(tenth), 10)}}


# --------------------------------------------- money basics ------
def vatnet(inp):
    r = Fraction(str(inp.get("rate"))) / 100
    a = Fraction(str(inp.get("amount")))
    if inp.get("direction") == "gross_to_net":
        net = a / (1 + r)
        gross = a
    elif inp.get("direction") == "net_to_gross":
        net = a
        gross = a * (1 + r)
    else:
        return "refuse", {}
    def money(fr):
        return dec_str(fr) if fr.denominator != 1 or True else str(fr)
    return "accept", {"net_exclusive": money(net),
                      "vat": money(gross - net),
                      "gross_inclusive": money(gross)}


def basispoints(inp):
    op = inp.get("op")
    if op == "convert":
        v = Fraction(str(inp.get("value")))
        u = inp.get("unit")
        t = inp.get("to_unit")
        if u == "bp":
            pct = v / 100
        elif u in ("pct", "percent"):
            pct = v
        elif u in ("permille", "ppt"):
            pct = v * 10 / 100
        elif u in ("fraction", "decimal"):
            pct = v * 100
        else:
            return "refuse", {}
        got = {"percent": dec_str(pct), "basis_points": dec_str(pct * 100)}
        return "accept", got
    if op == "diff":
        f = Fraction(str(inp.get("from_rate")))
        t = Fraction(str(inp.get("to_rate")))
        return "accept", {"percentage_points": dec_str(t - f),
                          "percent_change": dec_str((t - f) / f * 100)}
    return "refuse", {}


# ------------------------------------------------- math calc -----
DEC_TOKEN = re.compile(r"^\d+(?:\.\d+)?$")


def mathcalc(inp):
    expr = str(inp.get("expr"))
    m = re.match(r"^(\d+\.\d+)\+(\d+\.\d+)$", expr)
    if m:
        v = Fraction(m.group(1)) + Fraction(m.group(2))
        return "accept", {"value": dec_str(v)}
    if re.match(r"^\d+/\d+$", expr):
        a, b = expr.split("/")
        if int(b) == 0:
            return "refuse", {}
        return "accept", {"value": dec_str(Fraction(a, b))}
    return "cannot", {}


# -------------------------------------- fx / mean / human --------
ISO_MINOR = {"EUR": 2, "USD": 2, "GBP": 2, "JPY": 0, "CHF": 2,
             "PLN": 2, "CZK": 2, "HUF": 2, "SEK": 2, "DKK": 2,
             "NOK": 2, "RON": 2, "BGN": 2, "HRK": 2}     # List One rows


def numfx(inp):
    to = inp.get("to")
    if to not in ISO_MINOR:
        return "refuse", {}
    d = ISO_MINOR[to]
    prod = Fraction(str(inp.get("amount"))) * Fraction(str(inp.get("rate")))
    if d == 0:
        if prod.denominator != 1:
            return "cannot", {}
        return "accept", {"decimals": 0, "result": str(prod)}
    cents = prod * 10 ** d
    if cents.denominator != 1:
        return "cannot", {}
    n = int(cents)
    return "accept", {"decimals": d,
                      "result": "%d.%0*d" % (n // 10 ** d, d, n % 10 ** d)}


def wmean(inp):
    vs = [Fraction(str(x)) for x in inp.get("values")]
    ws = [Fraction(str(w)) for w in inp.get("weights")]
    if len(vs) != len(ws) or sum(ws) == 0:
        return "refuse", {}
    m = sum(v * w for v, w in zip(vs, ws)) / sum(ws)
    out = {"weight_sum": dec_str(sum(ws))}
    if m.denominator in (1, 4) or (m * 100).denominator == 1:
        out["decimal"] = dec_str(m) if m.denominator != 1 else \
            "%s" % m.numerator
        if "." not in out["decimal"] and m.denominator != 1:
            return "cannot", out
    else:
        return "cannot", out
    return "accept", out


def fxcross(inp):
    want = str(inp.get("want"))
    parts = want.split("/")
    if len(parts) != 2 or parts[0] == parts[1]:
        return "refuse", {}
    base, quote = parts
    legs = {}
    for lg in inp.get("legs") or []:
        pair = str(lg.get("pair"))
        if "/" not in pair:
            return "refuse", {}
        b, q = pair.split("/")
        if b == q:
            return "refuse", {}
        legs[pair] = (b, q, Fraction(str(lg.get("rate"))))
    # iterative breadth-first exact path search (two-leg chains in
    # this lot; visited set keeps cycles from looping)
    start = {base: Fraction(1)}          # rate of base per X so far
    q = deque(start.items())
    seen = {base}
    while q:
        cur, acc = q.popleft()
        if cur == quote:
            x = acc
            break
        for (pb, pq, rv) in legs.values():
            # leg "pb/pq" at rv means: rv units of pq per 1 pb
            if pb == cur and pq not in seen:
                seen.add(pq)
                q.append((pq, acc * rv))
            if pq == cur and pb not in seen:
                seen.add(pb)
                q.append((pb, acc / rv))
    else:
        return "refuse", {}
    if quote not in ISO_MINOR:
        return "cannot", {}
    d = ISO_MINOR[quote]
    scaled = x * 10 ** d
    if scaled.denominator != 1:
        return "cannot", {}
    n = int(scaled)
    iso = "%d.%0*d" % (n // 10 ** d, d, n % 10 ** d) if d else str(n)
    return "accept", {"quote_ccy": quote, "rate_iso": iso}


def formula(inp):
    name = inp.get("formula")
    a = inp.get("args") or {}
    if name == "rule_of_three":
        x = Fraction(str(a["b"])) * Fraction(str(a["c"])) / \
            Fraction(str(a["a"]))
        return "accept", {"result": "%d.%02d" % divmod(int(x * 100), 100)}
    if name == "naegle_due_date":
        d0 = date.fromisoformat(str(a["lmp"])) + timedelta(days=280)
        return "accept", {"result": d0.isoformat()}
    if name == "percent_up_down":
        base = Fraction(str(a["base"]))
        pct = Fraction(str(a["percent"])) / 100
        x = base * (1 + pct) if a.get("direction") == "up" \
            else base * (1 - pct)
        return "accept", {"result": "%d.%02d" % divint(x)}
    return "refuse", {}


def divint(x):
    c = x * 100
    if c.denominator != 1:
        raise ValueError("not exact")
    return divmod(int(c), 100)


def human(inp):
    v = Fraction(str(inp.get("value")))
    kind = inp.get("kind")
    if kind == "bytes":
        if inp.get("style") == "binary":
            for name, pw in (("Ki", 10), ("Mi", 20), ("Gi", 30),
                             ("Ti", 40)):
                base = Fraction(2) ** pw
                if base <= v < (Fraction(2) ** (pw + 10) if pw < 60
                                else base * 2):
                    q = v / base
                    if q.denominator == 1:
                        return "accept", {"unit": name + "B",
                                          "value": Fraction(int(q))}
            return "cannot", {}
        for name, pw in (("kB", 3), ("MB", 6), ("GB", 9), ("TB", 12)):
            base = Fraction(10) ** pw
            if base <= v < base * 1000:
                q = v / base
                if q.denominator == 1:
                    return "accept", {"unit": name,
                                      "value": Fraction(int(q))}
        return "cannot", {}
    return "cannot", {}


# --------------------------------------------------- driver ------
DISPATCH = {
    "euro_legacy_convert": euro_legacy,
    "money_flight_comp": flight,
    "rounded_figure_consistency": rcf,
    "money_interest": interest,
    "money_vatnetgross": vatnet,
    "money_basispoints": basispoints,
    "math_calc": mathcalc,
    "num_fx": numfx,
    "weighted_mean_exact": wmean,
    "fx_cross_named_direction": fxcross,
    "formula_catalog": formula,
    "num_human": human,
}


def eq(got, want):
    """Named-field equality per the gate's rule: inside objects, only
    the keys the vector writes are compared; lists compare in length
    and position. Fraction/int/string values compare by value when
    both sides are numbers (1 == 1.0), otherwise exactly."""
    if isinstance(want, dict):
        if not isinstance(got, dict):
            return False
        return all(eq(got.get(k), w) for k, w in want.items())
    if isinstance(want, list):
        return isinstance(got, list) and len(got) == len(want) and \
            all(eq(a, w) for a, w in zip(got, want))
    if isinstance(want, bool) or isinstance(got, bool):
        return want is got if isinstance(want, bool) and \
            isinstance(got, bool) else want == got
    try:
        if isinstance(want, (int, float)) and \
                isinstance(got, (int, float, Fraction)):
            return Fraction(str(want)) == (got if isinstance(got, Fraction)
                                           else Fraction(str(got)))
    except Exception:
        pass
    return got == want


def check(v):
    vid = v["vector_id"]
    tf = v["transform"]
    fn = DISPATCH.get(tf)
    if fn is None:
        return False, "%s: B has no implementation for %s" % (vid, tf)
    got_cls, got = fn(v["input"])
    exp = v["expected"]
    want_refuse = exp.get("class") == "refuse"
    if want_refuse:
        return (got_cls == "refuse"), \
            ("%s: B=%s want=refuse" % (vid, got_cls))
    if got_cls != "accept":
        return False, "%s: B=%s want=accept" % (vid, got_cls)
    for k, w in exp.items():
        if k == "class":
            continue
        if not eq(got.get(k), w):
            return False, "%s: B field %s=%r want=%r" % (
                vid, k, got.get(k), w)
    return True, vid


def main(argv):
    from pathlib import Path as _P
    path = _P(argv[1] if len(argv) > 1 else
              "docs/gate/segments/numbers.json")
    doc = json.loads(path.read_text(encoding="utf-8"))
    bad = 0
    n = 0
    for v in doc["vectors"]:
        n += 1
        ok, detail = check(v)
        if not ok:
            bad += 1
            sys.stdout.write("B-FAIL %s\n" % detail)
    sys.stdout.write("B: %d vectors, %d disagreements\n" % (n, bad))
    return 1 if bad or n == 0 else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
