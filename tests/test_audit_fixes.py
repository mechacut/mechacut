"""Regression tests for the audit-report §3 fixes (v1.83.x hardening).

Each fix is checked against an INDEPENDENT reference, never the code under
test:
  F10 / F30  eth_abi + eth_account.encode_typed_data
  F12        stdlib base64.b64decode(validate=True)
  F13        node-semver range semantics (documented, unambiguous cases)
  F19/F20    datetime arithmetic with explicit UTC offsets
  F21        LibreOffice native-export creator names
  F22/F23    slug word-boundary truncation
  F26        ReDoS bound (never hang -> named refusal)
  F27        seat allocation resource bound
"""
import base64
import binascii

import pytest
from fastapi.testclient import TestClient

import main
import provenancekit

client = TestClient(main.app)


# --------------------------------------------------------------- F10/F30
def test_f10_abi_decode_oversized_length_word_refused():
    # length word = 2^256-1 claims a string far larger than the payload; the
    # decoder must refuse, not silently return the empty remainder (value bug)
    data = ("0x" + (32).to_bytes(32, "big").hex()   # offset word = 32
            + (2 ** 256 - 1).to_bytes(32, "big").hex())  # length = 2^256-1
    r = client.post("/api/v1/eth/abi-decode",
                    json={"types": ["string"], "data": data})
    assert r.status_code == 400, r.text

    # independent reference: eth_abi rejects the same payload
    from eth_abi import decode
    with pytest.raises(Exception):
        decode(["string"], bytes.fromhex(data[2:]))


def test_f30_eip712_uint256_array_matches_eth_account():
    from eth_account.messages import encode_typed_data
    from eth_utils import keccak

    msg = {
        "types": {
            "Permit": [
                {"name": "owner", "type": "address"},
                {"name": "ids", "type": "uint256[]"}],
            "EIP712Domain": [
                {"name": "name", "type": "string"},
                {"name": "version", "type": "string"},
                {"name": "chainId", "type": "uint256"},
                {"name": "verifyingContract", "type": "address"}],
        },
        "primaryType": "Permit",
        "domain": {
            "name": "Tok", "version": "2", "chainId": 8453,
            "verifyingContract": "0xCcCCccccCCCCcCCCCCCcCcCccCcCCCcCcccccccC"},
        "message": {
            "owner": "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed",
            "ids": [1, 2, 3]},
    }
    ref = encode_typed_data(full_message=msg)
    expected = "0x" + keccak(b"\x19\x01" + ref.header + ref.body).hex()

    r = client.post("/api/v1/eth/eip712", json=msg)
    assert r.status_code == 200, r.text
    assert r.json()["digest"] == expected


# ---------------------------------------------------------------- F12
def test_f12_base64_invalid_padding_refused():
    # "Zm9vYg=" is malformed (single '=' where '==' is required); strict
    # decode must refuse it, not silently re-pad into "foob"
    r = client.post("/api/v1/enc/base64", json={"text": "Zm9vYg=",
                                                 "op": "decode"})
    assert r.status_code == 400, r.text

    with pytest.raises(binascii.Error):
        base64.b64decode("Zm9vYg=", validate=True)  # reference: strict

    # the correctly padded form still decodes
    r2 = client.post("/api/v1/enc/base64", json={"text": "Zm9vYg==",
                                                 "op": "decode"})
    assert r2.status_code == 200 and r2.json()["result"] == "foob"


# ---------------------------------------------------------------- F13
def test_f13_semver_wildcard_matches_any():
    # node-semver: "*" / "x" / "X" match any release
    for rng in ("*", "x", "X"):
        r = client.post("/api/v1/semver/satisfies",
                        json={"version": "1.0.0", "range": rng})
        assert r.status_code == 200, r.text
        assert r.json()["satisfies"] is True, rng


def test_f13_semver_empty_range_is_false():
    for rng in ("", "   "):
        r = client.post("/api/v1/semver/satisfies",
                        json={"version": "1.0.0", "range": rng})
        assert r.status_code == 200, r.text
        assert r.json()["satisfies"] is False, repr(rng)


# ----------------------------------------------------------- F19/F20/F21
def test_f19_parse_applies_utc_offset():
    # creation 12:00+02:00 == 10:00Z, before mod 10:30Z -> MATCH
    out = provenancekit.provenance_audit({
        "creation_date": "2024-01-02T12:00:00+02:00",
        "mod_date": "2024-01-02T10:30:00Z"})
    assert out["verdict"] == "MATCH", out


def test_f19b_reverse_offset_is_mismatch():
    out = provenancekit.provenance_audit({
        "creation_date": "2024-01-02T10:00:00Z",
        "mod_date": "2024-01-02T11:00:00+02:00"})
    assert out["verdict"] == "MISMATCH", out


def test_f20_pdf_native_d_format_parsed():
    # D:YYYYMMDDHHmmSS is the native PDF date; creation after mod -> MISMATCH
    out = provenancekit.provenance_audit({
        "creation_date": "D:20240102120000Z",
        "mod_date": "D:20240101120000Z"})
    assert out["verdict"] == "MISMATCH", out


def test_f21_libreoffice_component_creator_is_native():
    for creator in ("Writer", "Impress", "Calc"):
        out = provenancekit.provenance_audit({
            "creator": creator, "producer": "LibreOffice 7.5"})
        assert out["verdict"] == "MATCH", (creator, out)


# ---------------------------------------------------------------- F22/F23
def test_f22_slug_keeps_case_when_lower_false():
    r = client.post("/api/v1/id/slug", json={"text": "A B", "lower": False})
    assert r.status_code == 200, r.text
    assert r.json()["slug"] == "A-B"


def test_f23_slug_exact_maxlen_word_boundary():
    # a slug of exactly max_len (hello-wonderful = 15 chars) is kept whole
    r = client.post("/api/v1/id/slug",
                    json={"text": "hello wonderful world today",
                          "max_len": 15})
    assert r.status_code == 200, r.text
    assert r.json()["slug"] == "hello-wonderful"


# ---------------------------------------------------------------- F26
def test_f26_redos_pattern_refused_never_hangs():
    # (a+)+$ against a...b is catastrophic backtracking; must be a 4xx
    r = client.post("/api/v1/regex/test",
                    json={"pattern": r"(a+)+$", "text": "a" * 32 + "b"})
    assert r.status_code == 400, r.text


def test_f26_safe_pattern_still_works():
    r = client.post("/api/v1/regex/test",
                    json={"pattern": r"\d+", "text": "a1 b2"})
    assert r.status_code == 200 and r.json()["matched"] is True


# ---------------------------------------------------------------- F27
def test_f27_seat_allocation_bounded():
    r = client.post("/api/v1/vote/seats",
                    json={"method": "dhondt", "seats": 1000000000,
                          "votes": {"A": 1, "B": 2}})
    assert r.status_code == 400, r.text
    assert "seats" in str(r.json())
