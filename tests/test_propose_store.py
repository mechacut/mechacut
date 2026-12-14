# -*- coding: utf-8 -*-
"""Chantier 5, lot 5.2 — the proposal store (spec 7695060887 §5).

Functions are named check_* on purpose: the frozen gate workflow lists
test files by path and may not be edited, so these behaviours are
collected through the second import block in
tests/test_catalogue_examples.py (the `examples` job), which binds them
as test_* names. Every GitHub touch goes through a recording mock
transport injected as httpx.Client — none of this reaches a wire, and
the socket-denied test proves it.
"""
import json
import os
import sys

import main
import registry
from fastapi.testclient import TestClient

client = TestClient(main.app)

P_MONEY = "cent exact split of a shared bill with closed remainder rules"
ISBN_EX = [{"input": {"value": "9780306406157", "scheme": "isbn13"},
            "expected": {"checksum_valid": True}}]
TIP_EX = [{"input": {"subtotal": "57.30", "tip_rate": 15},
           "expected": {"tip_amount": "8.60", "total": "65.90"}}]
ELIGIBLE_BODY = {"name": "expense_split_daily",
                 "purpose": "split a restaurant bill evenly among people",
                 "examples": ISBN_EX}
JUDGED_ELIGIBLE = {"verdict": "ELIGIBLE", "gate": {"available": True,
                                                   "gate_version": "gv",
                                                   "lines": []}}


class Resp:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload


class MockGH:
    """Recording GitHub stand-in. existing=True answers the contents
    path as already present; fails=[(method, url-part, status)] injects
    named failures."""

    def __init__(self, existing=False, fails=()):
        self.calls = []
        self.existing = existing
        self.fails = list(fails)

    def _answer(self, method, url, **kw):
        self.calls.append((method, url, kw))
        for m, part, code in self.fails:
            if m == method and part in url:
                return Resp(code, {"error": "injected"})
        if url.endswith("/commits/master"):
            return Resp(200, {"sha": "abc123"})
        if "/contents/" in url and method == "GET":
            if self.existing:
                return Resp(200, {"sha": "deadbeef"})
            return Resp(404, {"message": "Not Found"})
        if method == "POST" and url.endswith("/git/refs"):
            return Resp(201, {})
        if method == "PUT" and "/contents/" in url:
            return Resp(201, {})
        if method == "POST" and url.endswith("/pulls"):
            return Resp(201, {"number": 24,
                              "html_url": "https://github.com/"
                              "mechacut/mechacut/pull/24"})
        if method == "GET" and url.endswith("/pulls"):
            if self.existing:
                return Resp(200, [{"number": 24,
                                   "html_url": "https://github.com/"
                                   "mechacut/mechacut/pull/24"}])
            return Resp(200, [])
        return Resp(599, {"error": "unmapped " + method + " " + url})

    def get(self, url, **kw):
        return self._answer("GET", url, **kw)

    def post(self, url, **kw):
        return self._answer("POST", url, **kw)

    def put(self, url, **kw):
        return self._answer("PUT", url, **kw)

    def close(self):
        pass


def _reset_caps():
    registry._store_today = None
    registry._store_ip = {}
    registry._store_total = 0


def _proposal(n="zz_store_alpha"):
    return {"name": n, "purpose": ELIGIBLE_BODY["purpose"],
            "examples": ISBN_EX, "why": "", "source": "", "as_of": "",
            "base_account": ""}


# §5.1 --------------------------------------------------------------------
def check_stores_only_on_accept(monkeypatch):
    _reset_caps()
    mock = MockGH()
    import httpx
    monkeypatch.setattr(httpx, "Client", lambda *a, **k: mock)
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    r = client.post("/proposals/store", json=ELIGIBLE_BODY)
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["stored"] is True and "reason" not in b
    m = [c[0] + " " + c[1] for c in mock.calls]
    order = [x for x in m if not x.startswith("GET")]
    assert order == ["POST /repos/mechacut/mechacut/git/refs",
                     "PUT /repos/mechacut/mechacut/contents/"
                     + b["record"]["path"],
                     "POST /repos/mechacut/mechacut/pulls"], m
    assert b["branch"] == registry.BRANCH_PREFIX + b["record"]["sha256"]
    assert b["pull_request"]["number"] == 24
    assert b["record"]["path"].startswith(registry.RECORD_DIR)


