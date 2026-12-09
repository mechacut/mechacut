"""celestekit — bundle 145 (admissions 27-11, registre L65/L66/L67, payload
sha ed7e5fc9 / 423b030c / 813dcb95, campagne releveur celeste Wow!/SETI).
Trois outils, trois grammaires publiques CLOSES, chaque gold porte sa
REFERENCE publiee nommee.

astro_precess_equatorial applies IAU 2006 Resolution B1 / P03
(Capitaine, Wallace & Chapront 2003) equations 37-40 through equation 5,
as two successive transformations via J2000.

units_freq_wavelength — lambda = c/f avec c = 299792458 m/s EXACT (SI,
17e CGPM 1983). Ce n'est PAS une conversion units_convert : les familles
de units_convert sont fermees et MHz y est refuse PAR LE NOM ; ici la
paire fermee est la sienne — Hz kHz MHz GHz THz (noms de l'article 1 du
Reglement des radiocommunications ITU) croise nm um µm mm cm m km,
dans les DEUX sens. Golds : la raie HI 1420.405751768 MHz ->
21.106114054160 cm reproduite AU DERNIER CHIFFRE publie (valeur
Wikipedia « Hydrogen line » 21.106114054160(30) cm) ; le round-trip
ramene la frequence repos au milli-Hertz publie.

bigear_snr_decode — l'echelle d'impression du Big Ear, table FERMEE
publiee (5 etapes, Ehman, page citee) : espace = 0-1, chiffres 1-9 = 1-9,
lettres A-Z = 10-35 (entier TRONQUE du SNR). 6EQUJ5 se decompose en
intervalles [n, n+1) ; la suite 6.5 14.5 26.5 30.5 19.5 5.5 +- 0.5 est
celle du rapport, pas une devinette. L'outil expose les DIVERGENCES de
pic publiees (30.5 Ehman / 30.1 Mendez arXiv 2508.10657 / « entre 30 et
31 » Wikipedia / 30 sigma Kraus) et l'ABSENCE de source du « bruit 10 »
(nulle part publie ; le bruit est normalise a 1 sigma par construction —
les seuls 10 publies : canal 10 kHz, integration 10 s). Le 72 s est dit
comme le rapport le dit : 6 rangees x 12 s, et la HPBW 37 s N'EST PAS la
duree. Refus nommes : '0' absent du code publie (zero = blanc),
minuscules hors alphabet, caracteres inconnus.

Arithmetique : entrees et constantes en Decimal exact, trigonometrie IEEE
binary64 aux frontieres transcendantes (comme geokit, lecon 137),
quantification HALF_UP declaree, getcontext LOCAL (lecon b136).
"""
import hashlib
import json
import math
from decimal import Decimal, ROUND_HALF_UP, localcontext

# ---------------------------------------------------------------- model
PRECESS_NAME = "iau2006-p03-equatorial-precession"
PRECESS_VERSION = (
    "IAU 2006 Resolution B1: from 1 January 2009 the precession "
    "component is the P03 theory of Capitaine, Wallace & Chapront "
    "2003, A&A 412, 567, eq. 37 (precession of the equator) and "
    "eq. 38 (precession of the ecliptic). Equatorial coordinates use "
    "the equinox-based angles of eq. 40 and the rotation of eq. 5, "
    "P = R3(-z_A) R2(+theta_A) R3(-zeta_A), applied as two successive "
    "transformations through J2000, which is the procedure section 1 "
    "of that paper states.")
PRECESS_REF = (
    "IAU 2006 Resolution B1, "
    "https://www.iers.org/fileadmin/SharedDocs/Publikationen/EN/IERS/"
    "resolutions/IAU/IAU2006_Resolution_B1.pdf ; "
    "Capitaine, Wallace & Chapront, A&A 412, 567-586 (2003), "
    "https://syrte.obspm.fr/iau2006/aa03_412_P03.pdf")
