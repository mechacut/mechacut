"""Lot-2 freeze tests (instructions 7631289899 §4). Behaviours, not
implementation copies: the checker is invoked as a program, CODEOWNERS
is parsed with GitHub's published matching rules, and green A/green B
must survive a one-line kit comment."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import gate_version_check as gvc  # noqa: E402

FIXED_SHA = {                       # instructions §1 unchanged files
    # PR#47 re-pin (précédent 83310da): Dockerfile gagne exactement
    # `mcpcompactkit.py` dans la ligne COPY des kits — tout le reste
    # verbatim (base digest, install, chaque COPY existant, CMD, ENV,
    # EXPOSE) et .dockerignore intact (5f6d3525…). Ancienne valeur
    # 8772d32421c236743877c02c5c06449aac3a9ad446aa02a1fcb436ee83e0bc11.
    "Dockerfile": "399f6722d9fd57e4a8624ddad6e92cbe"
                  "0975db3be6866916f99c0fbdd56ece78",
    "requirements.txt": "911703f9ed6470a819a938f2905dd140"
                        "490ed573f0d400214c8e4f2e4ce81c7b",
    "docs/gate/segments/dates.json":
        "1ca7d7977260b51df23585efc192d6a1"
        "f58422f77605a443a7672cf4f2045742",
    "tests/test_gate_verdict.py":
        "08ba50b580503116424c1d850d2771e1"
        "59ba6f304353e34cf9b00a890fe82b0b",
}


def run_gate(out_path):
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "gate.py"),
         "--out", str(out_path)],
        cwd=ROOT, capture_output=True)
    return r


def run_checker(root, verdict, expect_ok=None):
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "gate_version_check.py"),
         str(root), str(verdict)], capture_output=True)
    if expect_ok is True:
        assert r.returncode == 0, r.stderr.decode()
    elif expect_ok is False:
        assert r.returncode != 0, "tampered verdict accepted!"
    return r


def tree_copy(dest, extra=None):
    """Minimal tree copy carrying exactly the hash-relevant files."""
    (dest / "scripts").mkdir(parents=True)
    (dest / ".github" / "workflows").mkdir(parents=True)
    shutil.copytree(ROOT / "docs" / "gate", dest / "docs" / "gate")
    shutil.copy(ROOT / "scripts" / "gate.py", dest / "scripts" / "gate.py")
    for p in (ROOT / ".github" / "workflows").iterdir():
        shutil.copy(p, dest / ".github" / "workflows" / p.name)
    for name in ("Dockerfile", "requirements.txt",
                 "requirements.lock"):
        if (ROOT / name).is_file():
            shutil.copy(ROOT / name, dest / name)
    if extra:
        for p in extra:
            src = ROOT / p
            d = dest / p
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, d)
    return dest


# ------------------------------------------------------------------ 1
def test_real_verdict_agrees(tmp_path):
    a, b = tmp_path / "A", tmp_path / "B"
    a.mkdir()
    b.mkdir()
    ra, rb = run_gate(a / "v.jsonl"), run_gate(b / "v.jsonl")
    assert ra.returncode == 0 and rb.returncode == 0
    assert (a / "v.jsonl").read_bytes() == (b / "v.jsonl").read_bytes()
    v = json.loads((a / "v.jsonl").read_text().splitlines()[0])
    assert v["verdict"] == "ACCEPT"
    assert v["vector_id"] == "dates/date_parse/1900-02-29"
    rc = run_checker(ROOT, a / "v.jsonl", expect_ok=True)
    printed = rc.stdout.decode().strip()
    lines = (a / "v.jsonl").read_text().splitlines()
    assert all(json.loads(ln)["gate_version"] == printed for ln in lines)


# ------------------------------------------------------------------ 2
def test_wrong_verdicts_fail(tmp_path):
    run = run_gate(tmp_path / "v.jsonl")
    assert run.returncode == 0
    # lot 3: the verdict file carries one line per vector; the reader
    # parses a single verdict object (the historical vector, first).
    good = (tmp_path / "v.jsonl").read_text()
    v = json.loads(good.splitlines()[0])

    def tamper(name, obj_line):
        p = tmp_path / name
        p.write_text(obj_line, encoding="utf-8")
        run_checker(ROOT, p, expect_ok=False)

    z = dict(v)
    z["gate_version"] = "0" * 64
    tamper("zeros.jsonl", json.dumps(z) + "\n")
    flipped = dict(v)
    gv = flipped["gate_version"]
    pos = 3
    flipped["gate_version"] = gv[:pos] + ("1" if gv[pos] != "1" else "2") \
        + gv[pos + 1:]
    tamper("flip.jsonl", json.dumps(flipped) + "\n")
    nodict = dict(v)
    del nodict["gate_version"]
    tamper("nogv.jsonl", json.dumps(nodict) + "\n")
    tamper("empty.jsonl", "")
    tamper("bad.jsonl", "not json\n")
    tamper("mixed.jsonl", json.dumps(v) + "\n" + json.dumps(z) + "\n")


# ------------------------------------------------------------------ 3
def test_checker_independence():
    import ast
    banned = {"time", "datetime", "random", "secrets", "uuid", "socket",
              "urllib", "http", "requests", "httpx", "locale",
              "zoneinfo"}
    src = (ROOT / "scripts" / "gate_version_check.py").read_text()
    tree = ast.parse(src)
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    assert not (found & banned)
    assert not ({"gate", "main", "test_gate_verdict"} & found)
    assert "os.environ" not in src
    assert "gate_version_check" not in (
        ROOT / "scripts" / "gate.py").read_text()


# ------------------------------------------------------------------ 4
def test_hashed_set_sensitivity(tmp_path):
    base = tree_copy(tmp_path / "base", extra=["lockkit.py"])
    d0 = gvc.gate_digest(base)
    targets = ["docs/gate/segments/dates.json",
               ".github/workflows/catalogue-examples.yml",
               "Dockerfile", "requirements.txt", "scripts/gate.py"]
    for rel in targets:
        t = tree_copy(tmp_path / rel.replace("/", "_"), extra=["lockkit.py"])
        f = t / rel
        f.write_bytes(f.read_bytes() + b"\n")
        assert gvc.gate_digest(t) != d0, rel
    # reserved lockfile joins the set when it exists
    t = tree_copy(tmp_path / "withlock", extra=["lockkit.py"])
    (t / "requirements.lock").write_bytes(b"pinned==1.0\n")
    assert gvc.gate_digest(t) != d0
    # and the runner agrees with the checker on that same tree
    import gate
    assert gate.gate_version(t) == gvc.gate_digest(t)
    # a kit comment is outside the set
    t = tree_copy(tmp_path / "kit", extra=["lockkit.py"])
    (t / "lockkit.py").write_text(
        (t / "lockkit.py").read_text(encoding="utf-8")
        + "\n# comment outside the hashed set\n", encoding="utf-8")
    assert gvc.gate_digest(t) == d0
    # the committed originals still carry §1's checksums
    for rel, want in FIXED_SHA.items():
        assert hashlib.sha256(
            (ROOT / rel).read_bytes()).hexdigest() == want, rel


# ------------------------------------------------------------------ 5
def test_one_line_kit_comment_keeps_both_greens(tmp_path):
    kit = ROOT / "lockkit.py"
    original = kit.read_bytes()
    try:
        kit.write_bytes(original + b"\n# lot-2 acceptance: kit touched\n")
        out = tmp_path / "v.jsonl"
        r = run_gate(out)
        assert r.returncode == 0, r.stderr.decode()[-300:]
        v = json.loads(out.read_text().splitlines()[0])
        assert v["verdict"] == "ACCEPT"
        assert v["actual"] == {"class": "refuse", "status": 400}
        assert v["reason_code"] == "matches_source"
        # Green B: calendar arithmetic only, no runner, no transform
        import datetime
        with pytest.raises(ValueError):
            datetime.date(1900, 2, 29)
        datetime.date(2000, 2, 29)
        leap = lambda y: (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
        assert leap(1900) is False and leap(2000) is True
        vec = json.loads(
            (ROOT / "docs" / "gate" / "segments" / "dates.json")
            .read_text(encoding="utf-8"))["vectors"][0]
        assert vec["reason_code"] == "not_a_gregorian_date"
        assert vec["expected"]["class"] == "refuse"
    finally:
        kit.write_bytes(original)
    assert kit.read_bytes() == original
    git = subprocess.run(["git", "-C", str(ROOT), "status", "--short",
                          "--", "lockkit.py"],
                         capture_output=True, text=True)
    assert git.stdout.strip() == ""


# ------------------------------------------------------------------ 6
def test_action_pins():
    import re
    rows = []
    for f in (ROOT / ".github" / "workflows").iterdir():
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.search(r"uses:\s*([^\s#]+)@([0-9a-f]+)(\s*#\s*(\S+))?",
                          line)
            if m:
                rows.append(m.groups())
    assert len(rows) == 5  # lot 5: setup-python left the gate job
    by_repo = {}
    for ref, sha, _c, tag in rows:
        assert re.fullmatch(r"actions/[a-z0-9-]+", ref), ref
        assert len(sha) == 40 and re.fullmatch(r"[0-9a-f]{40}", sha), sha
        assert tag in ("v4", "v5"), (ref, tag)
        by_repo.setdefault(ref.split("/")[1], []).append(sha)
    assert sorted(by_repo) == ["checkout", "download-artifact",
                               "setup-python", "upload-artifact"]
    assert len(by_repo["checkout"]) == 2
    assert len(by_repo["setup-python"]) == 1
    assert len(by_repo["upload-artifact"]) == 1
    assert len(by_repo["download-artifact"]) == 1
    # same tag = same commit everywhere
    for shas in by_repo.values():
        assert len(set(shas)) == 1
    # nothing floats: any uses: line without a 40-hex is forbidden
    for f in (ROOT / ".github" / "workflows").iterdir():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "uses:" in line:
                assert re.search(r"@([0-9a-f]{40})(\s|$|\s*#)", line), line


# ------------------------------------------------------------------ 7
def test_ownership_outcomes():
    # GitHub searches exactly three locations; only one may exist
    present = [p for p in ("CODEOWNERS", "docs/CODEOWNERS",
                           ".github/CODEOWNERS") if (ROOT / p).exists()]
    assert present == [".github/CODEOWNERS"]

    owners = owners_map(ROOT / ".github" / "CODEOWNERS")

    def owner_of(path):
        """GitHub rule: last matching pattern wins."""
        found = None
        for pat, own in owners:
            if pat_match(pat, path):
                found = own
        return found

    protected = [
        ".github/CODEOWNERS",
        "docs/gate/segments/dates.json",
        "docs/gate/segments/example.json",
        "docs/gate/notes.txt",
        "scripts/gate.py",
        "scripts/gate_version_check.py",
        "scripts/gate_dates_oracle.py",
        "scripts/gate_numbers_oracle.py",
        "docs/gate/segments/numbers.json",
        "docs/gate/property/numbers.json",
        "scripts/gate_property_replay.py",
        # lot 6 §3: green B and the two new gate files join the list
        "scripts/gate_intake_oracle.py",
        "docs/gate/pairs/checks.json",
        "docs/gate/intake/checks.json",
        # lot 7 §3: the canary, the promotion check and green B
        "scripts/gate_canary.py",
        "scripts/gate_promotion_check.py",
        "scripts/gate_canary_green_b.py",
        ".github/workflows/catalogue-examples.yml",
        ".github/workflows/new-workflow.yml",
        "Dockerfile",
        "requirements.txt",
        "requirements.lock",
    ]
    for p in protected:
        assert owner_of(p) == ["@Davincc77"], (p, owner_of(p))
    for p in ("lockkit.py", "main.py"):
        assert owner_of(p) is None, p


def owners_map(path):
    rules = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split(" #")[0].strip() if line.startswith("#") \
            else line
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        toks = line.split()
        rules.append((toks[0], [t for t in toks[1:]]))
    return rules


def pat_match(pat, rel):
    """gitignore-style, anchored: leading '/' anchors to root; a
    trailing '/' matches the whole subtree; exact file otherwise."""
    if pat.endswith("/"):
        return rel.startswith(pat.lstrip("/"))
    return rel == pat.lstrip("/")


# ------------------------------------------------------------------ 8
def test_lot1_files_byte_intact():
    for rel, want in FIXED_SHA.items():
        h = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert h == want, rel
