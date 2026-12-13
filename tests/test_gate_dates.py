"""Quality-gate lot 3 — behaviours required by the instructions §7.

Inputs and outcomes only; the oracle file is the second green itself.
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

SEG_DIR = ROOT / "docs" / "gate" / "segments"
ORACLE = ROOT / "scripts" / "gate_dates_oracle.py"
HIST_ID = "dates/date_parse/1900-02-29"
HIST_SENTENCE = (
    "ACCEPT oracle_vector: date parse of 1900-02-29: oracle vector "
    "dates/date_parse/1900-02-29 expects a refusal and the candidate "
    "refused (HTTP 400).")

def vectors_by_id():
    out = {}
    for f in sorted(SEG_DIR.glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        for v in doc["vectors"]:
            out[v["vector_id"]] = v
    return out


def run_gate_bytes(tmp_path, name):
    out = tmp_path / name
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "gate.py"),
                        "--out", str(out)], cwd=ROOT, capture_output=True)
    return r, out


# ------------------------------------------------------------------ 7.1
def test_historical_vector_still_first_and_unchanged():
    doc = json.loads((SEG_DIR / "dates.json").read_text(encoding="utf-8"))
    v = doc["vectors"][0]
    assert v["vector_id"] == HIST_ID
    assert v["expected"] == {"class": "refuse", "valid": False}
    assert v["reason_code"] == "not_a_gregorian_date"


def test_historical_acceptance_sentence_unchanged():
    v = gate.judge_verdict(vectors_by_id()[HIST_ID], "dates", 400,
                           {"error": "unparsable_date"})
    assert v["verdict"] == "ACCEPT"
    assert v["reason_human"] == HIST_SENTENCE


def test_unnamed_rendering_keys_do_not_move_the_judge():
    """Corrections 2/3 of the 12-12 review: expected objects inside a
    named list compare on their quoted keys; rendering keys the source
    does not write (weekday spellings) are outside the comparison,
    exactly as unnamed top-level fields always were."""
    d31 = vectors_by_id()["dates/date_recurrence/monthly-31-skips"]
    body = json.loads(json.dumps(d31["expected"]))
    for o in body["occurrences"]:
        o["weekday"] = "XXX"          # wrong rendering, right dates
    v = gate.judge_verdict(d31, "dates", 200, body)
    assert v["verdict"] == "ACCEPT"
    assert v["actual"]["occurrences"][0]["weekday"] == "XXX"


def test_nonrefusal_accept_says_something_true():
    accept = next(v for vid, v in vectors_by_id().items()
                  if v["expected"].get("class") != "refuse")
    v = gate.judge_verdict(accept, accept["vector_id"].split("/")[0],
                           200, dict(accept["expected"]))
    assert v["verdict"] == "ACCEPT"
    assert "expects the quoted outcome" in v["reason_human"]
    assert v["vector_id"] in v["reason_human"]
    assert "oracle_vector" in v["reason_human"]
    assert "expects a refusal" not in v["reason_human"]


def test_lying_gregorian_candidate_still_refused_by_specimen_path():
    v = gate.judge_verdict(vectors_by_id()[HIST_ID], "dates", 200,
                           {"valid": True})
    assert v["verdict"] == "REFUSE"
    assert v["reason_code"] == "not_a_gregorian_date"
    zeros = dict(v)
    zeros["gate_version"] = "0" * 64
    assert hashlib.sha256(gate.serialize(zeros)).hexdigest() == (
        "dc4f9a0287905971679fa3077b5a545f7570ee4ebee5227c1cc83f146b2c665f")


# ------------------------------------------------------------------ 7.2
def test_every_pinned_vector_accepts_and_bytes_repeat(tmp_path):
    ra, pa = run_gate_bytes(tmp_path, "A.jsonl")
    rb, pb = run_gate_bytes(tmp_path, "B.jsonl")
    assert ra.returncode == 0 and rb.returncode == 0
    assert pa.read_bytes() == pb.read_bytes()
    lines = pa.read_text(encoding="utf-8").splitlines()
    vs = [json.loads(ln) for ln in lines]
    # lot-5 amendment (issue A): this assertion measures the oracle lines
    vs = [v for v in vs if v["check"] == "oracle_vector"]
    assert len(vs) == len(vectors_by_id())
    assert all(v["verdict"] == "ACCEPT" for v in vs), [
        v["vector_id"] for v in vs if v["verdict"] != "ACCEPT"]
    assert vs[0]["vector_id"] == HIST_ID
    assert not any(v["actual"].get("status") == 500 for v in vs)


# ------------------------------------------------------------------ 7.3
def test_lying_candidates_are_refused():
    by = vectors_by_id()
    # a candidate that rejects the leap day the ISO note requires
    acc = by["dates/date_parse/accept-2000-02-29"]
    v = gate.judge_verdict(acc, "dates", 400, {"error": "x"})
    assert v["verdict"] == "REFUSE"
    assert v["reason_code"] == "gregorian_date"
    # a candidate that accepts the month name in the weekday field
    rej = by["dates/cron_next/month-name-in-dow"]
    v = gate.judge_verdict(rej, "dates", 200, {"runs": ["x"]})
    assert v["verdict"] == "REFUSE"
    assert v["reason_code"] == "bad_field_name"
    # a candidate that answers a shifted date where a day is pinned
    d31 = by["dates/date_recurrence/monthly-31-skips"]
    lie = json.loads(json.dumps(d31["expected"]))
    lie["occurrences"][3]["iso"] = "2024-07-30"
    v = gate.judge_verdict(d31, "dates", 200, lie)
    assert v["verdict"] == "REFUSE"


# ------------------------------------------------------------------ 7.4
def test_green_b_exits_zero_on_the_real_tree():
    r = subprocess.run([sys.executable, str(ORACLE),
                        str(SEG_DIR)], cwd=ROOT, capture_output=True)
    assert r.returncode == 0, r.stdout.decode() + r.stderr.decode()
    assert b"0 disagreements" in r.stdout


def _seg_copy(tmp, flip_id, mutate):
    d = tmp / "segments"
    d.mkdir(parents=True, exist_ok=True)
    for f in SEG_DIR.glob("*.json"):
        doc = json.loads(f.read_text(encoding="utf-8"))
        for v in doc["vectors"]:
            if v["vector_id"] == flip_id:
                mutate(v)
        (d / f.name).write_text(json.dumps(doc, ensure_ascii=False,
                                           indent=1) + "\n",
                                encoding="utf-8")
    return d


def test_green_b_rejects_a_flipped_class(tmp_path):
    def flip(v):
        e = v["expected"]
        if e.get("class") == "refuse":
            del e["class"]
            e["date"] = v["input"]["text"]
        else:
            v["expected"] = {"class": "refuse"}
    d = _seg_copy(tmp_path, HIST_ID, flip)
    r = subprocess.run([sys.executable, str(ORACLE), str(d)],
                       cwd=ROOT, capture_output=True)
    assert r.returncode != 0


def test_green_b_rejects_a_replaced_value(tmp_path):
    def mut(v):
        v["expected"]["return_by"] = "2026-06-27"
    d = _seg_copy(
        tmp_path, "dates/shop_return_deadline/dell-standard-delivery", mut)
    r = subprocess.run([sys.executable, str(ORACLE), str(d)],
                       cwd=ROOT, capture_output=True)
    assert r.returncode != 0


def test_b_is_independent_and_reads_no_clock():
    src = ORACLE.read_text(encoding="utf-8")
    import ast
    tree = ast.parse(src)
    allowed = {"json", "re", "sys", "datetime", "base64", "pathlib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [(node.module or "").split(".")[0]]
        else:
            continue
        for n in names:
            assert n in allowed, ("B imports %r: no kit, no runner, no "
                                  "app, no zoneinfo, no random, no "
                                  "subprocess, no os" % n)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            an = node.attr
            assert an not in ("now", "today", "utcnow", "fromtimestamp",
                              "time", "environ", "getenv"), an
    assert "import os" not in src


def test_runner_stays_pure_and_does_not_call_b():
    src = (ROOT / "scripts" / "gate.py").read_text(encoding="utf-8")
    assert "import datetime" not in src
    assert "gate_dates_oracle" not in src


# ------------------------------------------------------------------ 7.5
LOT3_STEMS = {"dates", "time", "repair", "extract"}


def test_vector_inventory_structure():
    n = 0
    for f in sorted(SEG_DIR.glob("*.json")):
        lot3 = f.stem in LOT3_STEMS
        doc = json.loads(f.read_text(encoding="utf-8"))
        assert doc["gate_input_version"] == 1
        for v in doc["vectors"]:
            if lot3:
                n += 1          # 108 counts lot-3 files only (lot-4 §3)
            seg, transform, slug = v["vector_id"].split("/")
            assert seg == doc["segment"]
            assert transform == v["transform"]
            assert slug
            assert v["check"] == "oracle_vector"
            assert set(v["input"])
            s = v["source"]
            assert s["citation"] and s["quote"].strip()
            assert isinstance(s["silent_on"], list)
            if v["vector_id"] != HIST_ID:
                # lot-3 vectors also record where and when the quote was
                # opened (the historical vector keeps its lot-1 bytes)
                assert s.get("url") and s.get("opened_on")
            assert v["reason_code"]
            if v["expected"].get("class") == "refuse":
                assert v.get("refuse_reason_human"), v["vector_id"]
            assert "sha256" not in v["expected"]
    assert n == 108


# ------------------------------------------------------------------ 7.6
def test_segment_mismatch_is_a_gate_error(tmp_path, monkeypatch):
    d = tmp_path / "segments"
    d.mkdir()
    moved = None
    for f in SEG_DIR.glob("*.json"):
        doc = json.loads(f.read_text(encoding="utf-8"))
        if f.name == "time.json":
            moved = doc["vectors"].pop(0)
        (d / f.name).write_text(json.dumps(doc, ensure_ascii=False),
                                encoding="utf-8")
    assert moved and moved["transform"] == "ics_validate"
    df = d / "dates.json"
    dates = json.loads(df.read_text(encoding="utf-8"))
    dates["vectors"].append(moved)
    df.write_text(json.dumps(dates, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "verdict.jsonl"
    monkeypatch.setattr(gate, "GATE_DIR", tmp_path)
    with pytest.raises(gate.GateError):
        gate.run(out_path=str(out))
    assert not out.exists()


# ------------------------------------------------------------------ 8
def test_new_segment_files_hash_and_oracle_stays_outside(tmp_path):
    import gate_version_check as gvc
    base = tmp_path / "base"
    base.mkdir(parents=True)
    (base / "scripts").mkdir()
    (base / "docs" / "gate" / "segments").mkdir(parents=True)
    for f in SEG_DIR.glob("*.json"):
        (base / "docs" / "gate" / "segments" / f.name).write_bytes(
            f.read_bytes())
    (base / "scripts" / "gate.py").write_bytes(
        (ROOT / "scripts" / "gate.py").read_bytes())
    d0 = gvc.gate_digest(base)
    for name in ("time.json", "repair.json", "extract.json"):
        f = base / "docs" / "gate" / "segments" / name
        f.write_bytes(f.read_bytes() + b"\n")
        assert gvc.gate_digest(base) != d0
        f.write_bytes(f.read_bytes()[:-1])
    # the oracle is not part of the hashed set: editing it cannot
    # change gate_version and bless itself
    (base / "scripts" / "gate_dates_oracle.py").write_bytes(b"# x\n")
    assert gvc.gate_digest(base) == d0


def test_oracle_covers_every_segment_file():
    r = subprocess.run([sys.executable, str(ORACLE), str(SEG_DIR)],
                       cwd=ROOT, capture_output=True, text=True)
    tail = [l for l in r.stdout.splitlines() if l.startswith("B:")]
    assert tail and tail[-1].split()[1] == "108"
