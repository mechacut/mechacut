"""Bundle 27 lot 2 — TAX IDs. Check digits are published algorithms, not
opinions: mod-11 Receita (CNPJ/CPF), INSEE SIREN weighting, SIRET =
SIREN + Luhn, VAT-EU per-country (DE iterative mod-11, FR derived from
SIREN key, IT odd-even mod-11, NL mod-11, LU mod-89), PT NIF mod-11 on the
closed gama set from Guia de validação M19.2.1.ii ponto 1.2, no prefix exception (resto 0/1 -> 0,
else 11 - x). A model "computes" these by vibes
and the invoice dies at the accountant; here the verdict is exact."""
import re


class TaxError(Exception):
    pass


def _digits(value):
    return re.sub(r"[^0-9]", "", str(value))


def _dv11(base, weights):
    """Brésil mod-11 (Receita published): remainder 0/1 -> digit 0."""
    s = sum(w * int(ch) for w, ch in zip(weights, base))
    r = s % 11
    return 0 if r < 2 else 11 - r


def cnpj_ok(value):
    d = _digits(value)
    if len(d) != 14 or len(set(d)) == 1:
        return False
    w1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    w2 = [6] + w1
    if _dv11(d[:12], w1) != int(d[12]):
        return False
    return _dv11(d[:13], w2) == int(d[13])


def cpf_ok(value):
    d = _digits(value)
    if len(d) != 11 or len(set(d)) == 1:
        return False
    for i in (9, 10):
        weights = list(range(i + 1, 1, -1))
        s = sum(w * int(x) for w, x in zip(weights, d[:i]))
        dv = 0 if s % 11 < 2 else 11 - s % 11
        if dv != int(d[i]):
            return False
    return True


def luhn_ok(d):
    s = 0
    for i, ch in enumerate(reversed(d)):
        n = int(ch)
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        s += n
    return s % 10 == 0


def siren_ok(value):
    """INSEE published: Luhn clé 1-2 on 9 digits (vector: INSEE's own
    SIREN 120 027 016 valid, 123 456 789 invalid — lettre sirene.fr
    novembre 2013)."""
    d = _digits(value)
    return len(d) == 9 and d != "0" * 9 and luhn_ok(d)


def siret_ok(value):
    """validinsee (INSEE-FR lab, published): SIRET valid iff Luhn on 14
    AND Luhn on its SIREN; documented exception — La Poste (SIREN
    356 000 000) predates the rule and is valid iff the raw digit-sum
    of the 14 is a multiple of 5."""
    d = _digits(value)
    if len(d) != 14 or d == "0" * 14:
        return False
    if d[:9] == "356000000":
        return sum(int(c) for c in d) % 5 == 0
    return luhn_ok(d) and luhn_ok(d[:9])


def vat_de(value):
    v = re.sub(r"[^A-Z0-9]", "", str(value).upper())
    m = re.match(r"^(?:DE)?(\d{9})$", v)
    if not m or m.group(1) == "0" * 9:
        return False
    digits = m.group(1)
    ident = 10
    for i in range(8):
        ident = (ident + int(digits[i])) % 11
        if ident == 0:
            ident = 11
        ident = (ident * 2) % 11
        if ident == 1:
            ident = 10
    return ident == int(digits[8])


def vat_fr(value):
    v = re.sub(r"[^A-Z0-9]", "", str(value).upper())
    m = re.match(r"^(?:FR)?(\d{2})(\d{9})$", v)
    if not m:
        return False
    key, siren = int(m.group(1)), m.group(2)
    if not siren_ok(siren):
        return False
    return key == (12 + 3 * (int(siren) % 97)) % 97


def vat_it(value):
    v = re.sub(r"[^A-Z0-9]", "", str(value).upper())
    m = re.match(r"^(?:IT)?(\d{11})$", v)
    if not m or m.group(1) == "0" * 11:
        return False
    d = m.group(1)
    s = 0
    for i, ch in enumerate(d[:10]):
        n = int(ch)
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        s += n
    return s % 10 == int(d[10])


def vat_nl(value):
    v = re.sub(r"[^A-Z0-9]", "", str(value).upper())
    m = re.match(r"^(?:NL)?(\d{9})B(\d{2})$", v)
    if not m:
        return False
    s = sum((9 - i) * int(ch) for i, ch in enumerate(m.group(1)))
    return s % 11 == 0


