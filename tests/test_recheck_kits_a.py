"""Recheck lot KITS-A — regression oracles for the 13 FAILs.

Each test is an independent oracle: the expected value comes from the
stdlib, an RFC, or a published reference named in the brief — never from
recomputing the module under test.
"""

import base64

import pytest

import micro
import identity
import edits
import context
import leakkit
import checkers
import htmltext
import repair


# --- FAIL 1: text_decode cp1252 punctuation (en dash) round-trips ---

def test_decode_cp1252_dash_roundtrip():
    orig = "Café déjà – propre"                      # en dash U+2013
    moji = orig.encode("utf-8").decode("cp1252")     # the mojibake input
    out = micro.text_decode(moji)
    assert out["text"] == orig
    assert out["repaired"] is True
