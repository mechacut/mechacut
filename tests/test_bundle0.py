"""Bundle 0 — agent navigation: manifest, on-demand schemas, skill packs."""

import hashlib

from fastapi.testclient import TestClient

import main
import routing

client = TestClient(main.app)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_manifest_complete_and_self_certified():
    r1 = client.get("/agent/manifest")
    r2 = client.get("/agent/manifest")
    assert r1.content == r2.content          # same bytes, forever
    assert r1.status_code == 200
    body = r1.text
    folded = "dense fold" in body  # b125_hermes: « (<8.8KB) » elague a
    # claim constant (le seuil vit dans le code du fold, le drapeau se
    # nomme lui-meme) — la batterie suit la mesure (b111/b112).
    for name, path, _pack, purpose, _tags in routing.TABLE:
        line = [l for l in body.splitlines() if l.startswith(name + " ")]
        assert line, name                     # every tool has its line
        assert path in line[0] or (folded and path[len("/api/v1/"):]
                                   in line[0]), name
        # prose mode carries the purpose; dense mode is legal ONLY when
        # the portability budget forces it, and then /tools/<name>.json
        # is declared as the purpose source in the NOTE line
        assert (purpose in line[0]) or folded, name
    ls = body.rstrip("\n").split("\n")
    # b160 STRUCTUREL : la signature vit desormais dans l'entete HTTP
    # X-Mechacut-Fold-Sha (le corps n'est plus charge de sa preuve).
    assert not any(l.startswith("# sha256=") for l in ls)
    assert r1.headers["x-mechacut-fold-sha"] == _sha(
        "\n".join(ls)), "fold signe par l'entete"


def test_manifest_token_budget():
    body = client.get("/agent/manifest").text
    # the promise: the whole catalogue is one fetch a weak model can carry.
    # Bounded absolutely AND amortized per line, so growth stays honest:
    # if a tool makes the manifest fat per line, this test says so.
    lines = body.splitlines()
    assert len(body) < 10240    # plafond PORTÉ 01-12 (decision humaine R1, Vince) :
    #                 la classe produit « recettes » (9 nouvelles, chacune
    #                 ~45-52 o de ligne) exigeait de franchir la borne 9 Kio
    #                 (9216 o, posee 29-11). Recalibre sur la prochaine borne
    #                 binaire propre : 10 Kio = 10 240 o. Meme famille que les
    #                 precedents 9 010 (b132) / 9 216 (29-11) ; la borne ne
    #                 relache rien sur l'UNICITE de la ligne — elle admet une
    #                 nouvelle CLASSE (recipes), pas un affaissement par outil.
    #      precedent cycle consigne : « le prochain cycle paie sa tete »
    #      — cette tete est la redundancy, coupee sans rien perdre.
    assert len(body) < 130 * len(lines)       # <= ~30 tokens per entry
    assert len(lines) == len(routing.TABLE) + 1  # b160: le corps = entete + 1 ligne par entree


def test_tool_spec_on_demand():
    r = client.get("/tools/color_palette.json")
    b = r.json()
    assert b["tier"] == "free" and b["pack"] == "design"
    assert "triad" in b["schema"]["inputSchema"]["properties"]["scheme"]["enum"]
    assert "sha256" in b
    for name, _p, _k, _u, _t in routing.TABLE:  # every TABLE name resolves
        assert client.get("/tools/%s.json" % name).status_code == 200


def test_tool_spec_unknown():
    r = client.get("/tools/csv_fx.json")
    assert r.status_code == 404
    b = r.json()
    assert b["error"] == "unknown_tool" and "csv_fix" in b["did_you_mean"]
    assert "manifest" in b["expected"]


def test_skill_packs_partition_the_suite():
    seen = 0
    for pack in routing.PACKS:
        r = client.get("/SKILL-%s.md" % pack)
        assert r.status_code == 200, pack
        body = r.text
        ls = body.rstrip("\n").split("\n")
        assert ls[-1] == "# sha256=" + _sha("\n".join(ls[:-1]))
        seen += body.count("\n## ")
    assert seen == len(routing.TABLE) == 263  # +seat_allocation_es +seat_allocation_be # +4 money eu/us
    # (23-11 bundle96) ; était 179 avec agent_mcpaudit (bundle92)


def test_pack_unknown():
    r = client.get("/SKILL-nope.md")
    assert r.status_code == 404
    assert r.json()["error"] == "unknown_pack"


def test_router_deterministic_and_relevant():
    r1 = c_route = client.get("/route", params={"q": "dirty csv to typed json"})
    r2 = client.get("/route", params={"q": "dirty csv to typed json"})
    assert r1.content == r2.content
    assert r1.status_code == 200
    b = r1.json()
    names = [t["tool"] for t in b["tools"][:5]]
    # recipe outranking its own units for a recipe-shaped query is
    # correct routing, not a regression; assert membership, not order
    # (bundle 71 note: nsegs are stemmed now — "typed" reaches
    # csv_types by NAME+TAG, 11 > csv_fix 9: a request for TYPED
    # json is type inference first; the old winner set stays valid)
    assert b["tools"][0]["tool"] in ("csv_fix", "csv_types",
                                     "recipe_clean_table",
                                     "recipe_data_trio")
    assert set(names) & {"csv_fix", "csv_types", "recipe_clean_table",
                         "recipe_data_trio"}
    assert all(t["score"] > 0 for t in b["tools"])
    scores = [t["score"] for t in b["tools"]]
    assert scores == sorted(scores, reverse=True)
    assert "sha256" in b
    # stop-words-only queries navigate to nothing, loudly and stably
    assert client.get("/route", params={"q": "the and to"}).json()["tools"] == []


