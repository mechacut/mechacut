# Bundle 163_hermes — mecha_scientific_calc (la calculette scientifique d'agent).
# Golds LITTERAUX du blob docs/proposals/mecha_scientific_calc.json (LOI),
# rejoués mot pour mot sur la route. La barrière AST anti-injection est
# prouvée ici : toute entrée non-whitelistée -> 400 parse_error, jamais exécutée.
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)
URL = "/api/v1/mecha/scientific-calc"


def _post(expr, **kw):
    return client.post(URL, json={"expr": expr, **kw})


# --- golds du blob (forme fermée, rejouée telle quelle) ---

def test_g1_sin_deg_exact():
    r = _post("sin(30 deg)")
    assert r.status_code == 200
    j = r.json()
    assert j["value"] == "1/2"
    assert j["kind"] == "rational"
    assert j["exact"] is True


def test_g2_det_entier():
    r = _post("det([[1,2],[3,4]])")
    assert r.status_code == 200
    j = r.json()
    assert j["value"] == "-2"
    assert j["kind"] == "integer"
    assert j["exact"] is True


def test_g3_solve_liste():
    r = _post("solve(x^2 - 4, x)")
    assert r.status_code == 200
    j = r.json()
    assert j["value"] == "[-2, 2]"
    assert j["kind"] == "list"
    assert j["exact"] is True


def test_g4_sqrt_symbolique():
    r = _post("sqrt(2)")
    assert r.status_code == 200
    j = r.json()
    assert j["value"] == "sqrt(2)"
    assert j["kind"] == "irrational"
    assert j["exact"] is True


def test_g5_irr_approx_nommee():
    r = _post("irr([-100,60,60,60])")
    assert r.status_code == 200
    j = r.json()
    assert j["value"] == "0.3630965394751765"
    assert j["kind"] == "number"
    assert j["exact"] is False


# --- la barrière anti-injection (règle 0, non négociable) ---

def test_s1_injections_bloquees():
    cases = [
        "__import__('os')",
        "open('/etc/passwd')",
        "eval('2+2')",
        "os.system('ls')",
        "lambda",
    ]
    for expr in cases:
        r = _post(expr)
        assert r.status_code == 400, f"{expr!r} n'a pas été refusée"
        j = r.json()
        assert j["error"] == "invalid_input"
        assert j["errors"][0]["field"] == "expr"
        assert "parse_error" in j["errors"][0]["message"], expr


# --- exactitude arithmétique (jamais de float nu) ---

def test_a1_decimal_exact():
    r = _post("0.1 + 0.2")
    j = r.json()
    assert j["value"] == "3/10"
    assert j["kind"] == "rational"


def test_a1b_point_sans_zero_exact():
    # régression : `.03` (point sans chiffre devant) tombait en float binaire
    # sale 0.13000000000000000444 — doit être exact comme 0.03.
    r = _post("0.1 + .03")
    j = r.json()
    assert j["value"] == "13/100"
    assert j["kind"] == "rational"
    assert j["exact"] is True


def test_g0_engine_version_porte():
    # le résultat porte la version du moteur — traçabilité pour rejouer un vieux
    # calcul à l'identique (le « pin de version » maison, voir competitive-landscape).
    r = _post("1 + 1")
    j = r.json()
    assert "engine_version" in j
    # Task 1 (Klicky 8062713575 §3/§4, explicite) : moteur versionné —
    # contrat symbolique + complexes rendus (MAJ documentée des golds, rendus
    # numériques des autres cas gelés inchangés). 1.2.2 = fix Klicky
    # N()/decimal_places (bug A bruit binaire, bug B sémantique décimales).
    assert j["engine_version"] == "1.2.2"


def test_a2_symboles_inconnus_parse_error():
    # Task 1 (8062713575 §3) : les identifiants propres SONT des variables
    # (contrat symbolic) — le refus nommé reste pour les APPELS inconnus.
    r = _post("foo(x)")
    assert r.status_code == 400
    assert "parse_error" in r.json()["errors"][0]["message"]


def test_a3_refus_domaine_nomme():
    # Task 1 (8062713575 §4 + addendum no-band-aids §4) : sqrt(-1) REND 200
    # "I" (plus de refus domaine en mode réel). Le refus domaine nommé reste
    # pour l'infini : 1/0.
    r = _post("sqrt(-1)")
    assert r.status_code == 200
    assert r.json()["value"] == "I"
    r = _post("1/0")
    assert r.status_code == 400
    assert "infini" in r.json()["errors"][0]["message"] or \
        "division" in r.json()["errors"][0]["message"], r.json()


def test_a4_complex_mode_explicite():
    r = _post("sqrt(-1)", complex_mode=True)
    assert r.status_code == 200
    assert r.json()["value"] == "I"
