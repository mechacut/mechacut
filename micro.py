"""Bundle 17 — daily micro-organs, all free (TOOLS-50 #53, #39, #26, #27).

Four chores an agent does every day and does by guessing: fixing mojibake,
saying durations and bytes like a human, escaping strings per dialect, and
comparing text after Unicode normalization. All closed: pinned tables,
documented rules, no heuristics that change with the wind.

Same request -> same bytes. No LLM, no network, no state.
"""
import base64
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
import unicodedata

__all__ = ["MicroError", "text_decode", "num_human", "text_escape",
           "text_normalize", "json_map", "semver_parse", "semver_sort",
           "text_sanitize", "file_identify", "text_punycode"]


class MicroError(Exception):
    pass


# ------------------------------------------------------------- text/decode
# Mojibake = UTF-8 bytes displayed as Latin-1/CP1252. Detection is a closed
# loop: encode back to latin-1, re-decode as UTF-8; keep the repair only
# when it changes the text AND introduces no replacement char.
_FRENCH = ("Ã©", "Ã¨", "Ã ", "Ã»", "Ã¢", "Ã®", "Ã´", "Ã¹", "Å", "â")


def text_decode(text, target="utf-8"):
    if not isinstance(text, str):
        raise MicroError("text must be a string")
    if target not in ("utf-8",):
        raise MicroError("target must be utf-8 (closed set for now)")
    repairs = 0

    def _fix(m):
        nonlocal repairs
        bad = m.group(0)
        good = None
        # Latin-1 first (the C3/C2 accent sequences); CP1252 covers the
        # 0x80-0x9F punctuation bytes Latin-1 cannot encode — the
        # en/em-dash and smart-quote mojibake round-trips only in CP1252.
        for enc in ("latin-1", "cp1252"):
            try:
                good = bad.encode(enc).decode("utf-8")
                break
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
        if good is not None and good != bad and "\ufffd" not in good:
            repairs += 1
            return good
        return bad

    fixed = re.sub(
        r"[\u00c2-\u00f4][\u0080-\u00bf]+"
        r"|[\u00c2-\u00f3][\u0080-\u00bf]"
        r"|\u00e2\u20ac[\u201a\u201e\u2018\u2019\u201c\u201d\u2022\u2013"
        r"\u2014\u2020\u2021\u2026\u2030\u2039\u203a\u0160\u0161\u017d"
        r"\u017e\u0178\u0152\u0153\u0192\u02c6\u02dc\u2122\u00a0-\u00bf]"
        r"|\u00c3[\u0080-\u00bf]"
        r"|\u00c2[\u0080-\u00bf]"
        r"|\u00e2\u201a\u00ac"
        r"|\u00ef\u00bb\u00bf", _fix, text)
    markers = sum(1 for m in _FRENCH if m in text)
    return {"text": fixed, "repaired": repairs > 0, "repairs": repairs,
            "suspect": repairs > 0 or markers > 1,
            "suspicious_markers": markers if repairs == 0 else 0}


# --------------------------------------------------------------- num/human
# IEC 80000-13 (§ 1-5): binary multiples are KiB/MiB/GiB... (×2**10 each),
# SI decimal multiples are kB/MB/GB... (×10**3). The tool names the RIGHT
# prefix for each base (style="binary" is the default, style="decimal" the
# SI reading); the byte count itself stays an exact integer.
_UNITS = (("B", 1), ("KiB", 1024), ("MiB", 1024 ** 2),
          ("GiB", 1024 ** 3), ("TiB", 1024 ** 4), ("PiB", 1024 ** 5))
_DEC = (("B", 1), ("kB", 10 ** 3), ("MB", 10 ** 6), ("GB", 10 ** 9),
        ("TB", 10 ** 12))


def _exact_dec_str(num, den):
    """Exact terminating-decimal string for num/den. Bytes bases are powers
    of 2 (binary) or powers of 10 (SI), so the denominator is 2^a·5^b and the
    quotient always terminates — render it at FULL precision, never float,
    never a cut (caselists v2.1 judges `value` by exact rational equality)."""
    from fractions import Fraction
    f = Fraction(num, den)
    sign = "-" if f.numerator < 0 else ""
    n, d = abs(f.numerator), f.denominator
    a = b = 0
    t = d
    while t % 2 == 0:
        t //= 2
        a += 1
    while t % 5 == 0:
        t //= 5
        b += 1
    if t != 1:  # non-terminating (cannot happen for these bases) — fall back
        return "%s%d/%d" % (sign, n, d)
    places = max(a, b)
    scaled = n * (10 ** places) // d
    s = str(scaled)
    if places == 0:
        return sign + s
    s = s.zfill(places + 1)
    return sign + s[:-places] + "." + s[-places:]


