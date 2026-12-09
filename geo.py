"""Bundle 28 lot 7 — GEO. Great-circle distance and geohash.

Bowditch, American Practical Navigator, 2019, Volume I, section 1208
(NGA Pub. No. 9): "There are many formulae appropriate for great circle
solutions." The worked example prints the spherical cosine

    cos D = (sin L1)(sin L2) + (cos L1)(cos L2)(cos DLo)

and "D = 78.23° = 4,693.8 nm". 78.23 × 60 = 4,693.8, so the nautical
mile in that example is one sixtieth of a degree.

"If crossing the equator, make L2 negative."

Section 1208 does not state a metre radius and does not state a
statute mile. Those units, when offered, cite another table of the
same publication or are omitted. The old radius 6_371_008.8 m is used
only for the metre/km figures, which §1208 does not give.
"""
import math
from decimal import Decimal, ROUND_HALF_UP

# Bowditch 2019 §1208 worked example: degrees × 60 = nautical miles.
NM_PER_DEGREE = Decimal(60)
# Not stated by §1208. Kept only so a caller can see the old sphere
# figure, and the response says the chapter does not govern it.
EARTH_RADIUS_M = 6_371_008.8
# Volume II (NGA Pub. No. 9, 2024 edition, opened), Table 9:
# "1 nautical mile = 1.15077945 statute miles".
# Section 1208 does not state this factor.
STATUTE_PER_NM = Decimal("1.15077945")
# Volume II Table 8: "1 meter = 39.370079 inches", "1 foot = 12 inches".
# Table 12's horizon formula uses 6076.1 feet per nautical mile.
# Section 1208 does not state a metre.
FT_PER_NM = Decimal("6076.1")
IN_PER_M = Decimal("39.370079")
IN_PER_FT = Decimal(12)
_B32 = "0123456789bcdefghjkmnpqrstuvwxyz"   # geohash alphabet (no a,i,l,o)


def _pt(v, what):
    if not isinstance(v, dict):
        raise ValueError("%s must be {lat, lon}" % what)
    lat, lon = float(v["lat"]), float(v["lon"])
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("%s out of range (-90..90, -180..180)" % what)
    return lat, lon


def _nm_units(nm, metres_sphere):
    """nm is the §1208 distance. metres_sphere is the old sphere figure.

    Section 1208 does not state a radius or a statute mile. Those
    figures are offered only with the sentence that says so.
    """
    q = Decimal("0.001")
    statute = (nm * STATUTE_PER_NM).quantize(q, rounding=ROUND_HALF_UP)
    return {
        "nautical_miles": str(nm.quantize(q, rounding=ROUND_HALF_UP)),
        "central_angle_deg": str((nm / NM_PER_DEGREE).quantize(
            Decimal("0.000001"), rounding=ROUND_HALF_UP)),
        "statute_miles": str(statute),
        "meters": round(metres_sphere, 1),
        "km": round(metres_sphere / 1000.0, 3),
        "units": {
            "nautical_miles": (
                "Bowditch 2019 §1208: D in degrees × 60 = nautical "
                "miles. The figure follows that formula and may differ "
                "from the printed figures by rounding, which the "
                "section states."),
            "statute_miles": (
                "Not stated by §1208. Bowditch Volume II Table 9 "
                "(2024 edition of the same Pub. No. 9): \"1 nautical "
                "mile = 1.15077945 statute miles\"."),
            "meters": (
                "Not stated by §1208. The metre and km figures use the "
                "sphere radius 6371008.8 m, which this chapter does not "
                "give. They are not the Bowditch distance."),
            "km": (
                "Same unstated radius as meters, divided by 1000. "
                "§1208 does not govern it."),
        },
    }


def _hav_m(la1, lo1, la2, lo2):
    """Metre distance on the radius §1208 does not state. The angle is
    the haversine; §1208 says many formulae are appropriate, and this
    angle matches the spherical cosine. The radius is not the text."""
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) \
        * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, h)))


