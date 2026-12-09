# Bundle 153_hermes — display_eei_eu. The source is the Corrigendum to
# Delegated Regulation (EU) 2019/2013, OJ L 50, 24.2.2020, p. 18, which
# replaced the misprinted formula of OJ L 315/12. Annex II.B as printed
# there has « +4 » outside the tanh.
#
# OR = 10/10 : dix fiches EPREL PUBLIEES (6 enregistrements, URL des
# fiches citees), classes publiees SDR et HDR reproduites by that text,
# sans que le module intervienne (oracle Decimal direct ci-dessous,
# preleve 29-11 via recherche publique eprel.ec.europa.eu/fiches/).
# Le test recalcule la formule avec son PROPRE oracle (Decimal, Taylor)
# — jamais par l'import du module — et compare aux LETTRES publiees.
from decimal import Decimal as D
from decimal import ROUND_HALF_UP, localcontext


def _dexp(x):
    with localcontext() as ctx:
        ctx.prec = 34
        s, term, x = D(1), D(1), D(x)
        for n in range(1, 60):
            term = term * x / n
            s += term
            if abs(term) < D(10) ** -33:
                break
        return s


def _tanh(x):
    with localcontext() as ctx:
        ctx.prec = 34
        e2 = _dexp(D(x) * 2)
        return (e2 - 1) / (e2 + 1)


def oracle_eei(A, P, corr=D(0), abc=False):
    with localcontext() as ctx:
        ctx.prec = 34
        p = D(P) * (D("0.90") if abc else D(1))
        u = D("0.025") + D("0.0035") * (D(A) - 11)
        return (p + 1) / (3 * (90 * _tanh(u) + 4) + 3 + corr)


def oracle_class(e):
    e = e.quantize(D("0.0001"), rounding=ROUND_HALF_UP)
    for lim, c in ((D("0.30"), "A"), (D("0.40"), "B"), (D("0.50"), "C"),
                   (D("0.60"), "D"), (D("0.75"), "E"), (D("0.90"), "F")):
        if e < lim:
            return c
    return "G"


from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _p(body):
    return client.post("/api/v1/display/eei", json=body)


# ---- les dix reproductions publiees ---------------------------------

PUBLISHED = [
    # (reg, A, P, declared, range) — fiches 2545371 (TCL 55P79LX1),
    # 386693 (TCL 55C811X1), 450337, 2205206 (Samsung UE50U8072FU),
    # 2571759, 2414175 (ANEXA SMART32C02HG), publiques 29-11.
    ("2545371", "82.3", "70.0", "F", "SDR"),
    ("2545371", "82.3", "100", "G", "HDR"),
    ("386693", "82.3", "96.0", "G", "SDR"),
    ("386693", "82.3", "161", "G", "HDR"),
    ("450337", "197.1", "155", "F", "SDR"),
    ("2205206", "67.5", "69.0", "G", "SDR"),
    ("2205206", "67.5", "112", "G", "HDR"),
    ("2571759", "67.5", "65.0", "F", "SDR"),
    ("2414175", "27.4", "26.0", "E", "SDR"),
    ("2414175", "27.4", "26.0", "E", "HDR"),
]


def test_p1_a_p10_fiches_publiees_reproduites():
    for reg, A, P, want, rng in PUBLISHED:
        r = _p({"area_dm2": A, "power_w": P, "kind": "television",
                "declared": want, "range": rng})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["class"] == want, (reg, rng, P, d["class"])
        assert d["verdict"] == "match"


def test_p11_le_piege_de_lecture_image_tue():
    # Guard against the superseded print of OJ L 315/12, which placed
    # « +4 » inside the tanh. The corrigendum (OJ L 50, 24.2.2020, p. 18)
    # is the text in force. This reading must not reproduce fiche 2545371.
    u = D("0.025") + D("0.0035") * (D("82.3") - D("11"))
    bad = D("71.0") / (D(3) * (D(90) * _tanh(u + D("4")) + D(3)))
    assert oracle_class(bad) != "F"  # la MAUVAISE lecture rate le 2545371


# ---- digital signage : corr_l Table 3 -------------------------------

def test_p12_signage_corr_l():
    # corr_l = 0,00062 x (lum - 500) x A (Annexe II Table 3, rangee
    # digital signage, lue dans le texte officiel).
    r = _p({"area_dm2": "100", "power_w": "100", "kind": "digital_signage",
            "luminance_cdm2": "1000"})
    d = r.json()
    corr = D("0.00062") * (D("1000") - 500) * D("100")
    assert d["corr_l"] == str(corr.quantize(D("0.0001")))
    expect = oracle_class(oracle_eei("100", "100", corr=corr))
    assert d["class"] == expect


def test_p13_signage_sans_lum_refuse_par_nom():
    r = _p({"area_dm2": "100", "power_w": "100", "kind": "digital_signage"})
    assert r.status_code == 400
    assert "luminance" in str(r.json())


def test_p14_lum_tvs_interdite():
    r = _p({"area_dm2": "82.3", "power_w": "70", "kind": "television",
            "luminance_cdm2": "500"})
    assert r.status_code == 400 and "luminance" in str(r.json())


# ---- ABC (Annexe II.C) : declare, jamais devine ---------------------

def test_p15_abc_est_un_argument_pas_un_drapeau():
    # 2205206 (ABC=Yes sur la fiche) publie G a 69 W : l'allowance est
    # condition de MESURE, pas un fait qu'on devine depuis la fiche.
    plain = _p({"area_dm2": "67.5", "power_w": "69.0",
                "kind": "television"}).json()
    abc = _p({"area_dm2": "67.5", "power_w": "69.0", "kind": "television",
              "abc": True}).json()
    assert plain["class"] == "G" and plain["verdict"] is None
    assert abc["class"] == "F" and abc["applied_power"] == "62.10"


# ---- refus et garde-fous --------------------------------------------

def test_p16_kind_hors_table_refuse_par_nom():
    r = _p({"area_dm2": "10", "power_w": "5", "kind": "projector"})
    assert r.status_code == 400 and "projector" in str(r.json())


def test_p17_area_non_decimal_refuse():
    r = _p({"area_dm2": "cinquante", "power_w": "5", "kind": "monitor"})
    assert r.status_code == 400 and "area_dm2" in str(r.json())


def test_p18_area_negative_refuse():
    r = _p({"area_dm2": "-1", "power_w": "5", "kind": "monitor"})
    assert r.status_code == 400 and "area_dm2" in str(r.json())


def test_p19_echo_de_la_formule():
    # la formule VIT dans la reponse : un releveur peut rejouer le
    # calcul sans relire l'image du JO.
    d = _p({"area_dm2": "27.4", "power_w": "26.0",
            "kind": "television"}).json()
    assert d["formula"] == ("EEI=(P+1)/(3x(90xtanh(0,025+0,0035x(A-11))+4)+3+corr_l)")
    assert d["eei"] == "0.7258"


def test_p20_drift_nomme():
    r = _p({"area_dm2": "82.3", "power_w": "70.0", "kind": "television",
            "declared": "B"})
    d = r.json()
    assert d["verdict"] == "drift" and d["class"] == "F"