def num_human(value, kind, style=None):
    try:
        n = Decimal(str(value).strip())
    except (TypeError, ValueError, InvalidOperation):
        raise MicroError("value must be numeric")
    if not n.is_finite():
        raise MicroError("value must be finite — NaN/Infinity refused: %r"
                         % str(value))
    if n == 0:
        n = Decimal(0)  # zero exponent is irrelevant and always valid
    # Bound size before int() or fixed-point output. Numeric domain texts do
    # not give maxima for these renderers; 10^40 and 1000 coefficient digits
    # are tool-owned safety limits, not source-published domain limits.
    if n != 0 and (n.adjusted() > 40 or n.adjusted() < -40 or
                   len(n.as_tuple().digits) > 1000):
        raise MicroError("value magnitude out of range — the source is silent "
                         "on numeric magnitude bounds; this tool's own safety "
                         "bounds are 10^40 and 1000 coefficient digits; "
                         "got value=%r" % str(value))
    if kind == "duration":
        if n != n.to_integral_value():
            raise MicroError(
                "duration counts whole seconds — %r has a fraction; "
                "truncate it explicitly, the tool will not do it for "
                "you" % value)
        secs = int(n)
        sign = "-" if secs < 0 else ""
        secs = abs(secs)
        d, rem = divmod(secs, 86400)
        h, rem = divmod(rem, 3600)
        m, s = divmod(rem, 60)
        parts = ([f"{d}d"] if d else []) + ([f"{h}h"] if h or d else []) \
            + ([f"{m}m"] if m or h or d else []) + [f"{s}s"]
        return {"human": sign + " ".join(parts), "kind": kind,
                "total_seconds": int(n)}
    if kind == "bytes":
        # A byte count must stay EXACT: float() collapses 2**53+1 back onto
        # 2**53 (both render "8 PiB", same sha256). Count on the integer and
        # refuse the collapsed range instead of rounding two sizes together.
        if n != n.to_integral_value():
            raise MicroError(
                "bytes wants a whole count, got a fraction: %r" % value)
        count = int(n)
        # P5 (7434549612): no 2**53 cap — the 10**40 magnitude bound above is
        # the only limit. A byte count stays an exact integer the whole way.
        binary = style != "decimal"
        table = _UNITS if binary else _DEC
        neg = count < 0
        ac = abs(count)
        unit, size = table[0]
        for u, s in table:
            if ac >= s:
                unit, size = u, s
        q = Decimal(ac) / Decimal(size)
        # P5 (7434549612 + caselists v2.1): `unit` is the largest prefix with
        # |count/base**n| >= 1 (NO carry roll — a value just below a power of
        # the base stays in its unit, and its exact quotient stays intact).
        # `human` quantizes to 2dp (ROUND_HALF_UP, never "%.2f" % Decimal
        # which reads 1.005 -> 1.00); `value` is the EXACT quotient
        # count/(base**n) at full precision, never float, never a 2dp cut.
        qr = q.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        sign = "-" if neg else ""
        if qr == qr.to_integral_value():
            human = sign + "%d %s" % (int(qr), unit)
        else:
            human = sign + "%s %s" % (qr, unit)
        return {"human": human, "kind": kind, "unit": unit,
                "value": ("-" if neg else "") + _exact_dec_str(ac, size),
                "base": "1024" if binary else "1000"}
    if kind == "roman":
        if n != n.to_integral_value():
            raise MicroError("roman needs an integer 1..3999 — %r is a "
                             "fraction, and II is not a Roman number" % value)
        i = int(n)
        if not 1 <= i <= 3999:
            raise MicroError("roman needs an integer 1..3999")
        out = ""
        for sym, val in (("M", 1000), ("CM", 900), ("D", 500),
                         ("CD", 400), ("C", 100), ("XC", 90), ("L", 50),
                         ("XL", 40), ("X", 10), ("IX", 9), ("V", 5),
                         ("IV", 4), ("I", 1)):
            while i >= val:
                out += sym
                i -= val
        return {"human": out, "kind": kind}
    if kind == "ordinal":
        if n != n.to_integral_value():
            raise MicroError("ordinal needs an integer — %r is a fraction, "
                             "and 1.5 has no English ordinal" % value)
        i = int(n)
        suf = ("th" if 11 <= abs(i) % 100 <= 13
               else {1: "st", 2: "nd", 3: "rd"}.get(abs(i) % 10, "th"))
        return {"human": "%d%s" % (i, suf), "kind": kind}
    raise MicroError("kind must be duration|bytes|roman|ordinal")


# -------------------------------------------------------------- text/escape
_DIALECTS = ("html", "sql", "shell", "csv", "json", "url")


def _esc_sql(v):
    return v.replace("\\", "\\\\").replace("'", "''")


def _esc_shell(v):
    safe = re.match(r"^[\w@%+=:,./-]+$", v)
    if safe and v:
        return v
    return "'" + v.replace("'", "'\\''") + "'"


def _esc_csv(v):
    if any(c in v for c in ',"\n\r'):
        return '"' + v.replace('"', '""') + '"'
    return v


def _esc_url(v):
    out = []
    for ch in unicodedata.normalize("NFC", v):
        # C (audit Cursor 04-12): le gate d'INJECTION ne peut laisser
        # passer aucun reserve RFC 3986 — & = ? # sont justement ce
        # qu'un query string doit coder. isalnum() est Unicode (e
        # accentue « sur ») : seul l'ASCII alnum est sur, tout le
        # reste part en octets percent-encoded.
        if ch.isascii() and (ch.isalnum() or ch in "-._~"):
            out.append(ch)
        else:
            out += ["%%%02X" % b for b in ch.encode("utf-8")]
    return "".join(out)


