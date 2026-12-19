# -*- coding: utf-8 -*-
"""OG/Twitter preview tags + HEAD on /calculator (Vince order 19/12,
relayed in klickd-ai#650 11:16Z). The card must show the calculator's
own interface, never the landing banner: static/brand/calculator.png is
a real 1200x630 render of the page, and the meta block points at it.
"""
from pathlib import Path

from fastapi.testclient import TestClient

import main

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(main.app)


def test_calculator_meta_tags_present_and_correct():
    html = client.get("/calculator").text
    assert ('<meta property="og:image" content="https://mechacut.studio'
            '/static/brand/calculator.png">') in html
    assert ('<meta name="twitter:image" content="https://mechacut.studio'
            '/static/brand/calculator.png">') in html
    assert ('<meta name="twitter:card" content="summary_large_image">'
            in html)
    assert ('<meta property="og:url" content="https://mechacut.studio'
            '/calculator">') in html
    assert ('<meta property="og:site_name" content="Mechacut">' in html)
    assert "Mechacut Calculator" in html
    # canonical untouched (the whole-file sha pin guards the rest)
    assert ('<link rel="canonical" href="https://mechacut.studio'
            '/calculator">') in html


def test_calculator_meta_says_no_marketing():
    """Accurate content only: phrases that are true of the route."""
    html = client.get("/calculator").text.lower()
    for blob in ("nothing is computed", "no account", "no key"):
        assert blob in html
    for hype in (" best ", "amazing", "revolutionary", "world-class"):
        assert hype not in html


def test_preview_image_real_and_1200x630():
    data = (ROOT / "static" / "brand" / "calculator.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    w = int.from_bytes(data[16:20], "big")   # IHDR, big-endian
    h = int.from_bytes(data[20:24], "big")
    assert (w, h) == (1200, 630)
    r = client.get("/static/brand/calculator.png")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"


def test_calculator_head_supported():
    g = client.get("/calculator")
    h = client.head("/calculator")
    assert h.status_code == 200
    assert h.content == b""
    assert h.headers["content-length"] == str(len(g.content))
    assert h.headers["content-type"].startswith("text/html")


# --- homepage card v2 + sitemap (addendum 7866013563, Vince 19/12) ---

def test_home_card_points_at_v2_and_busts_cache():
    html = client.get("/", headers={"accept": "text/html"}).text
    assert ('<meta property="og:image" content="https://mechacut.studio'
            '/static/brand/og-home-v2.png">') in html
    assert ('<meta name="twitter:image" content="https://mechacut.studio'
            '/static/brand/og-home-v2.png">') in html
    assert ('<meta property="og:image:width" content="1200">' in html
            and '<meta property="og:image:height" content="630">'
            in html)
    # versioned filename: the old banner must be gone from the meta block
    assert "banner-2560" not in html


def test_home_card_v2_real_1200x630_and_no_payment_words():
    data = (ROOT / "static" / "brand" / "og-home-v2.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    w = int.from_bytes(data[16:20], "big")
    h = int.from_bytes(data[20:24], "big")
    assert (w, h) == (1200, 630)
    r = client.get("/static/brand/og-home-v2.png")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    # The CARD carries zero payment mention: its copy is the meta block
    # (asserted below) and its image is the hero render (visually
    # verified 19/12: badge/hero/subline only). The page BODY legally
    # discusses payouts elsewhere — not the card's surface.
    import re
    txt = client.get("/", headers={"accept": "text/html"}).text
    metas = " ".join(re.findall(r"<meta[^>]*>", txt)).lower()
    for w_ in ("x402", "usdc", "payment", "$0.00"):
        assert w_ not in metas


def test_sitemap_lists_calculator():
    xml = client.get("/sitemap.xml").text
    assert ("<loc>https://mechacut.studio/calculator</loc>" in xml)
    assert xml.count("<url>") == 11
