"""basispointskit — /num/basis-points : la TABLE des échelles de taux.

Un taux peut s'écrire QUATRE façons pour la même valeur — en points de
base (« 25 bps »), en pour cent (« 0.25 % »), en fraction décimale
(« 0.0025 ») ou en pour-mille (« 2.5 ‰ »). Un petit modèle confond les
échelles EN CONFIANCE : il lit « 25 basis points » et applique 25 %
(×100), ou « a bondi de 1 pour cent » tantôt comme +1 point (absolu),
tantôt comme +1 % relatif. moveo.ai et chiron le documentent mot pour
mot : « a basis-point spread is treated as a percentage point ; the
arithmetic is internally consistent, the unit interpretation is
wrong ». Les deux fautes sont DÉTERMINISTES : un facteur EXACT entre
représentations, et deux définitions NOMBRÉES d'un écart de taux
(écart absolu en points vs variation relative en %). Ce module rend
les DEUX — il ne choisit jamais laquelle l'appelant « voulait dire ».

CA EXISTE DEJA (différenciation honnête, re-vérifiée 02-12) :
- num_format (style="percent") FORTE un « % » sans jamais convertir
  vers/depuis les points de base ; num_parse lit un « % » final mais
  ne connaît ni « bp/bps », ni « ‰ », ni la conversion d'échelle.
  Aucun de nos outils ne convertit bps <-> % <-> fraction, et aucun
  ne sépare l'écart en POINTS du % RELATIF.
- En externe, le « convert-percent-to-basis-points » de SkillsMP est
  une recette de PROSE pour développeur (pas un transform HTTP, pas
  de verdict, pas de nom d'ambiguïté) ; babel/Intl FORMATENT des
  nombres dans une locale, ils ne CONVERTISSENT pas d'échelle ni
  n'arbitrent %-point vs %-relatif.

ANGLE MORT couvert : le facteur d'échelle EXACT (bp <-> % <-> ‰ <->
fraction) et la DOUBLE lecture d'un écart de taux (points vs relatif),
sur Decimal exact, table close, zéro fetch, zéro LM, zéro horloge.

Specs ancrées : investor.gov (glossaire « Basis Point = one
one-hundredth of a percentage point »), Investopedia, Wikipedia
(« 1 bp = 1‱ = 0.01 % = 1/10000 = 10⁻⁴ »).
"""
from decimal import Decimal, InvalidOperation, localcontext

__all__ = ["BasisPointError", "basis_points_convert", "basis_points_diff"]

# 1 bp = 0.01 % = 0.0001 (fraction) = 0.1 ‰.
_BP = Decimal("0.01")          # 1 bp en pour cent
_PERMILLE_PER_PERCENT = Decimal("10")   # 1 % = 10 ‰
_ONE_HUNDRED = Decimal("100")


class BasisPointError(Exception):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field
        self.message = message


def _dec(raw, field):
    if isinstance(raw, bool):
        raise BasisPointError(field, "value must be a number, not a boolean")
    if isinstance(raw, (int, float)):
        d = Decimal(str(raw))
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise BasisPointError(field, "value is empty")
        try:
            d = Decimal(s)
        except InvalidOperation:
            raise BasisPointError(field, "value %r is not a plain number" % raw)
    else:
        raise BasisPointError(field, "value must be a number or numeric string")
    if not d.is_finite():
        raise BasisPointError(field, "value must be a finite number — "
                              "NaN/Infinity are not a rate")
    if d == 0:
        return d
    # M4 follow-up: the scale factors are EXACT (0.01/0.1/1/100); source is
    # silent on resource limits, so the input bounds below are tool-owned.
    # Gate 7473451943 §3: the master converts 1e41 (200); the ±10^40 bound
    # had no covering decision. Only coefficient materialisation stays
    # a named tool bound (A5).
    if len(d.as_tuple().digits) > 1000:
        raise BasisPointError(
            field, "value has more than 1000 coefficient digits — the "
            "source is silent on basis-point magnitude bounds; this tool's "
            "own bound is 1000 digits; got value=%r" % str(raw))
    if d.adjusted() > 999995:
        # Master 500s here (decimal.Overflow in the scaled product, probe
        # 07-12); A1d names the crash instead.
        raise BasisPointError(
            field, "value exponent exceeds the decimal domain (Emax 999999) "
            "— the master overflows on this; the tool names the bound; "
            "got value=%r" % str(raw))
    return d