# Eq. 37, arcseconds, t in Julian centuries from J2000.
# "Precession of the equator, P03 solution" and "with epsilon_0 = 84381''.406".
_PSI = (Decimal("5038.481507"), Decimal("-1.0790069"),
        Decimal("-0.00114045"), Decimal("0.000132851"),
        Decimal("-0.0000000951"))
_OMEGA = (Decimal("-0.025754"), Decimal("0.0512623"),
          Decimal("-0.00772503"), Decimal("-0.000000467"),
          Decimal("0.0000003337"))
_EPS0 = Decimal("84381.406")
# Eq. 38, precession of the ecliptic.
_P_A = (Decimal("4.199094"), Decimal("0.1939873"),
        Decimal("-0.00022466"), Decimal("-0.000000912"),
        Decimal("0.0000000120"))
_Q_A = (Decimal("-46.811015"), Decimal("0.0510283"),
        Decimal("0.00052413"), Decimal("-0.000000646"),
        Decimal("-0.0000000172"))
# Eq. 40, derived equatorial precession angles, arcseconds.
_ZETA = (Decimal("2.650545"), Decimal("2306.083227"),
         Decimal("0.2988499"), Decimal("0.01801828"),
         Decimal("-0.000005971"), Decimal("-0.0000003173"))
_ZED = (Decimal("-2.650545"), Decimal("2306.077181"),
        Decimal("1.0927348"), Decimal("0.01826837"),
        Decimal("-0.000028596"), Decimal("-0.0000002904"))
_THETA = (Decimal("2004.191903"), Decimal("-0.4294934"),
          Decimal("-0.04182264"), Decimal("-0.000007089"),
          Decimal("-0.0000001274"))
FREQ_NAME = "freq-wavelength-si-exact-145"
FREQ_VERSION = ("145-v1 — lambda = c/f, c = 299792458 m/s EXACT (SI 17e "
                "CGPM 1983), familles fermees Hz kHz MHz GHz THz (noms "
                "ITU Reglement des radiocommunications art. 1) x "
                "nm um µm mm cm m km")
FREQ_REF = ("c exact by SI definition (17th CGPM 1983); frequency "
            "prefix names per ITU Radio Regulations, Art. 1; HI-line "
            "published wavelength 21.106114054160(30) cm, "
            "https://en.wikipedia.org/wiki/Hydrogen_line")
BIGEAR_NAME = "bigear-printout-scale-145"
BIGEAR_VERSION = ("145-v1 — echelle d'impression N50CH publiee en 5 "
                  "etapes (Ehman) : espace = 0-1, '1'-'9' = 1-9, "
                  "'A'-'Z' = 10-35, entier tronque du SNR")
BIGEAR_REF = ("J. D. Ehman, 'The Wow! Signal', Big Ear 30th anniversary "
              "report, the published 5-step intensity coding, "
              "https://www.bigear.org/Wow30th/wow30th.htm")


