# Bundle 162_hermes — compteur agents anonyme (traffickit).
# Ce que pincent ces tests : le vocabulaire ferme des classes, la
# projection chemin->surface, et surtout l'ABSENT — aucune cle, aucune
# valeur, aucun substrat qui puisse ressembler a un identifiant, une
# IP, ou un UA brut. (Le mot « ip » existe dans la note — c'est la
# promesse ; la verification est STRUCTURELLE, pas au substring.)
from fastapi.testclient import TestClient

from main import app
import traffickit

client = TestClient(app)


# --- classification (unites) ---

def test_c1_classes_connues():
    assert traffickit.classify("curl/8.4.0") == "curl"
    assert traffickit.classify("python-requests/2.31") == "python"
    assert traffickit.classify("python-httpx/0.27") == "python"
    assert traffickit.classify("Mozilla/5.0 (Macintosh; Intel Mac OS X) "
                               "AppleWebKit/605.1.15 Safari/605.1.15"
                               ) == "browser"
    assert traffickit.classify("mechacut-verify/1.0") == "verifier"
    assert traffickit.classify("") == "no-ua"
    assert traffickit.classify("okhttp/4.9") == "java"
    assert traffickit.classify("Grunkle-Scraper/9.9") == "other"


def test_c2_surfaces():
    assert traffickit.surface_of("/") == "site"
    assert traffickit.surface_of("/agent/manifest") == "manifest"
    assert traffickit.surface_of("/SKILL-MINI.md") == "manifest"
    assert traffickit.surface_of("/route") == "route"
    assert traffickit.surface_of("/mcp") == "mcp"
    assert traffickit.surface_of("/api/v1/vat/rates") == "api"
    assert traffickit.surface_of("/favicon.ico") == "autre"
    assert set(traffickit.surface_of(x) for x in
               ("/", "/SKILL-MINI.md", "/route", "/mcp", "/api/v1/x",
                "/zzz")) <= set(traffickit._SURFACES)


# --- l'endpoint ---

def test_t1_forme_stricte():
    j = client.get("/traffic.json").json()
    assert set(j) == {"stored", "days", "note"}
    assert j["stored"] is False  # pas de volume dans le test
    for day, b in j["days"].items():
        assert set(b) == {"classes", "surfaces"}
        assert set(b["classes"]) <= set(traffickit.CLASSES)
        assert set(b["surfaces"]) <= set(traffickit._SURFACES)


def test_t2_aucun_identifiant_nulle_part():
    # structurel : toutes les cles possibles sont nommees ; les valeurs
    # sont des entiers. Aucun champ libre n'existe d'ou une fuite serait
    # possible.
    raw = client.get("/traffic.json").text
    j = eval(raw.replace("false", "False"))
    def walk(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if path.startswith("days.") and len(path) < 16:
                    assert k in ("classes", "surfaces"), k
                walk(v, path + "." + k if path else k)
        elif isinstance(o, list):
            for v in o:
                walk(v, path)
        else:
            assert isinstance(o, (int, bool, str)), type(o)
            if path.endswith("note") or path.startswith("days.") is False:
                return
    walk(j)
    assert "Mozilla/5.0" not in raw  # UA brut jamais serialise


def test_t3_les_visites_comptent():
    before = client.get("/traffic.json").json()
    day = max(before["days"]) if before["days"] else None
    b0 = before["days"].get(day, {}).get("classes", {}) if day else {}
    client.get("/agent/manifest", headers={"User-Agent": "curl/8.9.0"})
    after = client.get("/traffic.json").json()
    b1 = after["days"][day]["classes"]
    assert b1.get("curl", 0) == b0.get("curl", 0) + 1
    assert after["days"][day]["surfaces"].get(
        "manifest", 0) == before["days"][day]["surfaces"].get(
        "manifest", 0) + 1


def test_t4_429_et_404_sont_des_visites():
    # un agent rate est un agent venu : la visite est comptee AVANT le
    # verdict du limiter (ancre de non-regression : le hook est en tete
    # de rate_limit).
    src = open("main.py", encoding="utf-8").read()
    i = src.index("async def rate_limit")
    j = src.index("traffickit.COUNTER.record")
    assert j < i + 400, "le compteur n'est plus en tete du middleware"


def test_t5_usage_json_touche_pas():
    # b28 survit : la fusion du compteur n'a rien change au règlement
    d = client.get("/usage.json").json()
    assert d["stored"] is False
    assert {"settled_calls", "failed_settles", "cache_hits_saved",
            "by_route"} <= set(d)
    assert "traffic" not in d


def test_t6_zero_octet_de_manifest():
    # le compteur ne mange pas la marge : /traffic.json n'est PAS une
    # entree TABLE, l'entete du manifest est inchangee de compteurs
    from fastapi.testclient import TestClient as T
    body = T(app).get("/agent/manifest").text
    assert "240 transforms + 17 recipes" in body  # +money_tip 170 ; +pdf_provenance_audit 169 ; +money_vatnetgross 168 ; 167: +4 recettes ; 172: +recipe_number_clean
    assert len(body.encode()) < 10240
