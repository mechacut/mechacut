import ast
import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "scripts" / "gate.py"
REPLAY = ROOT / "scripts" / "gate_property_replay.py"
PDIR = ROOT / "docs" / "gate" / "property"

LOT5_TOOLS = {"money_split", "money_split_basket", "money_settle",
              "math_calc", "seat_allocation", "seat_allocation_es",
              "seat_allocation_be", "regex_test", "check_redlines"}


def load_gate():
    spec = importlib.util.spec_from_file_location("gate5", str(GATE))
    assert spec is not None and spec.loader is not None
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


def prop_vectors():
    out = []
    for p in sorted(PDIR.glob("*.json")):
        out += json.loads(p.read_text(encoding="utf-8"))["vectors"]
    return out


def _run_gate(out):
    return subprocess.run([sys.executable, str(GATE), "--out", str(out)],
                          cwd=ROOT, capture_output=True, text=True)


def normalize_oracle(lines):
    """The 154 oracle lines with gate_version stripped — the form that
    is stable across tree changes that do not touch oracle vectors."""
    return b"".join(
        json.dumps({k: v for k, v in l.items() if k != "gate_version"},
                   sort_keys=True, separators=(",", ":"),
                   ensure_ascii=False).encode("utf-8") + b"\n"
        for l in lines)


def test_property_lines_accept_and_deterministic(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    for p in (a, b):
        r = _run_gate(p)
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-500:]
    assert a.read_bytes() == b.read_bytes()
    lines = [json.loads(l) for l in a.read_text().splitlines()]
    prop = [l for l in lines if l["check"] in ("property_status",
                                               "property_deadline")]
    declared = 0
    for v in prop_vectors():
        chks = v["check"]
        n = len(chks) if isinstance(chks, list) else 1
        declared += (int(v["count"]) * n) if "seed" in v else n
    assert len(prop) == declared == 264
    assert all(l["verdict"] == "ACCEPT" for l in prop)


def test_lots_1_4_still_accept_first_154(tmp_path):
    out = tmp_path / "v.jsonl"
    r = _run_gate(out)
    assert r.returncode == 0
    lines = [json.loads(l) for l in out.read_text().splitlines()]
    oracle = lines[:154]
    assert all(l["check"] == "oracle_vector" for l in oracle)
    assert all(l["verdict"] == "ACCEPT" for l in oracle)
    assert oracle[0]["vector_id"] == "dates/date_parse/1900-02-29"
    # the normalized oracle digest equals the base's: measured against
    # a git worktree of 91f94e0d in the delivery note (CI checkouts are
    # shallow, so the comparison lives in the note, not in this file);
    # the hash of the normalized bytes is embedded for any later drift
    digest = hashlib.sha256(normalize_oracle(oracle)).hexdigest()
    assert digest == ORACLE154_SHA, digest


ORACLE154_SHA = ("a9f29558c50b985f753fc9134fb734c731f07d6a"
                  "a34b0312ee9d4412091b8584")  # = base 91f94e0d, verified


