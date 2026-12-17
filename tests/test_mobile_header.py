"""fix/mobile-header — structural + CSS contract (Klicky spec 7812468555 §5)."""
import os
import re

import main

ROOT = os.path.dirname(os.path.abspath(main.__file__))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def _header_slice(html):
    i = html.index("<header class=\"top\"")
    j = html.index("</header>", i) + len("</header>")
    return html[i:j]


def test_lang_links_outside_nav_before_navbtn():
    for page in ("static/landing.html", "static/tools.html"):
        h = _header_slice(_read(page))
        nav_end = h.index("</nav>")
        btn = h.index("class=\"navbtn\"")
        assert nav_end < btn, page
        first_lang = h.index("?lang=en")
        assert nav_end < first_lang < btn, page
        assert h.count("?lang=en") == h.count("?lang=fr") == h.count("?lang=pt") == 1, page
        for tok in ("{{cur.en}}", "{{cur.fr}}", "{{cur.pt}}"):
            assert tok in h, (page, tok)
        # no lang anchor survives inside <nav>
        assert "lang{{cur" not in h[:nav_end], page


def test_mobile_css_contract():
    for page in ("static/landing.html", "static/tools.html"):
        html = _read(page)
        m = re.search(r"@media \(max-width: 700px\) \{(.*?)\n  \}", html, re.S)
        assert m, page
        block = m.group(1)
        # language switcher is NOT hidden on mobile, and nothing hides .lang/.langsw
        assert not re.search(r"\.langsw[^{]*\{[^}]*display:\s*none", block)
        assert not re.search(r"\.lang[^.]{0,10}\{[^}]*display:\s*none", block)
        # 44px touch targets
        assert re.search(r"\.langsw a \{[^}]*min-width: 44px[^}]*min-height: 44px", block)
        assert re.search(r"\.navbtn \{[^}]*min-width: 44px[^}]*min-height: 44px", block)
        # open nav is a dropdown anchored below the header, not a full-screen overlay
        mo = re.search(r"nav\.open \{([^}]*)\}", block)
        assert mo, page
        open_rule = mo.group(1)
        assert "position: absolute" in open_rule and "top: 100%" in open_rule
        assert "inset: 0" not in open_rule.replace("inset: auto", "")
        # no fixed inset-0 overlay rule for the nav anywhere in mobile blocks
        for mm in re.finditer(r"@media \(max-width: (?:480|700)px\) \{(.*?)\n  \}", html, re.S):
            assert not re.search(r"nav[^{]*\{[^}]*position: fixed[^}]*inset: 0", mm.group(1))