_ESCAPERS = {
    "html": lambda v: (v.replace("&", "&amp;").replace("<", "&lt;")
                       .replace(">", "&gt;").replace('"', "&quot;")
                       .replace("'", "&#39;")),
    "sql": _esc_sql,
    "shell": _esc_shell,
    "csv": _esc_csv,
    "json": lambda v: __import__("json").dumps(v)[1:-1],
    "url": _esc_url,
}


def text_escape(value, dialects):
    if not isinstance(value, str):
        raise MicroError("value must be a string")
    if not isinstance(dialects, list) or not dialects:
        raise MicroError("dialects must be a non-empty array of: %s"
                         % ", ".join(_DIALECTS))
    bad = [d for d in dialects if d not in _DIALECTS]
    if bad:
        raise MicroError("unknown dialect(s) %s; allowed: %s"
                         % (", ".join(map(repr, bad)),
                            ", ".join(_DIALECTS)))
    out = {}
    for d in dict.fromkeys(dialects):        # dedupe, keep order
        out[d] = _ESCAPERS[d](value)
    return {"escaped": out, "dialects": list(out)}


# ----------------------------------------------------------- text/normalize
_FORMS = ("NFC", "NFD", "NFKC", "NFKD")


def text_normalize(text, form="NFC", strip_accents=False,
                   casefold=False, collapse_ws=False, fullwidth=False):
    if not isinstance(text, str):
        raise MicroError("text must be a string")
    if form not in _FORMS:
        raise MicroError("form must be one of: %s" % ", ".join(_FORMS))
    out = unicodedata.normalize(form, text)
    if strip_accents:
        out = "".join(c for c in unicodedata.normalize("NFD", out)
                      if not unicodedata.combining(c))
    if fullwidth:
        buf = []
        for c in out:
            code = ord(c)
            if code == 0x3000:
                buf.append(" ")
            elif 0xFF01 <= code <= 0xFF5E:
                buf.append(chr(code - 0xFEE0))
            else:
                buf.append(c)
        out = "".join(buf)
    if casefold:
        out = out.casefold()
    if collapse_ws:
        out = re.sub(r"\s+", " ", out).strip()
    return {"text": out, "form": form,
            "changed": out != text,
            "codepoints": len(out)}


_JSON_MAP_OPS = ("lower", "upper", "strip", "title", "slug", "kebab",
                 "snake", "camel", "round", "int", "str", "trunc")
_WORD_RX = __import__("re").compile(
    r"[A-Z]+(?![a-z])|[A-Z][a-z]+|[a-z0-9]+")


def _words(v):
    return _WORD_RX.findall(str(v))


def json_map(items, ops):
    """Closed element-wise transforms over a flat JSON array: NO ML, NO
    regex invention — a 12-op alphabet, applied in order. The missing
    half of reshape for lists of scalars."""
    if not isinstance(items, list) or not 1 <= len(items) <= 5000:
        raise MicroError("items: list of 1..5000 values")
    if not isinstance(ops, list) or not 1 <= len(ops) <= 20:
        raise MicroError("ops: list of 1..20 {op, places?}")
    for o in ops:
        if not isinstance(o, dict) or o.get("op") not in _JSON_MAP_OPS:
            raise MicroError("op must be one of: %s"
                             % ", ".join(_JSON_MAP_OPS))
    D = __import__("decimal")
    out = []
    for it in items:
        cur = it
        for o in ops:
            op = o["op"]
            if op == "round":
                q = D.Decimal(str(cur)).quantize(
                    D.Decimal(1).scaleb(-int(o.get("places", 2))),
                    rounding=D.ROUND_HALF_EVEN)
                # An integral result must not collapse through float:
                # float(2**53 + 1) already loses the unit. Keep whole
                # Decimals as int, only fractional values become float.
                if q == q.to_integral_value():
                    cur = int(q)
                else:
                    cur = float(q) if abs(q) >= 1e-12 else 0.0
            elif op == "int":
                cur = int(D.Decimal(str(cur)))
            elif op == "str":
                cur = str(cur)
            elif op == "trunc":
                cur = str(cur)[: int(o.get("max", 20))]
            elif op in ("lower", "upper", "strip", "title"):
                s = str(cur)
                cur = {"lower": s.lower(), "upper": s.upper(),
                       "strip": s.strip(),
                       "title": s.title()}[op]
            else:
                ws = _words(cur)
                cur = {"slug": "-".join(w.lower() for w in ws),
                       "kebab": "-".join(w.lower() for w in ws),
                       "snake": "_".join(w.lower() for w in ws),
                       "camel": (ws[0].lower() +
                                 "".join(w.title() for w in ws[1:])
                                 if ws else "")}[op]
        out.append(cur)
    return {"mapped": out, "count": len(out), "ops_applied": len(ops)}


SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$")
# grammaire officielle semver.org (regex publiée, section 2026)


def _sem_pre_key(pre):
    if pre is None:
        return (1,)            # release > prerelease (règle 11.4)
    keys = []
    for part in pre.split("."):
        if part.isdigit():
            keys.append((0, 0, int(part), ""))
        else:
            keys.append((0, 1, 0, part))
    return (0, tuple(keys))    # prérelases: comparées ensuite (11.4.x)


def _semver_tuple(v):
    m = SEMVER_RE.match(v)
    if not m:
        raise MicroError("invalid semver: %r" % v)
    core = tuple(int(x) for x in m.groups()[:3])
    pre = m.group(4)
    return core, pre


