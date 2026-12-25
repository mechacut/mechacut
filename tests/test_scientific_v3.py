import re
import time
import sympy

import mecha_scientific as ms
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


# ========== RED2 8067956481 + addendum + scope 8068023878 ==========

def test_red2_1_exact_honnete_embarque():
    # Mul(..., Float) et N() bruts ne portent plus exact:true. Valeur de
    # reference analytique 3*pi*exp(-2) = 0.42460... (validee par deux
    # methodes mpmath : quadosc/pi-points et chunk 250/500 concordants).
    j = _value("exp(1)/pi*integrate((2*cos(w)+w*sin(w))/(4+w**2),(w,0,1000))"
               if False else "integrate((2*cos(w)+w*sin(w))/(4+w**2),"
                            " (w, 0, 1000))")
    assert j["exact"] is False, j
    assert j["decimal"].startswith("0.4246"), j
    j = _value("erf(1)")
    assert j["exact"] is True and j["kind"] == "irrational" \
        and j["value"] == "erf(1)", j
    assert j["decimal"].startswith("0.8427"), j


def test_red2_2_quadrature_symbolique_sauvee():
    j = _value("integrate(exp(-x**2), (x, -oo, oo))")
    assert "pi" in j["value"], j
    j = _value("integrate(sin(a*x), (x, 0, 1))")
    assert j["kind"] in ("symbolic", "irrational"), j
    assert "Piecewise" in j["value"] or "cos" in j["value"], j


def test_red2_3_sum_start_et_chaines():
    j = _value("sum([1, 2, 3], 10)")
    assert j["value"] == "16", j
    _refused("sum(['a', 'b', 'c'], '')", "cha")
    assert _value("sum([Matrix([[1, 2]]), Matrix([[10, 20]])])") is not None


def test_red2_4_mod_matrix_scalaire():
    j = _value("Mod(Matrix([[1, 2], [3, 4]]), 2)")
    assert j["kind"] == "matrix" and "1" in j["value"], j
    j = _value("Mod(Matrix([[1, 2], [3, 4]]), Matrix([[1, 1], [1, 1]]))")
    assert j["kind"] == "matrix", j


def test_red2_5_refus_propage_dans_expression():
    # Le dict de refus au milieu d'un produit ne doit JAMAIS se muer en
    # "liste*entier" menteur (payloads #90/#93). Singularite 1/x sur
    # [-1, 1] : refus nomme "indefini/infini", pas un message d'operateur.
    r = _post("2*integrate(1/x, (x, -1, 1)) + 1")
    assert r.status_code == 400, r.text[:150]
    assert "liste" not in r.text, r.text[:200]
    # 4*sqrt(6)*integrate(1/sqrt(3x^2+2), (x,0,1e12)) = asinh legitime -> 200
    j = _value("4*sqrt(6)*integrate(1/sqrt(3*x**2+2), (x, 0, 10**12))")
    assert j is not None
    # 1/sqrt(negatif) : 200 complexe exact:false ou refus nomme, jamais toxique
    r = _post("4*sqrt(6)*integrate(1/sqrt(2*(u-u**2-u**3/3)), (u, -0.5, 0))")
    assert r.status_code in (200, 400), r.text[:150]
    if r.status_code == 200:
        assert r.json()["exact"] is False, r.json()


def test_red2_6_tan_matrix_exp_liste_round_decimal():
    assert _value("tan(Matrix([[0, 1], [1, 0]]))")["kind"] == "matrix"
    j = _value("exp([[1, 0], [0, 2]])")
    assert j["kind"] == "matrix", j
    # Decimal HALF_UP exact : 0.615 -> 0.62 (l'IEEE binaire donnait 0.61)
    assert _value("round(0.615, 2)")["value"] == "31/50", _value("round(0.615, 2)")
    assert _value("round(2.675, 2)")["value"] == "67/25", _value("round(2.675, 2)")
    j = _value("round((1+2*i)/3, 5)")
    assert j is not None


