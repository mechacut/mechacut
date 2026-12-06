# Bundle 150_hermes — LOT ARCHIVES & MONNAIES LEGACEES (v1.63.0).
# Trois lignes `accepted` du registre Grok, bâties contrat contre contrat
# (règle Vince 27-11 : le score de mots du POST n'est pas une preuve) :
#   warc_payload_digest  (Capsule, reçu e6be7893) — la porte ne savait
#     rendre ni base32 ni la forme sha1: des lignes CDX ; hash_digest
#     hashe ce qu'on lui donne et se tait sur le format d'archive.
#   swhid_compute        (Git, reçu a54eec57) — hasher les octets bruts
#     égale l'ID d'archive 0/23 : il faut le manifeste git
#     (« blob <len>\\0 », « tree », règle « / » pour les répertoires).
#     Spec swhid v1.2 + git-scm internals, cités aux cartes.
#   euro_legacy_convert  (Till, reçu 37d95eb2) — table FERMEE des taux
#     de conversion irrevocables (Conseil UE) + règle d'arrondi
#     1103/97 art.5 rendue ; le finding L'Express (1136,40 annonce,
#     1126,40 rendu) rejoué comme gold de précision.
# Oracles calculés hors module (hashlib/base64/Decimal directs) —
# jamais recopiés du code qu'ils jugent.
import base64
import json

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _p(path, body):
    return client.post(path, json=body)


# ================= warc_payload_digest =================

def test_w1_empty_payload_base32_canonique():
    r = _p("/api/v1/warc/payload-digest", {"payload_b64": ""})
    assert r.status_code == 200
    d = r.json()
    assert d["base32"] == "3I42H3S6NNFQ2MSVX7XZKYAYSCX5QBYJ"
    assert d["sha1_hex"] == "da39a3ee5e6b4b0d3255bfef95601890afd80709"
    assert d["warc_form"] == "sha1:3I42H3S6NNFQ2MSVX7XZKYAYSCX5QBYJ"


def test_w2_match_contre_digest_cdx():
    payload = base64.b64encode(b"abc").decode()
    r = _p("/api/v1/warc/payload-digest",
           {"payload_b64": payload,
            "digest": "sha1:VGMT4NSHA2AWVOR6EVYXQUGCNSONBWE5"})
    assert r.json()["verdict"] == "match"


def test_w3_drift_nomme():
    r = _p("/api/v1/warc/payload-digest",
           {"payload_b64": base64.b64encode(b"abc").decode(),
            "digest": "sha1:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"})
    assert r.json()["verdict"] == "drift"


def test_w4_digest_malforme_refuse_par_le_champ():
    r = _p("/api/v1/warc/payload-digest",
           {"payload_b64": "", "digest": "sha256:zz!!"})
    assert r.status_code == 400
    assert "digest" in json.dumps(r.json())


# ================= swhid_compute =================

def test_s1_blob_vide_egal_le_publie():
    # e69de29b… : la valeur git-book du blob vide — l'oracle est le
    # livre, pas mon module.
    r = _p("/api/v1/swhid/compute",
           {"kind": "content", "content_b64": ""})
    assert r.status_code == 200
    d = r.json()
    assert d["swhid"] == ("swh:1:cnt:e69de29bb2d1d6434b8b29ae775ad8c2"
                          "e48c5391")
    assert d["object"] == "blob"


def test_s2_blob_hello_world():
    r = _p("/api/v1/swhid/compute",
           {"kind": "content",
            "content_b64": base64.b64encode(b"hello world\n").decode()})
    assert r.json()["swhid"] == ("swh:1:cnt:3b18e512dba79e4c8300dd08aeb3"
                                 "7f8e728b8dad")