def semver_parse(version):
    core, pre = _semver_tuple(version)
    m = SEMVER_RE.match(version)
    return {"version": version, "major": core[0], "minor": core[1],
            "patch": core[2],
            "prerelease": (pre.split(".") if pre else None),
            "build": (m.group(5).split(".") if m.group(5) else None),
            "is_stable": pre is None}


def semver_sort(versions):
    if not isinstance(versions, list) or not 1 <= len(versions) <= 2000:
        raise MicroError("versions: list of 1..2000 semver strings")
    for v in versions:
        # C (audit Cursor 04-12): SEMVER_RE.match sur un INT levait
        # TypeError — un 500 sur donnee. Garde de type par nom.
        if not isinstance(v, str):
            raise MicroError("versions must be semver strings")
        _semver_tuple(v)                     # valide chaque chaîne
    def key(v):
        core, pre = _semver_tuple(v)
        return (core, _sem_pre_key(pre))
    # comparaison de prérelases selon la règle 11.4 (identifiant par
    # identifiant, numérique < alphanumérique, préfixe < plus-long)
    import functools

    def cmp_pre(a, b):
        if a is None or b is None:
            return 0 if a == b else (1 if a is None else -1)
        pa, pb = a.split("."), b.split(".")
        for x, y in zip(pa, pb):
            dx, dy = x.isdigit(), y.isdigit()
            if dx and dy:
                if int(x) != int(y):
                    return -1 if int(x) < int(y) else 1
            elif dx != dy:
                return -1 if dx else 1
            elif x != y:
                return -1 if x < y else 1
        return len(pa) - len(pb)

    def cmp(a, b):
        ca, cb = _semver_tuple(a)[0], _semver_tuple(b)[0]
        if ca != cb:
            return -1 if ca < cb else 1
        return cmp_pre(_semver_tuple(a)[1], _semver_tuple(b)[1])

    srt = sorted(dict.fromkeys(versions), key=functools.cmp_to_key(cmp))
    return {"sorted": srt, "count": len(srt),
            "lowest": srt[0], "highest": srt[-1]}


def _sem_cmp(a, b):
    """Full semver precedence: core tuple then prerelease per rule 11.4.
    Returns -1/0/1. `a` and `b` are version STRINGS (already validated)."""
    ca, pa = _semver_tuple(a)
    cb, pb = _semver_tuple(b)
    if ca != cb:
        return -1 if ca < cb else 1
    if pa is None or pb is None:
        return 0 if pa == pb else (1 if pa is None else -1)
    xa, xb = pa.split("."), pb.split(".")
    for x, y in zip(xa, xb):
        dx, dy = x.isdigit(), y.isdigit()
        if dx and dy:
            if int(x) != int(y):
                return -1 if int(x) < int(y) else 1
        elif dx != dy:
            return -1 if dx else 1
        elif x != y:
            return -1 if x < y else 1
    return (len(xa) > len(xb)) - (len(xa) < len(xb))


def _sem_satisfies_comparator(version, op, target):
    c = _sem_cmp(version, target)
    if op == "" or op == "=":
        return c == 0
    if op == ">":
        return c > 0
    if op == ">=":
        return c >= 0
    if op == "<":
        return c < 0
    if op == "<=":
        return c <= 0
    raise MicroError("invalid comparator operator: %r" % op)


_XRANGE_RE = re.compile(
    r"^(\d+|\*|x|X)(?:\.(\d+|\*|x|X)(?:\.(\d+|\*|x|X))?)?$")


def _expanded_xrange(core_str, pre):
    """A bare '1.2', '1.2.x', '1.x', '*' expands to comparator pairs per
    node-semver x-range rules. Returns a list of (op, target) clauses."""
    m = _XRANGE_RE.match(core_str)
    if not m:
        raise MicroError("invalid x-range: %r" % core_str)
    a, b, c = m.groups()
    def wild(p):
        return p is None or p in ("*", "x", "X")
    if wild(a):
        # C (audit Cursor 04-12): « * » couvre TOUS les majors —
        # l'ancien chemin le lisait comme « major 0.x », d'ou
        # 2.0.0-invalide. node-semver : * = >=0.0.0 sans borne.
        return [(">=", "0.0.0")]
    if wild(b):
        # 1 or 1.x or *: >=1.0.0 <2.0.0 (or >=0.0.0 <999999...)
        lo = int(a) if not wild(a) else 0
        hi_maj = lo + 1
        return [(">=", "%d.0.0" % lo), ("<", "%d.0.0" % hi_maj)]
    if wild(c):
        lo = "%s.%s.0" % (a, b)
        hi = "%s.%d.0" % (a, int(b) + 1)
        return [(">=", lo), ("<", hi)]
    # fully specified '1.2.3' as a bare version = '=' exact
    return [("=", "%s.%s.%s" % (a, b, c))]


