"""PR #46 (spec 8091992068) — quadrature NUMERIQUE directe sous N().

Tests (a)-(f) de la spec + garde de contrat. Endpoint reel, rendus
capturees — jamais l'helper interne (discipline run5).
"""
def _post(expr, **kw):
    from fastapi.testclient import TestClient
    from main import app
    c = TestClient(app)
    body = {"expr": expr}
    body.update(kw)
    return c.post("/api/v1/mecha/scientific-calc", json=body)


def _value(expr, **kw):
    r = _post(expr, **kw)
    assert r.status_code == 200, r.text[:220]
    return r.json()


# ---------------------------------------------------------------- (a)
def test_a_finite_real_quadrature():
    out = _value("N(integrate(exp(-x**2), (x, 0, 1)))")
    v = float(out["value"])
    assert abs(v - 0.746824132812427) < 1e-9, out
    assert out["exact"] is False, out  # quadrature = approche


# ---------------------------------------------------------------- (b)
# payload pilote i=24 (question HLE 66eb0720…, contour de Bromwich)
BROMWICH = (
    'N(integrate(im(exp(1*(u*cos(u)/sin(u)+i*u))*20/(10+sqrt(100+40*(u*cos(u)/sin(u)+i*u)))*exp((10-sqrt(100+40*(u*cos(u)/sin(u)+i*u)))*60/20)/(u*cos(u)/sin(u)+i*u)*(cos(u)/sin(u)-u/sin(u)^2+i)),(u,0.0001,3.1415)))/pi'
)


def test_b_bromwich_pilot_payload():
    out = _value(BROMWICH)
    # oracle independent mpmath dps=50 (coupe 9 chiffres) :
    # -1.021262532483...e-6 / pi
    # oracle dps50: integrale = -1.021262532483e-6 ; le payload divise
    # par pi -> -3.25077962e-7 (8 chiffres revifies a la main).
    v = out["value"].replace(" ", "")
    assert v.startswith("-3.2507796"), out["value"]
    assert out["exact"] is False, out


# ---------------------------------------------------------------- (c)
def test_c_improper_single_infinite():
    out = _value("N(integrate(exp(-x**2), (x, 0, oo)))")
    v = float(out["value"])
    assert abs(v - 0.886226925452758) < 1e-9, out


def test_c_both_infinite_named_refusal():
    r = _post("N(integrate(exp(-x**2), (x, -oo, oo)))")
    assert r.status_code == 400, r.text[:150]
    assert "decomposer" in r.text, r.text[:150]


# ---------------------------------------------------------------- (d)
def test_d_divergent_refused_not_garbage():
    r = _post("N(integrate(1/x, (x, 0, 1)))")
    assert r.status_code == 400, r.text[:200]
    t = r.text.lower()
    assert ("divergence" in t or "infini" in t or "instable" in t
            or "couteuse" in t or "non convergente" in t), r.text[:200]


# ---------------------------------------------------------------- (e)
def test_e_unbound_symbol_named_parse_error():
    r = _post("N(integrate(a*x, (x, 0, 1)))")
    assert r.status_code == 400, r.text[:150]
    assert "libre" in r.text and " a" in r.text, r.text[:150]


# ---------------------------------------------------------------- (f)
def test_f_exact_integrate_untouched_outside_N():
    out = _value("integrate(x**2, (x, 0, 1))")
    assert out["value"] == "1/3", out
    assert out["exact"] is True, out
    out = _value("integrate(2*x, (x, 0, 3))")
    assert out["value"] == "9", out


# ------------------------------------------------------------ (g) + gardes
def test_g_no_symbolic_integral_escape_under_N():
    # jamais d'Integral posee en 200 sous un N()
    for e in ("N(integrate(sin(x**3), (x, 0, 1)))",
              "N(integrate(exp(-x)*sin(x), (x, 0, 5)))"):
        out = _value(e)
        assert "Integral" not in out["value"], out
        assert "elem(" not in out["value"], out


def test_user_cannot_call_nquad_directly():
    r = _post("_nquad('x', 'x', '0', '1', 15)")
    assert r.status_code == 400, r.text[:150]
    assert "soulign" in r.text, r.text[:150]


def test_zero_bound_and_evalf_wrapper():
    out = _value("N(integrate(x**2, (x, 1, 1)))")
    assert float(out["value"]) == 0.0, out
    out = _value("integrate(exp(-x), (x, 0, 2)).evalf(8)")
    assert abs(float(out["value"]) - 0.86466472) < 1e-6, out


def test_nested_double_integral():
    # Sous N() : refus NOMME avec la sortie proposee (aucun payload
    # pilote n'imbrique ; la voie symbolique reste exacte).
    r = _post("N(integrate(integrate(x*y, (y, 0, 1)), (x, 0, 2)))")
    assert r.status_code == 400, r.text[:150]
    assert "imbriquees" in r.text, r.text[:150]
    # Sans N : l'iteratee symbolique reste EXACTE (la sortie proposee).
    out = _value("integrate(integrate(x*y, (y, 0, 1)), (x, 0, 2))")
    assert out["value"] == "1", out
    assert out["exact"] is True, out
