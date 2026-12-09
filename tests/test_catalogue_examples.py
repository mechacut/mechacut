"""Every published example is recomputed from the live handler.

A mismatch fails the run. Pending money transforms (fix2-money is not
in master) have no example. The agent reminder stays out of the human
catalogue. landing.html and calculator.html stay the bytes recorded
on master 9d57bbb.
"""

import hashlib
import html
from pathlib import Path

from fastapi.testclient import TestClient

import catalogue_examples as cat
import main
import routing

client = TestClient(main.app)
ROOT = Path(__file__).resolve().parent.parent

# sha256 of the files on master 9d57bbb. This branch must not move them.
LANDING_SHA = "9a23f89efb36e71ee32574f8e830d36b77433dd61621817a6203a4c48e5f576a"
CALCULATOR_SHA = "05a228cdddc7cc323884f00f805ea19ca6a43964774c86090fc6d61a70540dd6"


def _sha_file(name):
    data = (ROOT / name).read_bytes()
    return hashlib.sha256(data).hexdigest()


def _replay(ex):
    if ex["method"] == "GET":
        return client.get(ex["path"], params=ex.get("query") or None)
    return client.post(ex["path"], json=ex["body"])


def test_landing_and_calculator_unchanged():
    assert _sha_file("static/landing.html") == LANDING_SHA
    assert _sha_file("static/calculator.html") == CALCULATOR_SHA


def test_manifest_instruction_fits_the_budget():
    body = client.get("/agent/manifest").text
    assert "read /tools/<name>.json description and example before every call" in body
    assert "dense fold" in body
    assert len(body.encode("utf-8")) < 10240
    assert len(body.splitlines()) == len(routing.TABLE) + 1
    # the per-call reminder is on each description, not repeated on the
    # folded line (the 10 KiB manifest cannot hold 257 of them)
    assert cat.REMINDER not in body


def test_every_example_matches_live_output():
    examples = cat.load()
    names = [row[0] for row in routing.TABLE if row[0] not in cat.PENDING]
    assert set(examples) == set(names)
    for name in names:
        ex = examples[name]
        r = _replay(ex)
        assert r.status_code == ex["status"], (name, r.status_code, r.text[:200])
        assert r.content.decode("utf-8") == ex["result"], name


def test_descriptions_carry_the_example_the_source_and_the_reminder():
    examples = cat.load()
    for name, ex in examples.items():
        spec = client.get("/tools/%s.json" % name).json()
        marker = "<<out:%d>>%s" % (len(ex["result"]), ex["result"])
        assert marker in spec["purpose"], name
        assert ex["source"] in spec["purpose"], name
        assert cat.REMINDER in spec["purpose"], name
        assert marker in spec["schema"]["description"], name
        assert cat.REMINDER in spec["schema"]["description"], name


def test_pending_money_transforms_have_no_example():
    for name in cat.PENDING:
        assert name not in cat.load()
        spec = client.get("/tools/%s.json" % name).json()
        assert "<<out:" not in spec["purpose"]
        assert cat.REMINDER in spec["purpose"]
        assert "<<out:" not in spec["schema"]["description"]
        assert cat.REMINDER in spec["schema"]["description"]


def test_catalogue_shows_examples_without_the_agent_reminder():
    index = client.get("/catalogue").text
    assert html.escape(cat.TIP) in index
    assert cat.REMINDER not in index
    for pack in routing.PACKS:
        assert 'href="/catalogue/%s"' % pack in index
        page = client.get("/catalogue/%s" % pack).text
        assert page.startswith("<!DOCTYPE html>")
        assert html.escape(cat.TIP) in page
        assert cat.REMINDER not in page
        for name, _path, pk, _purpose, _tags in routing.TABLE:
            if pk != pack:
                continue
            assert name in page
            ex = cat.load().get(name)
            if name in cat.PENDING:
                continue
            assert html.escape(ex["result"]) in page, name
            assert html.escape(ex["source"]) in page, name


def test_unknown_segment_is_404():
    r = client.get("/catalogue/nope")
    assert r.status_code == 404
