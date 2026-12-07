"""archikit — bundle 150 (registre Grok, lot archives & monnaies legacees).

  warc_payload_digest  forme CDX/WARC du digest : base32(sha1(payload))
                       et « sha1:… », plus le verdict match/drift contre
                       un digest fourni. La douleur de Capsule : la porte
                       ne savait RENDRE aucun de ces formats.
  swhid_compute        SWHID v1.2 : le manifeste git d'abord
                       (« blob <len>\\0 », tree modes+names+NUL, regle
                       « / » pour les repertoires), sha1 ensuite. Hasher
                       les octets bruts egale l'ID 0/23 — dit, montre.
  euro_legacy_convert  table FERMEE des taux de conversion irrevocables
                       (Conseil UE) + regle d'arrondi 1103/97 art.5.
                       Hors table : refuse par son nom (PLN n'a jamais
                       ete fixe). La date d'effet voyage dans la reponse.

Oracles des tests : hashlib/base64/Decimal directs, valeurs publiees
(git-book, swhid.org/v1.2, EUR-Lex) — jamais recopies de ce module.
"""
import base64
import hashlib
import re
from decimal import (Decimal, ROUND_HALF_UP, InvalidOperation,
                     getcontext, localcontext)
from fractions import Fraction

_MODES = {"100644": "file", "100755": "executable", "120000": "symlink",
          "40000": "directory", "160000": "gitlink"}
_B32 = re.compile(r"^[A-Z2-7]{32}$")  # 20 octets sha1 = 32 chars
_HEX = re.compile(r"^[0-9a-fA-F]{40}$")


class ArchError(Exception):
    def __init__(self, msg, field):
        super().__init__(msg)
        self.msg, self.field = msg, field


def _b64_or_die(s, field):
    try:
        return base64.b64decode(s or "", validate=True)
    except Exception:
        raise ArchError("the field must be strict base64 (A-Z a-z 0-9 + / "
                        "=): %r" % (str(s)[:24],), field)


def warc_payload_digest(payload_b64, digest=None):
    payload = _b64_or_die(payload_b64, "payload_b64")
    sha1 = hashlib.sha1(payload).digest()
    b32 = base64.b32encode(sha1).decode().rstrip("=")
    out = {"sha1_hex": sha1.hex(),
           "base32": b32,
           "warc_form": "sha1:" + b32,
           "bytes": len(payload),
           "verdict": None}
    if digest:
        d = str(digest).strip()
        if d.lower().startswith("sha1:"):
            d = d[5:]
        if _B32.match(d.upper()):
            given = d.upper()
        elif _HEX.match(d):
            given = base64.b32encode(
                bytes.fromhex(d.lower())).decode().rstrip("=")
        else:
            raise ArchError(
                "the supplied digest is neither a 26-char base32 nor a "
                "40-hex sha1 (CDX/WARC forms only): %r" % d[:48], "digest")
        out["verdict"] = "match" if given == b32 else "drift"
        out["digest_given"] = given
    return out


def swhid_compute(kind, content_b64=None, entries=None):
    if kind == "content":
        if content_b64 is None:
            raise ArchError("kind 'content' needs content_b64 — an absent "
                            "field is not an empty blob", "content_b64")
        blob = _b64_or_die(content_b64, "content_b64")
        blob_sha = hashlib.sha1(b"blob %d\0" % len(blob) + blob).hexdigest()
        raw_sha = hashlib.sha1(blob).hexdigest()
        return {"swhid": "swh:1:cnt:" + blob_sha, "object": "blob",
                "blob_sha1": blob_sha, "raw_sha1": raw_sha,
                "raw_equals_blob": blob_sha == raw_sha,
                "bytes": len(blob)}
    if kind == "tree":
        if entries is None:
            raise ArchError("kind tree needs entries (mode, name, id): "
                            "an absent list is not an empty tree — the "
                            "empty tree is entries:[]", "entries")
        rows = []
        for i, e in enumerate(entries):
            mode, name, eid = str(e.get("mode", "")), e.get("name"), \
                str(e.get("id", ""))
            if mode not in _MODES:
                raise ArchError(
                    "tree mode %r is not in the git closed set (100644, "
                    "100755, 120000, 40000, 160000)" % mode,
                    "entries[%d].mode" % i)
            if not name or "/" in str(name) or str(name) in (".", ".."):
                raise ArchError("tree entry name must be a single path "
                                "segment: %r" % str(name)[:40],
                                "entries[%d].name" % i)
            if not _HEX.match(eid):
                raise ArchError("tree entry id must be 40 hex digits (the "
                                "object's sha1): %r" % eid[:48],
                                "entries[%d].id" % i)
            key = str(name) + ("/" if mode == "40000" else "")
            rows.append((key.encode(), mode, str(name), eid))
        body = b""
        for _, mode, name, eid in sorted(rows, key=lambda r: r[0]):
            body += (mode.encode() + b" " + name.encode("utf-8") + b"\0"
                     + bytes.fromhex(eid))
        tree_sha = hashlib.sha1(b"tree %d\0" % len(body) + body).hexdigest()
        return {"swhid": "swh:1:dir:" + tree_sha, "object": "tree",
                "tree_sha1": tree_sha, "entries": len(rows),
                "rule": "entries sorted by name; directories compared "
                        "as name+'/'; git header 'tree <len>\\0'"}
    raise ArchError(
        "kind %r is out of the closed scope: content and tree only — "
        "revision and release need the snapshot graph (swhid v1.2 §"
        "Object types), and that is a different contract" % kind, "kind")


