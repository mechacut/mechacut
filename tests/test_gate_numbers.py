"""Lot 4 (numbers): the behaviours of §7 of the instructions.

Reads docs/gate/segments/numbers.json and scripts/gate_numbers_oracle.py
the way lot 3's tests read theirs: structural rules, both greens live,
independence of B by source inspection, and the flipped-candidate
locks that keep the judge honest.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEG_DIR = ROOT / "docs" / "gate" / "segments"
ORACLE = ROOT / "scripts" / "gate_numbers_oracle.py"
RUNNER = ROOT / "scripts" / "gate.py"

SEVENTEEN = {
    "money_basispoints", "money_vatnetgross", "money_prorate",
    "money_aging", "money_split", "money_split_basket", "money_settle",
    "money_interest", "math_calc", "money_flight_comp", "num_fx",
    "weighted_mean_exact", "fx_cross_named_direction",
    "euro_legacy_convert", "formula_catalog", "num_human",
    "rounded_figure_consistency",
}


def doc():
    return json.loads((SEG_DIR / "numbers.json").read_text(
        encoding="utf-8"))


def vectors():
    return doc()["vectors"]


def by_id():
    return {v["vector_id"]: v for v in vectors()}


# ---------------------------------------------------------------- 7.2
def test_every_pinned_vector_accepts_live():
    out = ROOT / ".venv" / "tmp-gate-n4.json"
    r = subprocess.run([sys.executable, str(RUNNER), "--out", str(out)],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-800:]
    lines = [json.loads(l) for l in
             out.read_text(encoding="utf-8").splitlines()]
    # lot-5 amendment (issue A): restrict selection to oracle lines
    mine = [l for l in lines if l["vector_id"].startswith("numbers/")
            and l["check"] == "oracle_vector"]
    assert len(mine) == len(vectors())
    for l in mine:
        assert l["verdict"] == "ACCEPT", (l["vector_id"],
                                          json.dumps(l["actual"])[:200])
    out.unlink(missing_ok=True)


def test_two_runs_write_identical_bytes():
    a = ROOT / ".venv" / "tmp-a.json"
    b = ROOT / ".venv" / "tmp-b.json"
    for o in (a, b):
        r = subprocess.run([sys.executable, str(RUNNER), "--out",
                            str(o)], cwd=ROOT, capture_output=True,
                           text=True)
        assert r.returncode == 0
    assert a.read_bytes() == b.read_bytes()
    a.unlink()
    b.unlink()


# ---------------------------------------------------------------- 7.3
def test_lying_candidates_refuse():
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate4", str(RUNNER))
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    by = by_id()

    # (a) the §4.3 numbers accept with a shifted quotient
    acc = by["numbers/euro_legacy_convert/frf-rate-itself"]
    lie = json.loads(json.dumps(acc["expected"]))
    lie["eur_exact"] = "1.0000001"
    v = gate.judge_verdict(acc, "numbers", 200, lie)
    assert v["verdict"] == "REFUSE"

    # (b) the §4.3 numbers reject answered with a quotient
    rej = by["numbers/euro_legacy_convert/reject-code-outside-table"]
    v = gate.judge_verdict(rej, "numbers", 200,
                           {"eur_exact": "1", "rate": "6.55957"})
    assert v["verdict"] == "REFUSE"

    # (c) the SEC step flipped across the 2023-01-03 boundary
    rc = by["numbers/rounded_figure_consistency/"
            "sec13f-step-thousands-2022"]
    v = gate.judge_verdict(rc, "numbers", 200,
                           {"unit_rule": {"required_step": "1"}})
    assert v["verdict"] == "REFUSE"

    # (d) the strict/lenient delay boundary flipped (amended regime)
    am = by["numbers/money_flight_comp/amended-2027-exactly-three-"
            "not-met"]
    v = gate.judge_verdict(am, "numbers", 200,
                           {"threshold": {"met": True}})
    assert v["verdict"] == "REFUSE"


# ---------------------------------------------------------------- 7.4
def test_green_b_agrees_and_fails_on_a_flip():
    r = subprocess.run([sys.executable, str(ORACLE),
                        str(SEG_DIR / "numbers.json")],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    tail = [l for l in r.stdout.splitlines() if l.startswith("B:")]
    assert tail and tail[-1] == "B: 46 vectors, 0 disagreements"

    import tempfile
    with tempfile.TemporaryDirectory() as d:
        doc2 = json.loads((SEG_DIR / "numbers.json").read_text(
            encoding="utf-8"))
        doc2["vectors"][0]["expected"]["class"] = "refuse"
        f = Path(d) / "numbers.json"
        f.write_text(json.dumps(doc2), encoding="utf-8")
        r2 = subprocess.run([sys.executable, str(ORACLE), str(f)],
                            cwd=ROOT, capture_output=True, text=True)
        assert r2.returncode != 0
        doc3 = json.loads((SEG_DIR / "numbers.json").read_text(
            encoding="utf-8"))
        for v in doc3["vectors"]:
            if v["vector_id"] == "numbers/num_fx/jpy-zero-minor-exact":
                v["expected"]["result"] = "15001"
        f.write_text(json.dumps(doc3), encoding="utf-8")
        r3 = subprocess.run([sys.executable, str(ORACLE), str(f)],
                            cwd=ROOT, capture_output=True, text=True)
        assert r3.returncode != 0


def test_b_is_independent_by_source():
    src = ORACLE.read_text(encoding="utf-8")
    forbidden = ["main", "routing", "money", "settlementkit", "micro",
                 "archikit", "fxkit", "meankit", "roundkit", "amortize",
                 "calckit", "formulakit", "compkit", "basispointskit",
                 "vatnetkit", "numfmt", "creditlaw", "gate", "dates_oracle"]
    import ast
    tree = ast.parse(src)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    for f in forbidden:
        assert f not in imported, f
    # stdlib only here:
    assert imported <= {"json", "math", "re", "sys", "collections",
                        "datetime", "fractions", "pathlib"}
    assert "float(" not in src.replace("no binary float", "")
    assert "time." not in src and "datetime.now" not in src
    assert "os.environ" not in src and "getenv" not in src


# ---------------------------------------------------------------- 7.5
def test_silent_on_is_not_a_hidden_pin():
    for v in vectors():
        s = v["source"]
        assert s["citation"] and s["quote"].strip() and s["url"]
        assert s["opened_on"] == "2026-12-12"
        assert isinstance(s["silent_on"], list) and s["silent_on"]
        assert v["reason_code"]
        assert v["vector_id"].startswith("numbers/")
        assert v["check"] == "oracle_vector"
        if v["expected"].get("class") == "refuse":
            assert v.get("refuse_reason_human"), v["vector_id"]
        else:
            assert v["expected"], v["vector_id"]
        # a pinned key must not be a declared-silent decision: the
        # silent list is free text, so the enforceable half is that
        # pinned keys are non-empty names and the response hash is
        # never pinned.
        assert "sha256" not in v["expected"]
        for k in v["expected"]:
            assert k.strip() == k and k


# ---------------------------------------------------------------- 7.7
def test_only_this_lots_tools():
    for v in vectors():
        assert v["transform"] in SEVENTEEN, v["vector_id"]


def test_vector_ids_unique_and_sluged():
    ids = [v["vector_id"] for v in vectors()]
    assert len(ids) == len(set(ids))
    for i in ids:
        seg, transform, slug = i.split("/")
        assert seg == "numbers" and slug and "/" not in slug


# ---------------------------------------------------------------- 7.1
def test_lot3_still_green_alongside_numbers():
    out = ROOT / ".venv" / "tmp-gate-lot3.json"
    r = subprocess.run([sys.executable, str(RUNNER), "--out", str(out)],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0
    lines = [json.loads(l) for l in
             out.read_text(encoding="utf-8").splitlines()]
    # lot-5 amendment (issue A): restrict selection to oracle lines
    lot3 = [l for l in lines if not l["vector_id"].startswith("numbers/")
            and l["check"] == "oracle_vector"]
    assert len(lot3) == 108
    assert all(l["verdict"] == "ACCEPT" for l in lot3)
    first = lines[0] if lines[0]["vector_id"] == \
        "dates/date_parse/1900-02-29" else None
    assert first is not None, "historical vector must stay first"
    out.unlink()


def test_segment_of_numbers_file_is_numbers():
    assert doc()["segment"] == "numbers"
    assert doc()["gate_input_version"] == 1


def test_flight_boundary_letters_follow_distance_words():
    # a distance-shifted candidate on the 3500 boundary flips the
    # pinned band: proves the band letter is doing work
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate4", str(RUNNER))
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    b3500 = by_id()["numbers/money_flight_comp/band-b-boundary-3500"]
    lie = json.loads(json.dumps(b3500["expected"]))
    lie["band"]["letter"] = "c"
    v = gate.judge_verdict(b3500, "numbers", 200, lie)
    assert v["verdict"] == "REFUSE"


def test_aprc_value_is_pinned_not_a_label():
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate4", str(RUNNER))
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    ap = by_id()["numbers/money_interest/aprc-fee-at-t0"]
    lie = json.loads(json.dumps(ap["expected"]))
    lie["aprc"]["apr_percent"] = "1.1"
    v = gate.judge_verdict(ap, "numbers", 200, lie)
    assert v["verdict"] == "REFUSE"
