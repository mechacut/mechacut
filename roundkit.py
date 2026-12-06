"""roundkit — bundle 160 (registre Seal, recu 9bd14667, CONDITION :
golds re-traces MAISON — voir tests/test_bundle160_hermes.py, chaque
attendu calcule a la main sur les intervalles).

rounded_figure_consistency : juger une assertion CHIFFREE quand ce sur
quoi elle s'appuie etait PUBLIE ARRONDI. Un nombre publie au pas s
designe toute valeur reelle de [v - s/2, v + s/2] (convention des
tables publiees, des dizaines de milliers de l'INSEE aux milliers de
dollars du SEC). Les operations admises sont monotones par morceaux,
evaluees aux coins :

  identity        claim vs un chiffre publie
  sum             claim vs la somme de composantes publiees
  difference      claim vs a - b
  percent_change  claim vs (b - a) / a x 100   (a traversant zero :
                  refus nomme — le rapport n'est pas defini)

verdict : consistent (interieur ou CONTACT A LA BORNE — dit comme tel,
c'est le « 1 faux WRONG sur 16 » du rapport qui devient un cas nomme),
ou contradicted avec le gap exact aux bornes. Sans pas publie pour une
entree, pas de jugement : refus nomme. Les pas admis sont les puissances
de dix (le pas 7 de personne n'existe pas) ; claim_step optionnel : une
claim peut aussi etre un chiffre arrondi.
"""
from fractions import Fraction as F
from decimal import Decimal

OPS = {"identity": 1, "difference": 2, "percent_change": 2, "sum": None}

# FUSION sec_13f (ruling owner 29-11 « fond ») : la regle datee du Form
# 13F — amendements SEC (Rel. IA-5931), valeurs en MILLIERS de dollars
# avant le 2023-01-03, en DOLLARS ENTIERS a partir du 2023-01-03. Elle
# vit ici comme regle optionnelle de cette porte : pas de ligne neuve au
# manifest, la date d'effet est citee dans chaque reponse.
RULES = {
    "sec_13f": {"effective": "2023-01-03",
                "before": "thousands of USD",
                "after": "whole USD",
                "step_before": "1000", "step_after": "1",
                "cite": "SEC Form 13F amendments, Rel. IA-5931, "
                        "effective 2023-01-03"},
}


class RoundError(Exception):
    def __init__(self, msg, field):
        super().__init__(msg)
        self.msg, self.field = msg, field


def _num(x, field):
    s = str(x).strip().replace(",", ".")
    # C8: 1e999999999 / 1e-999999999 build a 10^999999999 Fraction and hang.
    try:
        d = Decimal(s)
    except Exception:
        raise RoundError("%s must be a plain number (%r is not)"
                         % (field, x), field)
    if not d.is_finite():
        raise RoundError("%s must be a finite number — NaN/Infinity refused: %r"
                         % (field, str(x)), field)
    if d == 0:
        d = Decimal(0)
    if d.adjusted() > 100000 or len(d.as_tuple().digits) > 1000 or \
            (d.as_tuple().exponent < -100000 and d != 0):
        raise RoundError("%s magnitude out of range — the source is silent on "
                         "numeric/resource bounds; this tool's own safety "
                         "bounds are 100000 exponent and 1000 coefficient "
                         "digits; got value=%r" % (field, str(x)), field)
    return F(s)


def _step(s, field):
    if s is None:
        raise RoundError("%s has no published step — a rounded figure "
                         "without its rounding step cannot be judged "
                         "(what interval does it claim? the door will "
                         "not guess it)" % field, field)
    t = str(s).strip().replace(",", ".")
    if t not in ("0.001", "0.01", "0.1") and not (
            t.isdigit() and set(t) <= set("0") and t != "0"
            or t in ("1", "10", "100", "1000", "10000", "100000",
                     "1000000")):
        raise RoundError("%s step must be a published power of ten "
                         "(0.001 to 1000000) — step %r belongs to no "
                         "table of anyone" % (field, s), field)
    return _num(t, field)


def _iv(v, s):
    return (v - s / 2, v + s / 2)


