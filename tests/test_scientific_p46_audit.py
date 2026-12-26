"""Tests PR#46 passe-audit 8096282943 — B1-B5 + T1-T3 en pin."""
import sys

sys.path.insert(0, ".")


def _post(expr):
    from fastapi.testclient import TestClient
    from main import app
    return TestClient(app).post("/api/v1/mecha/scientific-calc",
                                json={"expr": expr})


def _val(expr):
    import json as _j
    r = _post(expr)
    assert r.status_code == 200, r.text[:120]
    return _j.loads(r.text)


# B1 : bornes finies inversees -> signe correct
def test_b1_reversed_finite():
    assert _val("N(integrate(x, (x, 1, 0)))")["value"].startswith("-0.5")
    v = _val("N(integrate(exp(-x), (x, 2, 0)))")["value"]
    assert v.startswith("-0.864664716763387"), v


# B2 : infinis SIGNES
def test_b2_signed_infinities():
    v = _val("N(integrate(exp(-x**2), (x, oo, 0)))")["value"]
    assert v.startswith("-0.886226925452758"), v
    assert _val("N(integrate(exp(x), (x, 0, -oo)))")["value"] \
        .startswith("-1.0")


# B3 : queues divergentes -> 400 NOMME (jamais 200 douteux)
def test_b3_divergent_improper_refused():
    for e in ("N(integrate(exp(x), (x, 0, oo)))",
              "N(integrate(1, (x, 0, oo)))",
              "N(integrate(x, (x, 0, oo)))",
              "N(integrate(sin(x), (x, 0, oo)))",
              "N(integrate(cos(x), (x, 0, oo)))"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:90])
        assert "diverge" in r.text or "non decroissante" in r.text \
            or "instable" in r.text or "convergente" in r.text \
            or "non dominee" in r.text, (e, r.text[:90])


# B3 bis : queues convergentes rapides -> calculees, signe preserve
def test_b3_convergent_improper_ok():
    assert _val("N(integrate(exp(-x), (x, 0, oo)))")["value"] \
        .startswith("1.0")
    v = _val("N(integrate(exp(-x**2), (x, 0, oo)))")["value"]
    assert v.startswith("0.886226925452758"), v


# B3 v2 (re-audit 8098150618) — convergentes ALGEBRIQUES : le ratio
# 0.05 sur-refusait 1/x^2, 1/(1+x^2), etc. Elles doivent revenir,
# justes, avec l'orientation preservee.
def test_b3v2_algebraic_convergent():
    v = _val("N(integrate(1/(1+x**2), (x, 0, oo)))")["value"]
    assert v.startswith("1.5707963267948966192"), v
    v = _val("N(integrate(1/(1+x**2), (x, oo, 0)))")["value"]
    assert v.startswith("-1.5707963267948966192"), v
    v = _val("N(integrate(1/(1+x**2), (x, -oo, 0)))")["value"]
    assert v.startswith("1.5707963267948966192"), v
    assert _val("N(integrate(1/x**2, (x, 1, oo)))")["value"] \
        .startswith("1.0")
    assert _val("N(integrate(1/x**2, (x, oo, 1)))")["value"] \
        .startswith("-1.0")
    assert _val("N(integrate(1/x**2, (x, -oo, -1)))")["value"] \
        .startswith("1.0")
    assert _val("N(integrate(1/x**3, (x, 1, oo)))")["value"] \
        .startswith("0.5")
    assert _val("N(integrate(1/x**4, (x, 1, oo)))")["value"] \
        .startswith("0.3333333333")
    assert _val("N(integrate(1/x**6, (x, 1, oo)))")["value"] \
        .startswith("0.2")
    v = _val("N(integrate(1/(1+x**2)**2, (x, 0, oo)))")["value"]
    assert v.startswith("0.7853981633974483096"), v
    # voie .evalf() (hook) identique
    v = _val("integrate(1/(1+x**2), (x, 0, oo)).evalf()")["value"]
    assert v.startswith("1.5707963267948966192"), v


# B3 v2 bis — divergentes completes du re-audit restent 400 nomme
def test_b3v2_divergents_full():
    for e in ("N(integrate(1/x, (x, 1, oo)))",
              "N(integrate(1/sqrt(x), (x, 1, oo)))",
              "N(integrate(sin(pi*x/2), (x, 0, oo)))",
              "N(integrate(exp(x), (x, 0, oo)))",
              "N(integrate(cos(x), (x, 0, oo)))"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:80])


