"""ttutckit — bundle 159 (registre Host, recu bc9e1f2e, ADMIS 27-11).

utc_tt_offset_named_table : TAI-UTC et TT-UTC a un instant UTC, depuis
la table FERMEE et DATEE USNO tai-utc.dat (41 rangees, 1961-1971 en
regime lineaire « base + (MJD-ref) x rate », 1972+ en secondes entieres).
La CONDITION SIGNEE de l'owner est structurelle ici : chaque reponse
PORTE sa vintage (source, sha256 du blob, date d'extraction, nb de
rangees) — sans vintage nommee, la porte n'emet pas.

Golds traces MAIN 29-11 depuis le fichier (7.0540020 pour 1969-01-01,
etc.). L'ecart avec le gold du proposeur (« 7.57531125 » pour 1969, non
rejouable a une date propre depuis la ligne USNO) est consigne au
registre : c'est la raison d'etre du re-trace maison.

TT = TAI + 32.184 est la definition retroactive (adoptee en 1977) — la
porte le NOMME pour les dates anterieures, ne le cache pas. La seconde
intercalaire 23:59:60 n'existe que les 26 soirs ou elle a etemise ;
2015-12-31 etait ANNULEE (Bulletin C 49) — refusee par nom.
"""
from decimal import Decimal as D

DATA = {"rows": [["1961 JAN 1", 37300, "1.4228180", "37300", "0.001296"], ["1961 AUG 1", 37512, "1.3728180", "37300", "0.001296"], ["1962 JAN 1", 37665, "1.8458580", "37665", "0.0011232"], ["1963 NOV 1", 38334, "1.9458580", "37665", "0.0011232"], ["1964 JAN 1", 38395, "3.2401300", "38761", "0.001296"], ["1964 APR 1", 38486, "3.3401300", "38761", "0.001296"], ["1964 SEP 1", 38639, "3.4401300", "38761", "0.001296"], ["1965 JAN 1", 38761, "3.5401300", "38761", "0.001296"], ["1965 MAR 1", 38820, "3.6401300", "38761", "0.001296"], ["1965 JUL 1", 38942, "3.7401300", "38761", "0.001296"], ["1965 SEP 1", 39004, "3.8401300", "38761", "0.001296"], ["1966 JAN 1", 39126, "4.3131700", "39126", "0.002592"], ["1968 FEB 1", 39887, "4.2131700", "39126", "0.002592"], ["1972 JAN 1", 41317, "10.0", "41317", "0.0"], ["1972 JUL 1", 41499, "11.0", "41317", "0.0"], ["1973 JAN 1", 41683, "12.0", "41317", "0.0"], ["1974 JAN 1", 42048, "13.0", "41317", "0.0"], ["1975 JAN 1", 42413, "14.0", "41317", "0.0"], ["1976 JAN 1", 42778, "15.0", "41317", "0.0"], ["1977 JAN 1", 43144, "16.0", "41317", "0.0"], ["1978 JAN 1", 43509, "17.0", "41317", "0.0"], ["1979 JAN 1", 43874, "18.0", "41317", "0.0"], ["1980 JAN 1", 44239, "19.0", "41317", "0.0"], ["1981 JUL 1", 44786, "20.0", "41317", "0.0"], ["1982 JUL 1", 45151, "21.0", "41317", "0.0"], ["1983 JUL 1", 45516, "22.0", "41317", "0.0"], ["1985 JUL 1", 46247, "23.0", "41317", "0.0"], ["1988 JAN 1", 47161, "24.0", "41317", "0.0"], ["1990 JAN 1", 47892, "25.0", "41317", "0.0"], ["1991 JAN 1", 48257, "26.0", "41317", "0.0"], ["1992 JUL 1", 48804, "27.0", "41317", "0.0"], ["1993 JUL 1", 49169, "28.0", "41317", "0.0"], ["1994 JUL 1", 49534, "29.0", "41317", "0.0"], ["1996 JAN 1", 50083, "30.0", "41317", "0.0"], ["1997 JUL 1", 50630, "31.0", "41317", "0.0"], ["1999 JAN 1", 51179, "32.0", "41317", "0.0"], ["2006 JAN 1", 53736, "33.0", "41317", "0.0"], ["2009 JAN 1", 54832, "34.0", "41317", "0.0"], ["2012 JUL 1", 56109, "35.0", "41317", "0.0"], ["2015 JUL 1", 57204, "36.0", "41317", "0.0"], ["2017 JAN 1", 57754, "37.0", "41317", "0.0"]], "n_rows": 41, "sha256": "3524e1ae34d67e858873a89e59983bbc5bd100221da898e796c1b36036a310c3"}

EPOCH_MJD = 1858
TAI_TT = D("32.184")
FIRST_MJD = DATA["rows"][0][1]          # 1961 JAN 1
LAST_ROW = DATA["rows"][-1]             # 2017 JAN 1


class TTError(Exception):
    def __init__(self, msg, field):
        super().__init__(msg)
        self.msg, self.field = msg, field


_LEAP_EVES = None


