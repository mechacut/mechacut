"""KLI-44: each aligned handler, against the cited sentence's own example."""
import base64
import json
import struct
import zlib

import pytest
from fastapi.testclient import TestClient

import chainkit
import damagekit
import dates
import displaykit
import edits
import ethabi
import foiakit
import formatkit
import identity
import main
import meankit
import pngkit
import repair
import tables
import timekit
import ttutckit

client = TestClient(main.app)


def test_caip10_colon_and_32_hex_reference():
    # CAIP-10: account_id = chain_id + ":" + account_address.
    # The opened example's bip122 reference is 32 hex characters.
    d = chainkit.caip_parse(
        "eip155:1:0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed")
    assert d["caip10"] == (
        "eip155:1:0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed")
    btc = chainkit.caip_parse(
        "bip122:000000000019d6689c085ae165831e93")
    assert btc["chain"] == "Bitcoin"
    with pytest.raises(chainkit.CaipError):
        chainkit.caip_parse(
            "bip122:000000000019d6689c085ae165831e93"
            "4ff763ae46a2a6c17b7a91ef126d1c89")
    with pytest.raises(chainkit.CaipError):
        chainkit.caip_parse("eip155:" + "a" * 33)


def test_rfc3339_leap_second_shifted_by_offset():
    # §5.8: 1990-12-31T15:59:60-08:00 is the leap second.
    # §5.7: a local 23:59:60 that is not that UTC instant is refused.
    ok = formatkit.check_format(
        {"d": "1990-12-31T15:59:60-08:00"},
        {"$.d": "datetime-iso"})
    assert ok["valid"] is True
    assert ok["leap_second_paths"] == ["$.d"]
    bad = formatkit.check_format(
        {"d": "1990-12-31T23:59:60-08:00"},
        {"$.d": "datetime-iso"})
    assert bad["valid"] is False
    z = formatkit.check_format(
        {"d": "1990-12-31T23:59:60Z"}, {"$.d": "datetime-iso"})
    assert z["valid"] is True
    parsed = dates.parse_date("1990-12-31T15:59:60-08:00")
    assert parsed["leap_second"] is True
    assert parsed["utc"].startswith("1990-12-31T23:59:60")
    with pytest.raises(dates.DateError):
        dates.parse_date("1990-12-31T23:59:60-08:00")
    assert ttutckit.inserted_leap_utc_date(
        1990, 12, 31, 15, 59, "-08:00") == "1990-12-31"


def test_eip712_primary_type_first():
    # Opened example: Transaction(...)Asset(...)Person(...).
    typed = {
        "types": {
            "EIP712Domain": [{"name": "name", "type": "string"}],
            "Person": [{"name": "wallet", "type": "address"},
                       {"name": "name", "type": "string"}],
            "Asset": [{"name": "token", "type": "address"},
                      {"name": "amount", "type": "uint256"}],
            "Transaction": [{"name": "from", "type": "Person"},
                            {"name": "to", "type": "Person"},
                            {"name": "tx", "type": "Asset"}]},
        "primaryType": "Transaction",
        "domain": {"name": "X"},
        "message": {
            "from": {"wallet": "0x" + "11" * 20, "name": "A"},
            "to": {"wallet": "0x" + "22" * 20, "name": "B"},
            "tx": {"token": "0x" + "33" * 20, "amount": 1}}}
    out = ethabi.eip712_digest(typed)
    assert out["encode_type"] == (
        "Transaction(Person from,Person to,Asset tx)"
        "Asset(address token,uint256 amount)"
        "Person(address wallet,string name)")


def test_foia_b7f_is_statutory():
    # 5 U.S.C. § 552(b)(7)(F): life or physical safety.
    body = foiakit.audit({
        "kind": "deleted_page_sheet", "declared_total": 1,
        "lines": ["Page 1 ~ b7F - 1;"]})
    assert "b7F" in body["statute"]["statute_codes"]
    assert body["codes"]["in_statute"] == {"b7F": 1}