# R3 (RED 8099969375) — ratio 0.9 laissait passer les queues
# logarithmiques lentes (ratio dyadique -> 1 par construction :
# 1/(x log x) = 0.75..0.8) et le plancher 1e-4 etait contournable
# par echelle (1e-6 constant). Constantes MESUREES 0.7 / 1e-30 :
# toutes les algebriques p>=2 restent <= 0.5882.
def test_r3_slow_log_tails_refused():
    for e in ("N(integrate(1/(x*log(x)), (x, 2, oo)))",
              "N(integrate(1/(x*log(x+2)), (x, 1, oo)))",
              "N(integrate(1/(x*log(x)*log(log(x))), (x, 3, oo)))",
              "N(integrate(1/(x*log(x)**2), (x, 2, oo)))",
              "N(integrate(1/(x*log(x)**1.5), (x, 2, oo)))"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:80])


def test_r3_scaled_constant_refused():
    r = _post("N(integrate(1e-6, (x, 0, oo)))")
    assert r.status_code == 400, r.text[:80]


# R4 (RED 8101879435) — les coupures sont aveugles aux queues log
# ultra-lentes (troncature identique dps-proches) : la certification
# du reste passe par la SENSIBILITE DE PRECISION de la queue, seuil
# 5e-7 relatif SANS plancher (invariance d'echelle).
def test_r4_ultra_slow_logs_refused():
    for e in ("N(integrate(1/(x*log(x)**2*log(log(x))), (x, 3, oo)))",
              "N(integrate(1/(x*log(x)**3), (x, 2, oo)))",
              "N(integrate(1/(x*log(x)**4), (x, 2, oo)))"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:80])
        assert "certifiable" in r.text or "Cauchy" in r.text, r.text[:80]


def test_r4_scale_invariance():
    # l'echelle 1e-35/1e-50/1e-100 ne deplace plus la garde
    for e in ("N(integrate(1e-35/x, (x, 1, oo)))",
              "N(integrate(1e-50, (x, 1, oo)))",
              "N(integrate(1e-100/x, (x, 1, oo)))"):
        r = _post(e)
        assert r.status_code == 400, (e, r.text[:80])


def test_r4_convergentes_toutes_vertes():
    # non-regression obligatoires du verdict, ttes orientations
    v = _val("N(integrate(1/(1+x**4), (x, 0, oo)))")["value"]
    assert v.startswith("1.1107207345395915618"), v
    assert _val("N(integrate(1/x**2, (x, -oo, -1)))")["value"] \
        .startswith("1.0")
    assert _val("N(integrate(exp(-x), (x, 0, oo)))")["value"] \
        .startswith("1.0")


def test_r3_algebraic_still_green():
    v = _val("N(integrate(1/x**6, (x, 1, oo)))")["value"]
    assert v.startswith("0.2"), v
    v = _val("N(integrate(1/x**2, (x, 1, oo)))")["value"]
    assert v.startswith("1.0"), v


# B4 : .doit() reste SYMBOLIQUE exact
def test_b4_doit_symbolic_untouched():
    o = _val("integrate(x**2, (x, 0, 1)).doit()")
    assert o["value"] == "1/3", o
    assert o["exact"] is True, o


# B5 : multi-variables sous N -> refus nomme, jamais Integral en 200
def test_b5_multivar_refused():
    r = _post("N(integrate(sin(x**3 + y**3), (x, 0, 1), (y, 0, 1)))")
    assert r.status_code == 400, r.text[:120]
    assert "decomposer" in r.text or "multi" in r.text, r.text[:120]


# T1 : dps demande = chiffres reels (pas de float64 + padding 0)
def test_t1_dps_real_digits():
    v = _val("N(integrate(exp(-x**2), (x, 0, 1)), 30)")["value"]
    # vrais chiffres : ...427025399467... — l'ancien float64 donnait
    # ...42698844 au 16e.
    assert v.replace("0.", "").startswith("7468241328124270254"), v


# T2 : borne symbolique -> parse_error NOMME
def test_t2_symbolic_bound_named():
    r = _post("N(integrate(x, (x, 0, a)))")
    assert r.status_code == 400, r.text[:120]
    assert "borne" in r.text and " a" in r.text, r.text[:150]


# T3 : N() nu ne doit jamais leveler un IndexError interne
def test_t3_empty_N():
    r = _post("N()")
    assert r.status_code == 400, r.text[:120]
    assert "IndexError" not in r.text
