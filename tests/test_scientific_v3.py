# Run 4 T1 (Vince 8062441743 + addendum no-band-aids 8062527079 + exigences
# architecturales Klicky 8062713575) — mecha_scientific_calc v3.
# Familles : sablon AST (lambda/comprehensions/dunders hors), contrat
# symbolique (kind symbolic + free_symbols), anti-shadowing CODATA,
# complexes rendus (pas refusés), Sum/Product doit borné, seq borné (PAS de
# range), systèmes solve + `=` interne normalisé, == à profondeur 0, deg
# robuste, integrate 4 args + quadrature marquée exact:false, primitives
# standard (i/erf/re/im/diag/eye/zeros/ones/N/matrix/dsolve/bell/partitions/
# laplace/hadamard), et gardes DoS intactes.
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


def _refused(expr, msg_part, **kw):
    r = _post(expr, **kw)
    assert r.status_code == 400, (expr, r.status_code, r.text[:220])
    assert msg_part.lower() in r.text.lower(), (expr, r.text[:220])
    return r.json()


# ---------- contrat symbolique (72 « symbole inconnu » du run 4) ----------
def test_symbolic_contract():
    j = _value("expand((x+y)**3)")
    assert j["kind"] == "symbolic" and j["exact"] is True
    assert j["decimal"] is None and j["free_symbols"] == ["x", "y"], j
    assert j["value"] == "x**3 + 3*x**2*y + 3*x*y**2 + y**3", j
    j = _value("diff(sin(a*x), x)")
    assert j["kind"] == "symbolic" and j["value"] == "a*cos(a*x)", j
    j = _value("integrate(x**2, x)")
    assert j["kind"] == "symbolic" and j["free_symbols"] == ["x"], j


# ---------- anti-shadowing CODATA ----------
def test_codata_no_shadowing():
    # c/h/G nus = VARIABLES (plus de 299792458 silencieux)
    assert _value("c")["kind"] == "symbolic"
    j = _value("solve(x - c, x)")
    assert "299792458" not in j["value"], j
    # la physique passe par les noms namespaces
    assert _value("c_light")["value"] == "299792458"
    assert _value("h_planck/h_planck")["value"] == "1"


# ---------- complexes RENDUS, pas refusés (addendum §4) ----------
def test_complex_computes():
    j = _value("sqrt(-4)")
    assert j["kind"] == "complex" and j["value"] == "2*I", j
    assert _value("log(-1)")["value"] == "I*pi"
    j = _value("solve(x**2 + 1, x)")
    assert "I" in j["value"] and "-I" in j["value"], j
    # alias i minuscule + forme implicite 3i
    assert _value("i**2")["value"] == "-1"
    assert _value("2 + 3i")["kind"] == "complex"


# ---------- Sum/Product doit bornes + seq (PAS de range) ----------
def test_sums_and_seq():
    assert _value("Sum(k**2, (k, 1, 100))")["value"] == "338350"
    assert _value("Sum(k**2, (k, 1, 100)).doit()")["value"] == "338350"
    _value("sum(exp(-k), (k, 1, 2))")
    j = _value("seq(2*k, (k, 1, 5))")
    assert j["kind"] == "list" and j["value"] == "[2, 4, 6, 8, 10]", j
    _refused("range(10)", "inconnue")          # range ABOLI (Klicky §1)
    _refused("Sum(k, (k, 1, 10**9))", "limites de ressources")


# ---------- intégrales : 4 args, systèmes, quadrature ----------
def test_integrate_and_solve():
    j = _value("integrate(exp(-x), x, 0, 1)")
    assert j["decimal"].startswith("0.63212"), j
    j = _value("integrate(exp(-u)/(1+u**2), (u, 0, 100))")
    assert j["decimal"] is not None, j
    j = _value("solve([a + b - 5, a - b - 1], [a, b])")
    assert "3" in j["value"] and "2" in j["value"], j
    j = _value("solve(x = 4, x)")
    assert j["value"] in ("[4]", "4"), j


# ---------- == / relations à profondeur 0 ----------
def test_comparisons():
    assert _value("0.5 == 1/2")["value"] == "true"
    assert _value("5 == 5 == 5")["value"] == "true"
    assert _value("2 > 3")["value"] == "false"
    j = _value("x > 3")
    assert j["kind"] == "symbolic" and j["free_symbols"] == ["x"], j
    assert _value("limit((1 + 1/n)**n, n, oo) == E")["value"] == "true"


# ---------- sablon : lambda/compréhensions/dunder/appels inconnus ----------
def test_sandbox_blocks():
    _refused("(lambda f: (lambda x: f(x))(4))(lambda y: y)", "lambda")
    _refused("[x for x in (1, 2)]", "interdit")
    _refused("{k: v for k, v in [(1, 2)]}", "interdit")
    _refused("__import__('os')", "dunder")
    _refused("sqrtt(2)", "sqrt")             # appel inconnu nomme
    _refused("averyveryverylongname1(2)", "averyveryverylongname1")


