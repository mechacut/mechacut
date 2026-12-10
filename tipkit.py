"""tipkit — /money/tip : le pourboire que le modèle calcule sur la mauvaise base.

La faute quotidienne du serveur de restaurant, rendue impossible :
  1. Un modèle lit « 20 % de pourboire » et l'applique tantôt au SOUS-TOTAL
     (hors taxe), tantôt au TOTAL TTC, sans jamais l'annoncer — deux
     montants différents, le même JSON confiant. La machine reçoit
     tip_on EXPLICITE (pre_tax seul : post_tax est refusé, voir ci-dessous) et
     rend la base UTILISÉE nommée.
  2. Une « fee » de table (corkage, service, majoration — tout ce qui n'est
     pas de la nourriture) ne se tip PAS, mais elle rentre dans le total.
     Le modèle la pourboire comme si c'était un plat.

Tout en Decimal, cent-exact (HALF_UP 2 décimales — la caisse, pas la banque).
Le tip ne s'applique JAMAIS aux fees ; la base est {subtotal} ou
{subtotal + tax} selon tip_on, nommée dans la réponse, et l'AUTRE base est
rendue côte à côte (wrong_base_tip + wrong_base_total) pour que l'écart ne
passe jamais en silence. Le split cent-exact (reste par ordre de liste) est
DÉLÉGUÉ à money.money_split — la même règle fermée que /money/split, la
pointe du pourboire se répartit sur le total final, jamais sur la base de tip.

Règles fermées :
  tip_on = "pre_tax"  → base = subtotal
  tip_on = "post_tax" → REFUSÉ. Québec, Règlement d'application de la Loi sur
                        la protection du consommateur, art. 91.8.1(b) (SQ 2024,
                        c. 32, art. 67) : « any predetermined amount it
                        contains that corresponds to a proportion of the price
                        must be established on the basis of a price that
                        excludes the Québec sales tax and Canada's Goods and
                        Services Tax » ; Puerto Rico, Ley Núm. 9 de 2018,
                        art. 1 et 2. L'autre base (subtotal + tax) n'est plus
                        qu'un chiffre de comparaison (wrong_base_*).
  fees                  → jamais dans la base de tip, toujours dans le total
  tip_rate              → % strictement > 0 (un pourboire nul n'est pas un tip)
  participants          → [name | {name, weight?}], cent-exact, reste par ordre
"""
from decimal import Decimal, ROUND_HALF_UP

import money


class TipError(Exception):
    def __init__(self, field, message):
        self.field = field
        self.message = message
        super().__init__(message)


def _d(x, what):
    try:
        return Decimal(str(x))
    except Exception:
        raise TipError(what, "%s must be a number, got %r" % (what, x))


def _money(d):
    return format(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")


def tip(subtotal, tip_rate, tip_on="pre_tax", tax_rate=None, fees=None,
        participants=None):
    s = _d(subtotal, "subtotal")
    if s < 0:
        raise TipError("subtotal", "subtotal must be >= 0")
    t = _d(tip_rate, "tip_rate")
    if not (Decimal(0) < t <= Decimal(100)):
        raise TipError("tip_rate", "tip_rate must be in (0,100]")
    if tip_on == "post_tax":
        raise TipError(
            "tip_on",
            "tip_on 'post_tax' is refused: a tip that is a proportion of "
            "the price is computed on a price that excludes the sales "
            "tax (Quebec Consumer Protection Act regulation s. "
            "91.8.1(b); Puerto Rico Ley 9-2018 art. 1 and 2) — use "
            "tip_on 'pre_tax'")
    if tip_on != "pre_tax":
        raise TipError("tip_on", "tip_on must be pre_tax")

    tax = _d(tax_rate, "tax_rate") if tax_rate not in (None, "") else Decimal(0)
    if not (Decimal(0) <= tax <= Decimal(100)):
        raise TipError("tax_rate", "tax_rate must be in [0,100]")
    fee = _d(fees, "fees") if fees not in (None, "") else Decimal(0)
    if fee < 0:
        raise TipError("fees", "fees must be >= 0")

    tax_amount = _money(s * tax / Decimal(100))
    tax_dec = Decimal(tax_amount)

    pre_base = s
    post_base = s + tax_dec
    base_used = pre_base if tip_on == "pre_tax" else post_base
    other_base = post_base if tip_on == "pre_tax" else pre_base

    tip_amount = _money(base_used * t / Decimal(100))
    tip_dec = Decimal(tip_amount)
    other_tip = _money(other_base * t / Decimal(100))
    other_dec = Decimal(other_tip)

    total = _money(s + tax_dec + fee + tip_dec)
    other_total = _money(s + tax_dec + fee + other_dec)

    out = {
        "tip_on": tip_on,
        "base_used": _money(base_used),
        "tip_amount": tip_amount,
        "subtotal": _money(s),
        "tax_amount": tax_amount,
        "fees": _money(fee),
        "total": total,
        "wrong_base_tip": other_tip,
        "wrong_base_total": other_total,
    }

    if participants:
        split = money.money_split(total, participants, "remainder_order")
        out["shares"] = split["shares"]
        out["remainder_cents"] = split["remainder_cents"]
        out["total_after_split"] = split["assigned"]
    return out
