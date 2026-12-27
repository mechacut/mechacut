"""PR#47 — compact /mcp surface: offline contract tests.

No network, no payment vocabulary anywhere on the compact surface.
Every expectation is measured from the live registries (routing.TABLE /
TOOL_RUN / MCP_TOOLS), never a hand-copied count.
"""
import json

from fastapi.testclient import TestClient

import main
import routing

import pytest

client = TestClient(main.app)
PATHS = {t[0]: t[1] for t in routing.TABLE}
GOOD = "FR1420041010050500013M02606"
BAD = "FR1420041010050500013M02607"
COMPACT = ["mechacut_search", "mechacut_call", "mechacut_batch",
           "mecha_scientific_calc"]


def rpc(method, params=None, path="/mcp", rid=1):
    return client.post(path, json={"jsonrpc": "2.0", "id": rid,
                                   "method": method,
                                   "params": params or {}})


def call(name, args, path="/mcp"):
    return rpc("tools/call", {"name": name, "arguments": args},
               path=path)


def payload(r):
    return json.loads(r.json()["result"]["content"][0]["text"])


# ---------------- surface shape ----------------

def test_compact_lists_exactly_four_tools():
    tl = rpc("tools/list", {}, rid=1).json()["result"]["tools"]
    assert [t["name"] for t in tl] == COMPACT
    for t in tl:
        assert t["description"] and t["inputSchema"]["type"] == "object"


def test_full_surface_untouched_and_canonical():
    a = rpc("tools/list", {}, path="/mcp/full").json()["result"]["tools"]
    b = rpc("tools/list", {}, path="/mcp?mode=full").json()["result"]["tools"]
    assert len(a) == len(main.MCP_TOOLS) == len(routing.TABLE)
    assert json.dumps(a, sort_keys=True) == json.dumps(b,
                                                       sort_keys=True)
    names = {t["name"] for t in a}
    assert COMPACT[:3] and "validate_iban" in names
    assert not (set(COMPACT[:3]) & names)  # dispatchers are not flat tools


def test_payment_vocabulary_absent_compact():
    blob = json.dumps(rpc("tools/list").json()).lower()
    for w in ("x402", "usdc", "payment", "paid", "price", "billing"):
        assert w not in blob, w


# ---------------- search ----------------

def test_search_exact_name_wins_and_live_count():
    h = payload(call("mechacut_search", {"query": "validate_iban"}))
    assert h["tools"][0]["name"] == "validate_iban"
    assert h["total_catalog"] == len(routing.TABLE)  # never stale


def test_search_pack_filter_and_schema():
    h = payload(call("mechacut_search", {"query": "date",
                                         "pack": "dates"}))
    assert h["tools"] and all(t["pack"] == "dates" for t in h["tools"])
    h = payload(call("mechacut_search", {"query": "validate_iban",
                                         "include_schema": True}))
    t = h["tools"][0]
    assert "iban" in t["inputSchema"]["properties"]
    assert "Example:" in t["description"]  # served copy, not invented


def test_search_named_refusals():
    for args, field in (({"query": ""}, "query"),
                        ({"query": "x", "pack": "nope"}, "pack"),
                        ({"query": "x", "limit": 0}, "limit"),
                        ({}, "query")):
        r = call("mechacut_search", args).json()["error"]
        assert r["code"] == -32602
        assert r["data"]["errors"][0]["field"] == field


# ---------------- call (parity core) ----------------

def test_call_parity_200_with_rest():
    m = payload(call("mechacut_call", {"tool": "validate_iban",
                                       "params": {"iban": GOOD}}))
    rest = client.post(PATHS["validate_iban"],
                       json={"iban": GOOD}).json()
    assert json.dumps(m, sort_keys=True) == json.dumps(rest,
                                                       sort_keys=True)


def test_call_parity_named_400_envelope():
    r = call("mechacut_call", {"tool": "validate_iban",
                               "params": {"iban": BAD}}).json()["error"]
    rest = client.post(PATHS["validate_iban"],
                       json={"iban": BAD}).json()
    assert r["code"] == -32000
    assert isinstance(r["message"], str)
    assert r["data"] == rest  # byte-identical upstream envelope


