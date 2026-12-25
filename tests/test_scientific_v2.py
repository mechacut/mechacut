# Klicky 7945560485 — mecha_scientific_calc v2. Cas gelés : notation
# scientifique exacte (jamais d'euler-clobbering), primitives STEM
# élargies, 400 nommant le symbole rejeté, == avec locals, worker pool
# (busy -> 503 + Retry-After, zéro 500, zéro bloquage > ~0,5 s), et les
# non-régressions deg/décimaux-exacts/Euler.
from fastapi.testclient import TestClient

import mecha_scientific as ms
from main import app

client = TestClient(app)
URL = "/api/v1/mecha/scientific-calc"


def _post(expr, **kw):
    return client.post(URL, json={"expr": expr, **kw})


def _value(expr, **kw):
    r = _post(expr, **kw)
    assert r.status_code == 200, (expr, r.status_code, r.text[:200])
    return r.json()


# ---------- §2 notation scientifique exacte ----------
def test_sci_notation_exact():
    # Rendus canoniques vérifiés empiriquement (mc_render.py) : le contrat
    # rend les rats minuscules en notation scientifique exacte.
    j = _value("1.6e-19 * 2", decimal_places=20)
    assert j["value"] == "1/3125000000000000000", j
    assert j["decimal"] == "3.2000000000000000000e-19", j
    assert j["exact"] is True and j["kind"] == "rational", j
    j = _value("6.022e23", decimal_places=2)
    assert j["value"] == "602200000000000000000000", j
    assert j["kind"] == "integer" and j["exact"] is True, j
    j2 = _value("1.6E-19 * 2", decimal_places=20)  # uppercase E identique
    assert j2["decimal"] == "3.2000000000000000000e-19", j2
    assert _value("2e3 + 1")["value"] == "2001"
    # §3 addendum: le mantissa à point leading '.5e3' passe AVANT _SCI_RE
    j = _value(".5e3", decimal_places=4)
    assert j["value"] == "500" and j["exact"] is True, j


def test_sci_never_clobbers_euler():
    # 'e' isolé = Euler ; jamais un 'e' de notation. bool -> "true" (contrat).
    j = _value("e + E == 2*E")
    assert j["value"] == "true", j
    j = _value("exp(1) == E")
    assert j["value"] == "true", j
    j = _value("1.6e-19*2 == 3.2e-19")
    assert j["value"] == "true", j


def test_decimal_exactness_regression():
    j = _value("0.1 + 0.2", decimal_places=20)
    assert j["decimal"] == "0.3", j
    j = _value("0.1 + 0.2 == 3/10")
    assert j["value"] == "true", j
    j = _value("sin(30 deg)", decimal_places=6)
    assert j["decimal"] == "0.5", j