def test_json_patch_test_without_value_is_refused():
    # RFC 6902 §4.6: the test operation MUST contain a "value" member.
    # A missing member is not JSON null, even when the target is null.
    with pytest.raises(repair.PatchError):
        repair.json_patch({"a": None}, [{"op": "test", "path": "/a"}])
    assert repair.json_patch(
        {"a": None},
        [{"op": "test", "path": "/a", "value": None}]) == {"a": None}


def test_excel_15_digits_then_scientific_display():
    # The opened page: 12345678901234567890 is stored as
    # 12345678901234500000 and displayed as 1.23457E+19.
    rule, pred = damagekit.classify_cell(
        "12345678901234567890", "en", __import__("datetime").date(2026, 1, 1))
    assert rule == "long_number_truncated"
    assert pred["stored_value"] == "12345678901234500000"
    assert pred["displayed"] == "1.23457E+19"


def test_yaml12_core_keeps_yes_no_on_off():
    doc = tables.format_parse(
        "a: yes\nb: no\nc: on\nd: off\ne: true\nf: 1\n", "yaml")
    assert doc == {"a": "yes", "b": "no", "c": "on", "d": "off",
                   "e": True, "f": 1}


def test_cron_star_anywhere_is_not_restricted():
    # crontab(5): a field is restricted when it does not contain "*".
    # "0 0 */2 * 1": day-of-month contains "*", so the two day fields
    # are AND, not odd days OR Mondays. 2026-11-02 is Monday and even;
    # 2026-11-09 is Monday and odd.
    for nxt in (
            dates.cron_next("0 0 */2 * 1", count=1,
                            after="2026-11-01T00:00")["runs"][0]["iso"],
            timekit.cron_next("0 0 */2 * 1", "2026-11-01T00:00",
                              count=1)["runs"][0]):
        assert nxt.startswith("2026-11-09"), nxt
    # Both fields lack "*": OR. The next Monday is not the 31st.
    either = dates.cron_next("0 0 31 * 1", count=1, after="2026-11-01T00:00")
    assert either["runs"][0]["iso"].startswith("2026-11-02")


def test_ulid_timestamp_above_2_to_48_refused():
    over = (identity._b32_encode(2**48, 10)
            + identity._b32_encode(0, 16))
    with pytest.raises(identity.IdentityError):
        identity.ulid_op(mode="parse", ulid=over)
    top = identity.ulid_op(mode="make", timestamp_ms=2**48 - 1, seed="k")
    parsed = identity.ulid_op(mode="parse", ulid=top["ulid"])
    assert parsed["timestamp_ms"] == 2**48 - 1


def test_jwt_and_base64_one_alphabet():
    # RFC 4648 §3.3: characters outside the requested alphabet are rejected.
    raw = b">>>"
    std = base64.b64encode(raw).decode()
    url = base64.urlsafe_b64encode(raw).decode()
    assert "+" in std and "-" in url
    assert identity.enc_convert(std, op="decode", variant="base64")[
        "result"]
    with pytest.raises(identity.IdentityError):
        identity.enc_convert(std, op="decode", variant="base64url")
    assert identity.enc_convert(url, op="decode", variant="base64url")[
        "result"]
    with pytest.raises(identity.IdentityError):
        identity.enc_convert(url, op="decode", variant="base64")
    header = base64.urlsafe_b64encode(
        b'{"alg":"none","typ":"JWT"}').decode().rstrip("=")
    payload = base64.b64encode(
        json.dumps({"sub": "x"}).encode()).decode().rstrip("=")
    # Force a standard-alphabet character into the payload if needed.
    if "+" not in payload and "/" not in payload:
        payload = base64.b64encode(b"\xfb\xff").decode().rstrip("=")
    bad = client.post("/api/v1/jwt/decode",
                      json={"token": header + "." + payload + ".sig"})
    assert bad.status_code == 400
    good_payload = base64.urlsafe_b64encode(
        json.dumps({"sub": "x"}).encode()).decode().rstrip("=")
    ok = client.post("/api/v1/jwt/decode", json={
        "token": header + "." + good_payload + ".sig"})
    assert ok.status_code == 200
    assert ok.json()["payload"]["sub"] == "x"