# Taux IRREVOCABLES, reglement du Conseil (JO) — un taux par monnaie,
# fige a la date d'effet. Hors liste = jamais fixe = refus nomme.
EUR_LEGACY = {
    "ATS": ("13.7603", "1999-01-01"), "BEF": ("40.3399", "1999-01-01"),
    "DEM": ("1.95583", "1999-01-01"), "ESP": ("166.386", "1999-01-01"),
    "FIM": ("5.94573", "1999-01-01"), "FRF": ("6.55957", "1999-01-01"),
    # F1 (audit Cursor 04-12): Reg 2866/98 art. 1 tel qu'amende par le
    # Reg (EU) 2025/1409 — BGN 1,95583 entre le 2026-01-01 ; la Grece
    # est entree le 2001-01-01, pas 1999.
    "BGN": ("1.95583", "2026-01-01"),
    "GRD": ("340.750", "2001-01-01"), "IEP": ("0.787564", "1999-01-01"),
    "ITL": ("1936.27", "1999-01-01"), "NLG": ("2.20371", "1999-01-01"),
    "PTE": ("200.482", "1999-01-01"), "CYP": ("0.585274", "2008-01-01"),
    "MTL": ("0.429300", "2008-01-01"), "SIT": ("239.64", "2007-01-01"),
    "SKK": ("30.126", "2009-01-01"), "EEK": ("15.6466", "2011-01-01"),
    "LVL": ("0.702804", "2014-01-01"), "LTL": ("3.4528", "2015-01-01"),
    "LUF": ("40.3399", "1999-01-01"),
    "HRK": ("7.53450", "2023-01-01"),
}


def _round_fraction_half_up(q, places):
    """Round a Fraction to `places` decimals, HALF-UP, via integer divmod.

    Decimal division rounds at the working precision and re-rounds a long
    decimal amount into a false tie (the true quotient 1.005 - 1e-40 must
    stay 1.00, never 1.01). Integer divmod is exact at any length.
    """
    neg = q < 0
    a = -q if neg else q
    scale = 10 ** places
    whole, rem = divmod(a.numerator * scale, a.denominator)
    if 2 * rem >= a.denominator:
        whole += 1
    return -whole if neg else whole


def _precision_note(prec, mode):
    # Vince decision 7464475903 (A3b): the answer must STATE the precision
    # actually used and that the amount/rate quotient is a repeating decimal
    # whose intermediate precision the source never fixes. Existing fields
    # keep their type and name; this is one added key.
    modes = {"ROUND_HALF_EVEN": "half-even, the Decimal context default",
             "ROUND_HALF_UP": "half-up", "ROUND_DOWN": "down (truncation)",
             "ROUND_CEILING": "ceiling", "ROUND_FLOOR": "floor",
             "ROUND_UP": "up", "ROUND_05UP": "05-up"}
    return ("eur_exact is the amount/rate quotient ROUNDED TO %d SIGNIFICANT "
            "DIGITS (%s) — not the exact value: divided by the irrevocable "
            "Règl. 2866/98 rate the quotient is a repeating decimal, the "
            "source fixes no precision for this intermediate; the payable "
            "amount stays eur_rounded (Règl. 1103/97 art. 5)"
            % (prec, modes.get(str(mode), str(mode))))