# ---------- primitives standard du jeu Run 4 ----------
def test_primitives_run4():
    assert _value("erf(0)")["value"] == "0"
    assert _value("erfc(0)")["value"] == "1"
    assert _value("re(2 + 3*I)")["value"] == "2"
    assert _value("im(2 + 3*I)")["value"] == "3"
    assert _value("zeros(2, 2)")["kind"] == "matrix"
    assert _value("ones(2)")["kind"] == "matrix"
    assert _value("partitions(5)")["value"] == "7"
    assert _value("bell(3)")["value"] == "5"
    assert _value("hadamard_product(Matrix([[1,2],[3,4]]),"
                  " Matrix([[2,0],[0,3]]))")["kind"] == "matrix"
    assert _value("laplace_transform(t, t, s)[0]") is not None


# ---------- deg robuste (run 4 : « ) deg » cassait) ----------
def test_deg_sugar():
    # sémantique UNIQUE du postfixe : X deg = X en degrés converti en radians.
    assert _value("sin(30 deg)")["value"] == "1/2"
    j = _value("(acos(0)) deg")
    assert j["decimal"].startswith("0.0274155"), j
    # pour rendre un radian en degrés : * 180/pi
    assert _value("acos(0) * 180/pi")["value"] == "90"


# ---------- gardes DoS/sécurité intactes ----------
def test_guards_intact():
    _refused("9**9**9", "limites de ressources")
    _refused("2**(10**10)", "limites de ressources")
    r = _post("Matrix([[1,2],[3,4]]) * Matrix([[1],[2],[3]])")
    assert r.status_code == 400 and "lignes/colonnes" in r.text, r.text


def test_engine_version():
    assert _value("2+2")["engine_version"] == "1.1.0"


# ================= RED 8065892617 — regressions verrouillees =============

def test_red_b1_lambda_poc_neutre():
    # Les deux PoC exacts du verdict (vars: devant le gate, + 0i).
    _refused("vars: x; (lambda f,n: f(f,n))(lambda s,n: 1 if n<=1 "
             "else n*s(s,n-1), 5)", "lambda")
    _refused("(lambda f,n: f(f,n))(lambda s,n: 1 if n<=1 else n*s(s,n-1), 5)"
             " + 0i", "interdit")


def test_red_b2_attribut_dunder():
    _refused("Matrix([[1]]).__class__", "dunder")
    _refused("sin(1).__class__", "dunder")
    j = _value("Matrix([[1,2],[3,4]]).det()")   # méthode sûre toujours OK
    assert j["value"] == "-2", j


def test_red_b3_abs_min_max_round():
    assert _value("abs(-3)")["value"] == "3"
    assert _value("Abs(-3)")["value"] == "3"
    assert _value("min(1, 2, 3)")["value"] == "1"
    assert _value("max(2, 5)")["value"] == "5"
    assert _value("min([1, 2, 3])")["value"] == "1"
    assert _value("round(2.567, 2)")["decimal"].startswith("2.57") or \
        _value("round(2.567, 2)")["value"].startswith("2.57")


def test_red_b4_exact_honnete():
    j = _value("N(pi, 50)", decimal_places=50)
    assert j["exact"] is False, j
    # -oo embarque -> refus nomme, jamais 200
    _refused("integrate(1/sqrt(2*(u-1/3*u**3-u)), (u, 0, 1))", "infini")


def test_red_b4_quadrature_oscillante():
    # Le cas oracle du verdict : soit refuse, soit 200 exact:false PROCHE de
    # la verite (0.36739355...) — jamais 200 exact:true faux.
    j = _post("exp(1)/pi*integrate((2*cos(w)+w*sin(w))/(4+w**2),(w,0,1000))")
    if j.status_code == 200:
        d = j.json()
        assert d["exact"] is False, d
        assert d["decimal"].startswith("0.36"), d
    else:
        assert j.status_code == 400, j.text


def test_red_c1_sommes_imbriquees_cap():
    _refused("Sum(1, (a, 1, 500), (b, 1, 500))", "limites de ressources")


def test_red_c2_somme_dans_produit():
    j = _value("2*Sum(k, (k, 1, 5))")
    assert j["value"] == "30", j


def test_red_c3_dsolve_e_I_deg_sum_matrices():
    j = _value("dsolve(Derivative(y(t), t) - y(t), y(t))")
    assert "exp" in j["value"], j
    j = _value("vars: e; diff(e^2, e)")
    assert j["value"] == "2*e", j
    assert _value("Sum(e, (e, 1, 3))")["value"] == "6"
    assert _value("3I")[ "value"] == "3*I"
    j = _value("floor(Matrix([[1.5, 2.7], [3.1, 4.9]]))")
    assert j["kind"] == "matrix" and "1" in j["value"], j
    j = _value("sum([Matrix([[1, 2], [3, 4]]), Matrix([[10, 20], [30, 40]])])")
    assert j["kind"] == "matrix" and "11" in j["value"], j
    assert _value("degree + 1")["kind"] == "symbolic"
    assert _value("sum(k, k, 1, 10)")["value"] == "55"
    j = _value("Matrix([[1, 2], [3, 4]]).row(0)")
    assert j["kind"] in ("matrix", "list") and "1" in j["value"], j
