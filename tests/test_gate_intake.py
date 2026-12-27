"""Lot 6 gate tests — behaviours per instructions §11. Inputs and
outcomes only; nothing here pastes a line from the instruction."""
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "scripts" / "gate.py"
BORACLE = ROOT / "scripts" / "gate_intake_oracle.py"

# normalized bytes of the lot-5 property lines + python_pin line,
# measured on the lot-5 head d9928677 with the same interpreter (the
# delivery note quotes the command); drift here means lot 6 moved a
# lot-5 line, which §14 forbids.
BASE_PROPS_PIN = ("7282ae9a56a636293f84c2794bdd570384c239a38e54c0693c"
                  "0fd2190bfe1bee")
ORACLE154_SHA = ("a9f29558c50b985f753fc9134fb734c731f07d6aa34b0312ee9d"
                 "4412091b8584")

SELF_BODY = None  # filled from the fixture file: §15 keeps one truth
ISBN_BODY = None


def load_gate():
    spec = importlib.util.spec_from_file_location("gate6", str(GATE))
    assert spec is not None and spec.loader is not None
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


def fixtures():
    doc = json.loads((ROOT / "docs" / "gate" / "intake" /
                      "checks.json").read_text(encoding="utf-8"))
    return doc["vectors"]


_cache = {}


