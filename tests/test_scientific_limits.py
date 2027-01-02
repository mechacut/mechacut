# Incident prod 15 Dec 2026 — `9**9**9` gelait mechacut.studio 3 min.
# Cas gelés (spec #650 7736852841-next / Klicky 15 Dec) : chaque abusive
# rend le refus nommé `resource_limit` SOUS la limite d'horloge, le worker
# est libéré (processus enfant tuer, pas signal.alarm), et le serveur
# répond encore à `2+2` juste après. Aucun message Python brut ne fuit.
import math
import time

from fastapi.testclient import TestClient

import mecha_scientific as ms
from main import app

client = TestClient(app)
URL = "/api/v1/mecha/scientific-calc"

ABUSE = [
    "9**9**9",
    "factorial(10**7)",
    "binomial(10**9,5*10**8)",
    "solve(x**9999-1,x)",
    "2**(10**8)",
    "sin(10**100000)",
]


def _post(expr, **kw):
    return client.post(URL, json={"expr": expr, **kw})


def test_abuse_cases_named_refusal_under_the_limit():
    for expr in ABUSE:
        t0 = time.monotonic()
        r = _post(expr)
        dt = time.monotonic() - t0
        assert dt < 3.0, "%s a duré %.2fs" % (expr, dt)
        assert r.status_code == 400, expr
        j = r.json()
        assert j["error"] == "invalid_input", (expr, j)
        assert j["errors"][0]["field"] == "expr", expr
        assert "resource_limit" in j["errors"][0]["message"], (expr, j)
        assert "Traceback" not in r.text and "Exceeds the limit" not in r.text


def test_pmt_excel_order_becomes_named_refusal_not_raw_py_message():
    # le seul reproche survivant de l'incident : pmt(0.05/12,360,200000)
    # (ordre Excel inversé) rendait le ValueError CPython brut des
    # 4300 chiffres. Il doit désormais être un refus nommé, sans fuite.
    r = _post("pmt(0.05/12,360,200000)")
    assert r.status_code == 400
    assert "resource_limit" in r.json()["errors"][0]["message"]
    assert "4300" not in r.text
    assert "set_int_max_str_digits" not in r.text


def test_server_still_answers_2plus2_after_the_whole_barrage():
    for expr in ABUSE:
        _post(expr)
    r = _post("2+2")
    assert r.status_code == 200
    assert r.json()["value"] == "4"


def test_wall_clock_kill_frees_the_worker(monkeypatch):
    # 1 ms sur un calcul qui met bien plus que 1 ms même worker chaud :
    # l'enfant est tué (worker LIBERE) et le serveur répond encore juste
    # derrière — c'est la preuve demandée par le spec (pas un alarm).
    monkeypatch.setattr(ms, "EVAL_TIMEOUT_S", 0.001)
    r = _post("solve(x**23 - 2*x + 1, x)")
    assert r.status_code == 400
    assert "resource_limit" in r.json()["errors"][0]["message"]
    monkeypatch.undo()
    r2 = _post("2+2")
    assert r2.status_code == 200
    assert r2.json()["value"] == "4"


def test_legit_big_results_unchanged():
    # les gardes ne touchent AUCUN résultat légitime : ces cas ont des
    # valeurs gelées et leurs sha sont produits par le moteur (1.2.2 depuis
    # le fix Klicky N()/decimal_places — rendu numérique des cas gelé
    # inchangé, revifie).
    j = _post("factorial(100)").json()
    assert int(j["value"]) == math.factorial(100)
    assert j["engine_version"] == "1.2.2"
    j2 = _post("2**64").json()
    assert j2["value"] == "18446744073709551616"
    j3 = _post("sin(30 deg)").json()
    assert j3["value"] == "1/2" and j3["exact"] is True


def test_worker_restart_cold_spawn_still_serves():
    # après un kill, l'appel suivant SPAWN un worker froid (import sympy
    # ~1 s) — le ready-wait de 30 s doit l'absorber : la requête passe,
    # jamais un refus dû au seul redémarrage.
    r = _post("2+2")
    assert r.status_code == 200
    assert r.json()["value"] == "4"
    t0 = time.monotonic()
    r2 = _post("sqrt(2)")
    assert r2.status_code == 200 and r2.json()["value"] == "sqrt(2)"
    assert time.monotonic() - t0 < 5.0