def judge(claim, op, inputs, claim_step=None, rule=None,
          filing_date=None):
    if op not in OPS:
        raise RoundError("op must be one of %s — anything else needs "
                         "its own monotonicity argument, and this door "
                         "does not invent one" % ", ".join(sorted(OPS)),
                         "op")
    if not isinstance(inputs, list) or not inputs:
        raise RoundError("inputs must be a non-empty list of published "
                         "figures with their steps", "inputs")
    want = OPS[op]
    if want is not None and len(inputs) != want:
        raise RoundError("op %s takes exactly %d input(s), got %d"
                         % (op, want, len(inputs)), "inputs")
    if want is None and len(inputs) < 2:
        raise RoundError("op sum needs at least two components",
                         "inputs")
    vals, steps = [], []
    for i, o in enumerate(inputs):
        if not isinstance(o, dict) or "value" not in o:
            raise RoundError("inputs[%d] must be {value, step}" % i,
                             "inputs")
        vals.append(_num(o["value"], "inputs[%d].value" % i))
        steps.append(_step(o.get("step"), "inputs[%d]" % i))
    c = _num(claim, "claim")
    cs = _step(claim_step, "claim") if claim_step is not None else F(0)
    ci = _iv(c, cs) if cs else (c, c)
    ivs = [_iv(v, s) for v, s in zip(vals, steps)]
    if op == "identity":
        lo, hi = ivs[0]
    elif op == "sum":
        lo, hi = sum(i[0] for i in ivs), sum(i[1] for i in ivs)
    elif op == "difference":
        lo, hi = ivs[0][0] - ivs[1][1], ivs[0][1] - ivs[1][0]
    else:  # percent_change
        a, b = ivs
        if a[0] <= 0 <= a[1]:
            raise RoundError("percent_change across zero: the base "
                             "interval [%s, %s] contains 0 — the ratio "
                             "is undefined there, and no verdict is "
                             "issued" % (_s(a[0]), _s(a[1])), "inputs")
        # The image of (b-a)/a*100 over the two intervals is the range of
        # its FOUR corners — the pairing (b_min-a_max)/a_max and
        # (b_max-a_min)/a_min is correct only while the base stays positive;
        # a negative base inverts the ordering and produced an interval with
        # lo > hi (e.g. [-160, -1200/7]). min/max of the four corners is
        # correct for every base sign.
        corners = [((bb - aa) / aa * 100)
                   for bb in (b[0], b[1]) for aa in (a[0], a[1])]
        lo, hi = min(corners), max(corners)
    gap = F(0)
    contact = None
    if ci[1] < lo:
        gap = lo - ci[1]
    elif ci[0] > hi:
        gap = ci[0] - hi
    else:
        inside = ci[0] > lo and ci[1] < hi
        if not inside:
            contact = "boundary"
    out = {"op": op, "interval": [_s(lo), _s(hi)],
           "verdict": "consistent" if gap == 0 else "contradicted"}
    if rule is not None:
        ru = str(rule).strip().lower()
        if ru not in RULES:
            raise RoundError("rule %r is not a dated statutory rule this "
                             "door knows (known: %s) — the door names "
                             "rules, it does not guess eras"
                             % (rule, ", ".join(sorted(RULES))), "rule")
        fd = str(filing_date or "").strip()
        if len(fd) != 10 or fd[4] != "-" or fd[7] != "-" or not (
                fd[:4].isdigit() and fd[5:7].isdigit() and fd[8:].isdigit()):
            raise RoundError("rule %s is date-dependent: filing_date "
                             "(YYYY-MM-DD) is required — which era "
                             "applies is exactly the question the rule "
                             "answers, the door will not pick it for "
                             "you" % ru, "filing_date")
        r = RULES[ru]
        before = fd < r["effective"]
        req_step = r["step_before"] if before else r["step_after"]
        mismatch = [i for i, s in enumerate(steps) if s != F(req_step)]
        out["unit_rule"] = {"rule": ru,
                            "required": r["before"] if before else r["after"],
                            "required_step": req_step,
                            "filing_date": fd, "cite": r["cite"]}
        if mismatch:
            out["unit_rule"]["declared_step_mismatch"] = [
                "inputs[%d]" % i for i in mismatch]
    if gap:
        out["gap"] = _s(gap)
    if contact:
        out["contact"] = contact
    return out


def _s(f):
    if isinstance(f, F):
        return str(f.numerator) if f.denominator == 1 else "%d/%d" % (
            f.numerator, f.denominator)
    return str(f)
