"""Bundle 22 lot 2 — /check/redlines. The negative-constraint gate.

"Never include customer identifiers", "max 280 chars", "do not mention
pricing" — research (2026) shows these degrade as context grows, and a
schema cannot catch them. Closed rules, pure scan, same text -> same
verdict. First violation only (for forbidden words): the agent must not
relearn to dump the whole forbidden list.

rules (all optional, at least one required):
  forbid_words  list of literal strings, case-insensitive word match
  forbid_regex  list of regex (<= 200 chars, run through the safety gate)
  forbid_shapes list of PII shapes: email | card | iban | phone | ssn
  max_bytes     integer
"""
import re
import re2 as _re2

# P1 (7434549612): no wall-clock timeout anywhere — a clock makes "same
# input -> same verdict" false under CPU load (20/20 idle vs 3/20 busy).
# Backreferences and lookarounds are NOT linear-time (google-re2 cannot run
# them either), so they are refused by name; the syntactic ReDoS guard below
# is the structural, deterministic bound instead of a clock.
_BACKREF_RE = re.compile(r"\\(?:[0-9]+|[kg])")
_LOOKAROUND_RE = re.compile(r"\(\?(?:[=!]|<[=!])")
_MAX_TEXT_TIMES_PATTERN = 10_000_000


_SHAPES = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "card": re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    "iban": re.compile(r"\b[A-Z]{2}\d{2}[ ]?(?:[A-Z0-9]{4}[ ]?){3,7}\b"),
    "phone": re.compile(r"\b\+?\d{1,3}[ .-]?(?:\((?:\d{2,4})\)[ .-]?)?"
                        r"(?:\d[ .-]?){7,12}\d\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
}
MAX_RULES = 12

# ReDoS syntactic guard (same double detector as /regex/test): a group
# already quantified then quantified again — (a+)+ , (\d*)* — or four
# contiguous quantified atoms. Syntactic, not a linear-time proof.
_REDOS_NESTED = re.compile(r"\([^()]*[+*][^()]*\)[+*{]")
_REDOS_ADJACENT = re.compile(
    r"(?:(?:\\[dDwWsS]|\\[^\\]]*\\]|[A-Za-z0-9.])[+*]){4}")
# Any (non-nested) group with EXACTLY DUPLICATED alternatives is exponential
# under a quantifier — (a|a)+ splits every run of 'a'. Only exact duplicates
# are refused (P2, 7434549612): a PREFIX overlap like (Mr|Mrs)+ is linear.
# We scan EVERY non-nested group (quantified or not) so a duplicate nested
# inside a quantified group ((a|a)+) is still caught.
_GROUP_ALT = re.compile(r"\(([^()]*)\)")
_CLASS_RE = re.compile(r"\\[dDwWsS]|\[[^\]]*\]|\\.|[A-Za-z0-9+]")


def _alternatives_overlap(group):
    """True if two top-level alternatives in a (non-nested) group are
    EXACTLY identical — the only exponential split (P2, 7434549612). A
    non-capturing flag (?: ) is not an alternative."""
    if group.startswith("?:"):
        group = group[2:]
    parts, depth, cur = [], 0, []
    for ch in group:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "|" and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if depth != 0:
        return False  # nested — let _REDOS_NESTED judge those
    parts.append("".join(cur))
    if len(parts) < 2:
        return False
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            if a == b:
                return True
    return False