def _leap_eves():
    """dates des soirs a 23:59:60 = la veille de chaque rangee 1972+,
    sauf le saut initial 1972 JAN 1 (redefinition, pas une seconde)."""
    global _LEAP_EVES
    if _LEAP_EVES is None:
        import datetime
        _LEAP_EVES = {}
        for r in DATA["rows"]:
            if r[1] < 41317 or r[0] == "1972 JAN 1":
                continue
            y, mo, d = r[0].split()
            MON = {"JAN":1,"FEB":2,"MAR":3,"APR":4,"MAY":5,"JUN":6,"JUL":7,"AUG":8,"SEP":9,"OCT":10,"NOV":11,"DEC":12}
            day = datetime.date(int(y), MON[mo], int(d))
            _LEAP_EVES[(day - datetime.timedelta(days=1)).isoformat()] = r
    return _LEAP_EVES


def inserted_leap_utc_date(year, month, day, hour, minute, offset):
    """RFC 3339 §5.7–§5.8. Second 60 is the leap second only when the
    UTC instant (local minus the zone offset) is 23:59:60 on a day
    that has an inserted leap second. Returns that UTC date, or None.
    A missing offset is not a zone, so it is not that instant."""
    import datetime
    if not offset:
        return None
    if offset in ("Z", "z"):
        off_min = 0
    else:
        sign = 1 if offset[0] == "+" else -1
        body = offset[1:].replace(":", "")
        if len(body) != 4 or not body.isdigit():
            return None
        oh, om = int(body[:2]), int(body[2:])
        if oh > 23 or om > 59:
            return None
        off_min = sign * (oh * 60 + om)
    try:
        local = datetime.datetime(int(year), int(month), int(day),
                                  int(hour), int(minute))
    except (TypeError, ValueError):
        return None
    utc = local - datetime.timedelta(minutes=off_min)
    if (utc.hour, utc.minute) != (23, 59):
        return None
    key = utc.date().isoformat()
    if key not in _leap_eves():
        return None
    return key


def offsets(utc):
    import datetime
    s = str(utc or "").strip()
    if len(s) < 10:
        raise TTError("utc must be YYYY-MM-DD or an ISO instant", "utc")
    datepart, timepart = s[:10], s[10:]
    if timepart:
        timepart = timepart.lstrip("T").rstrip("Zz")
    try:
        y, m, d = (int(x) for x in datepart.split("-"))
        day = datetime.date(y, m, d)
    except Exception:
        raise TTError("utc date part is not a real calendar date: %r"
                      % (datepart,), "utc")
    leap_now = False
    if timepart:
        bits = timepart.split(":")
        if len(bits) == 2:
            bits = bits + ["00"]
        if len(bits) != 3:
            raise TTError("time part must be HH:MM or HH:MM:SS", "utc")
        try:
            hh, mm, ss = (int(b) for b in bits)
        except Exception:
            raise TTError("time part is not numeric: %r" % (timepart,),
                          "utc")
        if ss == 60:
            # F12 (audit Cursor 04-12): 23:59:60 est la SEULE forme
            # d'un second de rattrapage UTC. Un :60 a midi etait
            # avale; la bascule ne deplace pas le jour calendrier.
            if hh != 23 or mm != 59:
                raise TTError(
                    "a leap second is inserted at 23:59:60 UTC only — "
                    "%02d:%02d:%02d is not a real insertion" % (hh, mm, ss),
                    "utc")
            eve = _leap_eves()
            key = day.isoformat()
            if key in eve:
                leap_now = True
            else:
                raise TTError(
                    "no leap second was issued on %s — the 23:59:60 of "
                    "this evening did not exist (the table's %s rows are "
                    "the only leap-second evenings since 1972; 2015-12-31 "
                    "for instance was announced then WITHDRAWN by IERS "
                    "Bulletin C 49)" % (s[:10], str(len(_leap_eves()))), "utc")
        elif ss > 60 or hh > 23 or mm > 59:
            raise TTError("time part out of range: %r" % (timepart,),
                          "utc")
    mjd = day.toordinal() - datetime.date(EPOCH_MJD, 11, 17).toordinal()
    if mjd < FIRST_MJD:
        raise TTError("before coverage: UTC itself (with TAI offsets) "
                      "begins 1961-01-01 in this table — earlier dates "
                      "are a different question (UT2/ET), not a number "
                      "to guess", "utc")
    cur = None
    prev = None
    for r in DATA["rows"]:
        if r[1] <= mjd:
            prev, cur = cur, r
        else:
            break
    v = D(cur[2]) + D(mjd - int(cur[3])) * D(cur[4])
    v = v.normalize() if cur[4] == "0.0" else v
    if cur[4] != "0.0":
        vs = format(v, "f")
    else:
        vs = str(D(cur[2]))
    tt = (v + TAI_TT)
    out = {"utc": s, "mjd": mjd, "tai_utc": vs,
           "tt_utc": format(tt, "f"), "row": cur[0]}
    if cur[4] != "0.0":
        out["regime"] = "linear-drift"
    if leap_now:
        out["leap_second"] = "in_progress"
    if mjd >= LAST_ROW[1]:
        out["last_row"] = LAST_ROW[0]
        out["note"] = ("37 since 2017-01-01; no leap second issued since; "
                       "CGPM 2026 resolution: leap seconds abolished "
                       "effective 2027-05-20 — the value continues, and "
                       "this door says so instead of pretending to foresee")
    if mjd < 43000:
        out["tt_note"] = ("TT was defined in 1977; TT = TAI + 32.184 is "
                          "the retroactive definition (IAU), named here, "
                          "not assumed silent")
    out["vintage"] = {"source": "USNO tai-utc.dat",
                      "sha256": DATA["sha256"],
                      "retrieved": "2026-11-29",
                      "n_rows": DATA["n_rows"]}
    return out
