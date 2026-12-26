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


# ---------------------------------------------------------------- item 2
def test_binding_simple_chain():
    out = _value("a = 1+1; b = a*3; b")
    assert out["value"] in (6, "6", 6.0), out


def test_binding_pilot_shape_vars_header():
    # forme exacte du cluster 400 du pilot (56 syntaxe + resource bloat)
    out = _value("vars: k, d, W, q; R=sqrt((2*k*q-d/2)^2+W^2/4);"
                 " diff(k^2+q^2-R,k)", decimal_places=10)
    assert out["kind"] == "symbolic", out  # contrat v3 free-symbols
    txt = str(out["value"])
    assert "sqrt" in txt and "k" in txt, txt[:120]


def test_binding_matrix_chain():
    out = _value("X = Matrix([[1,2],[3,4]]); Y = X.T; X*Y")
    txt = str(out["value"]).replace("\n", "").replace(" ", "")
    assert "[[5,11],[11,25]]" in txt, out


def test_binding_bare_final_assignment_named():
    msg = _err("a=1+1; b=a;")
    assert "finale" in msg.lower(), msg[:160]


def test_binding_protected_name_refused():
    msg = _err("solve = 1; solve")
    assert "reserve" in msg.lower(), msg[:160]


def test_binding_double_refused():
    msg = _err("a=1; a=2; a")
    assert "double" in msg.lower(), msg[:160]


def test_binding_over_cap_refused():
    expr = ";".join(["x%d=%d" % (i, i) for i in range(20)]) + ";x0"
    msg = _err(expr)
    assert "16" in msg, msg[:160]


def test_binding_sandbox_not_relaxed():
    msg = _err("p = __import__('os'); p")
    assert "dunder" in msg.lower() or "non autoris" in msg.lower(), msg[:160]
    msg2 = _err("f = lambda t: t; f(1)")
    assert "lambda" in msg2.lower() or "construction" in msg2.lower(), msg2[:160]


def test_binding_equality_segment():
    out = _value("a=0.5; b=1/2; a==b")
    assert out["value"] in (True, "true"), out


# ---------------------------------------------------------------- item 3
def test_seq_symbolic_index_lazy():
    out = _value("seq([10,20,30][k], (k, 0, 2))")
    assert out["value"] == "[10, 20, 30]", out


def test_seq_mod_index_lazy():
    out = _value("seq([10,20,30][Mod(k,3)], (k, 0, 5))")
    assert out["value"] == "[10, 20, 30, 10, 20, 30]", out


def test_seq_nested_bounds_product():
    out = _value("seq((i,j), (i, 1, 2), (j, 1, 2))")
    assert out["value"] == "[(1, 1), (1, 2), (2, 1), (2, 2)]", out


def test_seq_row_tolist_lazy():
    out = _value("seq(Matrix([[7,8],[9,10]]).row(i).tolist(), (i, 0, 1))")
    assert out["value"] == "[[[7, 8]], [[9, 10]]]", out


def test_seq_out_of_range_named_not_crash():
    # row(2) hors matrice 2 lignes : refus nomme (borne legitime), jamais
    # un 200 silencieusement faux.
    r = _post("seq(Matrix([[7,8],[9,10]]).row(i).tolist()[0], (i, 0, 2))")
    assert r.status_code == 400, r.text[:120]


def test_seq_single_bound_regression():
    out = _value("seq(k^2, (k, 1, 3))")
    assert out["value"] == "[1, 4, 9]", out


def test_eigenvals_toplevel_list_pairs():
    out = _value("eigenvals([[4,1],[0,4]])")
    assert out["value"] == "[[4, 2]]", out


def test_eigenvals_N_no_attributeerror():
    out = _value("N(eigenvals(Matrix([[2,0],[0,3]])))")
    txt = str(out["value"])
    assert "2.0" in txt and "3.0" in txt, out


def test_eigenvals_method_map():
    out = _value("Matrix([[2,1],[0,3]]).eigenvals()")
    assert out["kind"] == "map", out


def test_matmul_1x1_scaling():
    out = _value("Matrix([[6]])*Matrix([[1/32,1/16,1/8],[1/4,1/2,1],"
                  "[0,1,1]])", decimal_places=6)
    txt = str(out["value"]).replace("\n", "").replace(" ", "")
    assert "3/16" in txt and "3/2" in txt and "6" in txt, out


def test_matmul_genuine_mismatch_still_refused():
    msg = _err("eye(4)*eye(2)")
    assert "4" in msg and "2" in msg, msg[:180]


def test_binding_matrix_mul_dyn():
    out = _value("X = Matrix([[1,2],[3,4]]); Y = X.T; X*Y")
    txt = str(out["value"]).replace("\n", "").replace(" ", "")
    assert "[[5,11],[11,25]]" in txt, out


def test_nsolve_matrix_column_system_replay_regression():
    # Rejeu after #1: nsolve(Matrix([e1..e4]), [v1..v4], x0) — sympy
    # aplatit les systemes en colonne; le comptage naive comptait la
    # matrice pour 1 equation (REGRESSION capturee, payload i=560).
    out = _value("nsolve(Matrix([x+y-3, x-y-1]), [x, y], [1, 0])",
                 decimal_places=8)
    txt = str(out["value"]).replace("\n", "").replace(" ", "")
    assert "2" in txt and "1" in txt, out