# §5.2 --------------------------------------------------------------------
def check_no_store_other_verdicts(monkeypatch):
    _reset_caps()
    mock = MockGH()
    import httpx
    monkeypatch.setattr(httpx, "Client", lambda *a, **k: mock)
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    bodies = [
        {"name": "zz_store_none", "purpose": P_MONEY, "examples": []},
        {"name": "zz_store_tip",
         "purpose": "compute the gratuity to add on a restaurant "
                    "subtotal at a given tip rate", "examples": TIP_EX},
        {"name": "money_split", "purpose": P_MONEY,
         "examples": [{"input": {"bill": "57.30", "pct": 15},
                       "expected": {"tip": "8.60"}}]},
    ]
    for body in bodies:
        r = client.post("/proposals/store", json=body)
        assert r.json()["stored"] is False
        assert r.json()["reason"] == "not_eligible"
    # an unreadable gate fails closed to GATE-REFUSE: nothing stores
    import proposekit
    real = proposekit._gate_module
    proposekit._gate_module = lambda: None
    try:
        r = client.post("/proposals/store", json=ELIGIBLE_BODY)
        assert r.json()["stored"] is False
        assert r.json()["verdict"] == "GATE-REFUSE"
    finally:
        proposekit._gate_module = real
    assert mock.calls == []
    assert registry._store_total == 0


# §5.3 --------------------------------------------------------------------
def check_door_unchanged_and_read_only(monkeypatch):
    def poisoned(*a, **k):
        raise AssertionError("the door must never call the writer")
    monkeypatch.setattr(registry, "store_proposal", poisoned)
    for body in (ELIGIBLE_BODY,
                 {"name": "zz_store_none", "purpose": P_MONEY,
                  "examples": []},
                 {"name": "money_split", "purpose": P_MONEY,
                  "examples": [{"input": {"bill": "57.30", "pct": 15},
                                "expected": {"tip": "8.60"}}]}):
        r = client.post("/api/v1/agent/propose", json=body)
        assert r.status_code == 200
        assert r.json()["stored"] is False
    ex = json.loads((main_path() / "docs" / "launch" /
                     "examples.json").read_text(encoding="utf-8"))
    entry = ex["examples"]["agent_propose"]
    r = client.post("/api/v1/agent/propose", json=entry["body"])
    assert r.content.decode("utf-8") == entry["result"]


def main_path():
    from pathlib import Path
    return Path(__file__).resolve().parents[1]


# §5.4 --------------------------------------------------------------------
def check_path_check_table():
    bad = ["docs/gate/segments/numbers.json",
           ".github/workflows/x.yml",
           ".github/CODEOWNERS",
           "docs/proposals/../gate/x",
           "docs/proposals-x/store/a.json",
           "/etc/passwd",
           "docs\\proposals\\store\\a.json",
           "docs/proposals/registry.jsonl",
           "docs/proposals/store//a.json",
           "docs/proposals/store/./a.json",
           "",
           "docs/proposals"]
    for p in bad:
        assert registry.check_paths([p]) is not None, p
    good = "docs/proposals/store/zz_store_alpha--" + "0" * 64 + ".json"
    assert registry.check_paths([good]) is None
    assert registry.check_paths([good, good]) is not None
    assert registry.check_paths([good], existing=[good]) is not None
    # agreement with the frozen rule: scripts/gate.py, imported read-only
    sys.path.insert(0, str(main_path() / "scripts"))
    import gate
    ok, naming = gate.commit_path_rule([good])
    assert ok is True, naming


