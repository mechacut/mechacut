# Klicky 01-01 — fix bugs A + B du moteur 1.2.2.
#
# BUG A : N(x, n) rendait le FLOAT re-inflate a 20 chiffres signifi-
#         catifs -> bruit binaire expose ("13.851350784301757813" pour
#         N(1025/74, 6)). Regle : jamais plus de chiffres significatifs
#         que le Float n'en porte (d = floor((_prec-1)*log10(2))).
# BUG B : decimal_places comptait des CHIFFRES SIGNIFICATIFS. Il compte
#         desormais les DECIMALES APRES LA VIRGULE quand il est pose
#         explicitement. SENTINELLE : decimal_places == 20 est le DEFAUT
#         du schema -> elle garde la semantique historique « plafond a 20
#         chiffres significatifs » (bornee par les chiffres reels du
#         Float) pour que les appels par defaut et les pins geles ne
#         derivent pas. dp == 0 garde l'arrondi a l'unite.
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
URL = "/api/v1/mecha/scientific-calc"


def _post(expr, **kw):
    return client.post(URL, json={"expr": expr, **kw})


def _value(expr, **kw):
    r = _post(expr, **kw)
    assert r.status_code == 200, (expr, r.status_code, r.text[:200])
    return r.json()


# ---------------- BUG A — les 2 repros exacts de Klicky ----------------
def test_bug_a_N_1025_74_6_default_dp():
    # dp=20 (defaut) -> EXACTEMENT 6 chiffres significatifs corrects.
    j = _value("N(1025/74, 6)", decimal_places=20)
    assert j["value"] == "13.8514", j
    assert j["decimal"] == "13.8514", j
    assert j["kind"] == "number" and j["exact"] is False, j


def test_bug_a_N_pi_10_default_dp():
    # dp=20 (defaut) -> 10 chiffres significatifs corrects, pas de bruit.
    j = _value("N(pi, 10)", decimal_places=20)
    assert j["value"] == "3.141592654", j
    assert j["decimal"] == "3.141592654", j
    assert j["exact"] is False, j


# ------- BUG B — les repros exacts : decimales, pas chiffres sig. ------
def test_bug_b_float_dp2_is_two_decimals():
    # ancien "14." (2 chiffres SIGNIF) -> attendu "13.85" (2 DECIMALES).
    j = _value("N(1025/74, 6)", decimal_places=2)
    assert j["value"] == "13.85", j
    assert j["decimal"] == "13.85", j


def test_bug_b_float_dp6_is_six_decimals():
    # le contrat decimales depasse le plafond de chiffres sig du Float :
    # c'est la demande EXPLICITE de l'utilisateur, rendue fidele a la
    # valeur du Float -> "13.851351", plus "13.8514" (semantique sig).
    j = _value("N(1025/74, 6)", decimal_places=6)
    assert j["value"] == "13.851351", j
    assert j["decimal"] == "13.851351", j


def test_bug_b_rational_dp4_is_four_decimals():
    # ancien "13.85" (4 chiffres SIGNIF) -> attendu "13.8514" (4 DECIMALES).
    j = _value("1025/74", decimal_places=4)
    assert j["value"] == "1025/74", j           # forme exacte intacte
    assert j["decimal"] == "13.8514", j
    assert j["kind"] == "rational" and j["exact"] is True, j


def test_bug_b_rational_negative_symmetric():
    j = _value("-1025/74", decimal_places=4)
    assert j["value"] == "-1025/74", j
    assert j["decimal"] == "-13.8514", j        # HALF_EVEN symetrique


# -------- SENTINELLE : dp==20 garde la semantique chiffres sig ---------
def test_sentinel_dp20_keeps_sig_cap_20():
    # N(pi,50) est un Float a 50 chiffres ; dp=20 (defaut) -> plafond a
    # 20 chiffres SIGNIFICATIFS, rendu gele Klicky (19 decimales).
    j = _value("N(pi, 50)", decimal_places=20)
    assert j["value"] == "3.1415926535897932385", j
    assert j["decimal"] == "3.1415926535897932385", j
    assert j["exact"] is False, j