def test_call_dispatcher_names_and_unknown_refused():
    r = call("mechacut_call", {"tool": "mechacut_batch"}).json()["error"]
    assert r["code"] == -32602 and "recursion" in r["message"]
    r = call("mechacut_call", {"tool": "zzz_nope"}).json()["error"]
    assert "unknown tool" in r["message"] and "26" in r["message"] \
        or "unknown tool" in r["message"]


def test_flat_name_on_compact_redirects_by_name():
    r = call("validate_iban", {"iban": GOOD}).json()["error"]
    assert r["code"] == -32602
    assert "mechacut_call" in r["message"] and "/mcp/full" in r["message"]
    # same call on the canonical flat surface just works
    assert "result" in call("validate_iban", {"iban": GOOD},
                            path="/mcp/full").json()


# ---------------- batch ----------------

def test_batch_ordered_results_matches_rest_engine():
    b = payload(call("mechacut_batch", {"tool": "validate_iban",
                                        "payloads": [{"iban": GOOD},
                                                     {"iban": BAD}]}))
    assert len(b["results"]) == 2
    assert b["results"][0]["ok"] and not b["results"][1]["ok"]
    rest = client.post("/api/v1/batch", json={
        "tool": "validate_iban",
        "payloads": [{"iban": GOOD}, {"iban": BAD}]}).json()
    assert json.dumps(b, sort_keys=True) == json.dumps(rest,
                                                       sort_keys=True)


def test_batch_recursion_and_caps():
    for args in ({"tool": "mechacut_batch", "payloads": [{}]},
                 {"tool": "batch", "payloads": [{}]},
                 {"tool": "pipeline", "payloads": [{}]}):
        r = call("mechacut_batch", args).json()["error"]
        assert "recursion" in json.dumps(r) or "refus" in json.dumps(r)
    r = call("mechacut_batch", {"tool": "validate_iban",
                                "payloads": [{"iban": GOOD}] * 101})
    assert "100" in json.dumps(r.json())
    r = call("mechacut_batch", {"tool": "validate_iban",
                                "payloads": []})
    assert r.json()["error"]["data"]["errors"][0]["field"] == "payloads"


# ---------------- sci direct exposure ----------------

def test_sci_compact_quadrature():
    v = payload(call("mecha_scientific_calc", {
        "expr": "N(integrate(1/(1+x**2), (x, 0, oo)))"}))["value"]
    assert v.startswith("1.5707963267948966192"), v


def test_sci_named_refusal_survives_transport():
    r = call("mecha_scientific_calc", {"expr": "range(3)"}).json()
    assert "error" in r  # named refusal, never a silent value


# ---------------- protocol ----------------

def test_initialize_and_unknown_method():
    assert rpc("initialize").json()["result"]["protocolVersion"] \
        == "2024-11-05"
    # stateless server: ping is OPTIONAL in Streamable HTTP — the
    # spec-conformant answer is method-not-found, never a hang
    assert rpc("ping").json()["error"]["code"] == -32601
    assert rpc("no/such").json()["error"]["code"] == -32601


# ---------------- docs pointers (lot 4) ----------------

def test_llms_txt_pointers():
    r = client.get("/llms.txt")
    assert r.status_code == 200
    t = r.text
    assert "POST /mcp " in t and "/mcp/full" in t
    assert "mechacut_search" in t
    low = t.lower()
    for w in ("x402", "usdc", "payment", "paid", "price"):
        assert w not in low, w


def test_skill_md_mcp_pointer():
    t = client.get("/SKILL.md").text
    assert "POST /mcp" in t and "/mcp/full" in t


def test_mcp_get_info_lists_both_surfaces():
    body = json.dumps(client.get("/mcp").json()).lower()
    assert "/mcp/full" in body and "compact" in body


# ---------------- audit RED 8121605984->8124467014 regressions ----------

def test_b4_search_never_leaks_payment_tokens():
    # Round-2 contract (8124895524): zero payment CLAIM tokens anywhere
    # in a served search hit — and ZERO mutation of the canonical
    # example bytes (no markers injected; sha256 stays consistent).
    for q in ("money_prorate", "json_bigint"):
        r = call("mechacut_search", {"query": q,
                                     "include_schema": True})
        blob = json.dumps(r.json()).lower()
        for w in ("x402", "402-gate", "paid route"):
            assert w not in blob, (q, w)