def vat_lu(value):
    v = re.sub(r"[^A-Z0-9]", "", str(value).upper())
    m = re.match(r"^(?:LU)?(\d{8})$", v)
    return bool(m) and int(m.group(1)) % 89 == 0


# Gamas de premier(s) chiffre(s) du Guia de validação M19.2.1.ii
# (PRODERAM 2020, Ação 19.2.1, PDF 2016-08-26), ponto 1.2 — pas un texte de l'AT :
# 1-3 pessoa singular, 45 não-residente retida na fonte, 5 pessoa coletiva,
# 6 administração, 70/71/72/74/75/77/79 cas especiais, 90/91/98/99
# condomínios/sociedades irregulares/heranças/não residentes. La gamme 8 est
# périmée, verbatim : « "empresário em nome individual" (deixou de ser
# utilizado, já não é válido) ».
_NIFPT_GAMAS = ("1", "2", "3", "45", "5", "6", "70", "71", "72", "74",
                "75", "77", "79", "90", "91", "98", "99")


def nif_pt(value):
    v = _digits(value)
    if len(v) != 9 or not v.startswith(_NIFPT_GAMAS):
        return False
    s = sum(int(ch) * (9 - i) for i, ch in enumerate(v[:8]))
    # Controlo modulo 11, sans exception de gamme : « Se o resto for 0 ou 1,
    # o dígito de controle será 0 / Se for outro algarismo x, o dígito de
    # controle será o resultado de 11 - x » (Guia de validação M19.2.1.ii, ponto 1.2).
    chk = 11 - s % 11
    if chk >= 10:
        chk = 0
    return chk == int(v[8])


_CHECKS = {
    "cnpj": cnpj_ok, "cpf": cpf_ok, "siren": siren_ok, "siret": siret_ok,
    "nif_pt": nif_pt,
}
_VATS = {"DE": vat_de, "FR": vat_fr, "IT": vat_it, "NL": vat_nl,
         "LU": vat_lu}


def detect_kind(value):
    up = re.sub(r"[^A-Z0-9]", "", str(value).upper())
    d = _digits(value)
    for cc in ("DE", "FR", "IT", "NL", "LU"):
        if up.startswith(cc):
            return "vat_" + cc.lower()
    if len(d) == 14:
        return "AMBIGUOUS:cnpj|siret"
    if len(d) == 11 and up.startswith("NL"):
        return "vat_nl"
    if len(d) == 11:
        return "cpf"
    if len(d) == 9 and up.startswith("NL"):
        return "vat_nl"
    if len(d) == 9:
        return "siren"
    if len(d) == 8 and up.startswith("LU"):
        return "vat_lu"
    return None


def tax_validate(value, kind="auto"):
    if not isinstance(value, str) or not value.strip():
        raise TaxError("value must be a non-empty string")
    k = detect_kind(value) if kind == "auto" else kind
    if isinstance(k, str) and k.startswith("AMBIGUOUS:"):
        return {"input": value, "detected": None,
                "ambiguous_kinds": k.split(":", 1)[1].split("|"),
                "verdict": "shape fits two closed algorithms (BR CNPJ / FR "
                           "SIRET): pass kind explicitly — guessing is the "
                           "failure mode this endpoint exists to remove"}
    if k is None:
        return {"input": value, "detected": None,
                "verdict": "unknown shape: no closed algorithm applies; "
                           "this is NOT a claim of invalidity"}
    if k.startswith("vat_"):
        cc = k.split("_")[1].upper()
        if cc not in _VATS:
            raise TaxError("VAT country %r outside closed subset "
                           "(DE FR IT NL LU)" % cc)
        return {"input": value, "kind": k, "valid": _VATS[cc](value),
                "algorithm": "EU VAT check-digit rule for %s (published)"
                             % cc}
    if k not in _CHECKS:
        raise TaxError("kind %r unknown (cnpj cpf siren siret nif_pt "
                       "vat_de/fr/it/nl/lu)" % k)
    return {"input": value, "kind": k, "valid": _CHECKS[k](value),
            "algorithm": {"cnpj": "mod-11 double DV (Receita Federal)",
                          "cpf": "mod-11 two DV, repeated digits rejected",
                          "siren": "Luhn clé 1-2 sur 9 chiffres (INSEE)",
                          "siret": "Luhn clé 1-2 sur 14 chiffres",
                          "nif_pt": "mod-11, closed gama set (Guia de validação "
                                    "M19.2.1.ii ponto 1.2, no prefix exception)"}[k]}