def test_s3_octets_bruts_ne_sont_pas_le_blob():
    # la douleur 0/23 de Git : le sha1 du fichier (da39a3ee…) n'ÉGALE
    # PAS l'ID d'archive du blob vide. L'outil dit les DEUX, nommés.
    r = _p("/api/v1/swhid/compute",
           {"kind": "content", "content_b64": ""})
    d = r.json()
    assert d["raw_sha1"] == "da39a3ee5e6b4b0d3255bfef95601890afd80709"
    assert d["blob_sha1"] == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
    assert d["raw_equals_blob"] is False


def test_s4_arbre_vide_publie():
    # 4b825dc6… = l'empty tree canonique (git), valeur publiee.
    r = _p("/api/v1/swhid/compute",
           {"kind": "tree", "entries": []})
    assert r.json()["swhid"] == ("swh:1:dir:4b825dc642cb6eb9a060e54bf8d6"
                                 "9288fbee4904")


def test_s5_mode_illegal_refuse():
    r = _p("/api/v1/swhid/compute", {"kind": "tree", "entries": [
        {"mode": "070000", "name": "x",
         "id": "3b18e512dba79e4c8300dd08aeb37f8e728b8dad"}]})
    assert r.status_code == 400
    assert "mode" in json.dumps(r.json())


def test_s6_kind_hors_scope_nomme():
    r = _p("/api/v1/swhid/compute", {"kind": "revision", "content_b64": ""})
    assert r.status_code == 400
    assert "revision" in json.dumps(r.json())


# ================= euro_legacy_convert =================

def test_e1_frf_finding_lexpress_rejoue():
    # Till : l'article annonce 1 136,40 € ; la table irrevocable rend
    # 1 126,40. Le gold est LE quotient de la table, pas l'article.
    r = _p("/api/v1/money/euro-legacy",
           {"amount": "7388.68", "from": "FRF"})
    assert r.status_code == 200
    d = r.json()
    assert d["eur_rounded"] == "1126.40"
    assert d["rate"] == "6.55957"
    assert d["rounding"] == "half-up 2dp (Reg 1103/97 art.5)"


def test_e2_dem_exact_et_arrondi():
    r = _p("/api/v1/money/euro-legacy", {"amount": "100", "from": "DEM"})
    d = r.json()
    assert d["eur_rounded"] == "51.13"
    assert d["eur_exact"].startswith("51.12918811962184852466")


def test_e3_hrk_datee():
    # 7,53450 vaut depuis le 2023-01-01 — la date d'effet vit dans la
    # reponse, pas dans une note de bas de page.
    r = _p("/api/v1/money/euro-legacy", {"amount": "1", "from": "HRK"})
    d = r.json()
    assert d["eur_rounded"] == "0.13" and d["effective"] == "2023-01-01"


def test_e4_hors_table_refuse_par_nom():
    # PLN n'a jamais ete irrevocablement fixe (Pologne hors zone euro).
    r = _p("/api/v1/money/euro-legacy", {"amount": "10", "from": "PLN"})
    assert r.status_code == 400
    assert "PLN" in json.dumps(r.json())


def test_e5_cla_single_letter_garde():
    r = _p("/api/v1/money/euro-legacy", {"amount": "0", "from": "FRF"})
    assert r.json()["eur_rounded"] == "0.00"  # l'echelle DECLAREE est rendue


def test_e6_tiny_amount_keeps_master_exact_quotient_and_cent_rounding():
    # Reg 1103/97 art. 5 fixes the rounded result at cents; the exact
    # quotient remains separately represented even when it rounds to zero.
    r = _p("/api/v1/money/euro-legacy", {"amount": "1e-41", "from": "DEM"})
    assert r.status_code == 200
    assert r.json()["eur_exact"] == "5.1129188119621848524667276808311560820726E-42"
    assert r.json()["eur_rounded"] == "0.00"


def test_e7_extreme_tiny_amount_keeps_master_exact_decimal_exponent():
    r = _p("/api/v1/money/euro-legacy",
           {"amount": "1e-999999999", "from": "DEM"})
    assert r.status_code == 200
    assert r.json()["eur_exact"] == "5.1129188119621848524667276808311560820726E-1000000000"
    assert r.json()["eur_rounded"] == "0.00"