def _model(name, version, ref, extra=None):
    m = {"name": name, "version": version, "reference": ref}
    if extra:
        m.update(extra)
    m["sha256"] = hashlib.sha256(json.dumps(
        m, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return m


class CelesteKitError(Exception):
    def __init__(self, msg, field="payload"):
        super().__init__(msg)
        self.msg, self.field = msg, field


def _dec(v, field):
    """Decimal STRICT : chiffres seuls, jamais 'nan'/'inf'/texte."""
    if isinstance(v, bool):
        raise CelesteKitError("%s: number expected, got boolean" % field,
                              field)
    if isinstance(v, (int, Decimal)):
        d = Decimal(str(v)) if isinstance(v, int) else v
    elif isinstance(v, float):
        d = Decimal(repr(v))
    elif isinstance(v, str):
        s = v.strip()
        try:
            d = Decimal(s)
        except Exception:
            raise CelesteKitError("%s: decimal string expected, got %r"
                                  % (field, v), field)
    else:
        raise CelesteKitError("%s: number expected" % field, field)
    if not d.is_finite():
        raise CelesteKitError("%s: finite decimal expected, got %s"
                              % (field, d), field)
    return d


def _q(d, n):
    return str(d.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP))


def _pad_s(d_str):
    """'7.379' -> '07.379' — deux chiffres au champ secondes, publie."""
    ip, _, fp = d_str.partition(".")
    out = "%02d.%s" % (int(ip), fp) if fp else "%02d" % int(ip)
    return out


# ============================ astro_precess_equatorial ================

# P03 §6.1.2: the polynomials "can be expected to be valid over the entire time span used (in our case 1000–3000AD)". Epochs outside that span are stated.


def _parse_ra(v):
    """RA -> (heures_Decimal, secondes_Decimal exactes). Formes fermees."""
    if v is None:
        raise CelesteKitError("ra required", "ra")
    if isinstance(v, str):
        s = v.strip().lower().replace("h", ":").replace("m", ":") \
            .replace("s", ":")
        if s.endswith(":"):
            s = s[:-1]
        if ":" in s:
            fields = s.split(":")
            if not 1 <= len(fields) <= 3 or any(f == "" for f in fields):
                raise CelesteKitError("ra_format — expected H, H:M or "
                                      "H:M:S (19:22:25.64 or "
                                      "19h22m24.64s), got %r" % v, "ra")
            parts = []
            for i, f in enumerate(fields):
                x = _dec(f, "ra")
                if x < 0:
                    raise CelesteKitError("ra_sign — right ascension "
                                          "hours are never negative",
                                          "ra")
                if i > 0 and x >= 60:
                    raise CelesteKitError(
                        "sexagesimal_field_range — minutes and seconds "
                        "are 0..59.x, got %s" % f, "ra")
                parts.append(x)
            while len(parts) < 3:
                parts.append(Decimal(0))
            secs = parts[0] * 3600 + parts[1] * 60 + parts[2]
        else:
            h = _dec(s, "ra")
            if h < 0:
                raise CelesteKitError("ra_sign — right ascension hours "
                                      "are never negative", "ra")
            secs = h * 3600
    else:
        secs = _dec(v, "ra") * 3600
    if secs >= Decimal(24) * 3600:
        raise CelesteKitError(
            "ra_hours_range — 0h <= RA < 24h: the printed range is "
            "'00h00m00s up to but not including 24h00m00s' (Ehman Big "
            "Ear 30th report)", "ra")
    return secs / Decimal(3600), secs


def _parse_dec(v):
    """Dec -> secondes d'arc exactes (signees)."""
    if v is None:
        raise CelesteKitError("dec required", "dec")
    if isinstance(v, str):
        s = v.strip()
        sign = Decimal(1)
        if s.startswith("-"):
            sign, s = Decimal(-1), s[1:]
        elif s.startswith("+"):
            s = s[1:]
        if ":" in s:
            fields = s.split(":")
            if not 1 <= len(fields) <= 3 or any(f == "" for f in fields):
                raise CelesteKitError("dec_format — expected D or D:M "
                                      "or D:M:S (-27:03), got %r" % v,
                                      "dec")
            parts = []
            for i, f in enumerate(fields):
                if f[:1] in ("-", "+"):
                    raise CelesteKitError(
                        "dec_field_sign — the sign is taken ONCE on "
                        "the degrees; per-field signs (-27:+3) are "
                        "refused, never resolved by guessing", "dec")
                x = _dec(f, "dec")
                if i > 0 and x >= 60:
                    raise CelesteKitError("sexagesimal_field_range — "
                                          "minutes and seconds are "
                                          "0..59.x, got %s" % f, "dec")
                parts.append(x)
            while len(parts) < 3:
                parts.append(Decimal(0))
            mag = parts[0] * 3600 + parts[1] * 60 + parts[2]
        else:
            mag = _dec(s, "dec") * 3600
    else:
        dd = _dec(v, "dec")
        sign = Decimal(-1) if dd < 0 else Decimal(1)
        mag = abs(dd) * 3600
    if mag > Decimal(90) * 3600:
        raise CelesteKitError("dec_range — declination -90..+90", "dec")
    return sign * mag


def precess_equatorial(ra=None, dec=None, from_epoch=None, to_epoch=None,
                       digits=None):
    """Equatorial precession by IAU 2006 Resolution B1 / P03.

    Resolution B1: "that, beginning on 1 January 2009, the precession
    component of the IAU 2000A precession-nutation model be replaced by
    the P03 precession theory, of Capitaine et al. (2003, A&A, 412,
    567-586) for the precession of the equator (Eqs. 37) and the
    precession of the ecliptic (Eqs. 38)".

    Eq. 37 is labelled "Precession of the equator" (psi_A, omega_A).
    Eq. 38 is labelled "Precession of the ecliptic" (P_A, Q_A).
    The introductory sentence of the paper says "(37) and (38) ...
    relative to the ecliptic and equator, respectively", which names
    the pair in the other order. The equation headings, the later
    sentence "Using solutions (37) for psi_A and omega_A", and
    Resolution B1 agree: 37 is the equator, 38 is the ecliptic. Those
    headings are followed.

    Equatorial coordinates use eq. 40 (zeta_A, z_A, theta_A), which the
    paper derives from eq. 37, and eq. 5:
    P = R3(-z_A) · R2(+theta_A) · R3(-zeta_A).
    Section 1: two successive transformations, starting epoch to J2000
    then J2000 to the final epoch. t is a Julian century from J2000.
    A year number is that Julian epoch year. The paper does not define
    a Besselian epoch; none is converted.

    Nutation is not in equations 37, 38 or 40. It is not applied.
    """
    applied = []
    if digits is None:
        d = 3
        applied.append("digits")
    else:
        d = digits
    ra_hours, ra_secs = _parse_ra(ra)
    dec_secs = _parse_dec(dec)
    if from_epoch is None or to_epoch is None:
        raise CelesteKitError("from_epoch and to_epoch are required "
                              "(Julian epoch years; J2000 is 2000), never "
                              "assumed",
                              "to_epoch" if from_epoch is not None
                              else "from_epoch")
    e_from = _dec(from_epoch, "from_epoch")
    e_to = _dec(to_epoch, "to_epoch")
    # t = (Julian epoch year - 2000) / 100. The paper's unit is the
    # Julian century from J2000. It does not state another zero.
    t_from = (e_from - Decimal(2000)) / Decimal(100)
    t_to = (e_to - Decimal(2000)) / Decimal(100)
    outside = e_from < 1000 or e_from > 3000 or e_to < 1000 or e_to > 3000
    ang_from = _p03_angles(t_from)
    ang_to = _p03_angles(t_to)
    ra_rad = float(ra_secs) * math.pi / (12 * 3600)
    dec_rad = float(dec_secs) * math.pi / (180 * 3600)
    r = _vec(ra_rad, dec_rad)
    # r_date = P(t) r_J2000, so r_to = P(t_to) P(t_from)^T r_from.
    moved = _mul(_p_matrix(ang_to), _mul(_transpose(_p_matrix(ang_from)), r))
    ra_out, dec_out = _from_vec(moved)
    # seconds of RA and of arc, for the printed sexagesimal
    ra_sec = (Decimal(repr(ra_out)) * Decimal(12 * 3600) / Decimal(str(math.pi))
              ) % (Decimal(24) * 3600)
    # Decimal(repr) of a float is exact for that float. Quantize.
    ra_q = ra_sec.quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    ra_q = ra_q % (Decimal(24) * 3600)
    dec_sec = Decimal(repr(dec_out)) * Decimal(180 * 3600) / Decimal(str(math.pi))
    dec_q = dec_sec.quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    rh = int(ra_q // 3600)
    rm = int((ra_q % 3600) // 60)
    rs = ra_q % 60
    dsign = "-" if dec_q < 0 else ""
    mag = abs(dec_q)
    dd = int(mag // 3600)
    dm = int((mag % 3600) // 60)
    ds = mag % 60
    out = {"tool": "astro_precess_equatorial",
           "governing": {
               "text": "IAU 2006 Resolution B1",
               "url": ("https://www.iers.org/fileadmin/SharedDocs/"
                       "Publikationen/EN/IERS/resolutions/IAU/"
                       "IAU2006_Resolution_B1.pdf"),
               "paper": ("Capitaine, Wallace & Chapront 2003, A&A 412, "
                         "567, eqs. 37, 38, 40 and 5"),
               "paper_url": "https://syrte.obspm.fr/iau2006/aa03_412_P03.pdf",
           },
           "inputs": {"ra_hours": _q(ra_hours, 9),
                      "dec_deg": _q(dec_secs / Decimal(3600), 9),
                      "from_epoch": str(e_from), "to_epoch": str(e_to)},
           "time": {
               "unit": "Julian century from J2000.0",
               "t_from": str(t_from), "t_to": str(t_to),
               "silent": ("Equations 37-40 do not define a Besselian "
                          "epoch. The year number is the Julian epoch "
                          "year, t = (year - 2000) / 100. No Besselian "
                          "conversion is applied."),
           },
           "p03_arcsec": {"from": ang_from, "to": ang_to},
           "output_epoch": str(e_to),
           "output": {"ra_dms": "%02d:%02d:%s" % (rh, rm, _pad_s(str(rs))),
                      "dec_dms": "%s%02d:%02d:%s" % (dsign, dd, dm,
                                                     _pad_s(str(ds))),
                      "ra_hours": _q(ra_q / Decimal(3600), 9),
                      "dec_deg": _q(dec_q / Decimal(3600), 9)},
           "nutation": ("Equations 37, 38 and 40 are precession. They do "
                        "not state a nutation. None is applied.")}
    if outside:
        out["validity"] = ("P03 states validity over 1000–3000 AD; "
                           "this epoch is outside that span")
    if e_from == e_to:
        out["note"] = ("same_epoch_identity — the two epochs are the "
                       "same Julian epoch, so P(t) P(t)^T is the "
                       "identity")
    out["model"] = _model(
        PRECESS_NAME, PRECESS_VERSION, PRECESS_REF,
        {"equations": "37 equator, 38 ecliptic, 40 zeta/z/theta, 5 rotation",
         "neglected": "nutation — not in eqs. 37-40",
         "trig": "IEEE binary64 rotation, Decimal polynomial coefficients"})
    out["digits"] = {"mode": "HALF_UP", "value": d,
                     "continuous_fields_dp": 9}
    if applied:
        out["applied_defaults"] = applied
    return out


def _poly(coeffs, t, constant=None):
    """coeffs are c1..c5 or, if constant is set, (c0, c1..)."""
    acc = Decimal(0) if constant is None else constant
    p = t
    for c in coeffs:
        acc += c * p
        p *= t
    return acc


def _p03_angles(t):
    """Arcsecond polynomials, equations 37, 38 and 40, as printed."""
    def s(x):
        return format(x, "f")
    return {
        "psi_A": s(_poly(_PSI, t)),
        "omega_A": s(_EPS0 + _poly(_OMEGA, t)),
        "epsilon_0": s(_EPS0),
        "P_A": s(_poly(_P_A, t)),
        "Q_A": s(_poly(_Q_A, t)),
        "zeta_A": s(_ZETA[0] + _poly(_ZETA[1:], t)),
        "z_A": s(_ZED[0] + _poly(_ZED[1:], t)),
        "theta_A": s(_poly(_THETA, t)),
    }


def _arcsec_rad(arcsec):
    return float(arcsec) * math.pi / (180.0 * 3600.0)


def _p_matrix(ang):
    """Eq. 5: P = R3(-z_A) R2(+theta_A) R3(-zeta_A).

    R3 and R2 are the standard right-handed coordinate rotations used
    with that equation in the IERS/SOFA formulation the paper cites:
    R3(phi) = [[c, s, 0], [-s, c, 0], [0, 0, 1]],
    R2(phi) = [[c, 0, -s], [0, 1, 0], [s, 0, c]].
    The paper writes the product and does not reprint the matrix
    entries. Those two matrices are the ones that make P(0) the
    identity, which eq. 40 requires: zeta_A(0) = -z_A(0) and theta_A(0) = 0.
    """
    z = _arcsec_rad(Decimal(ang["z_A"]))
    th = _arcsec_rad(Decimal(ang["theta_A"]))
    ze = _arcsec_rad(Decimal(ang["zeta_A"]))
    return _mm(_r3(-z), _mm(_r2(th), _r3(-ze)))


def _r3(phi):
    c, s = math.cos(phi), math.sin(phi)
    return ((c, s, 0.0), (-s, c, 0.0), (0.0, 0.0, 1.0))


def _r2(phi):
    c, s = math.cos(phi), math.sin(phi)
    return ((c, 0.0, -s), (0.0, 1.0, 0.0), (s, 0.0, c))


def _mm(a, b):
    return tuple(
        tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3))
        for i in range(3))


def _mul(m, v):
    return tuple(sum(m[i][k] * v[k] for k in range(3)) for i in range(3))


def _transpose(m):
    return tuple(tuple(m[j][i] for j in range(3)) for i in range(3))


def _vec(ra, dec):
    return (math.cos(dec) * math.cos(ra),
            math.cos(dec) * math.sin(ra),
            math.sin(dec))


def _from_vec(v):
    x, y, z = v
    n = math.sqrt(x * x + y * y + z * z)
    if n == 0:
        raise CelesteKitError("precession produced a zero vector", "ra")
    x, y, z = x / n, y / n, z / n
    dec = math.asin(max(-1.0, min(1.0, z)))
    ra = math.atan2(y, x)
    if ra < 0:
        ra += 2 * math.pi
    return ra, dec


# ============================ units_freq_wavelength ===================

FREQ_UNITS = {"Hz": 0, "kHz": 3, "MHz": 6, "GHz": 9, "THz": 12}
LEN_UNITS = {"km": 3, "m": 0, "cm": -2, "mm": -3, "um": -6, "µm": -6,
             "nm": -9}
FREQ_ORDER = ("Hz", "kHz", "MHz", "GHz", "THz")
LEN_ORDER = ("km", "m", "cm", "mm", "um", "nm")
C_M_S = Decimal(299792458)
SPANNING = 30              # |adjusted exponent| cap on m and Hz sides


def freq_wavelength(value=None, unit=None, out=None, digits=None):
    applied = []
    if digits is None:
        d = 12
        applied.append("digits")
    else:
        d = digits
    if value is None:
        raise CelesteKitError("value required", "value")
    if unit is None:
        raise CelesteKitError(
            "unit required — one of Hz kHz MHz GHz THz | km m cm mm "
            "um µm nm (exact case); units_convert refuses MHz by name "
            "— that closed-family gap is why this tool exists", "unit")
    if not isinstance(unit, str):
        raise CelesteKitError("unit must be a name from the closed "
                              "table", "unit")
    if unit in FREQ_UNITS:
        family, exp = "frequency", FREQ_UNITS[unit]
    elif unit in LEN_UNITS:
        family, exp = "wavelength", LEN_UNITS[unit]
    else:
        raise CelesteKitError(
            "unit_unknown — %r is not in the closed pair: Hz kHz MHz "
            "GHz THz | km m cm mm um µm nm — case-sensitive (SI units "
            "are: 'Mhz' and 'MHZ' are not 'MHz') and this table is "
            "lambda = c/f, not units_convert" % unit, "unit")
    v = _dec(value, "value")
    if v <= 0:
        raise CelesteKitError(
            ("frequency_range — f must be > 0: zero frequency is DC "
             "and its wavelength is infinite, never a printed number"
             if family == "frequency" else
             "wavelength_range — lambda must be > 0 (no negative "
             "wavelength)"), "value")
    if out is None:
        out = "m" if family == "frequency" else "Hz"
        applied.append("out")
    if not isinstance(out, str):
        raise CelesteKitError("out must be a unit name", "out")
    want = "wavelength" if family == "frequency" else "frequency"
    table = LEN_UNITS if want == "wavelength" else FREQ_UNITS
    if out in FREQ_UNITS if family == "frequency" else out in LEN_UNITS:
        raise CelesteKitError(
            "out_unit_same_family — out %r is a %s unit, the input "
            "family; the answer crosses the pair lambda = c/f "
            "(same-family scaling is units_convert's job)"
            % (out, family), "out")
    if out not in table:
        raise CelesteKitError("out_unit_unknown — out must be one of "
                              "%s" % " ".join(LEN_ORDER
                                              if want == "wavelength"
                                              else FREQ_ORDER), "out")
    with localcontext() as ctx:
        ctx.prec = 60
        if family == "frequency":
            base_hz = v * Decimal(10) ** exp
            base_m = C_M_S / base_hz
        else:
            base_m = v * Decimal(10) ** exp
            base_hz = C_M_S / base_m
        for name, x in (("base", base_m), ("base", base_hz)):
            if abs(x.adjusted()) > SPANNING:
                raise CelesteKitError(
                    "value_out_of_range — beyond about 1e-30..1e30 in "
                    "the pair (m or Hz) the printed table loses digits "
                    "it cannot honour", "value")
        result = (base_m * Decimal(10) ** (-table[out])
                  if want == "wavelength"
                  else base_hz / Decimal(10) ** table[out])
        if result.quantize(Decimal(1).scaleb(-d),
                           rounding=ROUND_HALF_UP) == 0:
            raise CelesteKitError(
                "result_below_digits — the answer is smaller than the "
                "smallest number %d digits can print: raising digits "
                "(or switching out) is the repair, a silent zero is "
                "not an answer" % d, "digits")
        other = {}
        if want == "wavelength":
            for u in LEN_ORDER:
                other[u] = _q(base_m * Decimal(10) ** (-LEN_UNITS[u]), d)
        else:
            for u in FREQ_ORDER:
                other[u] = _q(base_hz / Decimal(10) ** FREQ_UNITS[u], d)
    out_dict = {"tool": "units_freq_wavelength",
                "input": {"value": str(v), "unit": unit,
                          "family": family},
                "constants": {"c_m_per_s": str(C_M_S),
                              "exactness": "c is exact by SI "
                                           "definition (17th CGPM "
                                           "1983) — the pair is "
                                           "arithmetic, not a measured "
                                           "ratio"},
                "result": {"unit": out, "family": want,
                           "value": _q(result, d)},
                "other_units": other,
                "pair": "lambda = c / f — both directions, closed "
                        "tables",
                "model": _model(
                    FREQ_NAME, FREQ_VERSION, FREQ_REF,
                    {"division": "Decimal, local precision 60, "
                                 "HALF_UP at the digits named"}),
                "digits": {"mode": "HALF_UP", "value": d}}
    if applied:
        out_dict["applied_defaults"] = applied
    return out_dict


# ============================ bigear_snr_decode =======================

BIGEAR_MAX_LEN = 200


def _code_interval(ch):
    if ch == " ":
        return "space", 0
    if "1" <= ch <= "9":
        return ch, int(ch)
    if "A" <= ch <= "Z":
        return ch, 10 + (ord(ch) - ord("A"))
    if ch == "0":
        raise CelesteKitError(
            "zero_code_absent — '0' is not a Big Ear code: the "
            "published coding prints an integer value of zero as a "
            "BLANK, digits start at 1 (Ehman, 30th report, step 5)",
            "string")
    if "a" <= ch <= "z":
        raise CelesteKitError(
            "lowercase_code — the published alphabet is UPPER CASE "
            "letters A through Z; a transcript with 'u' is refused, "
            "never folded by guessing", "string")
    raise CelesteKitError("unknown_code — %r is not in the published "
                          "scale (space, 1-9, A-Z)" % ch, "string")


def bigear_decode(string=None):
    if string is None:
        raise CelesteKitError("string required — the printed sequence, "
                              "e.g. 6EQUJ5", "string")
    if not isinstance(string, str):
        raise CelesteKitError("string must be the printout text",
                              "string")
    if string == "":
        raise CelesteKitError("empty_printout — nothing to decode: the "
                              "scale codes one character per 12-second "
                              "row", "string")
    if len(string) > BIGEAR_MAX_LEN:
        raise CelesteKitError("printout_too_long — %d characters, cap "
                              "%d (a printout row window)"
                              % (len(string), BIGEAR_MAX_LEN), "string")
    digits = []
    for i, ch in enumerate(string):
        code, lo = _code_interval(ch)
        digits.append({"index": i, "char": code,
                       "snr_truncated": lo,
                       "interval": {"lo": str(lo), "hi": str(lo + 1),
                                    "closed_form": "[%d,%d)"
                                                   % (lo, lo + 1)},
                       "best_estimate": _q(Decimal(lo) + Decimal("0.5"),
                                           1)})
    peak_lo = max(e["snr_truncated"] for e in digits)
    peak_chars = [{"index": e["index"], "char": e["char"]}
                  for e in digits if e["snr_truncated"] == peak_lo]
    rows = len(string)
    out = {"tool": "bigear_snr_decode",
           "input": {"string": string, "rows": rows},
           "scale": {"mapping": "space = [0,1) | '1'-'9' = 1..9 | "
                                "'A'-'Z' = 10..35 (integer truncation "
                                "of SNR)",
                     "code_formula": "letter code = ord(ch) - "
                                     "ord('A') + 10"},
           "digits": digits,
           "best_estimate_sequence": " ".join(
               e["best_estimate"] for e in digits),
           "peak": {"chars": peak_chars,
                    "interval": "[%d,%d)" % (peak_lo, peak_lo + 1),
                    "best_estimate": _q(Decimal(peak_lo) +
                                        Decimal("0.5"), 1),
                    "truncation_bar": "+/- 0.5 (the fraction is "
                                      "discarded by the printout — "
                                      "Ehman's own estimate rule)",
                    "system_noise_note": "the system noise itself adds "
                                         "1.0 at the 1-sigma level "
                                         "(2.0 at 95.44%) — the "
                                         "printed bars are truncation, "
                                         "not radiometry"},
           "cadence": {"seconds_per_row": "12",
                       "integration_s": "10",
                       "processing_s": "~2",
                       "duration_nominal_s": str(rows * 12),
                       "first_to_last_s": str((rows - 1) * 12),
                       "note": "the published 72 s for 6EQUJ5 = 6 rows "
                               "x 12 s (Ehman); the 37 s HPBW on the "
                               "same page is NOT the duration"},
           "published_variants": {
               "peak_snr": [
                   {"value": "30.5 +/- 0.5",
                    "who": "Ehman, Big Ear 30th report — '30.5 +/- 0.5 "
                           "times stronger than the background noise'",
                    "source": "https://www.bigear.org/Wow30th/"
                              "wow30th.htm"},
                   {"value": "30.1 +/- 0.4",
                    "who": "Mendez 2025 recalibration",
                    "source": "https://arxiv.org/abs/2508.10657"},
                   {"value": "between 30 and 31",
                    "who": "Wikipedia, Wow! signal",
                    "source": "https://en.wikipedia.org/wiki/"
                              "Wow%21_signal"},
                   {"value": "30 sigma",
                    "who": "Kraus",
                    "source": "https://technosearch.seti.org/wp-"
                              "content/uploads/2018/09/WOW%20official."
                              "pdf"}],
               "ambient_noise_10": "ABSENT — no published source for "
                                   "a 'background noise of 10': the "
                                   "metric is normalized to 1 sigma by "
                                   "construction (the baseline is "
                                   "subtracted); the nearest published "
                                   "'10's are the 10 kHz channel width "
                                   "and the 10 s integration",
               "rule": "every variant above is CITED with its own "
                       "source; the tool renders the interval the "
                       "printout itself encodes and never averages a "
                       "disagreement into one number"},
           "not_a_message": "the sequence is an intensity coding, not "
                            "an encoded message (published reading of "
                            "the same page)"}
    out["scale"].update(_model(BIGEAR_NAME, BIGEAR_VERSION, BIGEAR_REF))
    return out
