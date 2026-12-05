# -*- coding: utf-8 -*-
"""Round-3 Lot 4 items K1-K11 (Rail 7428289449), oracle-backed. The K5
(agent_failchan) and K6 (pkg_name) regressions are pinned in their own
bundles; K11's four orphan cases (benford NaN, json_map 2**53+1, eth_abi
int8 0xc8, check_agreement) are pinned here so the Probe findings cannot
fall off any lot.
"""
import base64
import time

import pytest
from fastapi.testclient import TestClient

import allowkit
import contexttaxkit
import eth
import ethabi
import identity
import micro
import poultrykit
import redlines
import verdict
import webkit
import benfordkit
import main

client = TestClient(main.app)


def _post(path, body, budget=1.0):
    t0 = time.monotonic()
    r = client.post(path, json=body)
    dt = time.monotonic() - t0
    assert dt < budget, "took %.2fs, expected < %.1fs (hang regression)" % (dt, budget)
    return r.status_code, r.json()


# ------------------------------------------------------------- K1 id_uuid
def test_k1_id_uuid_v7_timestamp_iso_uses_integer_arithmetic():
    # 253402300799999 ms == 9999-12-31T23:59:59.999000Z; the float path
    # gave ...59.998993.
    r = identity.id_uuid(op="v7", at=253402300799999, seed="x")
    assert r["timestamp_iso"] == "9999-12-31T23:59:59.999000+00:00", r


# ------------------------------------------------------------- K2 redlines
def test_k2_redlines_overlapping_alternatives_are_time_bounded():
    # (?:a|a)+$ and ((a|a))+$ backtracked for 7-14 s; the safe engine must
    # refuse them in well under 1 s.
    for pat in ("(?:a|a)+$", "((a|a))+$"):
        t0 = time.monotonic()
        with pytest.raises(ValueError):
            redlines.check_redlines("a" * 26 + "b", {"forbid_regex": [pat]})
        assert time.monotonic() - t0 < 1.0, pat


# ------------------------------------------------------------- K3 gzip
def test_k3_gzip_level_zero_is_store_with_xfl_zero():
    raw = base64.b64encode(b"hello world").decode()
    r = webkit.compress_gzip(raw, level=0)
    arc = base64.b64decode(r["gzip_b64"])
    assert arc[8] == 0x00, r            # XFL 0 (other, stored)
    assert r["archive_bytes"] > 0, r


def test_k3_gzip_level_bool_is_refused():
    raw = base64.b64encode(b"hello world").decode()
    with pytest.raises(webkit.WebError):
        webkit.compress_gzip(raw, level=True)


def test_k3_gzip_endpoint_level_zero_not_coerced_to_nine():
    code, body = _post("/api/v1/gzip/roundtrip",
                       {"payload_b64": base64.b64encode(b"hi").decode(),
                        "mode": "compress", "level": 0})
    assert code == 200, body
    arc = base64.b64decode(body["gzip_b64"])
    assert arc[8] == 0x00, body


# ------------------------------------------------------------- K4 poultry
def test_k4_poultry_stuffed_thaw_refused_with_fsis_rule():
    with pytest.raises(poultrykit.PoultryError) as e:
        poultrykit.run_poultry({"mode": "thaw", "stuffed": True, "weight": "12"})
    assert "from frozen" in str(e.value)


# ------------------------------------------------------------- K7 allowlist
def test_k7_allowlist_no_rule_matched_rule_is_empty_list():
    r = allowkit.allow_check(
        [{"subject": "a", "action": "read", "allow": True}],
        [{"subject": "x", "action": "y"}], default_deny=False)
    row = r["verdicts"][0]
    assert row["matched_rule"] == [], row
    assert row["reason"] == "no_rule", row


# ------------------------------------------------------------- K8 mcplist
def test_k8_mcplist_declared_count_bool_refused():
    code, body = _post("/api/v1/agent/mcp-list-completeness",
                       {"pages": [{"tools": [{"name": "a"}]}],
                        "declared_count": True})
    assert code == 400, body


# ------------------------------------------------------------- K9 eth_selector
def test_k9_eth_selector_empty_type_between_commas_refused():
    with pytest.raises(eth.EthError):
        eth.eth_selector("f(address,,uint256)")
    # zero-parameter signature stays valid
    assert eth.eth_selector("f()")["selector"].startswith("0x")


# ------------------------------------------------------------- K10 contexttax
def test_k10_contexttax_30_digit_price_is_named_400():
    with pytest.raises(contexttaxkit.ContextTaxError) as e:
        contexttaxkit.context_tax([{"name": "a", "description": "x" * 10}],
                                  input_per_mtok="1" * 30)
    assert "significant digits" in str(e.value)


# ------------------------------------------------------------- K11 orphans
def test_k11_benford_nan_is_400():
    with pytest.raises(benfordkit.BenfordKitError) as e:
        benfordkit.test_run("first_digit", [10] * 9, "NaN", "100")
    assert "finite" in str(e.value)


def test_k11_json_map_2_to_53_plus_1_stays_exact():
    r = micro.json_map([9007199254740993], [{"op": "round", "places": 2}])
    assert r["mapped"] == [9007199254740993], r


def test_k11_eth_abi_decode_int8_0xc8_out_of_range_refused():
    data = "0x" + "00" * 31 + "c8"   # word value 200, out of int8 [-128,128)
    with pytest.raises(ethabi.EthError):
        ethabi.abi_decode(["int8"], data)


def test_k11_check_agreement_mixed_units_disagree():
    r = verdict.check_agreement(["$100", "100%", "100"])
    assert r["agree"] is False, r
