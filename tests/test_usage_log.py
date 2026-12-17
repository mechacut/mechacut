"""feat/usage-log (7816740935): every handled call prints exactly one
structured usage line — and nothing caller-shaped ever reaches stdout."""
import json
import re

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)

MARK = "SENTINEL-MARKER-9f31"


def _lines(capsys):
    out = capsys.readouterr().out
    lines = [l for l in out.splitlines() if l.strip()]
    usage = []
    for l in lines:
        try:
            d = json.loads(l)
        except Exception:
            continue
        if d.get("event") == "usage":
            usage.append(d)
    assert usage, "no usage lines captured"
    return usage


def test_usage_lines_shape_and_leaks(capsys):
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1,
                                  "method": "initialize"})
    assert r.status_code == 200
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 2,
                                  "method": "tools/list"})
    assert r.status_code == 200
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 3,
                                  "method": "tools/call",
                                  "params": {"name": "validate_iban",
                                             "arguments": {"iban": MARK}}})
    assert r.status_code == 200
    r = client.post("/api/v1/validate/iban", json={"iban": MARK})
    assert r.status_code in (200, 400)
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 9,
                                  "method": MARK + "-evil"})
    us = _lines(capsys)
    by = {}
    for d in us:
        by[(d["surface"], d.get("method"), d.get("route"))] = d
    assert by[("mcp", "initialize", None)]["status"] == "ok"
    assert by[("mcp", "tools/list", None)]["status"] == "ok"
    call = by[("mcp", "tools/call", None)]
    assert call["name"] == "validate_iban"
    rest = by[("rest", None, "/api/v1/validate/iban")]
    assert rest["status"] in ("ok", "refused")
    inv = by[("mcp", "invalid", None)]
    assert inv["status"] == "refused"
    blob = "\n".join(json.dumps(d, sort_keys=True) for d in us)
    assert MARK not in blob
    assert "testclient" not in blob.lower()
    assert "python-httpx" not in blob and "Mozilla" not in blob
    for d in us:
        assert set(d) <= {"event", "surface", "method", "name", "route",
                          "status"}, d