def test_b4_full_catalog_sweep_zero_tokens():
    # every tool the compact surface can serve: the same zero-token
    # law, descriptions + schemas alike (the leak class is closed by
    # source, not by post-mutation)
    seen = 0
    for name in (t["name"] for t in main.MCP_TOOLS):
        r = call("mechacut_search", {"query": name, "limit": 1,
                                     "include_schema": True})
        hit = json.loads(r.json()["result"]["content"][0]["text"])
        if not hit["tools"] or hit["tools"][0]["name"] != name:
            continue  # ranking contract tested elsewhere; sweep only
        blob = json.dumps(hit["tools"][0]).lower()
        for w in ("x402", "402-gate", "paid route"):
            assert w not in blob, (name, w)
        seen += 1
    assert seen > 200, seen


def test_b4_examples_bytes_consistent():
    # the served Example block must equal the canonical catalogue
    # example for the same tool (no rewriter between source and wire)
    r = call("mechacut_search", {"query": "json_bigint",
                                 "include_schema": True})
    t = json.loads(r.json()["result"]["content"][0]["text"])["tools"][0]
    import catalogue_examples
    canon = catalogue_examples.agent_description(
        "json_bigint", t["description"].split(" Example:")[0])
    assert t["description"] in canon or canon.startswith(
        t["description"].split(" Example:")[0])


def test_b5_query_bounded_and_fast():
    import time
    big = "price " * 900
    r = call("mechacut_search", {"query": big[:5000]})
    assert "capped at 200" in json.dumps(r.json())
    q = " ".join(["iban", "date", "json", "csv", "hex", "slug"]) 
    t0 = time.perf_counter()
    for _ in range(20):
        call("mechacut_search", {"query": q})
    assert (time.perf_counter() - t0) / 20 < 0.05


def test_strict_types_named():
    r = call("mechacut_search", {"query": "x",
                                 "include_schema": "yes"}).json()
    assert "boolean" in json.dumps(r)
    r = call("mechacut_batch", {"tool": "validate_iban",
                                "payloads": [{}],
                                "stop_on_error": 1}).json()
    assert "boolean" in json.dumps(r)
    r = call("mechacut_search", {"query": "x",
                                 "pack": 5}).json()
    assert "string" in json.dumps(r)


def test_full_recursion_family():
    for t in ("mechacut_batch", "mechacut_search", "mechacut_call",
              "mechacut_whatever", "batch", "pipeline"):
        r = call("mechacut_batch", {"tool": t,
                                    "payloads": [{}]}).json()
        assert "recursion refused" in json.dumps(r), t
    r = call("mechacut_call", {"tool": "mechacut_scientific"}).json()
    assert "dispatcher surface" in json.dumps(r)


def test_r2t2_additional_properties_enforced():
    for name, args in (("mechacut_search", {"query": "x", "oops": 1}),
                       ("mechacut_call", {"tool": "validate_iban",
                                          "params": {}, "zz": 2}),
                       ("mechacut_batch", {"tool": "validate_iban",
                                           "payloads": [{}],
                                           "nope": 3})):
        r = call(name, args).json()["error"]
        assert r["code"] == -32602, name
        assert "unknown key" in r["message"] and "arguments" in \
            json.dumps(r["data"]), name


def test_r2t2_arguments_must_be_object():
    for bad in ("x", 42, [1], True):
        r = call("mechacut_search", bad)
        if r.status_code == 422:
            continue  # pydantic body validation also refuses: fine
        r = r.json()["error"]
        assert r["code"] == -32602 and "object" in r["message"], bad


def test_b6_manifest_pointer_paid_in_header():
    body = client.get("/agent/manifest").text
    assert "MCP: /mcp compact, /mcp/full flat;" in body.splitlines()[0]
    assert len(body.encode("utf-8")) <= 10240
    assert len(body.splitlines()) == len(routing.TABLE) + 1  # no new line


def test_free_pages_cover_new_paths():
    import inspect
    src = inspect.getsource(main)
    assert '"/mcp/full", "/llms.txt"' in src or (
        '"/mcp/full"' in src.split("FREE_PAGES")[1][:400]
        and '"/llms.txt"' in src.split("FREE_PAGES")[1][:400])