def gate_lines():
    if "lines" not in _cache:
        out = Path("/tmp/tgi_verdict.jsonl")
        r = subprocess.run([sys.executable, str(GATE), "--out", str(out)],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
        _cache["lines"] = [json.loads(l)
                           for l in out.read_text().splitlines()]
        _cache["file"] = out
    return _cache["lines"]


def norm_lines(lines):
    h = hashlib.sha256()
    for l in lines:
        h.update((json.dumps({k: v for k, v in l.items()
                              if k != "gate_version"},
                             sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False).encode("utf-8")
                  + b"\n"))
    return h.hexdigest()


def door_client():
    if "client" not in _cache:
        sys.path.insert(0, str(ROOT))
        import main
        main.RATE_LIMIT = 10 ** 9
        from fastapi.testclient import TestClient
        _cache["client"] = TestClient(main.app)
    return _cache["client"]


# ---------------------------------------------------------------- §11.1
def test_lots_1_5_still_accept_byte_for_byte():
    lines = gate_lines()
    assert norm_lines(lines[:154]) == ORACLE154_SHA
    assert lines[0]["vector_id"] == "dates/date_parse/1900-02-29"
    props = [l for l in lines if l["check"] in ("property_status",
                                                "property_deadline")]
    assert len(props) == 264
    assert norm_lines(props + [lines[-1]]) == BASE_PROPS_PIN
    for args in (["scripts/gate_dates_oracle.py", "docs/gate/segments"],
                 ["scripts/gate_numbers_oracle.py",
                  "docs/gate/segments/numbers.json"],
                 ["scripts/gate_property_replay.py",
                  str(_cache["file"])]):
        r = subprocess.run([sys.executable] + args, cwd=ROOT,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "0 disagreements" in (r.stdout + r.stderr)


# ---------------------------------------------------------------- §11.2
def test_lot6_lines_accept_deterministically(tmp_path):
    lines = gate_lines()
    a = tmp_path / "a.jsonl"
    b = tmp_path / "b.jsonl"
    for p in (a, b):
        r = subprocess.run([sys.executable, str(GATE), "--out", str(p)],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0
    assert a.read_bytes() == b.read_bytes()
    block = lines[154:174]
    assert [l["check"] for l in block] == \
        ["segment_accept", "segment_reject", "pin_source",
         "pin_source"] + ["pin_source"] * 16
    assert all(l["verdict"] == "ACCEPT" for l in block)
    assert lines[174]["check"].startswith("property")
    assert lines[-1]["check"] == "python_pin"


# ---------------------------------------------------------------- §11.3
def test_the_two_greens_through_the_door():
    fx = fixtures()
    c = door_client()
    r1 = c.post("/api/v1/agent/propose", json=fx[0]["input"])
    assert r1.status_code == 200
    j1 = r1.json()
    assert j1["verdict"] == "GATE-REFUSE" and j1["blob"] is None
    assert j1["stored"] is False
    line0 = j1["gate"]["lines"][0]
    assert (line0["verdict"], line0["check"], line0["reason_code"],
            line0["segment"]) == ("REFUSE", "oracle_vector",
                                  "not_a_gregorian_date", "dates")
    assert line0["expected"] == {"class": "refuse", "valid": False}
    r2 = c.post("/api/v1/agent/propose", json=fx[1]["input"])
    j2 = r2.json()
    assert r2.status_code == 200 and j2["verdict"] == "ELIGIBLE"
    assert j2["blob"] and j2["stored"] is False
    assert len(j2["gate"]["lines"]) == 1
    assert j2["gate"]["lines"][0]["verdict"] == "ACCEPT"


# ---------------------------------------------------------------- §11.4
def test_matching_is_exact():
    g = load_gate()
    hist_in = {"text": "1900-02-29"}
    hist_ex = {"class": "refuse", "valid": False}
    isbn_in = {"value": "9780306406157", "scheme": "isbn13"}
    isbn_ex = {"checksum_valid": True}

    def judge(ex_in, ex_ex, name="probe"):
        return g.intake_judge([{"input": ex_in, "expected": ex_ex}],
                              name)[0]
    # exact backed match accepts (the historical vector quotes refuse
    # + valid False; that IS its expected):
    assert judge(hist_in, copy.deepcopy(hist_ex))["verdict"] == "ACCEPT"
    assert judge(isbn_in, isbn_ex)["verdict"] == "ACCEPT"
    # true is not 1, 1 is not 1.0:
    assert judge(isbn_in, {"checksum_valid": 1})["verdict"] == "REFUSE"
    assert judge(isbn_in, {"checksum_valid": 1.0})["verdict"] == \
        "REFUSE"
    # missing key:
    assert judge(isbn_in, {} )["verdict"] == "REFUSE"
    # extra key on the example:
    l = judge(hist_in, {"valid": True})
    assert l["verdict"] == "REFUSE" and l["reason_code"] == \
        "not_a_gregorian_date" and l["check"] == "oracle_vector"
    # a backed example next to an unbacked one refuses the proposal:
    lines = g.intake_judge([{"input": isbn_in, "expected": isbn_ex},
                            {"input": {"no": 1}, "expected": {"no": 2}}],
                           "twotest")
    assert [l["verdict"] for l in lines] == ["ACCEPT", "REFUSE"]
    # the door never says ELIGIBLE for it:
    c = door_client()
    body = {"name": "ztwotest_probe",
            "purpose": ("Certify two library card stamps before the "
                        "shelver trusts the shelf"),
            "why": "one number right and one invented", "source": "",
            "as_of": "2026-12-13",
            "examples": [{"input": isbn_in, "expected": isbn_ex},
                         {"input": {"no": 1}, "expected": {"no": 2}}]}
    j = c.post("/api/v1/agent/propose", json=body).json()
    assert j["verdict"] == "GATE-REFUSE"
    # duplicate planted input → exit 2, no verdict file:
    tree = tmp_dir = Path("/tmp/tgi_tree")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    shutil.copytree(ROOT / "docs" / "gate", tree / "docs" / "gate")
    seg = tree / "docs" / "gate" / "segments" / "extract.json"
    doc = json.loads(seg.read_text(encoding="utf-8"))
    doc["vectors"][0]["input"] = {"text": "1900-02-29"}
    seg.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    g2 = load_gate()
    g2.GATE_DIR = tree / "docs" / "gate"
    with pytest.raises(g2.GateError):
        g2.check_frozen_inputs()


# ---------------------------------------------------------------- §11.5
def test_scout_is_an_attachment():
    g = load_gate()
    lines = g.intake_judge(
        [{"input": {"nope": 1}, "expected": {"nope": 2}}], "scoutish")
    assert lines[0]["verdict"] == "REFUSE"   # names a scout artifact?
    c = door_client()
    body = {"name": "zscout_artifact_probe",
            "purpose": ("Attach the field notes of the shelf robot so "
                        "the next shift trusts the count"),
            "why": ("repris verbatim de l'artifact scout: 37 tomes "
                    "comptes a la main"),
            "source": "scout://mechacut-shelf/2026-12",
            "as_of": "2026-12-13",
            "examples": [{"input": {"nope": 1},
                          "expected": {"nope": 2}}]}
    j = c.post("/api/v1/agent/propose", json=body).json()
    assert j["verdict"] == "GATE-REFUSE"
    # a backed proposal keeps its source byte for byte in the blob:
    fx = fixtures()
    j2 = c.post("/api/v1/agent/propose", json=fx[1]["input"]).json()
    assert j2["blob"]["source"] == fx[1]["input"]["source"]
    assert j2["blob"]["why"] == fx[1]["input"]["why"]


# ---------------------------------------------------------------- §11.6
def test_duplicate_of_requires_reproduction():
    # lot 5.1 §4.5: DUPLICATE-OF only when a candidate reproduces
    # EVERY example. This payload's name is taken but its examples do
    # not reproduce, so the trigger records differences and the gate —
    # unbacked gold — refuses. Byte equality against the refreshed
    # examples.json entry is pinned here and by the catalogue test.
    ex = json.loads((ROOT / "docs" / "launch" /
                     "examples.json").read_text(encoding="utf-8"))
    entry = ex["examples"]["agent_propose"]
    c = door_client()
    r = c.post("/api/v1/agent/propose", json=entry["body"])
    assert r.status_code == 200
    j = r.json()
    assert j["verdict"] == "GATE-REFUSE"
    assert "gate" in j, "the gate is consulted on non-duplicates"
    assert j == json.loads(entry["result"])


# ---------------------------------------------------------------- §11.7
def test_nothing_stored_every_path():
    c = door_client()
    fx = fixtures()
    tree_digest = lambda: _hash_tree(ROOT / "docs")
    before = tree_digest()
    for body, want in ((fx[0]["input"], "GATE-REFUSE"),
                       (fx[1]["input"], "ELIGIBLE")):
        j = c.post("/api/v1/agent/propose", json=body).json()
        assert j["verdict"] == want and j["stored"] is False
    assert tree_digest() == before
    import inspect
    import proposekit
    src = inspect.getsource(proposekit)
    assert not re.search(r"\.write_text\(|\.write_bytes\(|open\([^)]*[\"']w",
                         src)


def _hash_tree(p):
    h = hashlib.sha256()
    for f in sorted(p.rglob("*")):
        h.update(f.name.encode())
        if f.is_file():
            h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


# ---------------------------------------------------------------- §11.8
def test_fail_closed(tmp_path):
    import proposekit
    real = proposekit._gate_module
    proposekit._gate_module = lambda: None
    try:
        c = door_client()
        fx = fixtures()
        j = c.post("/api/v1/agent/propose",
                   json=fx[1]["input"]).json()
        assert j["verdict"] == "GATE-REFUSE"
        assert j["gate"] == {"available": False, "gate_version": None,
                             "lines": []}
        assert j["blob"] is None and j["stored"] is False
        # a taken name is no longer answered as a duplicate: the body's
        # example cannot be reproduced, so the gate decides — refused
        # here, and the gate was never available (7689861411)
        ex = json.loads((ROOT / "docs" / "launch" /
                         "examples.json").read_text(encoding="utf-8"))
        entry = ex["examples"]["agent_propose"]
        j2 = c.post("/api/v1/agent/propose",
                    json=entry["body"]).json()
        assert j2["verdict"] == "GATE-REFUSE"
        assert j2["gate"]["available"] is False
        assert j2["blob"] is None and j2["stored"] is False
    finally:
        proposekit._gate_module = real


# ---------------------------------------------------------------- §11.9
def test_judge_is_pure():
    import inspect
    g = load_gate()
    for fn in (g.intake_judge, g.derive_recipe_map,
               g.commit_path_rule, g.judge_recipe_lines):
        src = inspect.getsource(fn)
        for ban in (r"\brandom\b", r"\bsecrets\b", r"\buuid\b",
                    r"\btime\b", r"os\.environ", r"\bsocket\b",
                    r"\bdatetime\b", r"open\("):
            assert not re.search(ban, src), (fn.__name__, ban)


# --------------------------------------------------------------- §11.10
def test_lying_candidates_refused():
    g = load_gate()
    pair = json.loads((ROOT / "docs" / "gate" / "pairs" /
                       "checks.json").read_text())["vectors"][0]
    seg = "checks"
    lie = g.judge_verdict(pair, seg, 200, {"checksum_valid": False})
    assert lie["verdict"] == "REFUSE"
    assert lie["reason_code"] == "isbn_check_digit_invalid"
    fx = fixtures()
    door_lie = {"verdict": "ELIGIBLE", "blob": {"name": "x"},
                "stored": False,
                "gate": {"available": True, "gate_version": "0" * 40,
                         "lines": []}}
    line = g.judge_verdict(fx[0], "checks", 200, door_lie)
    assert line["verdict"] == "REFUSE"
    assert line["reason_code"] == "door_answered_a_self_copied_expected"
    brick_lie = g.judge_recipe_lines(
        [("recipe_iso_bundle", ["date_parse"], "h", 1)],
        {"date_parse": [("dates/date_parse/1900-02-29", "REFUSE")]},
        "gv")
    assert brick_lie[0]["verdict"] == "REFUSE"
    assert brick_lie[0]["actual"]["refusing_vector_ids"] == \
        ["dates/date_parse/1900-02-29"]


# --------------------------------------------------------------- §11.11
def test_recipe_map():
    g = load_gate()
    derived = g.derive_recipe_map()
    assert len(derived) == 16
    import routing
    rows = {r[0] for r in routing.TABLE}
    for recipe, bricks, _fn, _ln in derived:
        assert recipe in rows and recipe.startswith("recipe_")
        assert all(b in rows and not b.startswith("recipe_")
                   for b in bricks)
    # a tree copy whose main.py adds one more brick call changes
    # exactly that recipe's line:
    import ast as _ast
    tree = Path("/tmp/tgi_tree2")
    if tree.exists():
        shutil.rmtree(tree)
    tree.mkdir(parents=True)
    shutil.copy2(ROOT / "main.py", tree / "main.py")
    src_text = (tree / "main.py").read_text(encoding="utf-8")
    ttree = _ast.parse(src_text)
    tdefs = {n.name: n for n in ttree.body
             if isinstance(n, _ast.FunctionDef)}
    target = next((d for d in derived if not d[1]), derived[0])
    fname = target[2]
    # a planted call must name a TOOL_RUN *value* (a run function), the
    # way every real brick call does:
    import ast as _a2
    ttree2 = _a2.parse((ROOT / "main.py").read_text(encoding="utf-8"))
    tool_run2 = {}
    for n in ttree2.body:
        if isinstance(n, _a2.Assign) and isinstance(n.value, _a2.Dict) \
                and any(getattr(t, "id", "") == "TOOL_RUN"
                        for t in n.targets):
            for k, v in zip(n.value.keys, n.value.values):
                kk = getattr(k, "value", None)
                if isinstance(kk, str) and isinstance(v, _a2.Name):
                    tool_run2[kk] = v.id
    want_brick = "list_dedupe"
    planted_fn = tool_run2[want_brick]
    end = tdefs[fname].end_lineno          # 1-based, inclusive
    lines = src_text.splitlines()
    lines.insert(end, "    %s([])  # planted brick call" % planted_fn)
    (tree / "main.py").write_text("\n".join(lines) + "\n",
                                  encoding="utf-8")
    g2 = load_gate()
    derived2 = g2.derive_recipe_map(root=tree)
    one = [(a, b) for a, b in zip(derived, derived2) if a[1] != b[1]]
    assert len(one) == 1, [a[:2] for a in one]
    changed, new = one[0]
    assert want_brick in new[1] and changed[0] == new[0]


# --------------------------------------------------------------- §11.12
def test_b_is_live_and_independent():
    lines = gate_lines()
    f = str(_cache["file"])
    r = subprocess.run([sys.executable, str(BORACLE), f], cwd=ROOT,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "0 disagreements" in r.stdout
    src = BORACLE.read_text(encoding="utf-8")
    for line in src.splitlines():
        if re.match(r"\s*(import|from)\s", line):
            for banned in ("gate_version_check", "gate_dates_oracle",
                           "gate_numbers_oracle", "gate_property_replay",
                           "scripts.gate", "scripts/gate"):
                assert banned.replace("/", ".") not in line, line
    tamper_cases = {}
    raw = [json.loads(l) for l in
           Path(f).read_text(encoding="utf-8").splitlines()]

    def tname(tag, mutate):
        bad = copy.deepcopy(raw)
        mutate(bad)
        p = Path("/tmp/tgi_tamper.jsonl")
        p.write_text("\n".join(json.dumps(l, sort_keys=True,
                                          separators=(",", ":"),
                                          ensure_ascii=False)
                               for l in bad) + "\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(BORACLE), str(p)],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode != 0, tag

    def flip_pair(ls):
        ls[155]["verdict"] = "REFUSE"

    def flip_fixture(ls):
        ls[156]["actual"]["verdict"] = "ELIGIBLE"

    def flip_recipe(ls):
        ls[158]["verdict"] = "REFUSE"

    def drop_line(ls):
        del ls[160]

    def alter_reason(ls):
        ls[156]["actual"]["gate"]["lines"][0]["reason_code"] = "zzz"

    for name, fn in (("pair", flip_pair), ("fixture", flip_fixture),
                     ("recipe", flip_recipe), ("drop", drop_line),
                     ("reason", alter_reason)):
        tname(name, fn)


# --------------------------------------------------------------- §11.13
def test_path_rule():
    g = load_gate()
    ok_lists = [["docs/proposals/a.json"],
                ["docs/proposals/a.json", "kitx.py"],
                ["docs/gate/pairs/checks.json"]]
    bad_lists = [["docs/proposals/a.json", "docs/gate/x.json"],
                 ["docs/proposals/a.json", ".github/CODEOWNERS"]]
    for lst in ok_lists:
        assert g.commit_path_rule(lst)[0] is True
    for lst in bad_lists:
        assert g.commit_path_rule(lst)[0] is False
    p = Path("/tmp/tgi_paths.txt")
    p.write_text("\n".join(bad_lists[0]), encoding="utf-8")
    r = subprocess.run([sys.executable, str(GATE), "--check-paths",
                        str(p)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 1 and "PATH-RULE FAIL" in r.stdout
    p.write_text("\n".join(ok_lists[1]), encoding="utf-8")
    r = subprocess.run([sys.executable, str(GATE), "--check-paths",
                        str(p)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0 and "PATH-RULE PASS" in r.stdout


# --------------------------------------------------------------- §11.14
def test_hashed_set(tmp_path):
    g = load_gate()
    withdirs = tmp_path / "a"
    nodirs = tmp_path / "b"
    for t in (withdirs, nodirs):
        (t / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copytree(ROOT / "docs" / "gate", t / "docs" / "gate")
        shutil.copy2(ROOT / "scripts" / "gate.py",
                     t / "scripts" / "gate.py")
    for sub in ("pairs", "intake"):
        shutil.rmtree(withdirs / "docs" / "gate" / sub)
        shutil.rmtree(nodirs / "docs" / "gate" / sub)
    gv_with = g.gate_version(ROOT)
    gv_without = g.gate_version(withdirs)
    assert gv_with != gv_without
    files = [str(p) for p in g._versioned_files(ROOT)]
    assert not any("gate_intake_oracle" in f for f in files)
    assert any("docs/gate/pairs" in f for f in files)
    assert any("docs/gate/intake" in f for f in files)


# --------------------------------------------------------------- §11.15
def test_ownership():
    co = (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
    for path in ("/scripts/gate_intake_oracle.py", "/docs/gate/pairs/",
                 "/docs/gate/intake/"):
        assert path in co and "@Davincc77" in co.split(path)[1][:80]
    assert not re.search(r"^\s*\*\s", co, re.M)


# --------------------------------------------------------------- §11.16
def test_image_unchanged():
    import hashlib as H
    # PR#47 re-pin (précédent 83310da): Dockerfile = +mcpcompactkit.py
    # dans la ligne COPY des kits, tout le reste verbatim; .dockerignore
    # inchangé. Ancien Dockerfile 8772d32421c2…0bc11.
    base = {"Dockerfile": "399f6722d9fd57e4a8624ddad6e92cbe"
                          "0975db3be6866916f99c0fbdd56ece78",
            ".dockerignore": "5f6d3525e0ef46fa493ad04b1fb93568"
                             "f9f305cad86a83dbf437afc310a83a2c"}
    for f, want in base.items():
        got = H.sha256((ROOT / f).read_bytes()).hexdigest()
        assert got == want, f


# ------------------------------------------- ruling on 7673759840
def test_base_property_fault_before_new_faults(tmp_path):
    """A tree with a foreign-segment property vector and NO main.py:
    the base GateError of the property segment check must still be
    what raises."""
    g = load_gate()
    g.GATE_DIR = tmp_path
    (tmp_path / "property").mkdir()
    (tmp_path / "segments").mkdir()
    doc = json.loads((ROOT / "docs" / "gate" / "property" /
                      "numbers.json").read_text(encoding="utf-8"))
    doc["vectors"] = [v for v in doc["vectors"]
                      if v["vector_id"] ==
                      "numbers/money_split/extreme-positive-exponent"]
    doc["vectors"][0]["transform"] = "date_parse"    # foreign segment
    (tmp_path / "property" / "numbers.json").write_text(
        json.dumps(doc), encoding="utf-8")
    assert not (tmp_path / "main.py").exists()
    with pytest.raises(g.GateError) as ei:
        g.run(caller=lambda p, b: (400, {}), root=tmp_path)
    assert "property file says" in str(ei.value)


def test_missing_main_py_is_gate_fault(tmp_path):
    """Every base check passes, root has no main.py: GateError, no
    verdict file, never a raw FileNotFoundError."""
    g = load_gate()
    gate_dir = tmp_path / "docs" / "gate"
    (gate_dir / "segments").mkdir(parents=True)
    (gate_dir / "property").mkdir()
    g.GATE_DIR = gate_dir
    out = tmp_path / "verdict.jsonl"
    assert not (tmp_path / "main.py").exists()
    with pytest.raises(g.GateError) as ei:
        g.run(caller=lambda p, b: (200, {}), root=tmp_path,
              out_path=out)
    assert "main.py" in str(ei.value)
    assert not out.exists()


def test_unparsable_main_py_is_gate_fault(tmp_path):
    g = load_gate()
    gate_dir = tmp_path / "docs" / "gate"
    (gate_dir / "segments").mkdir(parents=True)
    (gate_dir / "property").mkdir()
    g.GATE_DIR = gate_dir
    (tmp_path / "main.py").write_text("def (unparsable\n",
                                      encoding="utf-8")
    out = tmp_path / "verdict.jsonl"
    with pytest.raises(g.GateError) as ei:
        g.run(caller=lambda p, b: (200, {}), root=tmp_path,
              out_path=out)
    assert "unparsable" in str(ei.value)
    assert not out.exists()
