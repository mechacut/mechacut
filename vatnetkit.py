"""vatnetkit — /money/vat-net-gross : le retournement TVA HT <-> TTC,
et le piège « × 0,8 au lieu de ÷ 1,2 » DÉNONCÉ PAR NOM.

Douleur : un petit modèle lit « 120 € TTC à 20 % de TVA » et calcule le
HT en 120 × 0,8 = 96 (il retranche 20 % du tout), alors que le taux
s'applique au HT : TTC = HT × 1,2, donc HT = TTC ÷ 1,2 = 100. La faute
est au cœur de la facturation courante et d'API de calcul d'agents ; les
sources (keisoku « 120 includes 20% VAT → pretax = 120/1.2 = 100, not
96 », houseofcalculator, percentages.co.uk, daftra « applying 5% to a
VAT-inclusive amount overstates ») la documentent mot pour mot. C'est
une faute DÉTERMINISTE : un facteur (1+r/100) exact, et une seule
erreur de forme — multiplier par (1−r/100) au lieu de diviser par
(1+r/100).

Ce module rend les DEUX directions, en Decimal exact, et il ne choisit
jamais quelle lecture l'appelant « voulait » : sur une demande
gross→net, il rend net_exact ET wrong_multiply (le résultat du piège) ET
wrong_gap (l'écart chiffré), de sorte qu'un agent ne peut pas les
confondre sans le voir.

CA EXISTE DEJA (différenciation honnête, re-vérifiée 03-12) :
- eu_vat_rate_table (vatkit b156) rend le TAUX applicable (table datée)
  mais ne convertit JAMAIS un montant HT<->TTC ; money_discount prend
  X % d'un prix (celui d'un prix, pas un retournement TVA) ; recipe_invoice /
  invoice_validate_totals comparent des lignes, pas le HT<->TTC.
  La sayings.py porte une entrée ORPHELINE « /api/v1/deal/vat » (aucune
  route main.py/routing.py, endpoint 404) : le catalogue ANNONCE un
  calcul de TVA qu'aucun outil ne sert — ce module le devient.
- En externe, keisoku/houseofcalculator/percentages.co.uk vendent un
  calculateur HTML (pas une règle HTTP, pas de verdict, pas de nom de
  piège) ; daftra liste l'erreur comme « quick fix » de prose, pas un
  transform qui la DÉNONCE dans sa réponse.

ANGLE MORT couvert : le facteur de retournement EXACT (HT×f↔TTC÷f) et
le piège ×(1−r) RENDU NOM explicitement (wrong_multiply + wrong_gap),
Decimal exact, table close, zéro fetch, zéro LM, zéro horloge.

Specs ancrées : la définition TTC = HT × (1 + taux/100) est universelle
(daftra UAE, percentages.co.uk UK, keisoku ; VAT Notice 700/735 HMRC
pour la convention du taux appliqué au HT).
"""
from decimal import Decimal, InvalidOperation

__all__ = ["VatNetError", "vat_net_gross"]

_ONE_HUNDRED = Decimal("100")


class VatNetError(Exception):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field
        self.message = message


def _dec(raw, field):
    if isinstance(raw, bool):
        raise VatNetError(field, "value must be a number, not a boolean")
    d = None
    if isinstance(raw, (int, float)):
        d = Decimal(str(raw))
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise VatNetError(field, "value is empty")
        try:
            d = Decimal(s)
        except InvalidOperation:
            raise VatNetError(field, "value %r is not a plain number" % raw)
    else:
        raise VatNetError(field, "value must be a number or numeric string")
    if not d.is_finite():
        raise VatNetError(field, "value must be finite — NaN/Infinity "
                                 "are not a money amount or a tax rate")
    return d


def _resolve_direction(raw):
    if not isinstance(raw, str) or not raw.strip():
        raise VatNetError("direction", "direction is required")
    key = raw.strip().lower()
    aliases = {
        "gross_to_net": "gross_to_net", "gross2net": "gross_to_net",
        "ttc_to_ht": "gross_to_net", "inclusive": "gross_to_net",
        "net_to_gross": "net_to_gross", "net2gross": "net_to_gross",
        "ht_to_ttc": "net_to_gross", "exclusive": "net_to_gross",
    }
    d = aliases.get(key)
    if d is None:
        raise VatNetError(
            "direction", "unknown direction %r — one of gross_to_net "
                         "(decote la TVA incluse, ttc_to_ht) or "
                         "net_to_gross (ajoute la TVA, ht_to_ttc)" % raw)
    return d


def vat_net_gross(amount, rate, direction):
    """HT <-> TTC, et le piège ×(1−r) RENDU NOM.

    amount    : nombre ou string (le montant connu).
    rate      : nombre ou string, taux de TVA en POUR CENT (20 = 20 %).
    direction : 'gross_to_net' (TTC -> HT, inclusive) | 'net_to_gross'
                (HT -> TTC, exclusive).

    Rend toujours net, gross, vat ; sur une demande gross->net, rend en
    plus wrong_multiply (le faux HT par multiplication) et wrong_gap
    (l'écart chiffré) — pour que l'erreur du petit modèle soit NOMBRÉE,
    pas possible à confondre en silence.
    """
    a = _dec(amount, "amount")
    r = _dec(rate, "rate")
    if r < 0:
        raise VatNetError("rate", "a VAT rate cannot be negative — %s "
                                 "is not a real tax rate" % r)
    d = _resolve_direction(direction)
    factor = _ONE_HUNDRED + r

    if d == "gross_to_net":
        gross = a
        net = a / factor * _ONE_HUNDRED
    else:
        net = a
        gross = a * factor / _ONE_HUNDRED

    vat = gross - net
    out = {
        "amount": format(a.normalize(), "f"),
        "rate_percent": format(r.normalize(), "f"),
        "direction": d,
        "net_exclusive": format(net.normalize(), "f"),
        "gross_inclusive": format(gross.normalize(), "f"),
        "vat": format(vat.normalize(), "f"),
    }
    if d == "gross_to_net":
        wrong = a * (_ONE_HUNDRED - r) / _ONE_HUNDRED
        out["wrong_multiply"] = format(wrong.normalize(), "f")
        out["wrong_gap"] = format((net - wrong).normalize(), "f")
        if r > 0 and wrong != net:
            out["note"] = ("the common error is to multiply by "
                           "(1 - rate/100) instead of dividing by "
                           "(1 + rate/100) — it understates the net by "
                           "the wrong_gap above")
    if r == 0:
        out["note"] = "rate is 0 % — net equals gross"
    return out