def test_scope_a11_a6_a7():
    assert _value("summation(i, (i, 1, 3))")["value"] == "6"
    j = _value("cross([1, 0, 0], [0, 1, 0])")
    assert j["kind"] == "matrix" and "1" in j["value"], j
    j = _value("matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]])")
    assert j["kind"] == "matrix" and "19" in j["value"], j
    assert _value("Mean([1, 2, 3])")["value"] == "2"
    j = _value("dsolve(Eq(Derivative(E(t), t), k*E(t)), E(t))")
    assert "E(" in j["value"], j
    j = _value("MatrixSymbol('A', 2, 2)**2")
    assert "A**2" in j["value"], j
    assert _value("Permutation([0, 2, 1])") is not None
    j = _value("[[1, 2], [3, 4]] * [[5, 6], [7, 8]]")
    assert j["kind"] == "matrix" and "19" in j["value"], j
    assert _value("[[1, 0], [0, 1]]**2")["kind"] == "matrix"
    assert _value("9 - Matrix([[1, 2], [3, 4]])")["kind"] == "matrix"
    assert _value("abs(Matrix([[1, -2]]))")["kind"] == "matrix"
    j = _value("Sum(Mod(floor(Matrix([13, 7])/2**k), 2), (k, 0, 3))")
    assert j is not None
    assert _value("Matrix(3, 3, {(0, 1): 1, (1, 0): 1})")["kind"] == "matrix"
    # RED3 #2 : elem() doit se RESOUDRE, pas ressortir brut
    assert _value("Sum(Matrix([1, 2, 3])[x], (x, 0, 2))")["value"] == "6"
    j = _value("nsolve(x - sin(1), x)", decimal_places=6)
    assert j["decimal"].startswith("0.84147"), j


def test_scope_400_maintenus():
    _refused("Matrix(3, 3, lambda i, j: i + j)", "lambda")
    _refused("[i for i in (0, 1, 2)]", "interdit")
    _refused("range(5)", "inconnue")
    _refused("chr(65)", "inconnue")
    _refused("foo(1)", "foo")
    _refused("list(Matrix([[1, 2]]))", "inconnue")
    _refused("[1, 2] * 1000000", "liste")


def test_red3_broadcast_and_div_elementwise():
    # RED3 #1 : broadcast elementwise (eye ne touchait que la diagonale)
    def _flat(s):
        return re.sub(r"\s+", "", s)

    j = _value("9 - Matrix([[1, 2], [3, 4]])")
    assert j["kind"] == "matrix", j
    assert _flat(j["value"]) == "Matrix([[8,7],[6,5]])", j
    j = _value("Matrix([[1, 2, 3], [4, 5, 6]]) + 1")
    assert j["kind"] == "matrix" and "2,3,4" in _flat(j["value"]).replace(",", ","), j
    assert _flat(j["value"]) == "Matrix([[2,3,4],[5,6,7]])", j
    j = _value("abs(Matrix([[-2, -1], [0, 1]]) + 1)"
               " - abs(Matrix([[-2, -1], [0, 1]]) - 1)")
    assert _flat(j["value"]) == "Matrix([[-2,-2],[0,2]])", j
    # #385 : ceil(M/(M+1)) elementwise
    j = _value("ceil(Matrix([[0, 2], [3, 0]])"
               " / (Matrix([[0, 2], [3, 0]]) + 1))")
    assert _flat(j["value"]) == "Matrix([[0,1],[1,0]])", j


def test_red4_index_hors_limites_et_2d():
    # RED4 #1 : OOB en 200 interdit — 400 nomme, zero "elem("
    for e in ("Sum(Matrix([1, 2, 3])[x], (x, 0, 5))",
              "Product(Matrix([2, 3, 4])[x], (x, 0, 5))"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:120])
        assert "elem(" not in r.text, (e, r.text[:120])
    # RED4 #2 : indexation 2D symbolique dans les sommes
    j = _value("Sum(Matrix([[1, 2], [3, 4]])[x, x], (x, 0, 1))")
    assert j["value"] == "5", j