def euro_legacy_convert(amount, frm):
    code = str(frm or "").strip().upper()
    if code not in EUR_LEGACY:
        raise ArchError(
            "%r is not in the CLOSED table of irrevocably fixed EU "
            "conversion rates (the 21 legacy currencies; currencies "
            "outside the euro area were never fixed and are not "
            "invented here)" % (code or frm,), "from")
    rate, eff = EUR_LEGACY[code]
    raw = str(amount).strip()
    # "plain decimal number" means exactly that: optional sign, digits, one
    # decimal point, optional exponent. A locale comma ("1,5") or an
    # underscore separator ("1_000") are NOT plain — refused by name, and
    # never fed to Decimal/Fraction (Fraction("1_000") would raise a raw
    # ValueError -> 500).
    # Gate 7471741055 C: the master parses with Decimal(str.replace(",","."))
    # — underscores inside digits are Python-legal and the master reads them,
    # commas become decimal points. Same parse, same refusal message, same
    # non-finite refusal (the register's eurx_09 shows the plain message).
    try:
        amt = Decimal(raw.replace(",", "."))
    except (InvalidOperation, ValueError):
        raise ArchError("amount must be a plain decimal number as a "
                        "string, e.g. \"7388.68\"", "amount")
    if not amt.is_finite():
        raise ArchError("amount must be a plain decimal number as a "
                        "string, e.g. \"7388.68\"", "amount")
    # Refuse LARGE magnitude before any fraction arithmetic: "1e999999999"
    # has a 10^999999999 numerator; building it hangs. Tiny magnitudes are
    # clamped to zero below (they round to 0.00 anyway).
    if amt != 0 and amt.adjusted() > 40:
        raise ArchError("amount magnitude out of range — the source is silent "
                        "on legacy-amount bounds; this tool's own safety bound "
                        "is 10^40; got amount=%r" % raw, "amount")
    tiny = amt == 0 or amt.adjusted() < -40
    if tiny:
        # The irrevocably-fixed rate (Règl. 2866/98) is exact, so amount/rate
        # must keep its full repeating expansion — never truncated to 28 digits
        # and never underflowed to 0 by a narrow Emin. Widen the context so
        # 1e-999999999 yields 5.11…e-1000000000 (not 0E-1000026).
        with localcontext() as ctx:
            ctx.prec = 41
            exp = amt.adjusted() if amt != 0 else 0
            ctx.Emin = min(ctx.Emin, exp - 100)
            ctx.Emax = max(ctx.Emax, exp + 100)
            exact = amt / Decimal(rate)
        exact_note = _precision_note(41, ctx.rounding)
    else:
        exact = amt / Decimal(rate)
        exact_note = _precision_note(getcontext().prec,
                                     getcontext().rounding)
    # ZERO with any exponent, or a magnitude so small it rounds to 0.00, both
    # short-circuit before Fraction(raw): Fraction("1e-999999999") would
    # materialize a billion-digit denominator. Regulation 1103/97 art. 5
    # rounds only the currency amount to cents; retain the exact-field contract.
    if tiny:
        # Gate 7471741055 B6: a signed zero keeps the master's sign there too.
        zero_r = "-0.00" if (amt == 0 and amt.is_signed()) else "0.00"
        return {"eur_exact": str(exact), "eur_rounded": zero_r, "rate": rate,
                "effective": eff,
                "rounding": "half-up 2dp (Reg 1103/97 art.5)",
                "currency": code, "eur_exact_precision": exact_note}
    cents = _round_fraction_half_up(Fraction(amt) / Fraction(rate), 2)
    # Gate 7471741055 B6: master quantizes on the Decimal scale, so a small
    # negative keeps the sign of the rounded zero: -0.004 -> "-0.00".
    sign = "-" if (cents < 0 or (cents == 0 and amt.is_signed())) else ""
    ac = abs(cents)
    rounded = "%s%d.%02d" % (sign, ac // 100, ac % 100)
    return {"eur_exact": str(exact),
            "eur_rounded": rounded,
            "rate": rate,
            "effective": eff,
            "rounding": "half-up 2dp (Reg 1103/97 art.5)",
            "currency": code, "eur_exact_precision": exact_note}