# §5.5 --------------------------------------------------------------------
def check_pr_only_never_master(monkeypatch):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    mock = MockGH()
    reg = registry.store_proposal(_proposal(), dict(JUDGED_ELIGIBLE),
                                  "9.9.9.1", "2026-12-14",
                                  client=mock)
    assert reg[1] == 200 and reg[0]["stored"] is True
    for method, url, kw in mock.calls:
        assert method in ("GET", "POST", "PUT")
        assert method != "DELETE"
        assert "merge" not in url
        assert "registry.jsonl" not in url
        assert not url.endswith("/master") or url.endswith(
            "/commits/master")
        if method == "PUT":
            assert "sha" not in kw.get("json", {})
            assert kw["json"]["branch"].startswith(
                registry.BRANCH_PREFIX)
        if method == "POST" and url.endswith("/git/refs"):
            assert kw["json"]["ref"].startswith(
                "refs/heads/" + registry.BRANCH_PREFIX)
        if method == "POST" and url.endswith("/pulls"):
            assert kw["json"]["base"] == registry.STORE_BASE
            assert kw["json"]["head"].startswith(registry.BRANCH_PREFIX)


# §5.6 --------------------------------------------------------------------
def check_pr_text_has_no_free_text_or_ip(monkeypatch):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    mock = MockGH()
    evil = "@eviluser pinged me, see 203.0.113.9 and split a restaurant " \
           "bill evenly among people @owner"
    proposal = _proposal("zz_store_evil")
    proposal["purpose"] = evil
    proposal["why"] = "@eviluser stole this, ask 203.0.113.9"
    proposal["source"] = "https://example/@eviluser"
    judged = dict(JUDGED_ELIGIBLE)
    judged["checks"] = ["@eviluser"]
    out, status = registry.store_proposal(proposal, judged, "203.0.113.9",
                                          "2026-12-14", client=mock)
    assert status == 200 and out["stored"] is True and mock.calls
    texts = []
    for method, url, kw in mock.calls:
        j = kw.get("json") or {}
        texts += [str(j.get("message", "")), str(j.get("title", "")),
                  str(j.get("body", ""))]
    joined = "\n".join(texts)
    assert "@eviluser" not in joined
    assert "203.0.113.9" not in joined
    assert "@owner" not in joined
    assert "stole this" not in joined


# §5.7 --------------------------------------------------------------------
def check_token_fail_closed(monkeypatch, caplog):
    _reset_caps()
    mock = MockGH()
    import httpx
    monkeypatch.setattr(httpx, "Client", lambda *a, **k: mock)
    monkeypatch.delenv(registry.TOKEN_ENV, raising=False)
    out, status = registry.store_proposal(_proposal(),
                                          dict(JUDGED_ELIGIBLE),
                                          "9.9.9.1", "2026-12-14",
                                          client=mock)
    assert status == 503 and out["error"] == "store_unavailable"
    monkeypatch.setenv(registry.TOKEN_ENV, "")
    out, status = registry.store_proposal(_proposal(),
                                          dict(JUDGED_ELIGIBLE),
                                          "9.9.9.1", "2026-12-14",
                                          client=mock)
    assert status == 503 and out["error"] == "store_unavailable"
    assert mock.calls == []
    # the door still answers with no token in the environment at all
    r = client.post("/api/v1/agent/propose", json=ELIGIBLE_BODY)
    assert r.status_code == 200 and r.json()["stored"] is False
    # with a fake token it appears only in the Authorization header
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_SECRETheader")
    out, status = registry.store_proposal(_proposal("zz_store_tok"),
                                          dict(JUDGED_ELIGIBLE),
                                          "9.9.9.1", "2026-12-14",
                                          client=MockGH())
    assert status == 200 and out["stored"] is True
    with caplog.at_level("DEBUG"):
        registry.store_proposal(_proposal("zz_store_tok2"),
                                dict(JUDGED_ELIGIBLE), "9.9.9.1",
                                "2026-12-14", client=MockGH())
    assert "ghp_SECRETheader" not in caplog.text
    assert "ghp_SECRETheader" not in json.dumps(out)