def test_red5_formes_exactes_retablies():
    # RED5 8071200671 : le trig-first degradaient les fermees licites
    for e, want in (("integrate(sin(x), (x, 0, pi))", "2"),
                    ("integrate(sin(x)**2, (x, 0, pi))", "pi/2"),
                    ("integrate(sin(1000*x), (x, 0, pi))", "0"),
                    ("integrate(tan(x), (x, -1, 1))", "0"),
                    ("integrate(cos(x), (x, 0, pi/2))", "1"),
                    ("integrate(tan(x), (x, 0, pi/4))",
                     "-log(sqrt(2)/2)")):
        j = _value(e)
        assert j["exact"] is True, (e, j)
        got = re.sub(r"\s+", "", j["value"])
        assert got == want or sympy.simplify(
            sympy.sympify(got) - sympy.sympify(want)) == 0, (e, j)
    # Si(1) licite : recale mais d'accord -> exact:true conserve
    j = _value("integrate(sin(x)/x, (x, 0, 1))")
    assert j["exact"] is True and "Si" in j["value"], j
    # sin(1/x) ferme a 1.57 s sous budget 2.0 s -> -Ci(1)+sin(1) exact
    j = _value("integrate(sin(1/x), (x, 0, 1))")
    assert j["exact"] is True and "Ci(1)" in j["value"], j
    # les deux quadratures ORACLE restent exact:false
    j = _value("exp(1)/pi*integrate((2*cos(w)+w*sin(w))/(4+w**2),"
               " (w, 0, 1000))")
    assert j["exact"] is False and j["decimal"].startswith("0.367393"), j
    j = _value("exp(1)/pi*integrate((2*cos(w)+w*sin(w))/(4+w**2),"
               " (w, 0, 10))")
    assert j["exact"] is False and j["decimal"].startswith("0.434469"), j


def test_red6_time_call_sans_fuite_de_threads():
    # RED6 8072452258 : _time_call ne doit laisser AUCUN thread zombie.
    import threading
    e10 = ("exp(1)/pi*integrate((2*cos(w)+w*sin(w))/(4+w**2),"
           " (w, 0, 10))")
    before = threading.active_count()
    out = ms._compute_contract(e10, 12, False, False)   # in-process, main
    assert threading.active_count() == before, (
        "thread leak: %d -> %d" % (before, threading.active_count()))
    assert out.get("exact") is False and out.get("decimal", "").startswith(
        "0.434469"), out
    # le delai SIGALRM doit DEGAGER immediatement (pas de cumul)
    for _ in range(3):
        ms._compute_contract(e10, 12, False, False)
    assert threading.active_count() == before


def test_red6_determinisme_sequentiel():
    # Le flake produit : I_20 (timeout symbolique -> quadrature) suivi de
    # sin(1/x) devait rester 200 exact:true.
    _post("exp(1)/pi*integrate((2*cos(w)+w*sin(w))/(4+w**2), (w, 0, 20))")
    j = _value("integrate(sin(1/x), (x, 0, 1))")
    assert j["exact"] is True and j["value"] == "-Ci(1) + sin(1)", j

def test_red7_symtimeout_frappe_les_except_exception():
    # RED7 #1 : une heuristic sympy a `except Exception:` ne doit pas
    # avaler le delai — _SymTimeout est un BaseException.
    def _swallower():
        try:
            while True:
                pass
        except Exception:
            return "swallowed"
    t0 = time.monotonic()
    try:
        ms._time_call(_swallower, 0.3)
        raise AssertionError("delai avale par except Exception")
    except ms._SymTimeout:
        pass
    assert time.monotonic() - t0 < 1.5


def test_red7_budget_clampe_sur_minuteur_externe():
    # RED7 #2 : un ITIMER_REAL externe plus court que le budget doit
    # sonner a SON echeance et etre delegue, pas differes.
    import signal
    class _OuterFired(BaseException):
        pass

    def _outer_handler(signum, frame):
        raise _OuterFired()

    def _slow():
        time.sleep(2.0)
        return "late"

    old = signal.signal(signal.SIGALRM, _outer_handler)
    signal.setitimer(signal.ITIMER_REAL, 0.4)
    t0 = time.monotonic()
    try:
        try:
            ms._time_call(_slow, 1.5)
            raise AssertionError("echeance externe non honoree")
        except _OuterFired:
            pass
        except ms._SymTimeout:
            raise AssertionError("externe muet en _SymTimeout")
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
    assert time.monotonic() - t0 < 1.2