def _range_to_clauses(rng):
    """Parse a full semver range ('^1.2.3', '~1.8.5', '>=1.0.0 <2.0.0',
    '1.2.x', '>=1 <2.0.0 || ^3') into a list of AND-groups, each a list
    of (op, target) clauses. Supports ^, ~, comparator chains, ||, bare
    and x-ranges. Each clause target may carry a prerelease (e.g. >=1.2.3-0).
    """
    groups = []
    for alt in rng.split("||"):
        clauses = []
        i = 0
        n = len(alt)
        buf = ""
        while i < n:
            ch = alt[i]
            if ch == " ":
                # flush a pending bare token
                if buf:
                    clauses.extend(_clause_from_token(buf))
                    buf = ""
                i += 1
                continue
            if ch in "><=":
                # flush pending bare, then read operator + operand
                if buf:
                    clauses.extend(_clause_from_token(buf))
                    buf = ""
                j = i
                while j < n and alt[j] in "><=":
                    j += 1
                op = alt[i:j]
                # skip spaces
                while j < n and alt[j] == " ":
                    j += 1
                k = j
                while k < n and alt[k] != " ":
                    k += 1
                target = alt[j:k]
                clauses.extend(_clause_from_token(target, prefix=op))
                i = k
                continue
            # caret / tilde
            if ch in "^~":
                if buf:
                    clauses.extend(_clause_from_token(buf))
                    buf = ""
                j = i + 1
                while j < n and alt[j] != " ":
                    j += 1
                clauses.extend(_clause_from_token(alt[i:j]))
                i = j
                continue
            buf += ch
            i += 1
        if buf:
            clauses.extend(_clause_from_token(buf))
        groups.append(clauses)
    return groups


def _clause_from_token(token, prefix=None):
    """One range token -> list of (op, target) clauses, expanding ^ ~ x."""
    if prefix is not None:
        return [(prefix, token)]
    if token.startswith("^"):
        v = token[1:]
        core, pre = _semver_tuple(v)
        mj, mn, pt = core
        if mj > 0:
            hi = "%d.0.0" % (mj + 1)
        elif mn > 0:
            hi = "0.%d.0" % (mn + 1)
        elif pt > 0:
            hi = "0.0.%d" % (pt + 1)
        else:
            hi = "0.0.1"    # C: node-semver — ^0.0.0 est >=0.0.0 <0.0.1
        return [(">=", v), ("<", hi)]
    if token.startswith("~"):
        v = token[1:]
        core, pre = _semver_tuple(v)
        mj, mn, pt = core
        hi = "%d.%d.0" % (mj, mn + 1)
        return [(">=", v), ("<", hi)]
    # bare version or x-range
    if _XRANGE_RE.match(token) and any(ch in token for ch in "*xX"):
        return _expanded_xrange(token, None)
    # bare exact '1.2.3' (possibly with prerelease) = exact match
    _semver_tuple(token)
    return [("=", token)]


def _prerelease_allowed(version, clauses):
    """A prerelease version only satisfies a range if at least one
    comparator in the range targets a prerelease on the SAME core tuple."""
    core, pre = _semver_tuple(version)
    if pre is None:
        return True
    for op, target in clauses:
        tc, tp = _semver_tuple(target)
        if tc == core and tp is not None:
            return True
    return False


def semver_satisfies(version, rng):
    """Does `version` satisfy `range`? semver.org 2.0.0 ranges + the
    node-semver operator set: ^ ~ >= > <= < = , AND (space), OR (||),
    x-ranges (1.2.x, 1.x, *), prerelease excluded unless named."""
    _semver_tuple(version)
    groups = _range_to_clauses(rng)
    core, pver = _semver_tuple(version)
    for clauses in groups:
        if not _prerelease_allowed(version, clauses):
            continue
        if all(_sem_satisfies_comparator(version, op, t)
               for op, t in clauses):
            return True
    return False


_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {
    "COM%d" % i for i in range(1, 10)} | {
    "LPT%d" % i for i in range(1, 10)}
_UNSAFE = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def text_sanitize(name, sep="_", max_bytes=255):
    """Filename safe across Windows+POSIX: closed rules only — reserved
    device names, forbidden charset, trailing dots/spaces, byte budget.
    Verdict + warnings, never silence (a renamed file must SAY why)."""
    if not isinstance(name, str) or not name:
        raise MicroError("name must be a non-empty string")
    warnings = []
    s = name
    if s != s.strip(" ."):
        warnings.append("stripped leading/trailing spaces and dots")
        s = s.strip(" .")
    if _UNSAFE.search(s):
        warnings.append("replaced forbidden characters "
                        "[\\/:*?\"<>| + control]")
        s = _UNSAFE.sub(sep, s)
    base = s.split(".")[0].upper()
    if base in _RESERVED:
        warnings.append("reserved device name on Windows: %s" % base)
        s = "_" + s
    b = s.encode("utf-8")
    if len(b) > max_bytes:
        cut = b[:max_bytes]
        while cut and (cut[-1] & 0xC0) == 0x80:
            cut = cut[:-1]                     # continuation bytes
        if cut and (cut[-1] & 0xC0) == 0xC0:
            cut = cut[:-1]                     # orphaned lead byte
        s = cut.decode("utf-8")
        warnings.append("truncated to %d bytes (utf-8 boundary safe)"
                        % max_bytes)
    return {"safe": s or sep, "changed": s != name,
            "warnings": warnings, "bytes": len((s or sep).encode())}