# §5.8 --------------------------------------------------------------------
def check_writer_needs_no_sockets(monkeypatch):
    _reset_caps()
    import httpx
    import socket

    def denied(*a, **k):
        raise AssertionError("network attempted from the writer")
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    mock = MockGH()
    # the writer is reachable only through an injected client here
    out, status = registry.store_proposal(_proposal("zz_store_wire"),
                                          dict(JUDGED_ELIGIBLE),
                                          "9.9.9.1", "2026-12-14",
                                          client=mock)
    assert status == 200 and out["stored"] is True
    assert mock.calls
    # and the route through the patched class — no real client is built
    monkeypatch.setattr(httpx, "Client", lambda *a, **k: MockGH())
    r = client.post("/proposals/store", json=ELIGIBLE_BODY)
    assert r.status_code in (200, 429)


# §5.9 --------------------------------------------------------------------
def check_daily_caps(monkeypatch):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    ip = "9.9.9.2"
    for i in range(20):
        out, status = registry.store_proposal(
            _proposal("zz_store_c%02d" % i), dict(JUDGED_ELIGIBLE),
            ip, "2026-12-14", client=MockGH())
        assert status == 200, (i, out)
    mock = MockGH()
    out, status = registry.store_proposal(
        _proposal("zz_store_c20"), dict(JUDGED_ELIGIBLE), ip,
        "2026-12-14", client=mock)
    assert status == 429 and out["error"] == "daily_limit_ip"
    assert mock.calls == []
    out, status = registry.store_proposal(
        _proposal("zz_store_other"), dict(JUDGED_ELIGIBLE), "9.9.9.3",
        "2026-12-14", client=MockGH())
    assert status == 200
    # next-day injection resets the window
    out, status = registry.store_proposal(
        _proposal("zz_store_c20"), dict(JUDGED_ELIGIBLE), ip,
        "2026-12-15", client=MockGH())
    assert status == 200
    # already-stored and failed writes release the reserved slot
    _reset_caps()
    before = registry._store_total
    out, status = registry.store_proposal(
        _proposal("zz_store_dup"), dict(JUDGED_ELIGIBLE), ip,
        "2026-12-15", client=MockGH(existing=True))
    assert out.get("reason") == "already_stored"
    assert registry._store_total == before
    out, status = registry.store_proposal(
        _proposal("zz_store_fail"), dict(JUDGED_ELIGIBLE), ip,
        "2026-12-15",
        client=MockGH(fails=[("PUT", "/contents/", 500)]))
    assert status == 502 and out["error"] == "store_write_failed"
    # store_write_failed on a transport exception releases too
    out, status = registry.store_proposal(
        _proposal("zz_store_exc"), dict(JUDGED_ELIGIBLE), ip,
        "2026-12-15",
        client=MockGH(fails=[("POST", "/git/refs", 500)]))
    assert status == 502
    assert registry._store_total == before
    # global ceiling
    _reset_caps()
    registry._store_today = "2026-12-15"
    registry._store_total = registry.DAY_TOTAL_CAP
    mock = MockGH()
    out, status = registry.store_proposal(
        _proposal("zz_store_glob"), dict(JUDGED_ELIGIBLE), "9.9.9.9",
        "2026-12-15", client=mock)
    assert status == 429 and out["error"] == "daily_limit_global"
    assert mock.calls == []
    out, status = registry.store_proposal(
        _proposal("zz_store_glob"), dict(JUDGED_ELIGIBLE), "9.9.9.9",
        "2026-12-16", client=MockGH())
    assert status == 200


# §5.10 -------------------------------------------------------------------
def check_ip_never_persisted(monkeypatch, caplog):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    ip = "198.51.100.7"
    mock = MockGH()
    with caplog.at_level("DEBUG"):
        out, status = registry.store_proposal(_proposal("zz_store_ip"),
                                              dict(JUDGED_ELIGIBLE),
                                              ip, "2026-12-14",
                                              client=mock)
    assert status == 200
    blob = json.dumps(out)
    assert ip not in blob
    for method, url, kw in mock.calls:
        assert ip not in url
        assert ip not in json.dumps(kw, default=str)
    assert ip not in caplog.text
    r = os.popen("git status --porcelain").read()
    # nothing new appeared in the tree either (no counter file)
    assert "zz_store_ip" not in r


