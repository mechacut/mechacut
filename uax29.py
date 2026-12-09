"""Default word and sentence boundaries, UAX #29.

The classes come from the Unicode 18.0.0 property files (uax29_data).
The rules are UAX #29 §4.1.1 (word) and §5.1.1 (sentence), including the
ignore-rule rewrite in §6.2. WB5a (French apostrophe tailoring) is not
applied: §4.2.2 marks it as a non-default tailoring, and this handler
keeps the default.

A counted word is a word-break segment that contains a letter or a number. UAX #29 §4: words "that contain only whitespace, punctuation, and similar characters" are ignored.
"""

import bisect
import unicodedata

from uax29_data import EP, SB, WB

_WB_STARTS = [r[0] for r in WB]
_SB_STARTS = [r[0] for r in SB]
_EP_STARTS = [r[0] for r in EP]


def _cls(table, starts, cp):
    i = bisect.bisect_right(starts, cp) - 1
    if i >= 0:
        a, b, name = table[i]
        if a <= cp <= b:
            return name
    return "Other"


def _wb(cp):
    return _cls(WB, _WB_STARTS, cp)


def _sb(cp):
    return _cls(SB, _SB_STARTS, cp)


def _ep(cp):
    return _cls(EP, _EP_STARTS, cp) == "Extended_Pictographic"


_WB_IGNORE = {"Extend", "Format", "ZWJ"}
_SB_IGNORE = {"Extend", "Format"}
_AH = {"ALetter", "Hebrew_Letter"}
_MID_Q = {"MidLetter", "MidNumLet", "Single_Quote"}
_MID_NUM = {"MidNum", "MidNumLet", "Single_Quote"}
_SA = {"STerm", "ATerm"}
_PARA = {"Sep", "CR", "LF"}
# SB8's negated class: OLetter | Upper | Lower | ParaSep | SATerm.
_SB8_STOP = {"OLetter", "Upper", "Lower", "Sep", "CR", "LF", "STerm", "ATerm"}
_WORDISH = {"ALetter", "Hebrew_Letter", "Numeric", "Katakana"}


def _skip_back(props, i, ignore):
    while i >= 0 and props[i] in ignore:
        i -= 1
    return i


def word_break_before(cps, props, i):
    """True when UAX #29 places a word boundary before cps[i]."""
    n = len(cps)
    if i <= 0 or i >= n:
        return True  # WB1, WB2
    prev_c = props[i - 1]
    this_c = props[i]
    # WB3
    if prev_c == "CR" and this_c == "LF":
        return False
    # WB3a, WB3b
    if prev_c in ("Newline", "CR", "LF") or this_c in ("Newline", "CR", "LF"):
        return True
    # WB3c — the ZWJ is not yet ignored
    if prev_c == "ZWJ" and _ep(cps[i]):
        return False
    # WB3d
    if prev_c == "WSegSpace" and this_c == "WSegSpace":
        return False
    # WB4: never break before Extend / Format / ZWJ
    if this_c in _WB_IGNORE:
        return False
    p = _skip_back(props, i - 1, _WB_IGNORE)
    if p < 0:
        return True
    left = props[p]
    right = this_c
    q = i + 1
    while q < n and props[q] in _WB_IGNORE:
        q += 1
    nxt = props[q] if q < n else None
    r = _skip_back(props, p - 1, _WB_IGNORE)
    before = props[r] if r >= 0 else None
    # WB5
    if left in _AH and right in _AH:
        return False
    # WB6 AHLetter × (MidLetter | MidNumLetQ) AHLetter
    if left in _AH and right in _MID_Q and nxt in _AH:
        return False
    # WB7
    if before in _AH and left in _MID_Q and right in _AH:
        return False
    # WB7a
    if left == "Hebrew_Letter" and right == "Single_Quote":
        return False
    # WB7b, WB7c
    if left == "Hebrew_Letter" and right == "Double_Quote" and nxt == "Hebrew_Letter":
        return False
    if before == "Hebrew_Letter" and left == "Double_Quote" and right == "Hebrew_Letter":
        return False
    # WB8, WB9, WB10
    if left == "Numeric" and right == "Numeric":
        return False
    if left in _AH and right == "Numeric":
        return False
    if left == "Numeric" and right in _AH:
        return False
    # WB11, WB12
    if before == "Numeric" and left in _MID_NUM and right == "Numeric":
        return False
    if left == "Numeric" and right in _MID_NUM and nxt == "Numeric":
        return False
    # WB13
    if left == "Katakana" and right == "Katakana":
        return False
    # WB13a, WB13b
    if left in (_AH | {"Numeric", "Katakana", "ExtendNumLet"}) and right == "ExtendNumLet":
        return False
    if left == "ExtendNumLet" and right in (_AH | {"Numeric", "Katakana"}):
        return False
    # WB15, WB16: pair regional indicators
    # WB15/WB16. ZWJ and other ignorables are transparent here, so a
    # flag ZWJ flag sequence does not look like an odd run of RI.
    if left == "Regional_Indicator" and right == "Regional_Indicator":
        count = 0
        k = p
        while k >= 0:
            if props[k] in _WB_IGNORE:
                k -= 1
                continue
            if props[k] != "Regional_Indicator":
                break
            count += 1
            k -= 1
        if count % 2 == 1:
            return False
    return True  # WB999