def check_redlines(text, rules):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")
    if not isinstance(rules, dict) or not rules:
        raise ValueError("rules object required (forbid_words, "
                         "forbid_regex, forbid_shapes, max_bytes)")
    # typing first: a list/string/bool here must be a 400, not a
    # TypeError or a letter-by-letter scan (max_bytes:[1] was 500)
    mw = rules.get("max_bytes")
    if mw is not None and (not isinstance(mw, int) or isinstance(mw, bool)
                           or mw < 0):
        raise ValueError("max_bytes must be a non-negative integer")
    fw = rules.get("forbid_words")
    if fw is not None and (isinstance(fw, str) or not isinstance(fw, list)
                           or any(not isinstance(w, str) for w in fw)):
        raise ValueError("forbid_words must be a list of literal strings")
    hits = []

    if mw is not None:
        # a budget is one integer; a list/object here is a caller bug -> 400
        # named, never int([1])->TypeError->500.
        if isinstance(mw, bool) or not isinstance(mw, int):
            try:
                mw = int(mw)
            except (TypeError, ValueError):
                raise ValueError("max_bytes must be an integer, got %r"
                                 % (mw,))
        n = len(text.encode("utf-8"))
        if n > mw:
            hits.append({"rule": "max_bytes", "kind": "budget",
                         "why": "%d bytes > %d" % (n, mw), "at": n - mw})

    # the first forbidden WORD is enough — the agent must not relearn
    # to dump the whole forbidden list (docstring: "first violation only").
    fw = rules.get("forbid_words") or []
    if isinstance(fw, str):
        raise ValueError("forbid_words must be a list of strings, not a "
                         "single string %r — one word can hide un-split "
                         "as a string" % fw)
    for w in fw[:MAX_RULES]:
        rx = re.compile(r"(?<![\w-])%s(?![\w-])" % re.escape(str(w)),
                        re.I)
        m = rx.search(text)
        if m:
            hits.append({"rule": "forbid_words:%s" % w, "kind": "word",
                         "why": "forbidden word present", "at": m.start()})
            break

    shapes = rules.get("forbid_shapes") or []
    unknown = [s for s in shapes if s not in _SHAPES]
    if unknown:
        raise ValueError("unknown shapes: %s; expected %s"
                         % (", ".join(map(str, unknown)),
                            ", ".join(sorted(_SHAPES))))
    for s in shapes[:MAX_RULES]:
        m = _SHAPES[s].search(text)
        if m:
            hits.append({"rule": "forbid_shapes:%s" % s, "kind": "shape",
                         "why": "%s-shaped token leaked" % s,
                         "at": m.start()})

    for r in (rules.get("forbid_regex") or [])[:MAX_RULES]:
        r = str(r)
        if len(r) > 200:
            raise ValueError("regex too long (max 200 chars)")
        if _REDOS_NESTED.search(r) or _REDOS_ADJACENT.search(r):
            raise ValueError(
                "regex refused: nested or repeated overlapping "
                "quantifiers (syntactic guard, not a linear-time proof)")
        if _BACKREF_RE.search(r) or _LOOKAROUND_RE.search(r):
            raise ValueError(
                "regex refused: backreferences and lookarounds are not "
                "linear-time (and not runnable by re2) — refuse by name")
        if len(text) * len(r) > _MAX_TEXT_TIMES_PATTERN:
            raise ValueError(
                "regex refused: text length x pattern size exceeds the "
                "fixed bound (%d) — split the scan, never a clock"
                % _MAX_TEXT_TIMES_PATTERN)
        # a quantified group with overlapping alternatives is exponential on
        # a non-match ((a|a)+$) — refuse it too, by the same syntactic gate.
        for gm in _GROUP_ALT.finditer(r):
            if _alternatives_overlap(gm.group(1)):
                raise ValueError(
                    "regex refused: a quantified group has overlapping "
                    "alternatives (e.g. (a|a)+) — exponential on a "
                    "non-match; rewrite with disjoint alternatives")
        try:
            rx = _re2.compile(r)
        except Exception as e:
            raise ValueError("bad regex %r: %s" % (r, e))
        # P1: no wall-clock timeout — RE2's engine time is linear in the
        # input (see the project statement quoted in the lot-5 PR), and
        # the text x pattern bound above caps the input. Constructs RE2
        # cannot run (backreferences, look-around, atomic/possessive)
        # are refused by name at the gates above and by RE2's parser
        # here.
        m = rx.search(text)
        if m:
            hits.append({"rule": "forbid_regex", "kind": "regex",
                         "why": "matched %r" % m.group(0)[:60],
                         "at": m.start()})

    return {"clean": not hits, "violations": len(hits),
            "first_violation": (hits[0] if hits else None),
            "all_violations": hits[:8]}
