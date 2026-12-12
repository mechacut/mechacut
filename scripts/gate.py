"""Deterministic quality-gate runner (spec QUALITY_GATE.md @ 43953ae8, lot 1).

Usage:  python scripts/gate.py --out PATH        (PATH required)

Loads every docs/gate/segments/*.json (sorted filename order, vectors in
file order), posts each vector's input in process to main.app through the
FastAPI TestClient (same method as scripts/golden.py — no server, no real
network), judges it against the vector's expected class/fields, and emits
one verdict line per vector: UTF-8 JSON, keys sorted, separators
(',', ':') (spec 4.2). Same tree -> same verdict bytes: this file reads
no clock, no randomness, no locale, no network, no environment (4.1).

Exit codes: 0 all ACCEPT, 1 at least one REFUSE (file written),
2 gate error (no file written).
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

GATE_DIR = ROOT / "docs" / "gate"
WORKFLOWS_DIR = ROOT / ".github" / "workflows"


class GateError(Exception):
    """Gate-level fault (bad vector file, unknown transform, segment
    mismatch). Never a verdict."""


# ---------------------------------------------------------------- routes
def route_table():
    """name -> (path, segment) from routing.TABLE, the catalogue itself.
    Imported lazily so gate_version-style tree functions need no app."""
    import routing
    table = {}
    for row in routing.TABLE:
        table[row[0]] = (row[1], row[2])
    return table


def load_segments():
    """[(path, segment-name, vectors-in-file-order)] sorted by filename.
    Spec 5.1 / instructions 2.1."""
    out = []
    seg_dir = GATE_DIR / "segments"
    for path in sorted(seg_dir.glob("*.json"), key=lambda p: p.name):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise GateError("unreadable vector file %s: %s" % (path, exc))
        for key in ("segment", "vectors"):
            if key not in doc:
                raise GateError("vector file %s lacks key %r"
                                % (path.name, key))
        out.append((path, doc["segment"], doc["vectors"]))
    return out


# ---------------------------------------------------------- gate_version
def _versioned_files(root):
    """The file set of instructions 2.2: docs/gate/** recursive,
    scripts/gate.py, every file in .github/workflows/, Dockerfile,
    requirements.txt — the existing ones only."""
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
        # reserved [choice] path requirements.lock: hashed only when it
        # is a regular file, same rule as the other optional members.
        p = root / name
        if p.is_file():
            files.append(p)
    return files


def gate_version(root=ROOT):
    """sha256 over, for each file sorted by POSIX relative path (byte
    order): relpath_utf8 + NUL + sha256_hex(file bytes) + LF
    [choice, instructions 2.2]."""
    files = _versioned_files(root)
    rels = sorted(f.relative_to(root).as_posix() for f in files)
    by_rel = {f.relative_to(root).as_posix(): f for f in files}
    h = hashlib.sha256()
    for rel in rels:
        fh = hashlib.sha256(by_rel[rel].read_bytes()).hexdigest()
        h.update(rel.encode("utf-8") + b"\x00" + fh.encode("ascii")
                 + b"\n")
    return h.hexdigest()


# --------------------------------------------------------------- mapping
def map_actual(expected, status, body):
    """[choice, instructions 2.1.2]: status; class 'refuse' when status
    is 400; every expected field (other than class) present in the
    response body."""
    actual = {"status": status}
    if status == 400:
        actual["class"] = "refuse"
    if isinstance(body, dict):
        for field in expected:
            if field == "class":
                continue
            if field in body:
                actual[field] = body[field]
    return actual


def _equals_named(actual, want):
    """Named-field equality per instructions §1: a field the source
    does not decide is 'absent from expected and from the comparison'.
    Inside a named field, keys the vector does not write are therefore
    not compared either: objects match on their quoted keys (a response
    may carry rendering keys beside them), lists match positionally."""
    if isinstance(want, dict):
        return isinstance(actual, dict) and all(
            _equals_named(actual.get(k), v) for k, v in want.items())
    if isinstance(want, list):
        return isinstance(actual, list) and len(actual) == len(want) and \
            all(_equals_named(a, w) for a, w in zip(actual, want))
    return actual == want


def judge_verdict(vector, segment, status, body):
    """The 14-key verdict object for one vector, given the candidate's
    (status, body). reason_code comes from the vector for REFUSE; for
    ACCEPT it is 'matches_source' [choice, instructions 2.1.4]."""
    expected = vector["expected"]
    actual = map_actual(expected, status, body)
    if expected.get("class") == "refuse":
        accepted = actual.get("class") == "refuse"
    else:
        accepted = status == 200 and all(
            _equals_named(actual.get(field), value)
            for field, value in expected.items() if field != "class")
    if accepted:
        verdict = "ACCEPT"
        reason_code = "matches_source"
        input_slug = vector["input"].get(
            "text", json.dumps(vector["input"], sort_keys=True,
                               separators=(",", ":")))
        if expected.get("class") == "refuse":
            # The historical sentence, unchanged (the specimen test and
            # the lot-2 reader lock it).
            reason_human = (
                "ACCEPT %s: %s of %s: oracle vector %s expects a refusal "
                "and the candidate refused (HTTP %d)."
                % (vector["check"], vector["transform"].replace("_", " "),
                   input_slug, vector["vector_id"], status))
        else:
            reason_human = (
                "ACCEPT %s: %s of %s: oracle vector %s expects the "
                "quoted outcome and the candidate returned it (HTTP %d); "
                "citation: %s."
                % (vector["check"],
                   vector["transform"].replace("_", " "), input_slug,
                   vector["vector_id"], status,
                   vector["source"]["citation"]))
    else:
        verdict = "REFUSE"
        reason_code = vector["reason_code"]
        if "refuse_reason_human" in vector:
            reason_human = vector["refuse_reason_human"]
        else:
            # Lot 3: expected-accept vectors carry no stored refusal
            # sentence (the historical specimen path above is
            # untouched); say truthfully what disagreed.
            reason_human = (
                "REFUSE %s: oracle vector %s expects the quoted outcome "
                "and the candidate returned HTTP %d without it."
                % (vector["check"], vector["vector_id"], status))
    return {
        "verdict": verdict,
        "gate_version": None,          # filled by the caller
        "transform": vector["transform"],
        "segment": segment,
        "check": vector["check"],
        "vector_id": vector["vector_id"],
        "input": vector["input"],
        "expected": vector["expected"],
        "actual": actual,
        "source": vector["source"],
        "reason_code": reason_code,
        "reason_human": reason_human,
    }


def serialize(verdict):
    return json.dumps(verdict, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


# -------------------------------------------------------------- calling
def live_caller(path, body):
    """In-process POST, exactly as scripts/golden.py does."""
    from fastapi.testclient import TestClient
    import main
    main.RATE_LIMIT = 10 ** 9   # the harness must never be rate-limited
    client = TestClient(main.app)
    resp = client.post(path, json=body)
    try:
        parsed = resp.json()
    except ValueError:
        parsed = None
    return resp.status_code, parsed


def run(caller=live_caller, root=ROOT, out_path=None):
    """Judge every vector. Returns (verdict_bytes, exit_code).
    Raises GateError before writing anything on a gate fault."""
    routes = route_table()
    gv = gate_version(root)
    lines = []
    any_refuse = False
    for _path, segment, vectors in load_segments():
        for vector in vectors:
            name = vector["transform"]
            if name not in routes:
                raise GateError("unknown transform %r in %s"
                                % (name, vector["vector_id"]))
            route_path, route_segment = routes[name]
            if route_segment != segment:
                raise GateError(
                    "segment mismatch: file says %r, routing.TABLE says "
                    "%r for %s" % (segment, route_segment,
                                   vector["vector_id"]))
            status, body = caller(route_path, vector["input"])
            verdict = judge_verdict(vector, segment, status, body)
            verdict["gate_version"] = gv
            if verdict["verdict"] == "REFUSE":
                any_refuse = True
            lines.append(serialize(verdict))
    data = b"".join(line + b"\n" for line in lines)
    if out_path is not None:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
    return data, (1 if any_refuse else 0)


def main_cli(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--out" not in argv:
        sys.stderr.write("usage: gate.py --out PATH\n")
        return 2
    out = argv[argv.index("--out") + 1]
    try:
        data, code = run(out_path=out)
    except GateError as exc:
        sys.stderr.write("gate error: %s\n" % exc)
        return 2
    sys.stdout.write(data.decode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main_cli())
