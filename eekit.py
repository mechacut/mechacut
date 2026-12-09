"""eekit — bundle 153 (registre Grok S3 Host, regu 61bbecc1...ea67).

display_eei_eu : l'equation EEIlabel de 2019/2013
Annexe II.B, telle qu'imprimee dans le rectificatif
JO L 50/18 (24.2.2020) ; l'impression originale
L 315/12 portait « +4 » dans le tanh (erreur
d'impression corrigee) :

    EEI = (P + 1) / ( 3 x ( 90 x tanh(0,025 + 0,0035 x (A - 11)) + 4 )
                      + 3 + corr_l )

corr_l (Annexe II Table 3) : television 0,0 ; monitor 0,0 ; digital
signage 0,00062 x (lum - 500) x A. Allowance ABC (Annexe II.C) :
argument DECLARE abc=true -> P x 0,90 — condition de mesure, jamais un
drapeau devine depuis la fiche (2205206 publie G a 69 W sans allowance).

tanh en Decimal pur (exp par serie de Taylor, localcontext ferme prec
34) — pas de virgule flottante, pas de contexte global (lecon 152 :
densitykit mutait getcontext). Classe via les bandes verrouillees de
energykit (2019/2013, borne basse inclue). Projecteur/autres types :
refuses par leur nom.
"""
import re
from decimal import Decimal, localcontext, ROUND_HALF_UP

from energykit import TABLES, EnergyError

_KINDS = {"television": Decimal(0), "monitor": Decimal(0),
          "digital_signage": None}
_DEC = re.compile(r"^\d+(?:\.\d+)?$")
_LETTERS = {"A", "B", "C", "D", "E", "F", "G"}
FORMULA = "EEI=(P+1)/(3x(90xtanh(0,025+0,0035x(A-11))+4)+3+corr_l)"


class EeError(Exception):
    def __init__(self, msg, field):
        super().__init__(msg)
        self.msg, self.field = msg, field


def _dec(value, field, positive=False):
    s = str(value or "").strip().replace(",", ".")
    if not _DEC.match(s):
        raise EeError("%s must be a plain decimal string (e.g. \"82.3\")"
                      % field, field)
    d = Decimal(s)
    if positive and d <= 0:
        raise EeError("%s must be positive — the regulation's tables "
                      "only play physical, published values" % field,
                      field)
    if not positive and d < 0:
        raise EeError("%s cannot be negative" % field, field)
    return d


def _dexp(x):
    s, term = Decimal(1), Decimal(1)
    for n in range(1, 90):
        term = term * x / n
        s += term
        if abs(term) < Decimal(10) ** Decimal(-36):
            break
    return s


def _tanh(x):
    e2 = _dexp(x * 2)
    return (e2 - 1) / (e2 + 1)


def _class(eei4):
    for lo, lo_inc, hi, hi_inc, cls, label in TABLES["2019/2013"][1]:
        ok = True
        if lo is not None:
            ok = ok and (eei4 >= lo if lo_inc else eei4 > lo)
        if hi is not None:
            ok = ok and (eei4 <= hi if hi_inc else eei4 < hi)
        if ok:
            return cls, label
    raise EeError("internal band miss", "kind")  # closed partition


def display_eei(area_dm2, power_w, kind, luminance_cdm2=None, abc=False,
                declared=None, rng="SDR"):
    k = str(kind or "").strip().lower()
    if k not in _KINDS:
        raise EeError("kind %r is outside the traced closed set "
                      "(television, monitor, digital_signage) — projectors "
                      "and other annexes are not this formula" % kind,
                      "kind")
    a = _dec(area_dm2, "area_dm2", positive=True)
    p = _dec(power_w, "power_w")
    if k == "digital_signage":
        if luminance_cdm2 is None:
            raise EeError("digital_signage requires luminance_cdm2 — "
                          "corr_l is 0,00062 x (lum - 500) x A and 'lum' "
                          "is the peak white luminance of the brightest "
                          "on-mode configuration (Annex II Table 3)",
                          "luminance_cdm2")
        lum = _dec(luminance_cdm2, "luminance_cdm2", positive=True)
        corr = Decimal("0.00062") * (lum - 500) * a
    else:
        if luminance_cdm2 is not None:
            raise EeError("luminance_cdm2 belongs to digital_signage only "
                          "— television and monitor carry corr_l = 0,0 by "
                          "the published table", "luminance_cdm2")
        corr = Decimal(0)
    dcl = None
    if declared is not None:
        dcl = str(declared).strip().upper()
        if dcl not in _LETTERS:
            raise EeError("declared class must be one of A-G", "declared")
    r = str(rng or "SDR").strip().upper()
    if r not in ("SDR", "HDR"):
        raise EeError("range must be SDR or HDR (the two published "
                      "declarations of 2019/2013 as amended)", "range")
    with localcontext() as ctx:
        ctx.prec = 34
        applied = p * Decimal("0.90") if abc else p
        u = Decimal("0.025") + Decimal("0.0035") * (a - 11)
        den = 3 * (90 * _tanh(u) + 4) + 3 + corr
        eei = (applied + 1) / den
        e4 = eei.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    cls, band = _class(e4)
    out = {"eei": str(e4), "class": cls, "applied_band": band,
           "applied_power": str(applied.quantize(Decimal("0.01"))),
           "corr_l": str(corr.quantize(Decimal("0.0001"))),
           "formula": FORMULA, "kind": k, "range": r,
           "abc": bool(abc), "verdict": None,
           "source": "2019/2013 Annex II.B as replaced by Corrigendum "
                     "OJ L 50, 24.2.2020, p.18 (+4 outside the tanh)"}
    if declared is not None:
        out["declared"] = dcl
        out["verdict"] = "match" if dcl == cls else "drift"
    return out
