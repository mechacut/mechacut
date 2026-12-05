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
import regex as _regex

_REGEX_TIMEOUT_S = 0.1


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
# A quantified group whose alternatives OVERLAP is exponential on a
# non-match — (a|a)+$ walks every split of "aaaa...a". Catch any
# quantified group where two top-level alternatives are identical or one
# is a prefix of the other. (a|a)+ and (a|ab)+ are refused; (foo|bar)+ is
# not (disjoint alternatives, linear).
_GROUP_ALT = re.compile(r"\(([^()]*)\)[+*{]")
_CLASS_RE = re.compile(r"\\[dDwWsS]|\[[^\]]*\]|\\.|[A-Za-z0-9+]")


def _alternatives_overlap(group):
    """True if two top-level alternatives in a (non-nested) group overlap:
    identical, or one is a prefix of the other."""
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
            if a == b or a.startswith(b) or b.startswith(a):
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
        n = len(text.encode("utf-8"))
        if n > mw:
            hits.append({"rule": "max_bytes", "kind": "budget",
                         "why": "%d bytes > %d" % (n, mw), "at": n - mw})

    # the first forbidden WORD is enough — the agent must not relearn
    # to dump the whole forbidden list (docstring: "first violation only").
    for w in (fw or [])[:MAX_RULES]:
        rx = re.compile(r"(?<![\w-])%s(?![\w-])" % re.escape(w), re.I)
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
        # a quantified group with overlapping alternatives is exponential on
        # a non-match ((a|a)+$) — refuse it too, by the same syntactic gate.
        for gm in _GROUP_ALT.finditer(r):
            if _alternatives_overlap(gm.group(1)):
                raise ValueError(
                    "regex refused: a quantified group has overlapping "
                    "alternatives (e.g. (a|a)+) — exponential on a "
                    "non-match; rewrite with disjoint alternatives")
        try:
            rx = _regex.compile(r)
        except Exception as e:
            raise ValueError("bad regex %r: %s" % (r, e))
        # K2: run every user regex through the SAFE engine — the regex module
        # enforces a hard CPU budget, so (?:a|a)+$ and ((a|a))+$ refuse in
        # ~50 ms instead of hanging 7-14 seconds on a backtracking blowup.
        # The syntactic guard above catches the common shapes; this is the
        # structural fallback that needs no per-pattern blocklist.
        try:
            m = rx.search(text, timeout=_REGEX_TIMEOUT_S)
        except TimeoutError:
            raise ValueError(
                "regex refused: evaluation timed out — too expensive; "
                "rewrite it linear-time")
        if m:
            hits.append({"rule": "forbid_regex", "kind": "regex",
                         "why": "matched %r" % m.group(0)[:60],
                         "at": m.start()})

    return {"clean": not hits, "violations": len(hits),
            "first_violation": (hits[0] if hits else None),
            "all_violations": hits[:8]}
