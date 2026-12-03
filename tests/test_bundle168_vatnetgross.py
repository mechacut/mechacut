"""Bundle 168 — /money/vat-net-gross : HT<->TTC + le piège ×(1−r) RENDU NOM.

Golds tracés À LA MAIN (jamais copiés du module), sur la définition :
  TTC = HT × (1 + r/100)   =>   HT = TTC ÷ (1 + r/100)
Chaîne d'ancrage : daftra (UAE 5 %), percentages.co.uk / keisoku
(« 120 includes 20 % VAT -> pretax = 120/1.2 = 100, not 120×0.8=96 »).

Oracle : chaque valeur est posée à la main ci-dessous, jamais relue de
l'implémentation.
"""
import pytest
from fastapi.testclient import TestClient

import main as m

client = TestClient(m.app)


def _post(url, body):
    r = client.post(url, json=body)
    return r.status_code, r.json()


# ------------------------------------------------------- module-level golds
def test_gross_to_net_20pct():
    from vatnetkit import vat_net_gross
    out = vat_net_gross("120", "20", "gross_to_net")
    # 120 TTC / 1.2 = 100 HT ; VAT 20 ; piège 120*0.8 = 96 ; écart 4.
    assert out["net_exclusive"] == "100"
    assert out["gross_inclusive"] == "120"
    assert out["vat"] == "20"
    assert out["wrong_multiply"] == "96"
    assert out["wrong_gap"] == "4"


def test_net_to_gross_20pct():
    from vatnetkit import vat_net_gross
    out = vat_net_gross("100", "20", "net_to_gross")
    assert out["net_exclusive"] == "100"
    assert out["gross_inclusive"] == "120"
    assert out["vat"] == "20"
    # pas de wrong_* sur une demande HT->TTC (le piège n'existe que
    # dans le sens de la décote).
    assert "wrong_multiply" not in out
    assert "wrong_gap" not in out


def test_gross_to_net_5pct_recurrent():
    from vatnetkit import vat_net_gross
    out = vat_net_gross("100", "5", "gross_to_net")
    # 100 / 1.05 = 95.238095... (récurrent, Decimal exact à 28 chiffres)
    assert out["net_exclusive"].startswith("95.23809")
    assert out["vat"].startswith("4.76190")


def test_net_to_gross_exact_cents():
    from vatnetkit import vat_net_gross
    out = vat_net_gross("200", "8.25", "net_to_gross")
    # 200 × 1.0825 = 216.50 ; VAT 16.50.
    assert out["gross_inclusive"] == "216.5"
    assert out["vat"] == "16.5"


def test_zero_rate_no_trap():
    from vatnetkit import vat_net_gross
    out = vat_net_gross("1", "0", "gross_to_net")
    assert out["net_exclusive"] == "1"
    assert out["vat"] == "0"
    assert "net equals gross" in out["note"]


def test_alias_ttc_to_ht():
    from vatnetkit import vat_net_gross
    out = vat_net_gross("120", "20", "ttc_to_ht")
    assert out["direction"] == "gross_to_net"
    assert out["net_exclusive"] == "100"


def test_alias_ht_to_ttc():
    from vatnetkit import vat_net_gross
    out = vat_net_gross("100", "20", "ht_to_ttc")
    assert out["direction"] == "net_to_gross"
    assert out["gross_inclusive"] == "120"


def test_refusal_negative_rate():
    from vatnetkit import vat_net_gross, VatNetError
    with pytest.raises(VatNetError) as e:
        vat_net_gross("100", "-5", "net_to_gross")
    assert e.value.field == "rate"


def test_refusal_unknown_direction():
    from vatnetkit import vat_net_gross, VatNetError
    with pytest.raises(VatNetError):
        vat_net_gross("100", "20", "sideways")


def test_refusal_boolean_amount():
    from vatnetkit import vat_net_gross, VatNetError
    with pytest.raises(VatNetError):
        vat_net_gross(True, "20", "net_to_gross")


# --------------------------------------------------------- HTTP golds (wired)
def test_http_gross_to_net():
    code, body = _post("/api/v1/money/vat-net-gross",
                       {"amount": "120", "rate": "20",
                        "direction": "gross_to_net"})
    assert code == 200
    assert body["net_exclusive"] == "100"
    assert body["wrong_multiply"] == "96"
    assert body["wrong_gap"] == "4"


def test_http_net_to_gross():
    code, body = _post("/api/v1/money/vat-net-gross",
                       {"amount": "100", "rate": "20",
                        "direction": "net_to_gross"})
    assert code == 200
    assert body["gross_inclusive"] == "120"
    assert body["vat"] == "20"


def test_http_400_negative_rate():
    code, body = _post("/api/v1/money/vat-net-gross",
                       {"amount": "100", "rate": "-5",
                        "direction": "net_to_gross"})
    assert code == 400
    assert body["error"] == "invalid_input"
    assert any(f["field"] == "rate" for f in body["errors"])


def test_http_400_missing_direction():
    code, body = _post("/api/v1/money/vat-net-gross",
                       {"amount": "100", "rate": "20"})
    assert code == 400
    assert body["error"] == "invalid_input"
    assert any("direction" in f["field"] for f in body["errors"])


def test_http_determinism_same_bytes():
    payload = {"amount": "120", "rate": "20", "direction": "gross_to_net"}
    _, b1 = _post("/api/v1/money/vat-net-gross", payload)
    _, b2 = _post("/api/v1/money/vat-net-gross", payload)
    assert b1 == b2


# --------------------------------------------------- routeur (needles x3 langs)
def test_route_en_vat_net_gross():
    r = client.get("/route", params={
        "q": "what is the net price before VAT if 120 includes 20 percent"})
    tools = r.json()["tools"]
    assert tools and tools[0]["tool"] == "money_vatnetgross"


def test_route_fr_tva_ht_ttc():
    r = client.get("/route", params={
        "q": "120 euros TTC à 20 pour cent, quel est le HT"})
    tools = r.json()["tools"]
    assert tools and tools[0]["tool"] == "money_vatnetgross"


def test_route_pt_bruto_liquido_taxa():
    r = client.get("/route", params={
        "q": "120 com taxa de 20 porcento, qual o valor sem o imposto"})
    tools = r.json()["tools"]
    assert tools and tools[0]["tool"] == "money_vatnetgross"
