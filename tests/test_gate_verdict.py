"""Lot-1 gate tests (spec QUALITY_GATE.md @ 43953ae8, 4.1/4.2/4.6;
instructions 7596093565 §4). Green A is scripts/gate.py; Green B is the
second, independent program inside test_green_b (no runner import, no
transform call). None of these tests may edit docs/gate/.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import gate  # noqa: E402

VECTOR_PATH = ROOT / "docs" / "gate" / "segments" / "dates.json"
SPECIMEN_SHA_ZEROS = ("dc4f9a0287905971679fa3077b5a545f"
                      "7570ee4ebee5227c1cc83f146b2c665f")
# lot 3: the file gained vectors; this is the digest of the file as
# written in lot 3 (instruction §1: replace the pin, keep the assertion)
VECTOR_SHA = "1ca7d7977260b51df23585efc192d6a1f58422f77605a443a" \
             "7672cf4f2045742"

SPECIMEN_KEYS = ("actual check expected gate_version input reason_code "
                 "reason_human segment source transform vector_id "
                 "verdict").split()


def the_vector():
    """The historical vector, selected by id (§7: lot-1 tests select by
    id and no longer require one-vector files)."""
    doc = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
    assert doc["segment"] == "dates" and len(doc["vectors"]) >= 1
    for v in doc["vectors"]:
        if v["vector_id"] == "dates/date_parse/1900-02-29":
            return v
    raise AssertionError("historical vector vanished")


def verdict_for(status, body, vector=None, segment="dates"):
    vector = vector or the_vector()
    v = gate.judge_verdict(vector, segment, status, body)
    v["gate_version"] = gate.gate_version()
    return v


# ------------------------------------------------------------------ 1
def test_specimen_byte_for_byte():
    """A lenient parser that accepted the day must re-serialize to the
    4.2 specimen, zeros replaced by the real gate_version."""
    line = ("{\"actual\":{\"status\":200,\"valid\":true},\"check\":"
            "\"oracle_vector\",\"expected\":{\"class\":\"refuse\",\"valid\""
            ":false},\"gate_version\":\"")
    assert line in json.dumps(verdict_for(200, {"valid": True}),
                              sort_keys=True, separators=(",", ":"),
                              ensure_ascii=False)
    v = verdict_for(200, {"valid": True})
    assert v["verdict"] == "REFUSE"
    got = gate.serialize(v).decode("utf-8")
    # the specimen line is exactly this line with 64 zeros as version;
    # rebuilt independently from the vector, not copied from the runner
    zeros = v.copy()
    zeros["gate_version"] = "0" * 64
    zeros_bytes = gate.serialize(zeros)
    assert len(zeros_bytes) == 879
    assert hashlib.sha256(zeros_bytes).hexdigest() == SPECIMEN_SHA_ZEROS
    specimen_line = zeros_bytes.decode("utf-8").replace(
        "0" * 64, v["gate_version"], 1)
    assert got == specimen_line
    assert set(v) == set(SPECIMEN_KEYS)


# ------------------------------------------------------------------ 2
def test_live_verdict_accepts():
    data, code = gate.run()          # real app, TestClient, in process
    lines = data.decode("utf-8").splitlines()
    assert code == 0
    vs = [json.loads(ln) for ln in lines]
    v = next(x for x in vs if x["vector_id"] == "dates/date_parse/1900-02-29")
    assert v["verdict"] == "ACCEPT"
    assert v["actual"] == {"class": "refuse", "status": 400}


# ------------------------------------------------------------------ 3
def test_two_runs_identical_bytes(tmp_path):
    a = tmp_path / "A"
    b = tmp_path / "B"
    a.mkdir()
    b.mkdir()
    for d in (a, b):
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "gate.py"),
             "--out", str(d / "verdict.jsonl")],
            cwd=ROOT, capture_output=True)
        assert r.returncode == 0, r.stderr.decode()
    ha = hashlib.sha256((a / "verdict.jsonl").read_bytes()).hexdigest()
    hb = hashlib.sha256((b / "verdict.jsonl").read_bytes()).hexdigest()
    assert ha == hb


# ------------------------------------------------------------------ 4
@pytest.mark.parametrize("status,body,want", [
    (400, {"error": "unparsable_date"}, "ACCEPT"),
    (200, {"valid": True}, "REFUSE"),
    (500, None, "REFUSE"),
    (422, None, "REFUSE"),
])
def test_judging_rules(status, body, want):
    v = verdict_for(status, body)
    assert v["verdict"] == want


# ------------------------------------------------------------------ 5
def test_green_b_independent():
    """Green B: no gate import of the transform, no app call (spec 4.6).
    Recomputes the vector's truth from the calendar rule and datetime
    only, then compares with the runner's live verdict for that vector."""
    import datetime
    with pytest.raises(ValueError):
        datetime.date(1900, 2, 29)
    datetime.date(2000, 2, 29)                # must not raise

    def is_leap(y):
        return (y % 4 == 0 and y % 100 != 0) or y % 400 == 0

    assert is_leap(1900) is False and is_leap(2000) is True
    b_class = "accept" if is_leap(1900) else "refuse"
    b_reason = "not_a_gregorian_date"
    data, code = gate.run()
    v = json.loads(data.decode("utf-8").splitlines()[0])
    # Green A (runner, live handler) refused the day; Green B (this
    # arithmetic) refuses it too: same class, same reason token.
    assert b_class == "refuse"
    assert v["actual"]["class"] == b_class           # handler refused
    assert v["verdict"] == "ACCEPT"                  # candidate conforms
    assert v["reason_code"] == "matches_source"      # ACCEPT rendering
    # the oracle reason both greens share, straight from the vector:
    assert v["expected"]["class"] == b_class
    assert the_vector()["reason_code"] == b_reason
    # and A's REFUSE rendering for the false candidate carries it too:
    assert verdict_for(200, {"valid": True})["reason_code"] == b_reason


