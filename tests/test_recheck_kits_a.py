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


# --- FAIL 2: text_punycode homoglyph verdict (mixed-script labels) ---

def test_punycode_homoglyph_mixed_script():
    d = micro.text_punycode("münchen.de")
    assert d["ascii_form"] == "xn--mnchen-3ya.de"
    assert d["homoglyph"] is False
    # Cyrillic 'р' + Latin 'aypal' in ONE label -> homoglyph
    assert micro.text_punycode("раypal.com")["homoglyph"] is True
    # two labels, each single-script, is NOT mixed
    assert micro.text_punycode("münchen.рф")["homoglyph"] is False


# --- FAIL 3: file_identify strips a leading UTF-8 BOM before the text gate ---

def test_file_identify_bom_text():
    blob = base64.b64encode(b"\xef\xbb\xbfhello").decode()
    d = micro.file_identify(blob)
    assert d["detected"] == "text/text"


# --- FAIL 4: json_map round keeps an integral Decimal as an int ---

def test_json_map_round_integral_stays_int():
    d = micro.json_map([9007199254740993], [{"op": "round", "places": 0}])
    assert d["mapped"] == [9007199254740993]
    assert isinstance(d["mapped"][0], int)


# --- FAIL 5: semver_sort is stable for equal-precedence build metadata ---

def test_semver_sort_stable_build_metadata():
    # build metadata is ignored by SemVer 2.0.0 precedence: all three
    # versions are equal keys, so a stable sort keeps input order.
    d = micro.semver_sort(["1.0.0+b", "1.0.0+a", "1.0.0"])
    assert d["sorted"] == ["1.0.0+b", "1.0.0+a", "1.0.0"]


# --- FAIL 6: ulid sort uppercases first, sorts the list (not a set) ---

def test_ulid_sort_casefold_keeps_each_id():
    U = identity.ulid_op(mode="make", timestamp_ms=123456, seed="x")["ulid"]
    d = identity.ulid_op(mode="sort", ids=[U, U.lower(), U])
    assert d["count"] == 3
    assert d["sorted"] == [U, U, U]


# --- FAIL 7: UUIDv7 timestamp must fit 48 unsigned bits (400, not 500) ---

def test_uuid_v7_negative_at_is_400_not_500():
    with pytest.raises(identity.IdentityError):
        identity.id_uuid(op="v7", at=-1)
    with pytest.raises(identity.IdentityError):
        identity.id_uuid(op="v7", at=2 ** 48)


# --- FAIL 8: path_normalize — relative POSIX path never climbs above start ---

def test_path_normalize_relative_keeps_leading_dotdot():
    # D6 (7437288879): a leading .. is KEPT (POSIX cd step 8 drops it only
    # when a preceding component is neither root nor dot-dot).
    d = edits.path_normalize("foo/../../etc/passwd", target_os="posix")
    assert d["path"] == "../etc/passwd"
    d2 = edits.path_normalize("C:/foo", target_os="posix")
    assert d2["absolute"] is False


# --- FAIL 9: text_chunk overlap covering the whole take must still advance ---

def test_chunk_overlap_covering_budget_terminates():
    d = context.text_chunk("Hi. Hi. Hi. This is a longer sentence indeed.",
                           budget=10, overlap=9)
    assert d["count"] >= 1
    assert all(c["text"] for c in d["chunks"])


# --- FAIL 10: redact keeps the space that follows a LUHN card number ---

def test_redact_keeps_space_after_card():
    AK = "AKIA" + "A" * 16
    t = "pay 4111111111111111 key redacted:%s end" % AK
    r = leakkit.redact(t)
    assert r["redacted"] == "pay [VISA_1] key redacted:[AWS_ACCESS_KEY_1] end"


# --- FAIL 11: validate_url brackets an IPv6 host (RFC 3986 §3.2.2) ---

def test_check_url_ipv6_host_bracketed():
    assert checkers.check_url("http://[::1]/foo/../bar")["canonical"] \
        == "http://[::1]/bar"
    assert checkers.check_url("http://[::1]:8080/")["canonical"] \
        == "http://[::1]:8080/"


# --- FAIL 12: html_text decodes entities once, not twice ---

def test_html_text_entity_decoded_once():
    assert htmltext.html_text("<p>&amp;</p>")["text"] == "&"
    assert htmltext.html_text("<p>&amp;amp;</p>")["text"] == "&amp;"


# --- FAIL 13: json_patch — RFC 6901 array index, RFC 6902 copy from root ---

def test_json_patch_array_index_no_leading_zero():
    with pytest.raises(repair.PatchError):
        repair.json_patch(["a", "b", "c"], [{"op": "add", "path": "/01",
                                             "value": "z"}])


def test_json_patch_copy_from_root():
    assert repair.json_patch({"a": 1},
                             [{"op": "copy", "from": "", "path": "/b"}]) \
        == {"a": 1, "b": {"a": 1}}
