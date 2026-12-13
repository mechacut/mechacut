"""Lot 7 — the second green (B).

An INDEPENDENT recomputation of everything the promotion rests on
(spec 43953ae8 §4.6: green A and green B share no implementation).
B does not import the canary program, the promotion check,
scripts/gate.py or scripts/gate_version_check.py — it re-derives the
hashed set and the hash rule with its own code, recomputes the
SHA-256 of both verdict files, reads the baked hash, and exits 0 only
when everything agrees. A disagreement is named, and B exits non-zero.

Its own hash rule (re-derived here, §4.1: same tree, same bytes):
sha256 over, for every file of the set sorted by POSIX relative path
in byte order: relpath_utf8 + NUL + sha256_hex(file bytes) + LF.
The set: every regular file under docs/gate/ recursively; the file
scripts/gate.py; every regular file directly under
.github/workflows/; Dockerfile; requirements.txt; requirements.lock.

Purity (§0 rule 6): no clock, no environment read for a decision, no
random source, no network.

Usage:
    python3 scripts/gate_canary_green_b.py RESULT_JSON CI_VERDICT \
        CANARY_VERDICT IMAGE_ROOT
[choice, lot 7 instructions §3 — place: under scripts/, CODEOWNERS
protected, kept outside the hashed set, so editing B cannot move
gate_version and bless itself.]
"""
import hashlib
import json
import os
import sys
from pathlib import Path

SET_DIRS = ("docs/gate",)                 # hashed recursively
SET_FILES = ("scripts/gate.py", "Dockerfile", "requirements.txt",
             "requirements.lock")
SET_WILDER = (".github/workflows",)       # regular files directly in


def b_hashed_set(root):
    """B's own walk: relative POSIX paths of every file of the set."""
    found = []
    for rel in SET_DIRS + SET_WILDER:
        base = root / rel
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for name in sorted(filenames):
                full = Path(dirpath) / name
                if full.is_file():
                    found.append(
                        full.relative_to(root).as_posix())
    for rel in SET_FILES:
        if (root / rel).is_file():
            found.append(rel)
    return found


def b_gate_hash(root):
    """B's own hash rule, independent code path from the runner."""
    files = sorted(b_hashed_set(root))
    h = hashlib.sha256()
    for rel in files:
        digest = hashlib.sha256((root / rel).read_bytes()).hexdigest()
        h.update(rel.encode("utf-8") + b"\x00" + digest.encode("ascii")
                 + b"\n")
    return h.hexdigest()


def b_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def b_baked(root):
    try:
        return (root / "gate_baked_version").read_text(
            encoding="utf-8").strip()
    except Exception:
        return None


def b_ci_gate_version(path):
    """The gate_version the CI verdict carries, read from its bytes."""
    try:
        raw = Path(path).read_bytes().splitlines()[0]
        return json.loads(raw.decode("utf-8"))["gate_version"]
    except Exception:
        return None


def main(argv):
    if len(argv) != 5:
        sys.stderr.write("usage: gate_canary_green_b.py RESULT_JSON "
                         "CI_VERDICT CANARY_VERDICT IMAGE_ROOT\n")
        return 1
    problems = []

    try:
        result = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        if not isinstance(result, dict):
            raise ValueError("not an object")
    except Exception as exc:
        print("B: cannot read the canary result: %s: %s"
              % (type(exc).__name__, exc))
        return 1

    root = Path(argv[4])
    try:
        own = b_gate_hash(root)
    except Exception as exc:
        print("B: cannot recompute the gate hash: %s: %s"
              % (type(exc).__name__, exc))
        return 1
    baked = b_baked(root)
    ci_gv = b_ci_gate_version(argv[2])

    try:
        canary_sha = b_sha(argv[3])
    except Exception:
        canary_sha = None
        problems.append("canary-verdict-unreadable")
    try:
        ci_sha = b_sha(argv[2])
    except Exception:
        ci_sha = None
        problems.append("ci-verdict-unreadable")

    if result.get("gate_hash_recomputed") != own:
        problems.append("gate-hash-disagrees-with-canary")
    if baked != own:
        problems.append("baked-hash-disagrees")
    if ci_gv is not None and ci_gv != own:
        problems.append("ci-gate-version-disagrees")
    if result.get("verdict_sha256") != canary_sha:
        problems.append("canary-verdict-sha-disagrees")
    if canary_sha is not None and canary_sha != ci_sha:
        problems.append("verdicts-differ-from-ci")

    if problems:
        print("B: disagreement: %s" % " ".join(problems))
        return 1
    print("B: agree: gate hash %s; verdict sha %s" % (own, canary_sha))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
