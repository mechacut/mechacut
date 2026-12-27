import json

from fastapi.testclient import TestClient

from main import app


def test_compact_sci_quadrature():
    c = TestClient(app)
    r = c.post("/mcp", json={"jsonrpc": "2.0", "id": 1,
                             "method": "tools/call", "params": {
        "name": "mecha_scientific_calc",
        "arguments": {"expr": "N(integrate(1/(1+x**2), (x, 0, oo)))"}}})
    j = r.json()
    assert "result" in j, j
    v = json.loads(j["result"]["content"][0]["text"])["value"]
    assert v.startswith("1.5707963267948966192"), v