def test_oracles_still_green():
    for args in (["scripts/gate_dates_oracle.py", "docs/gate/segments"],
                 ["scripts/gate_numbers_oracle.py",
                  "docs/gate/segments/numbers.json"]):
        r = subprocess.run([sys.executable] + args, cwd=ROOT,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        tail = [l for l in r.stdout.splitlines() if l.startswith("B:")]
        assert tail[-1].endswith("0 disagreements")


def test_lying_candidates_refuse():
    g = load_gate()
    vec = [v for v in prop_vectors()
           if v["vector_id"] ==
           "numbers/money_split/extreme-positive-exponent"][0]
    for bad_status in (500, 404, 413, 422):
        assert g.judge_property_status(vec, "numbers",
                                       bad_status)["verdict"] == "REFUSE"
    assert g.judge_property_status(vec, "numbers",
                                   400)["verdict"] == "ACCEPT"
    assert g.judge_property_deadline(vec, "numbers",
                                     200)["verdict"] == "REFUSE"
    assert g.judge_property_deadline(vec, "numbers",
                                     400)["verdict"] == "ACCEPT"
    # the oracle judges stay theirs alone: the historical vector under a
    # matching 400 keeps its oracle verdict shape
    ovec = copy.deepcopy(g.load_segments()[0][2][0])
    oline = g.judge_verdict(ovec, "dates", 400, {"valid": False})
    assert oline["check"] == "oracle_vector"
    assert oline["verdict"] == "ACCEPT"
    assert oline["vector_id"] == "dates/date_parse/1900-02-29"


def test_expansion_is_pure(tmp_path):
    g = load_gate()
    v = [x for x in prop_vectors()
         if x["vector_id"] == "numbers/money_split/fuzz"][0]
    a = [(i, k, json.dumps(inp, sort_keys=True), r, q)
         for i, k, (inp, r, q) in g.fuzz_inputs(v)]
    b = [(i, k, json.dumps(inp, sort_keys=True), r, q)
         for i, k, (inp, r, q) in g.fuzz_inputs(v)]
    assert a == b
    v2 = copy.deepcopy(v)
    v2["seed"] = "ffff0000ffff0000ffff0000ffff0000"
    c = [json.dumps(inp, sort_keys=True)
         for _i, _k, (inp, _r, _q) in g.fuzz_inputs(v2)]
    assert c != [x[2] for x in a]
    src = GATE.read_text(encoding="utf-8")
    tree = ast.parse(src)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(n.name.split(".")[0] for n in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    for banned in ("random", "secrets", "uuid", "time", "datetime",
                   "os", "subprocess", "socket"):
        assert banned not in imported, banned


def test_replay_live_and_independent(tmp_path):
    out = tmp_path / "v.jsonl"
    assert _run_gate(out).returncode == 0
    r = subprocess.run([sys.executable, str(REPLAY), str(out)],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-400:]
    assert r.stdout.splitlines()[-1].endswith("0 disagreements")

    base = [json.loads(l) for l in out.read_text().splitlines()]

    def tamper(mut):
        lines = copy.deepcopy(base)
        mut(lines)
        p = tmp_path / "tampered.jsonl"
        p.write_text("".join(json.dumps(l, sort_keys=True,
                                        separators=(",", ":"),
                                        ensure_ascii=False) + "\n"
                             for l in lines), encoding="utf-8")
        rr = subprocess.run([sys.executable, str(REPLAY), str(p)],
                            cwd=ROOT, capture_output=True, text=True)
        assert rr.returncode != 0, (mut, rr.stdout[-500:])

    def alter_input(lines):
        for l in lines:
            if l["check"] == "property_deadline" and \
                    l["vector_id"].startswith("numbers/money_split/fuzz") \
                    and l["expected"].get("relation") in ("inside", "at"):
                l["input"]["total"] = "1e999999999"   # flips relation
                return
        raise AssertionError("no inside/at money fuzz line")

    def drop_line(lines):
        idx = [i for i, l in enumerate(lines)
               if l["check"].startswith("property_")]
        del lines[idx[10]]

    def flip_class(lines):
        for l in lines:
            if l["check"] == "property_status" and \
                    l["verdict"] == "ACCEPT":
                l["verdict"] = "REFUSE"
                return

    def flip_pin(lines):
        lines[-1]["verdict"] = "REFUSE"

    def flip_relation(lines):
        for l in lines:
            if l["check"] == "property_deadline" and \
                    l["expected"].get("relation") == "inside":
                l["expected"]["relation"] = "beyond"
                return
        raise AssertionError("inside deadline not found")

    for mut in (alter_input, drop_line, flip_class, flip_pin,
                flip_relation):
        tamper(mut)

    src = REPLAY.read_text(encoding="utf-8")
    tree = ast.parse(src)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(n.name.split(".")[0] for n in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not imported & {"gate", "gate_version_check",
                           "gate_dates_oracle", "gate_numbers_oracle"}
    assert imported <= {"asyncio", "json", "re", "sys", "pathlib",
                        "decimal", "routing", "main"}
    assert "TestClient(" not in src
    assert "httpx" not in imported


def _tree_with(tmp_path, edit):
    tree = tmp_path / "tree"
    (tree / "scripts").mkdir(parents=True)
    (tree / ".github" / "workflows").mkdir(parents=True)
    shutil.copytree(ROOT / "docs" / "gate", tree / "docs" / "gate")
    shutil.copy(GATE, tree / "scripts" / "gate.py")
    for p in (ROOT / ".github" / "workflows").iterdir():
        shutil.copy(p, tree / ".github" / "workflows" / p.name)
    for name in ("Dockerfile", "requirements.txt", "requirements.lock"):
        shutil.copy(ROOT / name, tree / name)
    edit(tree)
    return tree


def test_python_pin_refuses_broken_tree(tmp_path):
    g = load_gate()
    assert g.python_pin_line(ROOT)["verdict"] == "ACCEPT"

    def tag_only(t):
        p = t / "Dockerfile"
        p.write_text(p.read_text().replace(
            "FROM python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a8"
            "46cfefeef7afdf9aa630404e82a7", "FROM python:3.13-slim"))

    def wf_other_digest(t):
        p = t / ".github" / "workflows" / "catalogue-examples.yml"
        p.write_text(p.read_text().replace(
            "image: python@sha256:168d", "image: python@sha256:0000"))

    def lock_range(t):
        p = t / "requirements.lock"
        p.write_text(p.read_text() + "\nsomepkg>=1.0\n")

    def lock_no_hash(t):
        p = t / "requirements.lock"
        lines = p.read_text().splitlines()
        i = next(j for j, s in enumerate(lines)
                 if s.startswith("annotated-doc=="))
        lines[i] = "annotated-doc==0.0.7"   # pin with no hashes
        j = i + 1
        while j < len(lines) and "--hash=" in lines[j]:
            j += 1
        del lines[i + 1:j]
        p.write_text("\n".join(lines) + "\n")

    def no_hashcheck(t):
        p = t / "Dockerfile"
        p.write_text(p.read_text().replace(
            "RUN pip install --no-cache-dir --require-hashes "
            "-r requirements.lock",
            "RUN pip install --no-cache-dir -r requirements.txt"))

    def other_patch(t):
        p = t / "Dockerfile"
        p.write_text(p.read_text().replace(
            "# gate-interpreter-patch: 3.13.18",
            "# gate-interpreter-patch: 3.14.0"))

    for i, edit in enumerate((tag_only, wf_other_digest, lock_range,
                              lock_no_hash, no_hashcheck, other_patch)):
        d = tmp_path / ("t%d" % i)
        d.mkdir(parents=True)
        tree = _tree_with(d, edit)
        assert g.python_pin_line(tree)["verdict"] == "REFUSE", edit


def test_segment_check_covers_property(tmp_path):
    g = load_gate()
    g.GATE_DIR = tmp_path
    (tmp_path / "property").mkdir()
    (tmp_path / "segments").mkdir()
    doc = json.loads((PDIR / "numbers.json").read_text())
    doc["vectors"] = [v for v in doc["vectors"]
                     if v["vector_id"] ==
                     "numbers/money_split/extreme-positive-exponent"]
    doc["vectors"][0]["transform"] = "date_parse"   # foreign segment
    (tmp_path / "property" / "numbers.json").write_text(json.dumps(doc))
    raised = False
    try:
        g.run(caller=lambda p, b: (400, {}), root=tmp_path)
    except g.GateError:
        raised = True
    assert raised


def test_hashed_set_moves(tmp_path):
    g = load_gate()
    gv0 = g.gate_version(ROOT)

    def touch_property(t):
        p = t / "docs" / "gate" / "property" / "numbers.json"
        p.write_text(p.read_text() + "\n")

    def touch_lock(t):
        p = t / "requirements.lock"
        p.write_text(p.read_text() + "\n# x\n")

    for i, edit in enumerate((touch_property, touch_lock)):
        d = tmp_path / ("h%d" % i)
        d.mkdir(parents=True)
        assert g.gate_version(_tree_with(d, edit)) != gv0

    # the replay program is not in the hashed set: its path never
    # appears among _versioned_files(ROOT)
    rels = {f.relative_to(ROOT).as_posix()
            for f in g._versioned_files(ROOT)}
    assert "scripts/gate_property_replay.py" not in rels
    assert "requirements.lock" in rels


def test_ownership_replay_path():
    txt = (ROOT / ".github" / "CODEOWNERS").read_text()
    rows = [l for l in txt.splitlines()
            if l.strip() and not l.strip().startswith("#")]
    mine = [l for l in rows if "gate_property_replay" in l]
    assert len(mine) == 1
    parts = mine[0].split()
    assert parts[1:] == ["@Davincc77"]


def test_no_catchall_handler():
    src = (ROOT / "main.py").read_text(encoding="utf-8")
    assert src.count("exception_handler") == 2
    assert "exception_handler(Exception)" not in src


def test_only_this_lots_tools():
    for v in prop_vectors():
        assert v["transform"] in LOT5_TOOLS, v["vector_id"]


def test_dockerfile_copy_list_unchanged():
    src = (ROOT / "Dockerfile").read_text()
    assert "COPY main.py chart.py" in src
    assert "COPY catalogue_examples.py ./" in src
    assert "COPY data/ ./data/" in src
    assert 'CMD ["sh", "-c", "uvicorn' in src
    assert "EXPOSE 8080" in src
    assert "ENV PYTHONUNBUFFERED=1" in src