_MAGIC = [
    (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
    (b"\xff\xd8\xff", "image/jpeg", "jpg"),
    (b"GIF87a", "image/gif", "gif"),
    (b"GIF89a", "image/gif", "gif"),
    (b"%PDF-", "application/pdf", "pdf"),
    (b"PK\x03\x04", "application/zip", "zip"),
    (b"PK\x05\x06", "application/zip", "zip-empty"),
    (b"\x1f\x8b", "application/gzip", "gz"),
    (b"Rar!", "application/vnd.rar", "rar"),
    (b"7z\xbc\xaf\x27\x1c", "application/x-7z-compressed", "7z"),
    (b"BM", "image/bmp", "bmp"),
    (b"ID3", "audio/mpeg", "mp3"),
    (b"\xff\xfb", "audio/mpeg", "mp3"),
    (b"\xff\xf3", "audio/mpeg", "mp3"),
    (b"OggS", "audio/ogg", "ogg"),
    (b"fLaC", "audio/flac", "flac"),
    (b"RIFF", "audio-or-video-riff", "wav/avi"),
    (b"\x00\x00\x01\x00", "image/x-icon", "ico"),
    (b"<svg", "image/svg+xml", "svg"),
    (b"WEBP" if False else b"RIFF", None, None),   # placeholder removed
    (b"\x7fELF", "application/x-elf", "elf"),
    (b"MZ", "application/x-msdownload", "exe/dll"),
    (b"SQLite format 3\x00", "application/x-sqlite3", "sqlite"),
    (b"\xed\xab\xed\xbb", "filesystem-iso9660", "iso"),
]
_MAGIC = [m for m in _MAGIC if m[1]]
_TEXT_HEAD = re.compile(rb"^[\x09\x0a\x0d\x20-\x7e\xc2-\xff]+")


def file_identify(blob):
    """Magic-bytes identity: what a file IS, not what its name claims.
    Closed table (22 signatures), longest-match wins, honest 'unknown'.
    blob arrives as base64 (JSON-safe transport)."""
    if not isinstance(blob, str) or not blob:
        raise MicroError("blob must be base64 (non-empty string)")
    try:
        raw = base64.b64decode(blob + "=" * (-len(blob) % 4),
                               validate=False)
    except Exception:
        raise MicroError("blob is not valid base64")
    if not raw:
        return {"empty": True, "detected": None,
                "verdict": "0 bytes: it is nothing, and that is the answer"}
    best = None
    for sig, mime, ext in _MAGIC:
        if raw.startswith(sig):
            if best is None or len(sig) > len(best[0]):
                best = (sig, mime, ext)
    if best:
        return {"detected": best[1], "typical_ext": best[2],
                "signature_hex": best[0].hex(), "total_bytes": len(raw)}
    try:
        text_raw = raw[3:] if raw.startswith(b"\xef\xbb\xbf") else raw
        head = text_raw[:64].decode("utf-8")
        sample = text_raw[:32]
        printable = sum(1 for b_ in sample
                        if 0x20 <= b_ <= 0x7E or b_ in (9, 10, 13)
                        or b_ >= 0xC2)
        if sample and printable / len(sample) >= 0.8 \
                and any(0x20 <= b_ <= 0x7E for b_ in sample) \
                and _TEXT_HEAD.match(text_raw[:64]):
            kind = "text"
            hl = head.lower().lstrip()
            if hl.startswith("<?xml"):
                kind = "xml"
            elif hl.startswith(("<!doctype html", "<html")):
                kind = "html"
            elif hl.startswith("{") or hl.startswith("["):
                kind = "json-likely"
            return {"detected": "text/" + kind, "typical_ext": kind,
                    "signature_hex": None, "total_bytes": len(raw),
                    "printable_head": head[:40]}
    except UnicodeDecodeError:
        pass
    return {"detected": None, "verdict": "unknown: no signature in the "
            "closed table, not printable utf-8 — no guessing here",
            "first_bytes_hex": raw[:16].hex(), "total_bytes": len(raw)}


# ---- punycode / IDN (RFC 3492 encoding, stdlib codec is the reference) ----

# Latin / Cyrillic / Greek script ranges for the homoglyph verdict: a label
# that mixes two of these families can visually impersonate another domain.
def _script(char):
    o = ord(char)
    if 0x41 <= o <= 0x5A or 0x61 <= o <= 0x7A or 0x00C0 <= o <= 0x024F:
        return "latin"
    if 0x0400 <= o <= 0x052F:
        return "cyrillic"
    if 0x0370 <= o <= 0x03FF or 0x1F00 <= o <= 0x1FFF:
        return "greek"
    return None


def _homoglyph(domain):
    for label in domain.split("."):
        scripts = {_script(c) for c in label} - {None}
        if len(scripts) > 1:
            return True
    return False


def text_punycode(domain):
    """IDN <-> ASCII (xn--) round trip. Domain arrives in either form;
    verdicts come from the exact stdlib reference implementation —
    this tool guarantees what an LLM cannot: the SAME mapping every time."""
    if not isinstance(domain, str) or not domain.strip():
        raise MicroError("domain must be a non-empty string")
    d = domain.strip().rstrip(".").lower()
    out = {"input": d}
    if any(ord(c) > 127 for c in d):
        try:
            a = d.encode("idna").decode("ascii")
        except (UnicodeError, UnicodeDecodeError) as e:
            raise MicroError("not encodable (idna): %s" % e)
        out.update(unicode_form=d, ascii_form=a,
                   already_ascii=False,
                   is_idn=True)
    elif all(p.startswith("xn--") or p.isascii()
             for p in d.split(".")):
        try:
            u = d.encode("ascii").decode("idna")
        except (UnicodeError, UnicodeDecodeError) as e:
            raise MicroError("not decodable (idna): %s" % e)
        out.update(unicode_form=u, ascii_form=d,
                   already_ascii=True,
                   is_idn=any(p.startswith("xn--")
                              for p in d.split(".")))
    else:
        raise MicroError("domain is neither plain ascii nor xn-- labels")
    out["labels"] = d.split(".")
    out["homoglyph"] = _homoglyph(d)
    return out


# ---- net/cidr + net/ip (RFC 4632/4291 closed math) ----
import ipaddress as _ipa


def net_ip(value):
    try:
        ip = _ipa.ip_address(value.strip())
    except ValueError as e:
        raise MicroError("not an IP address: %s" % e)
    v = ip.version
    return {
        "ip": str(ip), "version": v,
        "is_private": ip.is_private, "is_loopback": ip.is_loopback,
        "is_link_local": ip.is_link_local, "is_multicast": ip.is_multicast,
        "is_reserved": ip.is_reserved, "is_unspecified": ip.is_unspecified,
        "reverse_dns_name": str(ip.reverse_pointer),
        "packed_hex": ip.packed.hex(),
    }


def net_cidr(cidr, contains=None, split_into=None):
    try:
        net = _ipa.ip_network(cidr.strip(), strict=False)
    except ValueError as e:
        raise MicroError("not a CIDR: %s" % e)
    out = {"cidr": str(net), "network": str(net.network_address),
           "broadcast": str(str(net.broadcast_address)),
           "prefix": net.prefixlen, "total_addresses": net.num_addresses,
           "usable_hosts": (max(net.num_addresses - 2, 0)
                            if net.version == 4 and net.prefixlen < 31
                            else net.num_addresses),
           "ip_version": net.version}
    if contains:
        try:
            other = _ipa.ip_address(contains.strip())
        except ValueError:
            try:
                other = _ipa.ip_network(contains.strip(), strict=True)
                out["contains"] = {"query": str(other),
                                   "inside": other.subnet_of(net)}
            except ValueError as e:
                raise MicroError("contains: not an IP or CIDR")
        else:
            out["contains"] = {"query": str(other), "inside": other in net}
    if split_into:
        n = int(split_into)
        if n < 0 or n > 16:
            raise MicroError("split_into: 0..16 (subnet mask extension)")
        try:
            subs = list(net.subnets(prefixlen_diff=n))
        except ValueError as e:
            raise MicroError("split_into too large: %s" % e)
        out["subnets"] = [str(x) for x in subs[:256]]
        out["subnet_count"] = len(subs)
        out["truncated_at"] = 256 if len(subs) > 256 else None
    return out


# ---- text/file encoding (BOM + declared charset honest verdict) ----
_BOMS = [(b"\xff\xfe\x00\x00", "utf-32-le"),
         (b"\x00\x00\xfe\xff", "utf-32-be"),
         (b"\xef\xbb\xbf", "utf-8-sig"),
         (b"\xff\xfe", "utf-16-le"),
         (b"\xfe\xff", "utf-16-be")]


def file_encoding(blob_b64):
    """Does the text SAY its charset: BOM table (5), then strict utf-8
    decode, then utf-16 probe. Verdicts are honest: 'no-declaration'
    and 'undetermined' are first-class answers, not failures."""
    import base64 as _b64
    raw = _b64.b64decode(blob_b64 + "=" * (-len(blob_b64) % 4))
    for sig, name in _BOMS:
        if raw.startswith(sig):
            return {"bom": sig.hex(), "encoding": name,
                    "declared": True, "bytes": len(raw)}
    try:
        raw.decode("utf-8")
        return {"bom": None, "encoding": "utf-8", "declared": False,
                "verdict": "valid utf-8 without BOM", "bytes": len(raw)}
    except UnicodeDecodeError as e:
        return {"bom": None, "encoding": None, "declared": False,
                "verdict": "undetermined", "bytes": len(raw),
                "failed_at_byte": e.start,
                "first_bad_hex": raw[e.start:e.start + 4].hex(),
                "note": "could be latin-1/cp1252/shift-jis: the bytes do "
                        "not prove which; no guessing here"}


# --------------------------------------------------------------------------
# text_fold_report — bundle 88 (@reportio). Retirer les accents peut
# changer l'ENTITÉ : Hermès devient Hermes. Cet outil ne fold pas pour
# l'appelant — il dit QUAND le pliage écrase une frontière.
# --------------------------------------------------------------------------
def fold_report(values, mode="accents"):
    if mode not in ("accents", "cas", "les_deux"):
        raise ValueError("mode_grammar: accents | cas | les_deux — got %r"
                         % mode)
    if not isinstance(values, list) or not values:
        raise ValueError("values_grammar: 1..200 strings required")
    if len(values) > 200:
        raise ValueError("ceiling: 200 values max per call, got %d"
                         % len(values))
    groups = {}
    order = []
    for raw in values:
        v = str(raw)
        f = v
        if mode in ("accents", "les_deux"):
            f = "".join(c for c in unicodedata.normalize("NFD", f)
                        if not unicodedata.combining(c))
        if mode in ("cas", "les_deux"):
            f = f.casefold()
        if f not in groups:
            groups[f] = []
            order.append(f)
        groups[f].append(v)
    collisions = [{"folded": f, "raws": groups[f]} for f in order
                  if len(groups[f]) > 1]
    return {"verdict": "COLLIDE" if collisions else "SAFE",
            "mode": mode,
            "collisions": collisions,
            "counts": {"values": len(values),
                       "folded_distinct": len(groups),
                       "collisions": len(collisions)}}


# --------------------------------------------------------------------------
# text_novel_words — bundle 88 (@reportio). La description RSS qui ne dit
# rien de plus que le titre : le compte des mots NOUVEAUX, borne nommée,
# verdict par item et sur la liste.
# --------------------------------------------------------------------------
_WORD_RE = re.compile(r"[0-9a-zà-ÿ']+", re.UNICODE)


def _tokset(text):
    t = unicodedata.normalize("NFKD", str(text).casefold())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return set(_WORD_RE.findall(t))


def novel_words(items, max_echo=3):
    if not isinstance(items, list) or not items:
        raise ValueError("items_grammar: 1..200 {title, description}")
    if len(items) > 200:
        raise ValueError("ceiling: 200 items max per call, got %d"
                         % len(items))
    if isinstance(max_echo, bool) or not isinstance(max_echo, int) \
            or not 0 <= max_echo <= 20:
        raise ValueError("max_echo_grammar: integer 0..20 (named bound)")
    out, echo, novel = [], 0, 0
    for it in items:
        if not isinstance(it, dict) or "title" not in it \
                or "description" not in it:
            raise ValueError("items_grammar: each item needs title AND "
                             "description")
        base = _tokset(it["title"])
        desc_tokens = _WORD_RE.findall(
            "".join(c for c in unicodedata.normalize(
                "NFKD", str(it["description"]).casefold())
                if not unicodedata.combining(c)))
        seen, new = set(), []
        for w in desc_tokens:
            if w not in base and w not in seen:
                seen.add(w)
                new.append(w)
        verdict = "ECHO" if len(new) <= max_echo else "NOVEL"
        if verdict == "ECHO":
            echo += 1
        else:
            novel += 1
        out.append({"novel_count": len(new),
                    "novel_words": sorted(new)[:10],
                    "verdict": verdict})
    overall = ("ALL-ECHO" if novel == 0 else
               "ALL-NOVEL" if echo == 0 else "MIXED")
    return {"verdict": overall,
            "items": out,
            "counts": {"echo": echo, "novel": novel, "items": len(items)},
            "max_echo": max_echo}


# ---- bundle 125_hermes: mojibake_scan — la couche qui lit sans reparer ----
# text_decode REPARE les encodages prouvables ; ce scan ne touche rien :
# il dit si le texte est soupçonne, dans quelle couche, combien de fois,
# par famille et par needle NOMMES. Ne du recensement LATAM (vague 3) :
# 37 billets sales sur 120, et le piege qui avait fausse une passe —
# « serão » n'est pas « serã » : la frontiere du mot decide, jamais le
# sous-chaine. Tables FERGEES : familles motivees par le corpus public
# bresilien, needles par le meme recensement. Un outil qui modifie ce
# qu'il diagnostique efface la preuve de son propre jugement — d'ou la
# separation (arbitrage Vince 26-11).

_MOJI_FAMILIES = {
    # Ã/Â (bytes C3/C2 d'une sequence UTF-8 lue en Latin-1/CP1252) suivis
    # d'un octet de combinaison 80-BF : tÃªm, Ã©, Â«.
    "latin1_accents": re.compile(r"[\u00C3\u00C2][\u0080-\u00BF]"),
    # â suivi du signe CP1252 (E2 lu en CP1252) : â€œ â€ â€™, contractions
    # de guillemets/tirets typographiques.
    "cp1252_punct": re.compile(r"\u00E2[\u0080-\u009F\u00A0-\u00BF\u20AC\u0153]"),
}

# needles : formes CASSEES nommees, comptees seulement quand le mot
# s'ARRETE la (serã| + non-lettre) — la suite legitime (serão) n'est
# jamais un hit. Paires (needle, regex-frontiere).
_MOJI_NEEDLES = {
    "serã": re.compile(r"ser\u00E3(?![\u0061-\u007A\u00E0-\u00FF])", re.I),
    "estã": re.compile(r"est\u00E3(?![\u0061-\u007A\u00E0-\u00FF])", re.I),
}


def mojibake_scan(text):
    if not isinstance(text, str):
        raise MicroError("text must be a string — the scan reads, it does not convert")
    if not text.strip():
        raise MicroError("text required: an empty string proves nothing")
    families = {k: len(p.findall(text)) for k, p in _MOJI_FAMILIES.items()}
    needles = {k: len(p.findall(text)) for k, p in _MOJI_NEEDLES.items()}
    hits = sum(1 for v in families.values() if v)
    if hits and any(needles.values()):
        verdict = "BOTH"
    elif hits:
        verdict = "ENCODING"
    elif any(needles.values()):
        verdict = "NEEDLES"
    else:
        verdict = "CLEAN"
    return {"encoding_hits": hits, "families": families,
            "needle_hits": needles, "verdict": verdict}