def test_family_rail_points_storyboard_queries_at_moovicut():
    q = {"q": "storyboard my product launch"}
    r1 = client.get("/route", params=q)
    r2 = client.get("/route", params=q)
    assert r1.content == r2.content
    b = r1.json()
    assert b["elsewhere"][0]["url"] == "https://moovicut.studio"
    # data-shaped queries answer byte-identical to before: no rail key
    plain = client.get("/route",
                       params={"q": "dirty csv to typed json"}).json()
    assert "elsewhere" not in plain
    # the manifest carries the pointer for bots that never call /route
    assert "moovicut.studio" in client.get("/agent/manifest").text
    # both agent cards name the sister product
    assert "moovicut" in client.get("/").json()["family"]
    assert "moovicut" in client.get("/mcp").json()["family"]


def test_router_guards():
    r = client.get("/route", params={"q": "x" * 600})
    assert r.status_code == 400
    assert r.json()["error"] == "route_failed"
    r = client.get("/route", params={"q": "csv", "top": 0})
    assert r.status_code in (400, 422)
    assert "top" in r.text  # names the offending field, per B0.2


def test_recipe_clean_table_pipeline():
    dirty = "name,amount\r\nAlpha,1\r\nAlpha,1\r\nbeta, 2.5\r\nAlpha,1\r\n"
    r1 = client.post("/api/v1/recipe/clean-table", json={"csv": dirty})
    r2 = client.post("/api/v1/recipe/clean-table", json={"csv": dirty})
    assert r1.content == r2.content
    b = r1.json()
    assert b["steps"] == ["csv/fix", "values/normalize", "csv/types", "list/dedupe"]
    assert b["fix_notes"] == ["crlf_normalized"]
    assert b["removed_rows"] == 2
    # bundle 62 / gold B002 : les rows sont du TEXTE LITTÉRAL
    # normalisé — 2524.20 fondu en float perd la précision affirmée.
    assert b["rows"] == [{"name": "Alpha", "amount": "1"},
                         {"name": "beta", "amount": "2.5"}]
    assert b["columns"][1]["type"] == "float"
    assert "sha256" in b
    # a failing step returns its own repair prompt, untouched
    r = client.post("/api/v1/recipe/clean-table", json={"csv": ""})
    assert r.status_code == 400
    assert "CSV text with a header row" in r.text  # step 1's own prompt
    r = client.post("/api/v1/recipe/clean-table", json={"csv": "nobody"})
    assert r.status_code == 400
    assert "produced no rows" in r.text  # step 2 refuses, recipe passes it on


def test_recipe_clean_json_pipeline():
    r = client.post("/api/v1/recipe/clean-json",
                    json={"text": '{"a": 1}\n{"a": 2}'})
    b = r.json()
    assert b["repairs"] == ["jsonl_wrapped"]
    assert b["text"] == '[{"a":1},{"a":2}]'
    assert b["bytes"] == len(b["text"])
    r = client.post("/api/v1/recipe/clean-json",
                    json={"text": '{"a": 1}\n{"a": 2}', "style": "pretty"})
    # RFC 8785 §3.2.1: the canonical step refuses insignificant whitespace.
    assert r.status_code == 400
    assert "3.2.1" in r.text


def test_recipe_clean_json_pretty_is_refused_and_unpublished():
    # RFC 8785 §3.2.1: "Whitespace between JSON tokens MUST NOT be emitted."
    r = client.post("/api/v1/recipe/clean-json",
                    json={"text": '{"a": 1}', "style": "pretty"})
    assert r.status_code == 400
    err = r.json()["errors"][0]
    assert err["message"] == (
        "style=pretty is not canonical JSON: RFC 8785 §3.2.1 forbids "
        "whitespace between tokens")
    listed = client.post("/mcp/full", json={
        "jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()
    tool = next(t for t in listed["result"]["tools"]
                if t["name"] == "recipe_clean_json")
    assert tool["inputSchema"]["properties"]["style"]["enum"] == ["minified"]
    spec = client.get("/openapi.json").json()
    style = spec["components"]["schemas"]["RecipeCleanJsonRequest"][
        "properties"]["style"]
    assert style["enum"] == ["minified"]
    canon = spec["components"]["schemas"]["CanonicalRequest"][
        "properties"]["style"]
    assert canon["enum"] == ["minified"]
    r = client.post("/api/v1/json/canonical",
                    json={"input": {"a": 1}, "style": "pretty"})
    assert r.status_code == 400
    assert r.json()["errors"][0]["message"] == (
        "style=pretty is not canonical JSON: RFC 8785 §3.2.1 forbids "
        "whitespace between tokens")


def test_recipes_registry():
    r = client.get("/api/v1/recipes")
    b = r.json()
    assert sorted(b["recipes"]) == ["biblio-verify", "clean-json",
        "clean-table", "consistency-check", "contact-verify",
        "data-trio", "facts", "invoice", "invoice-due",
        "iso-bundle", "partage-reste", "payment-run",
        "provenance-report", "schedule", "shop-reste", "soldes2"]
    # le registre vendait 4 lignes alors que le manifest promet 9 recettes
    # depuis des bundles — la liste est désormais DÉRIVÉE de RECIPE_SPECS,
    # plus de main.py énuméré à la main (consigné bundle86, 24-11)
    assert "sha256" in b