def test_sentinel_dp_default_is_dp20():
    # ne pas poser decimal_places == le poser a 20 : memes octets.
    a = _value("N(pi, 50)")
    b = _value("N(pi, 50)", decimal_places=20)
    assert a["sha256"] == b["sha256"], (a, b)


def test_explicit_dp50_counts_decimals_on_float():
    # dp!=20 -> DECIMALES : N(pi,50) a 50 decimales = 51 chiffres rendus.
    j = _value("N(pi, 50)", decimal_places=50)
    v = j["value"]
    assert v.startswith("3.1415926535897932384626433832795028841971693993751"), v
    assert len(v.split(".")[1]) == 50, v


# ----------------- dp == 0 : arondi a l'unite, propre -------------------
def test_dp0_rational_unchanged():
    # pin légitime inchangée : 2.7 -> "3" (int(v.round(0))), sans point.
    j = _value("2.7", decimal_places=0)
    assert j["decimal"] == "3", j


def test_dp0_float_no_garbage():
    # l'ancien str(N(v, 0)) rendait "0.e+1" ; la voie Float dp=0 rend
    # desormais la forme entiere propre.
    j = _value("N(1025/74, 6)", decimal_places=0)
    assert j["value"] == "14", j
    assert j["decimal"] == "14", j


# ------------- HALF_EVEN deterministe (nombres bancaires) ---------------
def test_half_even_ties():
    assert _value("1/4", decimal_places=1)["decimal"] == "0.2", "tie 0.25 -> 0.2"
    assert _value("3/4", decimal_places=1)["decimal"] == "0.8", "tie 0.75 -> 0.8"


# ------------- Repro additionnels demands par Klicky --------------------
def test_N_2_3_3_dp2():
    j = _value("N(2/3, 3)", decimal_places=2)
    assert j["value"] == "0.67", j


def test_N_1_2_20_dp1():
    j = _value("N(1/2, 20)", decimal_places=1)
    assert j["value"] == "0.5", j


# ------------- Liste de non-regression (OK live par Klicky) -------------
def test_regression_sci_notation_small():
    # 1.6e-19*2 : rationnel exact, dp=20 sentinelle -> rendu gele intact.
    j = _value("1.6e-19 * 2", decimal_places=20)
    assert j["value"] == "1/3125000000000000000", j
    assert j["decimal"] == "3.2000000000000000000e-19", j
    assert j["kind"] == "rational" and j["exact"] is True, j
    assert _value("6.022e23", decimal_places=2)["value"] == \
        "602200000000000000000000"


def test_regression_primitives():
    assert _value("floor(7/2)", decimal_places=0)["decimal"] == "3"
    assert _value("ceil(3.2)", decimal_places=0)["decimal"] == "4"
    assert _value("binomial(5, 2)", decimal_places=0)["value"] == "10"
    assert _value("solve(t**2 - 5*t + 6, t)")["value"] == "[2, 3]"
    assert _value("0.1 + 0.2")["decimal"] == "0.3"
    assert _value("sin(30 deg)", decimal_places=6)["decimal"] == "0.5"


def test_regression_quadrature_default_dp():
    # quadrature -> Float 20 chiffres ; sentinelle dp=20 rend toujours
    # les 20 chiffres sign. sans bruit (pin mcp_compact identique).
    j = _value("N(integrate(1/(1+x**2), (x, 0, oo)))")
    assert j["value"].startswith("1.5707963267948966192"), j


# --------------------- Contrat : purete / reproductibilite --------------
def test_same_request_same_bytes():
    j1 = _value("N(1025/74, 6)", decimal_places=6)
    j2 = _value("N(1025/74, 6)", decimal_places=6)
    assert j1["sha256"] == j2["sha256"], (j1, j2)


def test_engine_version_122():
    assert _value("2+2")["engine_version"] == "1.2.2"
