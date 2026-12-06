"""fxkit — bundle 154 (registre Grok, Capsule + golds Probe verses).

fx_cross_named_direction : deux jambes BASE/QUOTE NOMMEES et une paire
visee -> le SENS DERIVE (chauffe du graphe, produit de FRACTIONS
EXACTES — jamais de flottant : le 174.7900000025 du rapport Host est la
contamination que ce contrat tue), l'arrondi a chiffres et mode NOMMES,
et l'unite mineure ISO 4217 de la devise citee (exigence IATI GX1-GX3
de Probe, fusion go Vince 26-11). Ce que les voisins rataient :
num_fx prenait un taux fourni et ne derivait jamais le sens (B6 :
109,75 rendu la ou le gold disait 91,12) ; money_rates ne traverse que
SON feed (B7 : jambes ignorees). Ici pas de chemin -> no_path sur le
champ « want » ; paire mal formee -> invalid_pair sur « legs[i].pair »,
expected BASE/QUOTE. Devise citee hors table ISO -> refuse par son nom :
jamais un expose invente.
"""
import re
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN, \
    ROUND_HALF_UP, localcontext
from fractions import Fraction

from money import ISO_DECIMALS

_PAIR = re.compile(r"^([A-Za-z]{3})/([A-Za-z]{3})$")
_DEC = re.compile(r"^\d+(?:\.\d+)?$")
_MODES = {"half-up": ROUND_HALF_UP, "half-even": ROUND_HALF_EVEN,
          "floor": ROUND_FLOOR, "ceil": ROUND_CEILING}


class FxError(Exception):
    def __init__(self, msg, field):
        super().__init__(msg)
        self.msg, self.field = msg, field


def _pair(s, field):
    m = _PAIR.match(str(s or "").strip())
    if not m or m.group(1) == m.group(2):
        raise FxError("must be a BASE/QUOTE pair of two distinct ISO-4217 "
                      "three-letter codes, e.g. \"EUR/USD\": %r" % (s,),
                      field)
    return m.group(1).upper(), m.group(2).upper()


def _frac_rate(value, field):
    s = str(value or "").strip().replace(",", ".")
    if not _DEC.match(s) or Decimal(s) <= 0:
        raise FxError("rate must be a positive plain decimal string (the "
                      "quote 1 BASE = rate QUOTE) — the FX quote sources "
                      "are silent on zero/negative rates; positivity is "
                      "this tool's own limit: %r" % (value,), field)
    # Parse the EXACT decimal digits, never through Decimal: a 60-digit
    # rate would otherwise be rounded to the working precision before the
    # last digit, silently moving a half-up tie.
    return Fraction(s)


def _round_frac(q, places, mode):
    """Round a POSITIVE Fraction to `places` decimals via integer divmod.

    Returns the scaled integer (value * 10**places). Immune to the Decimal
    working precision: a 40-digit rate is never cut, so 10**40 does not
    raise InvalidOperation and a 60-digit near-tie keeps its last digit.
    """
    scale = 10 ** places
    num = q.numerator * scale
    den = q.denominator
    whole, rem = divmod(num, den)
    if mode == "ceil":
        if rem:
            whole += 1
    elif mode == "floor":
        pass
    elif mode == "half-even":
        if 2 * rem > den or (2 * rem == den and (whole & 1)):
            whole += 1
    else:  # half-up
        if 2 * rem >= den:
            whole += 1
    return whole


def _fmt_scaled(q, places):
    """Render a non-negative integer scaled by 10**places with exactly
    `places` decimals (no exponent, trailing zeros kept)."""
    if places == 0:
        return str(q)
    s = str(q)
    if len(s) <= places:
        s = "0" * (places + 1 - len(s)) + s
    return s[:-places] + "." + s[-places:]


def fx_cross(legs, want, places, mode="half-up"):
    try:
        n = int(str(places))
    except (TypeError, ValueError):
        raise FxError("places must be an integer 0..30 (the named "
                      "rounding scale)", "places")
    if not 0 <= n <= 30:
        raise FxError("places must be between 0 and 30", "places")
    md = str(mode or "half-up").strip().lower()
    if md not in _MODES:
        raise FxError("mode must be one of: half-up, half-even, floor, "
                      "ceil (closed set — no silent default away from it)",
                      "mode")
    if not legs or not isinstance(legs, list):
        raise FxError("legs must be a non-empty list of named BASE/QUOTE "
                      "legs", "legs")
    edges = {}          # (a,b) -> Fraction
    seen = {}
    for i, leg in enumerate(legs):
        if not isinstance(leg, dict) or "pair" not in leg:
            raise FxError("each leg needs a pair and a rate",
                          "legs[%d]" % i)
        a, b = _pair(leg["pair"], "legs[%d].pair" % i)
        r = _frac_rate(leg.get("rate"), "legs[%d].rate" % i)
        key = (a, b)
        if key in seen and seen[key] != r:
            raise FxError("legs[%d] repeats %s/%s with a different rate — "
                          "two quotes for one pair is a contradiction, not "
                          "a second leg" % (i, a, b), "legs[%d].rate" % i)
        seen[key] = r
        edges[(a, b)] = r
    wa, wb = _pair(want, "want")
    # BFS sur le graphe NON ORIENTE ; chaque jambe se parcourt aussi a
    # l'envers (1/rate) — c'est LE sens que les voisins refusaient de
    # deriver.
    from collections import deque
    adj = {}
    for (a, b), r in edges.items():
        adj.setdefault(a, []).append((b, r, "%s/%s" % (a, b), False))
        adj.setdefault(b, []).append((a, Fraction(1, 1) / r,
                                      "%s/%s" % (a, b), True))
    prev = {wa: None}
    q = deque([wa])
    while q:
        cur = q.popleft()
        if cur == wb:
            break
        for nxt, r, nm, inv in adj.get(cur, []):
            if nxt not in prev:
                prev[nxt] = (cur, r, nm, inv)
                q.append(nxt)
    if wb not in prev:
        raise FxError(
            "no_path: no chain of the named legs joins %s to %s — the "
            "graph reaches %s; add the missing leg, never guess it"
            % (wa, wb, ", ".join(sorted(prev))), "want")
    if wa == wb:
        raise FxError("want must name two distinct currencies", "want")
    path = []
    steps = []
    cur = wb
    frac = Fraction(1, 1)
    while prev[cur] is not None:
        from_node, r, nm, inv = prev[cur]
        frac *= r
        steps.append((nm, inv))
        cur = from_node
    steps.reverse()
    path = [nm for nm, _ in steps]
    derived = ("inverse(%s)" % path[0] if len(steps) == 1 and steps[0][1]
               else "chain(%s)" % " x ".join(
                   nm if not inv else "inverse(%s)" % nm
                   for nm, inv in steps))
    q_rate = _round_frac(frac, n, md)
    rate = _fmt_scaled(q_rate, n)
    q_ccy = wb
    if q_ccy not in ISO_DECIMALS:
        raise FxError("quote currency %s is outside the house ISO-4217 "
                      "exponent table — minor_units would be invented, so "
                      "nothing is returned" % q_ccy, "want")
    qd = ISO_DECIMALS[q_ccy]
    q_iso = _round_frac(frac, qd, "half-up")
    return {"rate": rate, "places": n, "mode": md,
            "path": path,
            "derived": derived,
            "want": "%s/%s" % (wa, wb),
            "exact_fraction": "%d/%d" % (frac.numerator, frac.denominator),
            "quote_ccy": q_ccy, "quote_decimals": qd,
            "rate_iso": _fmt_scaled(q_iso, qd),
            "minor_units": q_iso}