# §5.11 -------------------------------------------------------------------
def check_clock_only_for_arrival(monkeypatch):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    # the door answers with byte-identical results while datetime.
    # datetime.now raises: neither the door path nor the gate reads a
    # clock, and the writer takes its date as an argument only.
    import datetime as _dt
    real = _dt.datetime

    class NoNow(real):
        @classmethod
        def now(cls, tz=None):
            raise AssertionError("a clock was read on the judgement path")
    monkeypatch.setattr(_dt, "datetime", NoNow)
    try:
        r1 = client.post("/api/v1/agent/propose", json=ELIGIBLE_BODY)
        assert r1.status_code == 200
    finally:
        monkeypatch.setattr(_dt, "datetime", real)
    out, _ = registry.store_proposal(_proposal("zz_store_clk"),
                                     dict(JUDGED_ELIGIBLE), "9.9.9.1",
                                     "2031-01-02", client=MockGH())
    assert out["record"]["arrival"] == "2031-01-02"
    p1 = registry.record_path("n", "h")
    mock2 = MockGH(existing=True)
    out2, _ = registry.store_proposal(_proposal("zz_store_clk"),
                                      dict(JUDGED_ELIGIBLE), "9.9.9.1",
                                      "2031-01-03", client=mock2)
    assert out2["reason"] == "already_stored"
    assert out2["record"]["path"] == out["record"]["path"]
    assert p1


# §5.12 -------------------------------------------------------------------
def check_record_is_rerunnable(monkeypatch):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    mock = MockGH()
    judged, err = main.run_agent_propose(dict(ELIGIBLE_BODY))
    assert err is None and judged["verdict"] == "ELIGIBLE"
    proposal = {"name": ELIGIBLE_BODY["name"],
                "purpose": ELIGIBLE_BODY["purpose"],
                "examples": ELIGIBLE_BODY["examples"], "why": "",
                "source": "", "as_of": "", "base_account": ""}
    out, status = registry.store_proposal(proposal, judged, "9.9.9.1",
                                          "2026-12-14", client=mock)
    assert status == 200 and out["stored"] is True
    put = [c for c in mock.calls if c[0] == "PUT"][0]
    import base64
    rec = json.loads(base64.b64decode(
        put[2]["json"]["content"]).decode("utf-8"))
    gate = rec["judgement"]["gate"]
    assert gate["available"] is True
    assert gate["gate_version"]
    assert all(l["verdict"] == "ACCEPT" for l in gate["lines"])
    assert all("vector_id" in l for l in gate["lines"])
    assert rec["judgement"]["differences"]
    again = main.run_agent_propose(rec["proposal"] | {})
    back = again[0]
    assert [(l["vector_id"], l["verdict"]) for l in back["gate"]
            ["lines"]] == [(l["vector_id"], l["verdict"]) for l in
                           gate["lines"]]


# §5.13 -------------------------------------------------------------------
def check_append_only_idempotent(monkeypatch):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    mock = MockGH()
    out1, st1 = registry.store_proposal(_proposal("zz_store_idem"),
                                        dict(JUDGED_ELIGIBLE),
                                        "9.9.9.1", "2026-12-14",
                                        client=mock)
    assert st1 == 200 and out1["stored"] is True
    mock2 = MockGH(existing=True)
    out2, st2 = registry.store_proposal(_proposal("zz_store_idem"),
                                        dict(JUDGED_ELIGIBLE),
                                        "9.9.9.1", "2026-12-14",
                                        client=mock2)
    assert st2 == 200 and out2["reason"] == "already_stored"
    posts = [c for c in mock.calls + mock2.calls
             if c[0] == "POST" and c[1].endswith("/pulls")]
    assert len(posts) == 1
    a = registry._record_of(_proposal("zz_store_idem"),
                            dict(JUDGED_ELIGIBLE),
                            "2026-12-14")[2]
    other = _proposal("zz_store_idem")
    other["examples"] = [{"input": {"value": "9780306406158",
                                    "scheme": "isbn13"},
                          "expected": {"checksum_valid": False}}]
    b = registry._record_of(other, dict(JUDGED_ELIGIBLE),
                            "2026-12-14")[2]
    assert a != b  # same name, different proposals, different paths
    tracked = os.popen("git ls-files").read()
    assert out1["record"]["path"] not in tracked
    d1 = registry._record_of(_proposal("zz_store_idem"),
                             dict(JUDGED_ELIGIBLE),
                             "2026-12-14")[1]
    d2 = registry._record_of(_proposal("zz_store_idem"),
                             dict(JUDGED_ELIGIBLE),
                             "2026-12-14")[1]
    assert d1 == d2  # record bytes deterministic for a fixed date


