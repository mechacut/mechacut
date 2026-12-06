"""meankit — bundle 157 (registre Rail, recu 4ab3eee5...c8b7).

weighted_mean_exact : moyenne ponderee en FRACTION REDUITE exacte. La
douleur tracee (fa00be6c) : math_calc rend 147/16 comme 9.1875 — ou
pire, une decimale a 30 chiffres quand le denominator n'est pas 2^a5^b.
Ici la reponse EST la fraction (116/13 du rapport), la somme des poids
est RENDUE (0.3+0.7 = 1, pas 0.9999999999999999), et l'affichage decimal
n'est qu'un rendu NOMME (exact s'il est fini, arrondi sinon — dit).
"""
from decimal import Decimal, localcontext
from fractions import Fraction


class MeanError(Exception):
    def __init__(self, msg, field):
        super().__init__(msg)
        self.msg, self.field = msg, field


def _f(x, field):
    s = str(x).strip().replace(",", ".")
    # M5: bound the cost BEFORE building the Fraction — 1e999999 has a
    # million-digit numerator and hangs/500s the exact arithmetic.
    try:
        d = Decimal(s)
    except Exception:
        raise MeanError("%s must be a plain number (%r is not)"
                        % (field, x), field)
    if not d.is_finite():
        raise MeanError("%s must be a finite number — NaN/Infinity refused: %r"
                        % (field, str(x)), field)
    if d == 0:
        d = Decimal(0)
    if d.adjusted() > 100000 or len(d.as_tuple().digits) > 1000 or \
            (d.as_tuple().exponent < -100000 and d != 0):
        raise MeanError("%s magnitude out of range — the source is silent on "
                        "numeric/resource bounds; this tool's own safety "
                        "bounds are 100000 exponent and 1000 coefficient "
                        "digits; got value=%r" % (field, str(x)), field)
    return Fraction(s)


def weighted_mean(values, weights):
    if not isinstance(values, list) or not values:
        raise MeanError("values must be a non-empty list", "values")
    if not isinstance(weights, list):
        raise MeanError("weights must be a list parallel to values",
                        "weights")
    if len(weights) != len(values):
        raise MeanError("weights must have the same length as values "
                        "(%d vs %d)" % (len(weights), len(values)),
                        "weights")
    vs = [_f(v, "values[%d]" % i) for i, v in enumerate(values)]
    ws = [_f(w, "weights[%d]" % i) for i, w in enumerate(weights)]
    den = sum(ws)
    if den == 0:
        raise MeanError("weights sum to zero — a weighted mean of "
                        "nothing is undefined, not zero", "weights")
    num = sum(v * w for v, w in zip(vs, ws))
    fr = num / den
    out: dict = {"exact": ("%d/%d" % (fr.numerator, fr.denominator)
                     if fr.denominator != 1 else str(fr.numerator)),
           "weight_sum": (str(den.numerator) if den.denominator == 1
                          else str(den))}
    d = fr.denominator
    x, y = d, 0
    while x % 2 == 0:
        x //= 2
        y += 1
    while x % 5 == 0:
        x //= 5
        y += 1
    if x == 1:  # denominateur 2^a 5^b : decimale finie exacte
        scale = 10 ** max(y, 0)
        scaled = fr * scale
        s = str(scaled.numerator).zfill(max(len(str(scaled.numerator)),
                                            y + 1))
        dec = (s[:-y] + "." + s[-y:]) if y else s
        out["decimal"] = dec
        out["decimal_exact"] = True
    else:
        # The exact value is a fraction whose decimal never terminates.
        # float() would collapse big magnitudes ("3.33...e+19" cut at the
        # 14-char mark) and lose the exponent. Render via Decimal at enough
        # precision to keep the magnitude and ~14 significant digits, as a
        # named rendering — never as the value.
        with localcontext() as ctx:
            ctx.prec = 30
            dec = Decimal(fr.numerator) / Decimal(fr.denominator)
        _sig = 14
        out["decimal"] = format(dec, ".%de" % (_sig - 1))
        out["decimal_exact"] = False
        out["note"] = ("the exact answer is the fraction: the decimal "
                       "shown is a named rendering, not the value")
    return out