def test_posix_empty_parameter_uses_default():
    # POSIX: if parameter is unset or null, the expansion of word
    # shall be substituted. An empty string is null.
    out, n, missing = edits.env_interpolate("${P:-fallback}", {"P": ""})
    assert out == "fallback" and n == 1 and missing == []
    out, _, _ = edits.env_interpolate("${P:-fallback}", {"P": "set"})
    assert out == "set"
    out, _, _ = edits.env_interpolate("${P:-fallback}", {})
    assert out == "fallback"


def test_nonnegative_values_and_positive_weights():
    # DLMF §1.2(iv): nonnegative numbers and positive weights.
    got = meankit.weighted_mean(["0", "4"], ["1", "1"])
    assert got["exact"] == "2"
    with pytest.raises(meankit.MeanError):
        meankit.weighted_mean(["-2", "4"], ["1", "1"])
    with pytest.raises(meankit.MeanError):
        meankit.weighted_mean(["1", "2"], ["1", "-1"])
    with pytest.raises(meankit.MeanError):
        meankit.weighted_mean(["1", "2"], ["1", "0"])


def test_png_ihdr_must_be_first():
    def ck(t, d):
        cc = t + d
        return (struct.pack(">I", len(d)) + cc
                + struct.pack(">I", zlib.crc32(cc) & 0xffffffff))
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    raw = zlib.compress(b"\x00\x00")
    good = (pngkit.PNG_SIG + ck(b"IHDR", ihdr) + ck(b"IDAT", raw)
            + ck(b"IEND", b""))
    assert pngkit.decode(good)["w"] == 1
    bad = (pngkit.PNG_SIG + ck(b"tEXt", b"Comment\x00x") + ck(b"IHDR", ihdr)
           + ck(b"IDAT", raw) + ck(b"IEND", b""))
    with pytest.raises(pngkit.PngError, match="IHDR"):
        pngkit.decode(bad)


def test_excel_hash_integer_omits_the_leading_zero():
    # Number-format codes: only "#" left of the decimal, a value less
    # than 1 begins with the decimal point.
    assert displaykit.run_display(
        {"value": "0.631", "format": "#.#"})["displayed"] == ".6"
    assert displaykit.run_display(
        {"value": "0.631", "format": "####.#"})["displayed"] == ".6"
    assert displaykit.run_display(
        {"value": "0.631", "format": "#.000"})["displayed"] == ".631"
    assert displaykit.run_display(
        {"value": "0.631", "format": "0.#"})["displayed"] == "0.6"
    assert displaykit.run_display(
        {"value": "1234.59", "format": "####.#"})["displayed"] == "1234.6"
    # 0.04 rounds to 0.0; the fractional # drops that zero, so the
    # display is the decimal point with no leading zero.
    assert displaykit.run_display(
        {"value": "0.04", "format": "#.#"})["displayed"] == "."
    assert displaykit.run_display(
        {"value": "0", "format": "#.#"})["displayed"] == "."
    assert not displaykit.run_display(
        {"value": "0.04", "format": "#.#"})["displayed"].startswith("0")


def test_leap_second_tz_and_cron_are_400():
    # 1990-12-31T23:59:60Z is a real leap second. POSIX rendering is
    # not settled, so these callers refuse it instead of crashing.
    tz = client.post("/api/v1/date/tz", json={
        "datetime": "1990-12-31T23:59:60Z", "targets": ["UTC"]})
    assert tz.status_code == 400, tz.text
    cron = client.post("/api/v1/cron/next", json={
        "expression": "0 0 * * *", "after": "1990-12-31T23:59:60Z"})
    assert cron.status_code == 400, cron.text


def test_sha256_name_uuid_is_version_8():
    # RFC 9562 §5.5: SHA-256 name-based UUIDs are in the UUIDv8 space.
    a = identity.id_uuid(op="v4_seeded", seed="davincc")
    b = identity.id_uuid(op="v4_seeded", seed="davincc")
    assert a == b
    assert a["version"] == 8
    assert a["uuid"][14] == "8"