# ---------- §3 primitives élargies ----------
def test_stem_primitives():
    assert _value("floor(3.7)", decimal_places=0)["decimal"] == "3"
    assert _value("ceil(3.2)", decimal_places=0)["decimal"] == "4"
    assert _value("Mod(17, 5)", decimal_places=0)["decimal"] == "2"
    j = _value("comb(5, 2) + perm(5, 2)", decimal_places=0)
    assert j["decimal"] == "30", j
    assert _value("log10(1000)", decimal_places=0)["decimal"] == "3"
    assert _value("log2(8)", decimal_places=0)["decimal"] == "3"
    j = _value("isprime(97)")
    assert j["value"] == "true", j
    j = _value("totient(9)", decimal_places=0)
    assert j["decimal"] == "6", j
    j = _value("divisors(12)")
    assert j["kind"] == "list" and j["value"] == "[1, 2, 3, 4, 6, 12]", j
    j = _value("factorint(360)")
    assert j["kind"] == "map" and j["value"] == "{2: 3, 3: 2, 5: 1}", j
    # MAJ Task 1 (8062713575 §3, explicitement autorisée) : la forme
    # symbolique est DÉSORMAIS LE RÉSULTAT (kind symbolic + free_symbols),
    # plus un refus. Le chemin subs(...) reste valable.
    j = _value("diff(sin(x)*x, x)")
    assert j["kind"] == "symbolic" and j["free_symbols"] == ["x"], j
    j = _value("subs(diff(sin(x)*x, x), x, 2)", decimal_places=6)
    assert j["value"] == "2*cos(2) + sin(2)", j  # symbolique mais évaluable
    assert j["decimal"].startswith("0.07700"), j
    j = _value("integrate(exp(-x**2), (x, -oo, oo))")
    assert "pi" in j["value"], j
    j = _value("limit((1 + 1/n)**n, n, oo) == E")
    assert j["value"] == "true", j
    j = _value("simplify((x + y)**2 - x**2 - 2*x*y - y**2)")
    assert j["decimal"] == "0", j
    # MAJ Task 1 (8062713575 §3, même autorisation que pour diff) : une Eq à
    # variables libres REND le résultat symbolique au lieu d'un refus nommé.
    j = _value("Eq(x + a, b)")
    assert j["kind"] == "symbolic" and j["free_symbols"] == ["a", "b", "x"], j
    j = _value("Eq(2 + 2, 4)")
    assert j["value"] == "true", j
    # régression §2 (Klicky): solve accepte la forme Equation directe
    j = _value("solve(Eq(x**2 - 5*x + 6, 0), x)")
    assert j["value"] == "[2, 3]", j
    # MAJ Task 1 (8062713575 §3) : Sum à borne symbolique reste l'expression
    # symbolique licite (free_symbols), plus un refus.
    j = _value("Sum(k, (k, 1, n))")
    assert j["kind"] == "symbolic" and j["free_symbols"] == ["n"], j
    j = _value("doit(Sum(k, (k, 1, 100)))", decimal_places=0)
    assert j["decimal"] == "5050", j
    _value("atan2(1, 1)", decimal_places=10)
    # résultats symboliques -> refus NOMMÉ (contrat numérique, préexistant)
    # MAJ Task 1 (8062713575 §3) : expand rend la forme développée symbolic.
    j = _value("expand((x + y)**3)")
    assert j["kind"] == "symbolic" and j["free_symbols"] == ["x", "y"], j
    j = _value("factor(x**2 - 1)")
    assert j["kind"] == "symbolic" and "(x - 1)" in j["value"], j
    _value("expand((1 + 2)**3)", decimal_places=0)  # arithmétique -> ok
    _value("solve(t**2 - 5*t + 6, t)")  # 't' symbolique désormais permis


def test_equality_uses_locals():
    for expr, expect in [
        ("ln(e) == 1", "true"),
        ("binomial(5,2) == 10", "true"),
        ("det(Matrix([[2, 1], [0, 3]])) == 6", "true"),
        ("N_A * 0 + c == c", "true"),
    ]:
        j = _value(expr)
        assert j["value"] == expect, (expr, j)


def test_refusals_name_the_symbol():
    r = _post("foo(x)")
    assert r.status_code == 400
    assert "foo" in r.text
    # MAJ Task 1 (8062713575 §3) : zz1 était refusé ; les identifiants math
    # propres sont DÉSORMAIS des variables licites (contrat symbolic). Le
    # refus nommé reste pour les noms HORS contrat (trop longs) et les
    # appels inconnus.
    r = _post("x + QQQQQQQQQQQQQQQQQQQQ")
    assert r.status_code == 400 and "QQQQQQQQQQQQQQQQQQQQ" in r.text, r.text
    r = _post("__import__('os').system('ls')")
    assert r.status_code == 400  # attribut -> refus nommé, pas de fuite


def test_dec_rad_sugar():
    j = _value("dec('101101')")
    assert j["value"] == "45", j
    j = _value("2 rad", decimal_places=0)
    assert j["decimal"] == "2", j


# ---------- §1 worker pool : busy -> 503, zéro 500 ----------
def test_busy_maps_to_503(monkeypatch):
    class _Sat:
        @staticmethod
        def call(*a, **k):
            return "busy", None
    monkeypatch.setattr(ms, "_pool", lambda: _Sat)
    r = _post("1+1")
    assert r.status_code == 503, r.status_code
    assert r.json()["error"] == "worker_busy"
    assert r.headers.get("retry-after") == "2"
    assert "Retry-After" in r.headers


def test_concurrency_no_500():
    import concurrent.futures as cf

    def one(i):
        return _post("integrate(exp(-x**2), (x, -oo, oo))"
                     if i % 2 else "floor(" + str(i) + ".5)").status_code
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        codes = list(ex.map(one, range(6)))
    assert all(c != 500 for c in codes), codes
    assert sum(1 for c in codes if c == 200) >= 4, codes


def test_invariants():
    assert ms.EVAL_TIMEOUT_S == 6.0
    assert "floor" in ms.ALLOWED_NAMES and "floor" in ms.LOCALS
    assert "oo" in ms.LOCALS and "a" in ms.ALLOWED_NAMES
