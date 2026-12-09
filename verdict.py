"""Bundle 22 — VERDICT. The output side of the coin: intake checked the
INPUT (does the request make sense?); VERDICT checks the OUTPUT of agents
that believe they agree, believe they obeyed, or believe what they cited.
Closed rules, pure functions, zero storage. Same payloads -> same verdict.

/check/agreement : N payloads claim to describe the same deal. Do they?

JSON Schema 2020-12 core §4.2.2
(https://json-schema.org/draft/2020-12/json-schema-core#section-4.2.2):
"Two JSON instances are said to be equal if and only if they are of
the same type and have the same value according to the data model.
[...] both are strings, and are the same codepoint-for-codepoint; or
both are numbers, and have the same mathematical value".

2.5 ≠ "2.5". 2.5 = 2.50 when both are numbers. "2.5" ≠ "2.50".
"""
import re
from decimal import Decimal, InvalidOperation

MAX_PAYLOADS = 8
MAX_DEPTH = 12

_NUM_RE = re.compile(r"^-?[\d,]*\.?\d+$")

_MISSING = object()  # identity sentinel for a key absent from one payload


def _dec(v):
    """Decimal if the value is numeric (int/float/numeric string)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return Decimal(str(v))
    if isinstance(v, str):
        t = v.strip()
        if _NUM_RE.match(t):
            try:
                return Decimal(t.replace(",", ""))
            except InvalidOperation:
                return None
    return None


def _collect(payload, pointer, out, depth):
    """Flatten to {pointer: value}, preserving containers at depth limit."""
    if depth > MAX_DEPTH:
        out[pointer] = payload
        return
    if isinstance(payload, dict):
        if not payload:
            out[pointer] = payload
        for k in sorted(payload):
            _collect(payload[k], "%s/%s" % (pointer, k), out, depth + 1)
    elif isinstance(payload, list):
        out[pointer] = payload
    else:
        out[pointer] = payload


def _json_type(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "array"
    if isinstance(v, dict):
        return "object"
    return type(v).__name__


def _math(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return Decimal(v) if isinstance(v, int) else Decimal(repr(v))


def _equal(a, b):
    # §4.2.2: same type, then same value. A numeric string is a string.
    # Numbers are compared after JSON decoding to binary64; two literals
    # that decode to the same double are equal here.
    if _json_type(a) != _json_type(b):
        return False
    da, db = _math(a), _math(b)
    if da is not None and db is not None:
        return da == db
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return False
        return all(_equal(a[k], b[k]) for k in a)
    return a == b


def check_agreement(payloads):
    """payloads: list of 2..8 JSON values. Returns the verdict dict."""
    if not isinstance(payloads, list) or len(payloads) < 2:
        raise ValueError("payloads must be a list of at least 2 objects")
    if len(payloads) > MAX_PAYLOADS:
        raise ValueError("at most %d payloads per call" % MAX_PAYLOADS)

    flats = []
    for p in payloads:
        d = {}
        _collect(p, "", d, 0)
        flats.append(d)
    pointers = sorted(set().union(*[set(f) for f in flats]))

    divergences = []
    for ptr in pointers:
        vals = [f.get(ptr, _MISSING) for f in flats]
        base = vals[0]
        kind = None
        for i, v in enumerate(vals):
            if i == 0:
                continue
            base_missing = base is _MISSING
            v_missing = v is _MISSING
            if base_missing or v_missing:
                if base_missing != v_missing:
                    kind = kind or "presence"
                continue
            if not _equal(base, v):
                if isinstance(base, list) and isinstance(v, list) \
                        and sorted(map(repr, base)) == \
                        sorted(map(repr, v)):
                    kind = kind or "order"
                elif _json_type(base) != _json_type(v):
                    # §4.2.2: a number and a string are not equal.
                    kind = kind or "type"
                else:
                    da, db = _math(base), _math(v)
                    if da is not None and db is not None:
                        kind = kind or "numeric"
                    else:
                        kind = kind or "value"
        if kind:
            shown = [(str(v)[:120] if v is not _MISSING else "«absent»")
                     for v in vals]
            divergences.append({"pointer": ptr or "/", "kind": kind,
                                 "values": shown})
    return {"agree": not divergences, "payloads": len(payloads),
            "compared_pointers": len(pointers),
            "divergences": divergences,
            "first_divergence": (divergences[0]["pointer"]
                                 if divergences else None),
            "number_limit": ("Numbers are compared after JSON decoding "
                             "to binary64; two literals that decode to "
                             "the same double are equal here.")}
