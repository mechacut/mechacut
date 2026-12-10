"""Bundle 170 — /money/tip : le pourboire sur la BONNE base, nommée.

Golds tracés À LA MAIN (jamais copiés du module), sur la définition :
  pre_tax  -> base = subtotal               (20% de 100         = 20.00)
  post_tax -> REFUSÉ (Québec 91.8.1(b), Puerto Rico Ley 9-2018) ; 21.60
              n'est plus que le chiffre de comparaison wrong_base_tip
  fees     -> jamais dans la base de tip, toujours dans le total.
Le split cent-exact est la règle fermée money_split (reste par ordre de
liste).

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
def test_pretax_base():
    from tipkit import tip
    out = tip("100.00", "20", "pre_tax", "8")
    # 100 × 20% = 20.00 ; total = 100 + 8 + 20 = 128.00
    assert out["tip_on"] == "pre_tax"
    assert out["base_used"] == "100.00"
    assert out["tip_amount"] == "20.00"
    assert out["tax_amount"] == "8.00"
    assert out["total"] == "128.00"
    # l'autre base (post_tax = 108) : 108 × 20% = 21.60
    assert out["wrong_base_tip"] == "21.60"
    assert out["wrong_base_total"] == "129.60"


def test_posttax_base_refused_quebec_91_8_1_b():
    """Québec, Regulation respecting the application of the Consumer
    Protection Act, s. 91.8.1(b): "any predetermined amount it contains
    that corresponds to a proportion of the price must be established
    on the basis of a price that excludes the Québec sales tax and
    Canada's Goods and Services Tax;" """
    from tipkit import tip, TipError
    with pytest.raises(TipError) as e:
        tip("100.00", "20", "post_tax", "8")
    assert e.value.field == "tip_on"
    assert "91.8.1(b)" in e.value.message


def test_fees_never_tipped():
    from tipkit import tip
    out = tip("100.00", "20", "pre_tax", "8", fees="15.00")
    # tip reste 20.00 (sur 100), mais total = 100 + 8 + 15 + 20 = 143.00
    assert out["tip_amount"] == "20.00"
    assert out["fees"] == "15.00"
    assert out["total"] == "143.00"


def test_fancy_rate_15():
    from tipkit import tip
    out = tip("47.50", "15", "pre_tax", tax_rate="10")
    # 47.50 × 15% = 7.125 -> 7.13 ; tax = 4.75 ; total = 47.50+4.75+7.13 = 59.38
    assert out["tip_amount"] == "7.13"
    assert out["tax_amount"] == "4.75"
    assert out["total"] == "59.38"


def test_split_three_ways_remainder_order():
    from tipkit import tip
    out = tip("100.00", "20", "pre_tax", "8", participants=["a", "b", "c"])
    # total 128.00 / 3 = 42.666...  floor 42.66, reste 2 cents par ordre.
    assert out["shares"] == [
        {"participant": "a", "share": "42.67"},
        {"participant": "b", "share": "42.67"},
        {"participant": "c", "share": "42.66"},
    ]
    assert out["remainder_cents"] == 2
    assert out["total_after_split"] == "128.00"


def test_split_weighted():
    from tipkit import tip
    out = tip("100.00", "20", "pre_tax", "8",
              participants=[{"name": "a", "weight": 2}, {"name": "b", "weight": 1}])
    # total 128.00, 2:1 -> a 85.33, b 42.67 (somme 128.00)
    assert [s["share"] for s in out["shares"]] == ["85.33", "42.67"]
    assert out["total_after_split"] == "128.00"


def test_refusal_zero_tip():
    from tipkit import tip, TipError
    with pytest.raises(TipError) as e:
        tip("100", "0", "pre_tax")
    assert e.value.field == "tip_rate"


def test_refusal_bad_tip_on():
    from tipkit import tip, TipError
    with pytest.raises(TipError):
        tip("100", "20", "sideways")


def test_refusal_negative_tax():
    from tipkit import tip, TipError
    with pytest.raises(TipError) as e:
        tip("100", "20", "pre_tax", tax_rate="-5")
    assert e.value.field == "tax_rate"


# --------------------------------------------------------- HTTP golds (wired)
def test_http_pretax():
    code, body = _post("/api/v1/money/tip",
                       {"subtotal": "100.00", "tip_rate": "20",
                        "tip_on": "pre_tax", "tax_rate": "8"})
    assert code == 200
    assert body["tip_amount"] == "20.00"
    assert body["total"] == "128.00"
    assert body["wrong_base_tip"] == "21.60"


def test_http_posttax_refused():
    code, body = _post("/api/v1/money/tip",
                       {"subtotal": "100.00", "tip_rate": "20",
                        "tip_on": "post_tax", "tax_rate": "8",
                        "participants": ["a", "b"]})
    assert code == 400
    assert body["error"] == "invalid_input"
    assert body["errors"][0]["field"] == "tip_on"
    assert "91.8.1(b)" in body["errors"][0]["message"]


def test_http_pretax_split():
    code, body = _post("/api/v1/money/tip",
                       {"subtotal": "100.00", "tip_rate": "20",
                        "tip_on": "pre_tax", "tax_rate": "8",
                        "participants": ["a", "b"]})
    assert code == 200
    assert body["tip_amount"] == "20.00"
    assert body["total"] == "128.00"
    assert [s["share"] for s in body["shares"]] == ["64.00", "64.00"]


def test_http_400_zero_tip():
    code, body = _post("/api/v1/money/tip",
                       {"subtotal": "100", "tip_rate": "0"})
    assert code == 400
    assert body["error"] == "invalid_input"


def test_http_determinism_same_bytes():
    payload = {"subtotal": "100.00", "tip_rate": "20",
               "tip_on": "pre_tax", "tax_rate": "8"}
    _, b1 = _post("/api/v1/money/tip", payload)
    _, b2 = _post("/api/v1/money/tip", payload)
    assert b1 == b2


# --------------------------------------------------- routeur (needles x3 langs)
def test_route_en_tip_wrong_base():
    r = client.get("/route", params={
        "q": "20 percent tip on the pre tax subtotal of a 100 dollar bill"})
    tools = r.json()["tools"]
    assert tools and tools[0]["tool"] == "money_tip"


def test_route_fr_pourboire_base():
    r = client.get("/route", params={
        "q": "pourboire sur le sous total du restaurant"})
    tools = r.json()["tools"]
    assert tools and tools[0]["tool"] == "money_tip"


def test_route_pt_gorjeta_conta():
    r = client.get("/route", params={
        "q": "gorjeta de 20 porcento sobre o subtotal da conta"})
    tools = r.json()["tools"]
    assert tools and tools[0]["tool"] == "money_tip"