def _sb_back(props, i, allow_sp):
    """Walk back over Sp* (optional) then Close*, skipping Extend/Format.

    Returns the index of the SATerm/ATerm that the sequence hangs on,
    or -1. Close* Sp* is ordered: spaces are outside the closes.
    """
    j = _skip_back(props, i - 1, _SB_IGNORE)
    if allow_sp:
        while j >= 0 and props[j] == "Sp":
            j = _skip_back(props, j - 1, _SB_IGNORE)
    while j >= 0 and props[j] == "Close":
        j = _skip_back(props, j - 1, _SB_IGNORE)
    if j >= 0 and props[j] in _SA:
        return j
    return -1


def _sb8_forward_lower(props, i):
    """( ¬(OLetter|Upper|Lower|ParaSep|SATerm) )* Lower after i."""
    k = i
    n = len(props)
    while k < n and props[k] not in _SB8_STOP:
        k += 1
    return k < n and props[k] == "Lower"


def sentence_break_before(props, i):
    """True when UAX #29 places a sentence boundary before index i."""
    n = len(props)
    if i <= 0 or i >= n:
        return True  # SB1, SB2
    prev_c = props[i - 1]
    this_c = props[i]
    # SB3
    if prev_c == "CR" and this_c == "LF":
        return False
    # SB4
    if prev_c in _PARA:
        return True
    # SB5
    if this_c in _SB_IGNORE:
        return False
    p = _skip_back(props, i - 1, _SB_IGNORE)
    # Extend/Format at the start have no base. SB5 attaches them; the
    # break stays at sot (SB1), not between the marks and the next class.
    if p < 0:
        return False
    left = props[p]
    # SB6 ATerm × Numeric
    if left == "ATerm" and this_c == "Numeric":
        return False
    # SB7 (Upper | Lower) ATerm × Upper
    if left == "ATerm" and this_c == "Upper":
        r = _skip_back(props, p - 1, _SB_IGNORE)
        if r >= 0 and props[r] in ("Upper", "Lower"):
            return False
    # SB8 ATerm Close* Sp* × ( ¬set )* Lower
    at = _sb_back(props, i, allow_sp=True)
    if at >= 0 and props[at] == "ATerm" and _sb8_forward_lower(props, i):
        return False
    # SB8a SATerm Close* Sp* × (SContinue | SATerm)
    if this_c in ("SContinue", "ATerm", "STerm") and _sb_back(props, i, True) >= 0:
        return False
    # SB9 SATerm Close* × (Close | Sp | ParaSep) — no space in the lookback
    if this_c in ("Close", "Sp") or this_c in _PARA:
        if _sb_back(props, i, allow_sp=False) >= 0:
            return False
    # SB10 SATerm Close* Sp* × (Sp | ParaSep)
    if (this_c == "Sp" or this_c in _PARA) and _sb_back(props, i, True) >= 0:
        return False
    # SB11 SATerm Close* Sp* ParaSep? ÷
    if _sb_back(props, i, True) >= 0:
        return True
    # a ParaSep that is the optional tail of SB11, already covered by SB4
    return False  # SB998


def _props(text, kind):
    cps = [ord(ch) for ch in text]
    fn = _wb if kind == "word" else _sb
    return cps, [fn(cp) for cp in cps]


def word_spans(text):
    """(start, end) of each UAX #29 word that contains a letter or number."""
    if not text:
        return []
    cps, props = _props(text, "word")
    spans = []
    start = 0
    for i in range(1, len(text) + 1):
        if i == len(text) or word_break_before(cps, props, i):
            if any(props[k] in _WORDISH or unicodedata.category(text[k])[0] in "LN" for k in range(start, i)):
                spans.append((start, i))
            start = i
    return spans


def sentence_content_spans(text):
    """Sentence content spans over the original text.

    Boundaries are UAX #29 §5.1.1. The whitespace UAX attaches to the
    end of a sentence (SB9–SB11 include trailing spaces before the
    break) is not part of the content span: the same strip the previous
    splitter used, so a sentence that UAX breaks in the same place keeps
    the same (start, end).
    """
    if not text:
        return []
    _cps, props = _props(text, "sentence")
    raw = []
    start = 0
    for i in range(1, len(text) + 1):
        if i == len(text) or sentence_break_before(props, i):
            raw.append(text[start:i])
            start = i
    spans = []
    pos = 0
    for part in raw:
        stripped = part.strip()
        if not stripped:
            continue
        at = text.find(stripped, pos)
        spans.append((at, at + len(stripped)))
        pos = at + len(stripped)
    return spans