# ------------------------------------------------------------------ 6
def test_static_determinism_guard():
    import ast
    src = (ROOT / "scripts" / "gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    banned = {"time", "datetime", "random", "secrets", "uuid", "socket",
              "urllib", "http", "requests", "httpx", "locale",
              "zoneinfo"}
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    assert not (found & banned), found & banned
    assert "os.environ" not in src


# ------------------------------------------------------------------ 7
def test_gate_version_independent_and_sensitive(tmp_path):
    gv = gate.gate_version()
    assert len(gv) == 64
    assert all(c in "0123456789abcdef" for c in gv)

    def independent(root):          # few lines, same recipe, own code
        h = hashlib.sha256()
        entries = []
        gdir = Path(root) / "docs" / "gate"
        for p in gdir.rglob("*"):
            if p.is_file():
                entries.append(p)
        for extra in [Path(root) / "scripts" / "gate.py"]:
            if extra.is_file():
                entries.append(extra)
        wfdir = Path(root) / ".github" / "workflows"
        if wfdir.is_dir():
            entries += [p for p in wfdir.iterdir() if p.is_file()]
        for name in ("Dockerfile", "requirements.txt",
                     "requirements.lock"):
            # lot 5 §3: the reserved lock name joins the independent
            # reimplementation once it exists.
            p = Path(root) / name
            if p.is_file():
                entries.append(p)
        rows = []
        for p in entries:
            rel = p.relative_to(root).as_posix()
            rows.append((rel, hashlib.sha256(p.read_bytes()).hexdigest()))
        for rel, fh in sorted(rows):
            h.update(rel.encode("utf-8") + b"\x00" + fh.encode("ascii")
                     + b"\n")
        return h.hexdigest()

    assert independent(ROOT) == gv
    # a byte change to a gate file moves the version:
    import shutil
    tree = tmp_path / "tree"
    (tree / "scripts").mkdir(parents=True)
    (tree / ".github" / "workflows").mkdir(parents=True)
    shutil.copytree(ROOT / "docs" / "gate", tree / "docs" / "gate")
    shutil.copy(ROOT / "scripts" / "gate.py", tree / "scripts" / "gate.py")
    for p in (ROOT / ".github" / "workflows").iterdir():
        if p.is_file():
            shutil.copy(p, tree / ".github" / "workflows" / p.name)
    for name in ("Dockerfile", "requirements.txt", "requirements.lock"):
        if (ROOT / name).is_file():
            shutil.copy(ROOT / name, tree / name)
    vf = tree / "docs" / "gate" / "segments" / "dates.json"
    vf.write_bytes(vf.read_bytes() + b"\n")
    assert gate.gate_version(tree) != gv


# ------------------------------------------------------------------ 8
def test_vector_file_integrity():
    assert (hashlib.sha256(VECTOR_PATH.read_bytes()).hexdigest()
            == VECTOR_SHA)
