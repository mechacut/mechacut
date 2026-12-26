"""SPEC 8088410343 — correctifs ciblés des clusters 400 du pilot Run 5.

Item 1 : nsolve multivarié (systèmes, guesses vectoriels, x0 validé,
symboles libres NOMMÉS, jamais de domain_error mensonger).
Item 2 : affectations locales bornées (`a = e1; b = e2; final`).
Item 3 : seq lazy sur index symbolique + bornes imbriquées, eigenvals
cohérents (N sans AttributeError), produit 1×1 × m×n = scaling scalaire.

Tirs par l'ENDPOINT (pas le helper interne) — barrière d'audit.
"""
import math

import pytest  # noqa: F401  (marqueurs/xfails éventuels)
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
URL = "/api/v1/mecha/scientific-calc"


def _post(expr, **kw):
    return client.post(URL, json={"expr": expr, **kw})


def _value(expr, **kw):
    r = _post(expr, **kw)
    assert r.status_code == 200, (expr, r.status_code, r.text[:220])
    return r.json()


def _err(expr, code="parse_error"):
    r = _post(expr)
    assert r.status_code == 400, (expr, r.status_code, r.text[:220])
    body = r.json()
    msg = str(body)
    assert code in msg, (expr, msg[:220])
    return msg


# ---------------------------------------------------------------- item 1
def test_nsolve_system_with_x0():
    # x^2+y=4, y=x+1  ->  x^2+x-3=0 -> x=(-1+sqrt13)/2, y=x+1
    out = _value("nsolve([x**2+y-4, y-x-1], [x, y], [1, 1])",
                 decimal_places=10)
    txt = str(out["value"]).replace("\n", "")
    xa = (-1 + math.sqrt(13)) / 2.0
    # troncature stable (le rendu porte 30 chiffres, pas %.6f)
    a6, b6 = ("%.6f" % xa)[:-1], ("%.6f" % (xa + 1))[:-1]
    assert a6 in txt and b6 in txt, out


def test_nsolve_system_vector_guess_fallback():
    # pas de x0 : guesses VECTORIELS de dim n (jamais scalaires)
    out = _value("nsolve([x**2+y-4, y-x-1], [x, y])", decimal_places=10)
    xa = (-1 + math.sqrt(13)) / 2.0
    assert ("%.6f" % xa)[:-1] in str(out["value"]).replace("\n", ""), out


def test_nsolve_system_eq_form():
    out = _value("nsolve([Eq(x+y-3, 0), Eq(x-y-1, 0)], [x, y], [1, 0])",
                 decimal_places=8)
    txt = str(out["value"]).replace("\n", "")
    assert "2." in txt and "1." in txt, out


def test_nsolve_trig_system():
    # x=cos(y), y=sin(x) — système connu, convergence depuis (0.5, 0.5)
    out = _value("nsolve([cos(x)-y, sin(y)-x], [x, y], [0.5, 0.5])",
                 decimal_places=8)
    txt = str(out["value"]).replace("\n", "")
    assert "0.69481969" in txt and "0.76816915" in txt, out


def test_nsolve_unbound_symbol_is_named():
    msg = _err("nsolve([x+y-3, x-z], [x, y], [1, 1])")
    assert "z" in msg and "libre" in msg.lower(), msg[:200]


def test_nsolve_x0_dim_mismatch_named():
    msg = _err("nsolve([x**2+y-4, y-x-1], [x, y], [1])")
    assert "dimension" in msg.lower(), msg[:200]


def test_nsolve_scalar_path_unchanged():
    out = _value("nsolve(x**2-2, x)", decimal_places=8)
    assert abs(float(out["value"]) - math.sqrt(2)) < 1e-7, out


def test_nsolve_dim_mismatch_eqs_vs_vars():
    msg = _err("nsolve([x**2-2, y-1], [x], [1])")
    assert "equation" in msg.lower() or "dimension" in msg.lower(), msg