def test_seq_container_nan_zoo_honesty():
    # Rejeu i=645 : un zoo sortant d'un seq (1/0 interne a k=0) sortait
    # en 200 container [zoo, ...] — le gate infini ne savait pas lire les
    # listes Python. desormais refuse nommement.
    r = _post("seq(N(re(1-(2*(sin(N(k*0.523598776,6)-0.174532925)"
             "+sin(0.174532925))/Abs(1-1/((-0.1+1.1*exp(I*N(k*0.523598776,"
             "6)))^2)))^2),5),(k,0,12))")
    assert r.status_code == 400, r.text[:150]
    assert "infini" in r.text or "indefini" in r.text.lower(), r.text[:150]


def test_seq_finite_still_ok():
    out = _value("seq(k^2, (k, 1, 3))")
    assert out["value"] == "[1, 4, 9]", out


# ---- AUDIT 8091447623 (RED #1) : B1-B5 + T1-T4 -----------------------


def test_B1_no_underscore_binding_target():
    for e in ("_foo = 1; 2 + 2", "__builtins__ = {1: 2}; 1 + 1",
              "_x = 3; _x * 2"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:120])
        assert "soulign" in r.text or "dunder" in r.text, (e, r.text[:120])


def test_B2_internal_helpers_not_callable():
    for e in ("_seq_lazy('a=1; a+k', '(k, 1, 3)')",
              "_matmul_dyn(Matrix([[2]]), Matrix([[3]]))",
              "_matindex([1, 2], 0)"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:120])
        assert "soulign" in r.text, (e, r.text[:120])


def test_B3_dict_result_honesty():
    for e in ("Matrix([[1/0, 0], [0, 1]]).eigenvals()", "{1: 1/0}",
              "Matrix([[oo, 0], [0, 1]]).eigenvals()"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:120])
        assert "infini" in r.text or "ind\u00e9fini" in r.text, (e,
                                                                r.text[:120])


def test_B4_N_on_dict_no_crash():
    # MS._Nn(sympy.Dict) plantait ('method' object is not iterable).
    # Par l'endpoint : N() sur un Dict -> valeur \u00e9valu\u00e9e, pas
    # d'AttributeError/TypeError interne.
    r = _post("N(Matrix([[1, 0], [0, 2]]).eigenvals(), 5)")
    assert r.status_code == 200, r.text[:150]


def test_B5_1d_matrix_everywhere():
    # expr, var ET x0 en Matrix 1-D = systeme (repro audit).
    r = _post("nsolve(Matrix([x+y-3, x-y-1]), Matrix([x, y]),"
              " Matrix([1, 1]))")
    assert r.status_code == 200, r.text[:150]
    assert "2.0" in r.text and "1.0" in r.text, r.text[:150]
    r = _post("nsolve([x+y-3, x-y-1], [x, y], Matrix([0, 0]))")
    assert r.status_code == 200, r.text[:150]


def test_T1_symbol_subscript_lazy_is_indexed():
    # Rejeu i=342/i=415 : ss[k] sous seq lazy = Indexed(ss, k), JAMAIS
    # « index hors matrice » (le moteur gel rend ss[k] tel quel).
    out = _value("seq(ss[k], (k, 0, 2))")
    assert out["value"].replace(" ", "") == "[ss[0],ss[1],ss[2]]", out
    out = _value("summation(a[k+1]-a[k], (k, 0, 2))")
    assert out["value"].replace(" ", "") == "-a[0]+a[3]", out
    # Parite de latence gel (payload i=353 SEIR, q 672a4e1a…) : un
    # nsolve dont les inconnues sont des atomes ne doit PAS etre
    # contamine par des Indexed (lambdify casse) — reproduit court.
    out = _value("nsolve([elem(E,1)-elem(E,0)-1, elem(E,0)+elem(E,1)-3],"
                 " [elem(E,0), elem(E,1)], [0, 0])")
    assert out["value"].replace(" ", "").replace("\n", "") \
        == "Matrix([[1.0],[2.0]])", out["value"]


def test_T2_nested_seq_cumulative_budget():
    r = _post("seq(seq(1, (j, 1, 105)), (i, 1, 105))")
    assert r.status_code == 400, r.text[:150]
    assert "cumul" in r.text, r.text[:150]
    r = _post("seq(seq(i + j, (j, 1, 3)), (i, 1, 3))")
    assert r.status_code == 200, r.text[:150]
    assert r.json()["value"] == "[[2, 3, 4], [3, 4, 5], [4, 5, 6]]", r.json()["value"]


def test_T3_scalar_nsolve_unbound_named():
    r = _post("nsolve(x + a - 1, x)")
    assert r.status_code == 400, r.text[:150]
    assert "libre" in r.text and "a" in r.text, r.text[:150]
    assert "convergence" not in r.text, r.text[:150]


def test_T4_unresolved_elem_refused_not_rendered():
    # Cas conteneur reel (Matrix + cle Piecewise symbolique) : refus
    # nomme, JAMAIS de rendu "elem(...)".
    r = _post("Matrix([x0,x1,x2])[Piecewise((0,Eq(k,0)),(1,Eq(k,1)),"
              "(2,True))]")
    assert r.status_code == 400, r.text[:150]
    assert "elem(" in r.text and "HTTP 200" not in r.text, r.text[:150]
    assert "index symbolique" in r.text, r.text[:150]
    # Cas pur symbole : x[k+1] est une expression indexee legtime —
    # rendu Indexed natif "x[k + 1]", jamais la fuite elem().
    out = _value("x[k+1]")
    assert out["value"].replace(" ", "") == "x[k+1]", out
    assert "elem(" not in out["value"], out
