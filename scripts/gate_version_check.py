"""Gate-version checker (spec QUALITY_GATE.md @ 43953ae8 §4.5 mechanism 3,
lot 2). Independent of the runner: recomputes gate_version from the
mechanism-1 file set and verifies every verdict line carries it.

Usage:  python scripts/gate_version_check.py ROOT VERDICT_FILE

Exit 0 only when the verdict file exists, holds at least one JSON
object per line, and every object's gate_version equals the recomputed
digest. Non-zero otherwise (missing/empty file, non-object line, absent
or malformed gate_version, any mismatch). Prints the recomputed digest.

Determinism (§4.1): no clock, random, network, locale, time-zone or
environment read; writes nothing; the checker itself is not hashed.
"""

import hashlib
import json
import sys
from pathlib import Path


def versioned_files(root):
    """Regular files of the mechanism-1 set: docs/gate/** recursively,
    scripts/gate.py, every regular file directly under
    .github/workflows/, and the root Dockerfile, requirements.txt and
    requirements.lock when each is a regular file (§3.3 [choice])."""
    root = Path(root)
    files = []
    gate = root / "docs" / "gate"
    if gate.exists():
        for p in gate.rglob("*"):
            if p.is_file():
                files.append(p)
    runner = root / "scripts" / "gate.py"
    if runner.is_file():
        files.append(runner)
    wf = root / ".github" / "workflows"
    if wf.is_dir():
        for p in wf.iterdir():
            if p.is_file():
                files.append(p)
    for name in ("Dockerfile", "requirements.txt", "requirements.lock"):
        p = root / name
        if p.is_file():
            files.append(p)
    return files


def gate_digest(root):
    """Lot-1 mixing rule kept: sha256 over, for each file sorted by
    repository-relative POSIX path (byte order):
    relpath_utf8 + NUL + lowercase-hex sha256(raw bytes) + LF."""
    files = versioned_files(root)
    rows = []
    for p in files:
        rel = p.relative_to(root).as_posix()
        rows.append((rel, hashlib.sha256(p.read_bytes()).hexdigest()))
    h = hashlib.sha256()
    for rel, fh in sorted(rows):
        h.update(rel.encode("utf-8") + b"\x00" + fh.encode("ascii")
                 + b"\n")
    return h.hexdigest()


def _valid_hex64(value):
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def check(root, verdict_path):
    """Returns (digest, ok)."""
    digest = gate_digest(root)
    path = Path(verdict_path)
    if not path.is_file():
        return digest, False
    data = path.read_bytes()
    if not data:
        return digest, False
    seen = 0
    for raw in data.splitlines():
        if not raw.strip():
            return digest, False          # blank line: not an object
        try:
            obj = json.loads(raw)
        except ValueError:
            return digest, False
        if not isinstance(obj, dict):
            return digest, False
        seen += 1
        gv = obj.get("gate_version")
        if gv is None or not _valid_hex64(gv):
            return digest, False
        if gv != digest:
            return digest, False
    return digest, seen > 0


def main_cli(argv):
    if len(argv) != 3:
        sys.stderr.write(
            "usage: gate_version_check.py ROOT VERDICT_FILE\n")
        return 2
    digest, ok = check(argv[1], argv[2])
    sys.stdout.write(digest + "\n")
    if not ok:
        sys.stderr.write("gate-version check failed for %s\n" % argv[2])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main_cli(sys.argv))