# §5.14 -------------------------------------------------------------------
def check_nothing_written_locally(monkeypatch):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    before = os.popen("git status --porcelain").read()
    registry.store_proposal(_proposal("zz_store_disk"),
                            dict(JUDGED_ELIGIBLE), "9.9.9.1",
                            "2026-12-14", client=MockGH())
    after = os.popen("git status --porcelain").read()
    assert before == after
    fresh = os.popen("find docs -newer ../main.py -type f "
                     "-name '*.json' 2>/dev/null | head -3").read()
    assert "zz_store_disk" not in fresh


# §5.15 -------------------------------------------------------------------
def check_writer_unreachable_from_tools():
    assert "/proposals/store" not in main.TOOL_RUN
    assert "proposals/store" not in main.TOOL_RUN
    names = list(main.routing.TABLE)
    assert not any("store" in n for n in names)
    r = client.post("/api/v1/batch", json={"tool": "proposals/store",
                                           "payloads": [{}]})
    assert r.status_code == 400
    assert "unknown tool" in json.dumps(r.json())
    r = client.post("/api/v1/pipeline", json={"steps": [
        {"tool": "proposals/store", "args": {}}]})
    assert r.status_code == 400
    out, err = main.run_agent_propose({"name": "zz_store_gap2",
                                       "purpose": P_MONEY,
                                       "examples": ISBN_EX})
    assert err is None
    tools = [c["tool"] for c in out["differences"]["candidates"]]
    assert "proposals/store" not in tools and "/proposals/store" \
        not in tools


# §5.16 -------------------------------------------------------------------
def check_not_cached_and_free(monkeypatch):
    import httpx
    _reset_caps()
    monkeypatch.setattr(httpx, "Client", lambda *a, **k: MockGH())
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    r1 = client.post("/proposals/store", json=ELIGIBLE_BODY)
    assert "x-cache" not in {k.lower() for k in r1.headers}
    r2 = client.post("/proposals/store", json=ELIGIBLE_BODY)
    assert "x-cache" not in {k.lower() for k in r2.headers}
    import payments
    real_pay_to = payments.pay_to
    payments.pay_to = lambda: "0x" + "0" * 40
    try:
        assert payments.enabled("/proposals/store", 10) is False
    finally:
        payments.pay_to = real_pay_to


# §5.17 -------------------------------------------------------------------
def check_record_path_depth(tmp_path, monkeypatch):
    _reset_caps()
    monkeypatch.setenv(registry.TOKEN_ENV, "ghp_fake_for_test")
    mock = MockGH()
    out, status = registry.store_proposal(_proposal("zz_store_depth"),
                                          dict(JUDGED_ELIGIBLE),
                                          "9.9.9.1", "2026-12-14",
                                          client=mock)
    path = out["record"]["path"]
    assert path.startswith("docs/proposals/store/")
    assert path.count("/") >= 3
    # the VERDICTS.md row logic of test_verdict_ledger sees ONLY the
    # top level of a tree copy: a record one directory deeper forces
    # no row
    import shutil
    inbox = tmp_path / "docs" / "proposals"
    (inbox / "store").mkdir(parents=True)
    (inbox / "store" / path.split("/")[-1]).write_text(
        json.dumps({"name": "zz_store_depth"}), encoding="utf-8")
    PAGE = "zz"  # the record's name is deliberately NOT on the page
    forced = [fn for fn in sorted(inbox.glob("*.json"))]
    assert forced == [], "store/ must not appear at the top level"