def geo_distance(a, b=None, route=None):
    """Two modes: point-to-point, or a closed route (sum of successive
    great-circle legs, order preserved — a route is not a set).

    Distance is the spherical cosine of Bowditch 2019 §1208, in
    nautical miles at 60 per degree. Section 1208: "There are many
    formulae appropriate for great circle solutions." The worked
    formula is the one applied. Refraction is not mentioned in §1208;
    none is applied.
    """
    cite = {
        "text": "Bowditch, American Practical Navigator, 2019, Volume I, §1208",
        "formula": "cos D = (sin L1)(sin L2) + (cos L1)(cos L2)(cos DLo)",
        "sign": "If crossing the equator, make L2 negative",
        "nautical_mile": "D in degrees × 60, as 78.23° = 4,693.8 nm",
        "refraction": ("§1208 does not mention refraction. None is "
                       "applied."),
    }
    if route:
        pts = [_pt(p, "route[%d]" % i) for i, p in enumerate(route)]
        if len(pts) < 2:
            raise ValueError("route needs >= 2 points")
        total = Decimal(0)
        metres = 0.0
        legs = []
        legs_m = []
        for (la1, lo1), (la2, lo2) in zip(pts, pts[1:]):
            nm = _bowditch_nm(la1, lo1, la2, lo2)
            legs.append(str(nm.quantize(Decimal("0.001"),
                                        rounding=ROUND_HALF_UP)))
            total += nm
            leg_m = _hav_m(la1, lo1, la2, lo2)
            legs_m.append(round(leg_m, 1))
            metres += leg_m
        out = {"mode": "route", "legs_nautical_miles": legs,
               "legs_m": legs_m, "total_m": round(metres, 1),
               "points": len(pts), "governing": cite}
        out.update(_nm_units(total, metres))
        return out
    if not b:
        raise ValueError("give b (point) or route (list)")
    la1, lo1 = _pt(a, "a")
    la2, lo2 = _pt(b, "b")
    nm = _bowditch_nm(la1, lo1, la2, lo2)
    out = {"mode": "pair", "governing": cite, "model": "spherical cosine",
           "radius_m_not_in_section_1208": EARTH_RADIUS_M}
    out.update(_nm_units(nm, _hav_m(la1, lo1, la2, lo2)))
    return out


def _bowditch_nm(la1, lo1, la2, lo2):
    """Spherical cosine, Bowditch 2019 §1208 Example 1 and Example 2.

    Same side of the equator: both latitudes enter as positive
    magnitudes (Example 1 uses sin 22° and sin 20° for two south
    latitudes). Crossing the equator: L2 is made negative
    (Example 2: sin 28° and sin -24°).
    DLo is the absolute difference of longitude, folded into 0..180
    because cos is even and cos(360° - x) = cos x.
    """
    dlo = abs(lo2 - lo1) % 360.0
    if dlo > 180.0:
        dlo = 360.0 - dlo
    L1 = abs(la1)
    L2 = abs(la2)
    if (la1 > 0 and la2 < 0) or (la1 < 0 and la2 > 0):
        L2 = -L2
    r1, r2, rd = math.radians(L1), math.radians(L2), math.radians(dlo)
    cos_d = (math.sin(r1) * math.sin(r2)
             + math.cos(r1) * math.cos(r2) * math.cos(rd))
    cos_d = max(-1.0, min(1.0, cos_d))
    deg = Decimal(repr(math.degrees(math.acos(cos_d))))
    return deg * NM_PER_DEGREE


def _geohash_encode(lat, lon, precision):
    lats = [-90.0, 90.0]
    lons = [-180.0, 180.0]
    even = True
    bits, ch, out = 0, 0, []
    while len(out) < precision:
        if even:
            mid = (lons[0] + lons[1]) / 2
            if lon >= mid:
                ch |= 1 << (4 - bits)
                lons[0] = mid
            else:
                lons[1] = mid
        else:
            mid = (lats[0] + lats[1]) / 2
            if lat >= mid:
                ch |= 1 << (4 - bits)
                lats[0] = mid
            else:
                lats[1] = mid
        even = not even
        bits += 1
        if bits == 5:
            out.append(_B32[ch])
            bits, ch = 0, 0
    return "".join(out), lats, lons


def geo_geohash(lat=None, lon=None, geohash=None, precision=6):
    p = int(precision)
    if not 1 <= p <= 12:
        raise ValueError("precision must be 1..12")
    if geohash:
        g = str(geohash).strip().lower()
        bad = [c for c in g if c not in _B32]
        if bad:
            raise ValueError("invalid geohash chars: %s (alphabet has no "
                             "a i l o)" % "".join(sorted(set(bad))))
        # decode to centre + error box
        lats = [-90.0, 90.0]
        lons = [-180.0, 180.0]
        even = True
        for c in g:
            v = _B32.index(c)
            for bit in (16, 8, 4, 2, 1):
                mid = (lons[0] + lons[1]) / 2 if even \
                    else (lats[0] + lats[1]) / 2
                on = bool(v & bit)
                if even:
                    lons = [mid, lons[1]] if on else [lons[0], mid]
                else:
                    lats = [mid, lats[1]] if on else [lats[0], mid]
                even = not even
        cl = (lats[0] + lats[1]) / 2
        co = (lons[0] + lons[1]) / 2
        return {"geohash": g, "lat": round(cl, 6), "lon": round(co, 6),
                "box": {"lat": [round(lats[0], 6), round(lats[1], 6)],
                        "lon": [round(lons[0], 6), round(lons[1], 6)]},
                "precision": len(g)}
    la, lo = _pt({"lat": lat, "lon": lon}, "point")
    g, blats, blons = _geohash_encode(la, lo, p)
    return {"geohash": g, "precision": p,
            "box": {"lat": [round(blats[0], 6), round(blats[1], 6)],
                    "lon": [round(blons[0], 6), round(blons[1], 6)]}}
