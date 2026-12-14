# -*- coding: utf-8 -*-
"""bundle55 — les trois sentences signées : phrase COMPLÈTE × trois
langues, chacune une seule fois, dans son créneau. Le hero porte la
signature ; le catalogue et le hub de bancs portent leur thèse. Une
locale qui dérive, une phrase qui se duplique ou un créneau qui bouge
— ce test est rouge avant que le mensuel sorte."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "static" / "landing.html").read_text(encoding="utf-8")
# refonte home/dev 02-12 : le creneau bundles a migre vers tools.html ;
# refonte C3 12-14 : les trois tests de creneaux suivent la migration.
TOOLS_TPL = (ROOT / "static" / "tools.html").read_text(encoding="utf-8")
LOCALES = {lang: json.loads((ROOT / "locales" / ("%s.json" % lang))
                            .read_text(encoding="utf-8"))
           for lang in ("en", "fr", "pt")}
HTML = {lang: re.sub(
    r"{{([a-zA-Z0-9_.]+)}}",
    lambda m, d=LOCALES[lang]: str(d.get(m.group(1), m.group(0))),
    TEMPLATE) for lang in LOCALES}

CREEDS = ("hero3", "bundles.creed", "bench.creed")


def test_three_creed_slots_in_template():
    assert ('<p class="creed">{{hero3}}<span class="sig"> — C.V.'
            '</span></p>') in TEMPLATE
    assert ('<h2>{{bundles.h2}}</h2>\n      <p class="quote">'
            '{{bundles.creed}}</p>') in TOOLS_TPL
    assert ('<h2>{{bench.h2}}</h2>\n      <p class="quote">'
            '{{bench.creed}}</p>') in TEMPLATE


def test_creed_sentences_verbatim_each_language():
    TOOLS_HTML = {lang: re.sub(
        r"{{([a-zA-Z0-9_.]+)}}",
        lambda m, d=LOCALES[lang]: str(d.get(m.group(1), m.group(0))),
        TOOLS_TPL) for lang in LOCALES}
    for lang, html in HTML.items():
        for key in CREEDS:
            s = LOCALES[lang].get(key)
            assert s, (lang, key)
            page = TOOLS_HTML[lang] if key == "bundles.creed" else html
            assert page.count(s) == 1, (lang, key, page.count(s))


def test_hero3_carries_the_signature_once():
    for lang, html in HTML.items():
        s = LOCALES[lang]["hero3"]
        assert html.count(s + '<span class="sig"> — C.V.</span>'
                         ) == 1, lang


def test_creeds_land_in_their_sections():
    # la devise du hero avant les bancs ; chaque créneau sous son
    # propre h2 — un quiproquo de section est un mensonge de mise en
    # page, pas une cosmétique. bundles a migre sur /tools (02-12) :
    # l'ordre hero3 < bench est verifie sur la landing, le creneau
    # bundles sur sa page.
    for lang, html in HTML.items():
        assert (html.index(LOCALES[lang]["hero3"])
                < html.index(LOCALES[lang]["bench.h2"]))
        assert (html.index(LOCALES[lang]["bench.h2"])
                < html.index(LOCALES[lang]["bench.creed"]))
        tools_html = re.sub(
            r"{{([a-zA-Z0-9_.]+)}}",
            lambda m, d=LOCALES[lang]: str(d.get(m.group(1), m.group(0))),
            TOOLS_TPL)
        assert (tools_html.index(LOCALES[lang]["bundles.h2"])
                < tools_html.index(LOCALES[lang]["bundles.creed"]))


def test_sentences_are_ours_not_borrowed():
    # trace de la décision (22-11) : la phrase d'@explainx_ai a inspiré
    # le CRÉNEAU, pas le TEXTE — le landing ne quote pas un tiers et
    # ne signe pas un tiers. Si un texte d'emprunt entrait ici, ce
    # test n'est pas le rempart : la revue humaine l'est — d'où sa
    # présence comme artifact de décision.
    for html in HTML.values():
        assert "explainx" not in html.lower()
        assert "form you give it" not in html.lower()
