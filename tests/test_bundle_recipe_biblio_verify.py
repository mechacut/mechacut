# -*- coding: utf-8 -*-
"""recipe_biblio_verify — RECETTE (suite integrite academique, go Vince 01-12).

Une RECETTE, pas une transform : compose refs_biblio_scan (parse la biblio,
extrait les ids, ne fetche jamais) -> check_refs + doi_name_equivalence pour
flaguer l'existence des ids extraits. Une seule POST transforme une biblio
brute en identifiants parses avec leurs drapeaux d'existence — jamais ne
inger e le document, jamais ne dit qui l'a ecrit.

Golds = LOI (contrat contract-recipe_biblio_verify.json, registre L73) :
rejou es MOT POUR MOT ci-dessous. Les 3 exemples input/expected sont les
golds, ancres sur la reponse reelle de refs_biblio_scan (dois extraits,
valid, no_ids_extracted).
"""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

URL = "/api/v1/recipe/biblio-verify"

INFO = (
    "the recipe parses and normalizes the references it is given; it never "
    "fetches the cited document and never declares a reference real or fake "
    "- that is the name-registry check, named separately and never conflated"
)

NO_IDS = "nothing to verify without an identifier; said as such, never an error"

EXISTENCE = "valid_doi_syntax but existence must be checked at the named registry"


def test_g1_two_refs_dois_and_existence_flags():
    refs = [
        "Smith, J. (2020) The Book. Nature, 580, 1-5. doi:10.1038/s41586-020-0000",
        "Doe, A. (2021) Fake Paper. Fake Journal, 2, 3-4. doi:10.0000/not-real",
    ]
    r = client.post(URL, json={"refs": refs})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["refs_in"] == 2
    assert d["note"] == INFO
    # chantier-2 row 30: identifiers now carries every kind the row
    # names (doi + isbn/issn/arxiv, each with its official grammar) —
    # "dois" kept for contract compatibility.
    assert list(d["results"][0].keys()) == ["raw", "dois", "identifiers",
                                            "status"]
    assert d["results"][0]["raw"] == refs[0]
    assert d["results"][0]["dois"] == [
        {"kind": "doi", "normalized": "10.1038/s41586-020-0000",
         "valid": True},
    ]
    assert d["results"][0]["status"] == "syntax_only"  # D8 bouge avec le champ
    assert d["results"][1]["raw"] == refs[1]
    assert d["results"][1]["dois"] == [
        {"kind": "doi", "normalized": "10.0000/not-real", "valid": True,
         "note": EXISTENCE},
    ]
    assert d["results"][1]["status"] == "syntax_only"
    assert len(d["sha256"]) == 64


def test_g2_no_identifier_named_not_error():
    refs = ["No DOI here, just a title."]
    r = client.post(URL, json={"refs": refs})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["refs_in"] == 1
    one = d["results"][0]
    assert one["raw"] == refs[0]
    assert one["dois"] == []
    assert one["status"] == "no_ids_extracted"
    assert one["note"] == NO_IDS
    assert len(d["sha256"]) == 64


def test_g3_empty_refs_refused_by_name():
    r = client.post(URL, json={"refs": []})
    assert r.status_code == 400, r.text
    d = r.json()
    assert d["error"] == "invalid_input"
    assert d["errors"][0]["field"] == "refs"
    assert d["errors"][0]["message"] == \
        "refs: a list of raw reference strings (1..100)"


def test_z1_composes_internal_transforms_no_http():
    # La recette appelle run_refs_biblio_scan + run_check_refs au niveau
    # Python (pattern run_recipe_invoice -> run_number_spell), jamais un
    # POST vers la porte : meme requete -> memes bytes, deux appels.
    refs = ["Smith, J. (2020) The Book. Nature, 580, 1-5. "
            "doi:10.1038/s41586-020-0000"]
    a = client.post(URL, json={"refs": refs})
    b = client.post(URL, json={"refs": refs})
    assert a.status_code == 200 and a.content == b.content
    assert a.json()["results"][0]["dois"][0]["normalized"] == \
        "10.1038/s41586-020-0000"


def test_z2_malformed_refs_refused():
    assert client.post(URL, json={"refs": "not a list"}).status_code == 400
    assert client.post(URL, json={"refs": ["x"] * 101}).status_code == 400
    assert client.post(URL, json={"refs": ["ok", 5]}).status_code == 400
    r = client.post(URL, json={"refs": ["x"], "mode": "fuzzy"})
    assert r.status_code == 400 and "mode" in str(r.json())
