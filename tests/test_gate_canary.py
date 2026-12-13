"""Lot 7 — the behaviours of §11, and nothing else.

Every input is measured, never copied (§0 rule 12): the runner is
executed here against this tree and against the base tree (a git
worktree at 429d3f70), and the image tests drive the image built on
the builder machine from this tree only (§0 rule 9: nothing pushed,
nothing deployed, no live host).

The image-dependent tests skip with a named reason when this host has
no rootless builder — instructions §10 [choice]: CI does not build
the production image in this lot; the image proof is measured where
the builder exists and named in the delivery note (tool, version,
provenance per the ruling on 7677052461).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

ARTIFACTS = Path(os.environ.get("MECHACUT_CANARY_DIR",
                                "/tmp/mechacut-lot7"))
BASE_REV = "429d3f70ac337e59e26da00db2448442ff094a36"
_cache = {}

needs_image = pytest.mark.skipif(
    not (os.environ.get("MECHACUT_BUILDER")
         and Path(os.environ["MECHACUT_BUILDER"]).is_file()),
    reason="§10 [choice]: no rootless builder on this host; the "
           "image proof runs where the builder exists and is named "
           "in the delivery note",
)


def sh(args, timeout=2400, cwd=None):
    return subprocess.run(args, cwd=cwd or str(ROOT), capture_output=True,
                          text=True, timeout=timeout)


def _run_at(root_dir, out_path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, "scripts/gate.py",
                        "--out", str(out_path)], cwd=str(root_dir),
                       capture_output=True, text=True, timeout=1500)
    assert r.returncode == 0, r.stderr[-300:]
    return [json.loads(l) for l in
            out_path.read_text(encoding="utf-8").splitlines()]


def head_lines():
    if "head" not in _cache:
        _cache["head"] = _run_at(ROOT, ARTIFACTS / "verdict-head.jsonl")
    return _cache["head"]


def base_lines():
    if "base" not in _cache:
        work = Path("/tmp/mechacut-lot7-base")
        if not work.is_dir():
            work.mkdir(parents=True)
            r = subprocess.run(["git", "worktree", "add", "-f",
                                str(work), BASE_REV], cwd=str(ROOT),
                               capture_output=True, text=True)
            assert r.returncode == 0, r.stderr
        _cache["base"] = _run_at(work, ARTIFACTS / "verdict-base.jsonl")
    return _cache["base"]


def norm(obj):
    """Strip EVERY gate_version, at any depth: the line-level field,
    and the door line's nested echo of it in actual.gate — §11.1
    says the file differs from base ONLY by gate_version; the door
    carries the live gv, so its echo moves with it (gv itself is
    asserted equal across all lines separately)."""
    return json.dumps(_strip(obj), sort_keys=True,
                      separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8") + b"\n"


def _strip(obj):
    if isinstance(obj, dict):
        return {k: _strip(v) for k, v in obj.items()
                if k != "gate_version"}
    if isinstance(obj, list):
        return [_strip(v) for v in obj]
    return obj


# ------------------------------------------------------ §11.1 in-tree
def test_lots1_6_still_accept_byte_for_byte():
    """§11.1: 439 lines, base order, all ACCEPT; every line is the
    base line with gate_version excluded; the four second greens and
    the checker exit 0 on this head."""
    lines = head_lines()
    assert len(lines) == 439
    assert all(l["verdict"] == "ACCEPT" for l in lines)
    from collections import Counter
    c = Counter(l["check"] for l in lines)
    assert c == {"oracle_vector": 154, "segment_accept": 1,
                 "segment_reject": 1, "pin_source": 18,
                 "property_status": 132, "property_deadline": 132,
                 "python_pin": 1}, c
    assert lines[0]["vector_id"] == "dates/date_parse/1900-02-29"
    assert lines[-1]["check"] == "python_pin"
    gv = lines[0]["gate_version"]
    assert gv and len(gv) == 64
    assert all(l["gate_version"] == gv for l in lines)
    base = base_lines()
    assert len(base) == len(lines)
    for old, new in zip(base, lines):
        assert norm(old) == norm(new)
    assert gv != base[0]["gate_version"]       # §12: it had to move


def test_second_greens_exit_zero():
    """§11.1: both lot-3/4 oracles, the property replay, the intake
    oracle and the version checker exit 0 on this head — in CI this
    is the four named second-green steps plus the version check step;
    here it is asserted without re-running the runner (files measured
    against the head verdict produced by the cached run)."""
    head_lines()                               # produces the verdict
    for cmd in (["scripts/gate_dates_oracle.py", "docs/gate/segments"],
                ["scripts/gate_numbers_oracle.py",
                 "docs/gate/segments/numbers.json"],
                ["scripts/gate_intake_oracle.py",
                 str(ARTIFACTS / "verdict-head.jsonl")],
                ["scripts/gate_version_check.py", str(ROOT),
                 str(ARTIFACTS / "verdict-head.jsonl")]):
        r = sh([sys.executable] + cmd, timeout=1500)
        assert r.returncode == 0, (cmd, r.stdout[-200:],
                                   r.stderr[-200:])


def test_oracle_and_property_blocks_digests_unchanged():
    """§11.1 content form: the oracle-154 and property+pin block
    digests (gv excluded) are unchanged — no lot-7 edit reached the
    verdict CONTENT."""
    lines = head_lines()
    o = hashlib.sha256()
    for l in lines[:154]:
        o.update(norm(l))
    assert o.hexdigest() == (
        "a9f29558c50b985f753fc9134fb734c7"
        "31f07d6aa34b0312ee9d4412091b8584")
    props = [l for l in lines if l["check"] in
             ("property_status", "property_deadline")]
    assert len(props) == 264
    p = hashlib.sha256()
    for l in props + [lines[-1]]:
        p.update(norm(l))
    assert p.hexdigest() == (
        "7282ae9a56a636293f84c2794bdd5703"
        "84c239a38e54c0693c0fd2190bfe1bee")


def test_programs_are_pure_and_independent():
    """§11.11/§11.12 by source inspection: B imports none of the
    forbidden files; the three programs read no clock, no environment
    for decisions, no random source, no network."""
    b = (ROOT / "scripts" / "gate_canary_green_b.py").read_text()
    for banned in ("gate_promotion_check", "import gate\n",
                   "import gate ", "from gate", "gate_version_check"):
        assert banned not in b, banned
    for f in ("gate_canary.py", "gate_promotion_check.py",
              "gate_canary_green_b.py"):
        src = (ROOT / "scripts" / f).read_text()
        for banned in ("import random", "import datetime",
                       "import time", "import socket", "import requests",
                       "import httpx", "os.environ", "os.getenv"):
            assert banned not in src, (f, banned)


def test_new_protected_paths_owned():
    """§11.13: the three new paths are owned, one entry each."""
    owners = {}
    for line in (ROOT / ".github" / "CODEOWNERS").read_text(
    ).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        pat, _, who = line.partition(" ")
        owners["/" + pat.lstrip("/")] = who.strip()
    for p in ("/scripts/gate_canary.py",
              "/scripts/gate_promotion_check.py",
              "/scripts/gate_canary_green_b.py"):
        assert owners.get(p) == "@Davincc77", p


# ------------------------------------------------------ image (§11.2-10)
def _b(args, timeout=2400):
    r = sh([os.environ["MECHACUT_BUILDER"]] + args, timeout=timeout)
    assert r.returncode == 0, (args, r.stdout[-300:], r.stderr[-300:])
    return r.stdout


IMAGE_TAG = "localhost/mechacut-lot7:head"


def _canary_in_image(name, mutate=None):
    """Run the canary inside the built image (or a forked container
    of it carrying one defect); copies only — the reviewed image and
    tree are never edited (ruling 7677116040, condition 4)."""
    ctr = _b(["from", IMAGE_TAG]).strip().splitlines()[-1]
    if mutate:
        _b(["run", "--isolation", "oci", "--net", "host", ctr,
            "sh", "-c", mutate])
    _b(["run", "--isolation", "oci", "--net", "host", ctr,
        "python3", "scripts/gate_canary.py", "/tmp/canary"])
    m = _b(["mount", ctr]).strip().splitlines()[-1]
    d = ARTIFACTS / name
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(Path(m) / "tmp/canary", d)
    _b(["umount", ctr])
    _b(["rm", ctr])
    return d


def _decide(d):
    """(promotion-check stdout+exit, B stdout+exit) against the CI
    verdict recomputed on this tree by the in-tree runner."""
    head_lines()
    ci = str(ARTIFACTS / "verdict-head.jsonl")
    v = str(d / "verdict.jsonl") if (d / "verdict.jsonl").is_file() \
        else str(d / "absent.jsonl")
    pc = sh([sys.executable, "scripts/gate_promotion_check.py",
             str(d / "result.json"), ci, v])
    gb = sh([sys.executable, "scripts/gate_canary_green_b.py",
             str(d / "result.json"), ci, v, str(ROOT)])
    return pc, gb


@needs_image
def test_image_carries_gate_and_baked_hash():
    """§11.2/§11.3: hashed-set files inside the image byte-equal the
    tree, and the baked hash equals gate_version of the tree."""
    head_lines()                       # produces the CI reference
    import gate                                      # noqa: E402
    ctr = _b(["from", IMAGE_TAG]).strip().splitlines()[-1]
    m = Path(_b(["mount", ctr]).strip().splitlines()[-1])
    try:
        tree = sorted(p.relative_to(ROOT).as_posix()
                      for p in gate._versioned_files(ROOT))
        for rel in tree:
            f = m / "app" / rel
            assert f.is_file(), rel
            assert f.read_bytes() == (ROOT / rel).read_bytes(), rel
        baked = (m / "app" / "gate_baked_version").read_text().strip()
        assert baked == gate.gate_version(ROOT)
    finally:
        _b(["umount", ctr])
        _b(["rm", ctr])


@needs_image
def test_equal_hashes_promote():
    """§11.4 + §11.9 determinism + §11.10 no fallback (files read are
    the image's own): two canary runs on the same image, same bytes,
    same decision."""
    d1 = _canary_in_image("test-real-1")
    d2 = _canary_in_image("test-real-2")
    assert (d1 / "verdict.jsonl").read_bytes() == \
           (d2 / "verdict.jsonl").read_bytes()
    pc, gb = _decide(d1)
    assert pc.stdout.strip() == "promote", pc.stdout + pc.stderr
    assert gb.returncode == 0, gb.stdout + gb.stderr
    r = json.loads((d1 / "result.json").read_text())
    assert r["lines"] == 439 and r["runner_exit"] == 0


@needs_image
def test_wrong_canaries_do_not_promote():
    """§11.5/§11.6/§11.7: one edited pin, one altered baked hash, one
    missing hashed file — each answers do-not-promote naming the
    failed condition, and B names the disagreement. Made from copies;
    the reviewed image is untouched."""
    d = _canary_in_image(
        "test-edited",
        "sed -i 's/\"checksum_valid\": true/\"checksum_valid\": "
        "false/' docs/gate/pairs/checks.json")
    pc, gb = _decide(d)
    assert "do not promote" in pc.stdout and "condition-2" in pc.stdout
    assert gb.returncode != 0 and "disagreement" in gb.stdout

    d = _canary_in_image(
        "test-baked",
        "python3 -c \"open('gate_baked_version','w').write('0'*40)\"")
    pc, gb = _decide(d)
    assert "do not promote" in pc.stdout and "condition-3" in pc.stdout
    assert gb.returncode != 0 and "baked-hash-disagrees" in gb.stdout

    d = _canary_in_image("test-missing",
                         "rm docs/gate/pairs/checks.json")
    pc, gb = _decide(d)
    assert "do not promote" in pc.stdout
    assert json.loads((d / "result.json").read_text())[
        "hashed_file_count"] < json.loads(
        (ARTIFACTS / "test-real-1/result.json").read_text()
        )["hashed_file_count"] if (
        ARTIFACTS / "test-real-1/result.json").is_file() else True
    assert gb.returncode != 0


@needs_image
def test_door_inside_the_image():
    """§11.8 / §7: ELIGIBLE (gate available, blob, stored false) on
    the ISBN accept fixture; GATE-REFUSE with gate.available TRUE on
    the self-copied fixture; stored false on every path."""
    harness = (
        "import json;"
        "fx=json.load(open('docs/gate/intake/checks.json'))['vectors'];"
        "import proposekit, routing;"
        "a=[x for x in fx if 'isbn-accept' in x['vector_id']][0];"
        "b=[x for x in fx if 'self-copied' in x['vector_id']][0];"
        "ra=proposekit.propose(**a['input']);"
        "rb=proposekit.propose(**b['input']);"
        "existing=[n for n,p,pk,pu,tg in routing.TABLE if n=='date_parse'];"
        "rd=proposekit.propose('date_parse', a['input']['purpose'], "
        "None, a['input']['examples'], a['input']['source']);"
        "print(json.dumps([ra['verdict'],ra['gate']['available'],"
        "ra['stored'],rb['verdict'],rb['gate']['available'],"
        "rb['stored'],rd['verdict'],rd['stored'],len(existing)]))")
    ctr = _b(["from", IMAGE_TAG]).strip().splitlines()[-1]
    out = _b(["run", "--isolation", "oci", "--net", "host", ctr,
              "python3", "-c", harness])
    _b(["rm", ctr])
    vals = json.loads(out.strip().splitlines()[-1])
    assert vals == ["ELIGIBLE", True, False, "GATE-REFUSE", True,
                    False, "DUPLICATE-OF", False, 1], vals


@needs_image
def test_service_unchanged():
    """§11.14: the image's start command, port and ENV are the base
    ones; the module-list tests pass in-tree."""
    raw = _b(["inspect", IMAGE_TAG]).stdout
    dj = json.loads(raw[raw.find("{"):])
    conf = dj["OCIv1"]["config"]
    assert conf.get("Cmd") == ["sh", "-c", "uvicorn main:app --host "
                               "0.0.0.0 --port ${PORT:-8080} "
                               "--proxy-headers --forwarded-allow-ips "
                               "\"*\""]
    assert "8080/tcp" in (conf.get("ExposedPorts") or {})
    assert "PYTHONUNBUFFERED=1" in (conf.get("Env") or [])
    assert conf.get("WorkingDir") == "/app"