# unit -> facteur qui convertit SA valeur vers des POUR CENT (le pivot).
# Chaque ligne est une définition fermée, ancrée sur les specs citées.
_UNIT_TO_PERCENT = {
    "basis_point": _BP,                    # 1 bp = 0.01 %
    "permille": Decimal("0.1"),            # 1 ‰ = 0.1 %
    "percent": Decimal("1"),
    "fraction": _ONE_HUNDRED,              # 1.0 (fraction) = 100 %
}

_UNIT_ALIASES = {
    "bp": "basis_point", "bps": "basis_point", "bips": "basis_point",
    "basis_point": "basis_point", "basis_points": "basis_point",
    "basispoints": "basis_point",
    "%": "percent", "percent": "percent", "pct": "percent",
    "fraction": "fraction", "frac": "fraction", "decimal": "fraction",
    "per_mille": "permille", "permille": "permille", "permyriad": "basis_point",
    "\u2030": "permille", "\u2031": "basis_point",
}


def _resolve_unit(raw, field):
    if not isinstance(raw, str) or not raw.strip():
        raise BasisPointError(field, "unit is required")
    key = raw.strip().lower()
    unit = _UNIT_ALIASES.get(key)
    if unit is None:
        raise BasisPointError(
            field, "unknown unit %r — one of basis_point (bp/bps), percent "
                   "(%%), permille (%s), or fraction" % (raw, "\u2030"))
    return unit


def basis_points_convert(value, unit):
    """Rend une valeur de taux dans les QUATRE représentations exactes.

    value : nombre ou string.
    unit  : 'basis_point' (bp/bps) | 'percent' | 'permille' | 'fraction'.
    """
    if not isinstance(unit, str) or not unit.strip():
        raise BasisPointError("unit", "unit is required")
    d = _dec(value, "value")
    u = _resolve_unit(unit, "unit")
    with localcontext() as ctx:
        ctx.prec = max(60, len(d.as_tuple().digits) + 10)
        percent = d * _UNIT_TO_PERCENT[u]
        return {
            "value": format(d.normalize(), "f"),
            "unit": u,
            "percent": format(percent.normalize(), "f"),
            "basis_points": format((percent / _BP).normalize(), "f"),
            "permille": format((percent * _PERMILLE_PER_PERCENT).normalize(), "f"),
            "fraction": format((percent / _ONE_HUNDRED).normalize(), "f"),
        }


def basis_points_diff(from_rate, to_rate, from_unit="percent",
                      to_unit="percent"):
    """L'écart entre deux taux rendu DANS LES DEUX LECTURES — jamais une.

    from_rate/to_rate : deux taux, chacun avec sa propre unité.
    Renvoie :
      - percentage_points : variation ABSOLUE (10 % -> 11 % = +1.00 pt)
      - percent_change    : variation RELATIVE (10 % -> 11 % = +10 %)
    La collision des deux (« a bondi de 1 pour cent ») est exactement la
    confusion que ce module force l'appelant à NOMÉR plutôt qu'à deviner.
    """
    if not isinstance(from_unit, str) or not from_unit.strip():
        raise BasisPointError("from_unit", "from_unit is required")
    if not isinstance(to_unit, str) or not to_unit.strip():
        raise BasisPointError("to_unit", "to_unit is required")
    f = _dec(from_rate, "from_rate")
    t = _dec(to_rate, "to_rate")
    fu = _resolve_unit(from_unit, "from_unit")
    tu = _resolve_unit(to_unit, "to_unit")
    f_pct = f * _UNIT_TO_PERCENT[fu]
    t_pct = t * _UNIT_TO_PERCENT[tu]

    points = t_pct - f_pct
    rel = None
    if f_pct != 0:
        rel = (points / f_pct) * _ONE_HUNDRED

    out = {
        "from_rate": {"value": format(f.normalize(), "f"), "unit": fu,
                      "percent": format(f_pct.normalize(), "f")},
        "to_rate": {"value": format(t.normalize(), "f"), "unit": tu,
                    "percent": format(t_pct.normalize(), "f")},
        "percentage_points": format(points.normalize(), "f"),
        "percentage_points_basis": format((points / _BP).normalize(), "f"),
        "percent_change": (format(rel.normalize(), "f")
                           if rel is not None else None),
    }
    if rel is not None and points == 0:
        out["note"] = ("rates are equal in the chosen units — zero points "
                       "and zero percent change")
    elif f_pct == 0:
        out["note"] = ("from_rate is zero — percent_change is undefined "
                       "(division), percentage_points still exact")
    return out
