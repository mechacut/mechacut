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
import re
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


def load_pairs():
    """Lot 6 §4.3/§6: the segment accept/reject pairs, one file per
    segment under docs/gate/pairs/, same shape as a segments file."""
    out = []
    pair_dir = GATE_DIR / "pairs"
    if not pair_dir.is_dir():
        return out
    for path in sorted(pair_dir.glob("*.json"), key=lambda p: p.name):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise GateError("unreadable pair file %s: %s" % (path, exc))
        for key in ("segment", "vectors"):
            if key not in doc:
                raise GateError("pair file %s lacks key %r"
                                % (path.name, key))
        out.append((path, doc["segment"], doc["vectors"]))
    return out


def load_intake():
    """Lot 6 §7.2: door fixtures under docs/gate/intake/, same shape."""
    out = []
    in_dir = GATE_DIR / "intake"
    if not in_dir.is_dir():
        return out
    for path in sorted(in_dir.glob("*.json"), key=lambda p: p.name):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise GateError("unreadable intake file %s: %s" % (path, exc))
        for key in ("segment", "vectors"):
            if key not in doc:
                raise GateError("intake file %s lacks key %r"
                                % (path.name, key))
        out.append((path, doc["segment"], doc["vectors"]))
    return out


# ================================================= lot 6: recipe lines
# Spec §5 item 6 line 396: "Recipes run the same vectors as their
# bricks." §2.6 line 146: "A wrong brick becomes a wrong recipe with
# no second oracle." The map is DERIVED from the code at each run
# ([choice §8]) — main.py is read as text and its syntax tree walked;
# no import, no execution, no stored map (line 360 forbids intake to
# edit docs/gate/, so a stored map could not stay fresh).

RECIPE_SOURCE = {
    "citation": ("QUALITY_GATE.md @ 43953ae88a445fe5c2c2b46758ce59320b5541f5"
                 ", §5 item 6 line 396 and §2.6 line 146"),
    "quote": ("Recipes run the same vectors as their bricks. A wrong "
              "brick becomes a wrong recipe with no second oracle."),
    "silent_on": [],
}


def derive_recipe_map(root=None):
    """[(recipe, sorted bricks, handler, handler line)] in
    routing.TABLE order. Pure text + AST: deterministic (§4.1)."""
    import ast
    import routing
    root = Path(root) if root else ROOT
    try:
        text = (root / "main.py").read_text(encoding="utf-8")
    except OSError as exc:
        raise GateError("cannot derive the recipe map: main.py of %s "
                        "is missing or unreadable (%s)" % (root, exc))
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        raise GateError("cannot derive the recipe map: main.py of %s "
                        "is unparsable (%s)" % (root, exc))
    modfns = {n.name: n for n in tree.body
              if isinstance(n, ast.FunctionDef)}
    tool_run = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Dict) \
                and any(getattr(t, "id", "") == "TOOL_RUN"
                        for t in n.targets):
            for k, v in zip(n.value.keys, n.value.values):
                kv = getattr(k, "value", None)
                if isinstance(kv, str) and isinstance(v, ast.Name):
                    tool_run[kv] = v.id
    run2names = {}
    for key, fname in tool_run.items():
        run2names.setdefault(fname, []).append(key)
    routes = route_table()
    handlers = {}
    for n in tree.body:
        if not isinstance(n, ast.FunctionDef):
            continue
        for d in n.decorator_list:
            if isinstance(d, ast.Call):
                for a in d.args:
                    if isinstance(a, ast.Constant) and \
                            isinstance(a.value, str):
                        handlers.setdefault(a.value, n)

    def calls_in(fn):
        return {nd.func.id for nd in ast.walk(fn)
                if isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Name)}

    out = []
    for row in routing.TABLE:
        if not row[0].startswith("recipe_"):
            continue
        recipe, path = row[0], routes[row[0]][0]
        fn = handlers.get(path)
        if fn is None:
            raise GateError(
                "recipe %s reaches its run function only through "
                "dynamic dispatch at %s — stop and ask (§8)"
                % (recipe, path))
        seen, stack = set(), [fn.name]
        while stack:
            f = stack.pop()
            if f in seen:
                continue
            seen.add(f)
            if f in modfns:
                stack.extend(calls_in(modfns[f]))
        bricks = set()
        for f in seen:
            for key in run2names.get(f, []):
                if not key.startswith("recipe_"):
                    bricks.add(key)
        out.append((recipe, sorted(bricks), fn.name, fn.lineno))
    return out


def judge_recipe_lines(recipe_map, frozen_by_transform, gv):
    """One line per recipe, routing.TABLE order (§8 [choice])."""
    out = []
    routes = route_table()
    for recipe, bricks, _fn, lineno in recipe_map:
        segment = routes[recipe][1]
        judged = 0
        refusing = []
        holes = []
        for brick in bricks:
            vectors = frozen_by_transform.get(brick, [])
            if not vectors:
                holes.append(brick)
            for vid, verdict in vectors:
                judged += 1
                if verdict != "ACCEPT":
                    refusing.append(vid)
        ok = not refusing
        silent = ["work the recipe does inline outside any brick: no "
                  "source vector"]
        silent += ["brick %s has no frozen vector: no source vector"
                   % b for b in holes]
        line = {
            "verdict": "ACCEPT" if ok else "REFUSE",
            "gate_version": gv,
            "transform": recipe,
            "segment": segment,
            "check": "pin_source",
            "vector_id": "%s/%s/bricks" % (segment, recipe),
            "input": {"bricks": bricks,
                      "handler": "main.py:%d" % lineno,
                      "vectors_judged": judged},
            "expected": {"all_brick_vectors_accept": True},
            "actual": {"all_brick_vectors_accept": ok,
                       "refusing_vector_ids": sorted(refusing)},
            "source": dict(RECIPE_SOURCE, silent_on=silent),
            "reason_code": ("matches_source" if ok
                            else "brick_vectors_refused"),
            "reason_human": (
                "ACCEPT pin_source: recipe %s runs the frozen vectors "
                "of its derived bricks (%d judged, all ACCEPT); "
                "silent_on names bricks without a vector and the "
                "inline work. spec §5 item 6 line 396, §2.6 line 146."
                % (recipe, judged)
                if ok else
                "REFUSE pin_source: recipe %s runs brick vectors that "
                "refuse: %s — a wrong brick becomes a wrong recipe "
                "(spec §2.6 line 146)."
                % (recipe, "; ".join(sorted(refusing)))),
        }
        out.append(line)
    return out


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def _canon_input(vector):
    return _canon(vector["input"])


def check_frozen_inputs():
    """Lot 6 §4.3: an example is backed by the ONE frozen vector with
    exactly its input. Two frozen vectors sharing an input make the
    match ambiguous: that is a gate fault (exit 2, no verdict file)."""
    seen = {}
    for _path, _segment, vectors in load_segments() + load_pairs():
        for vector in vectors:
            key = _canon_input(vector)
            if key in seen and seen[key] != vector["vector_id"]:
                raise GateError(
                    "frozen vectors share an input: %s and %s"
                    % (seen[key], vector["vector_id"]))
            seen[key] = vector["vector_id"]


# ============================================ lot 6: the intake judge
# Spec §5 item 6 (line 396): "`ELIGIBLE` only if the gate has `ACCEPT`
# on the proposal's examples." Spec §2.6 line 142: run the proposed
# `expected` against the source oracle, not against the future
# implementation. The gate's sources are its frozen vectors: every
# vector of docs/gate/segments/*.json and docs/gate/pairs/*.json
# (instructions §4.2 [choice]). Property vectors and door fixtures are
# not sources: they state classes and door answers, not quoted values.

INTAKE_SPEC_SOURCE = {
    "citation": ("QUALITY_GATE.md @ 43953ae88a445fe5c2c2b46758ce59320b5541f5"
                 ", §2.6 line 142 and §4 line 190 (source-first rule)"),
    "quote": ("A handler output is never a source. A previous pin is "
              "never a source. Master bytes are never a source."),
    "silent_on": ["the wording of the error string, the field name of "
                  "the validity answer beyond what a matched vector "
                  "names, and the shape of any future implementation"],
}


def frozen_source_set(root=None):
    """[(segment, vector)] over the gate's source vectors. Deterministic
    order: filename order, file order, segments then pairs."""
    out = []
    for _path, segment, vectors in load_segments() + load_pairs():
        for vector in vectors:
            out.append((segment, vector))
    return out


def _expected_agrees(expected, example_expected):
    """Exact equality on the canonical serialization, not language
    equality: `true` is not `1` and `1` is not `1.0` (instructions
    §4.3). Any extra or missing key disagrees."""
    try:
        a = json.dumps(expected, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False)
        b = json.dumps(example_expected, sort_keys=True,
                       separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError):
        return False
    return a == b


def intake_judge(examples, name, source_set=None):
    """One verdict-shaped line per example, in example order
    (instructions §4.4). `name` is the proposal's name (the transform
    of the line). Pure: reads the frozen files, no handler call, no
    clock, no environment, no randomness, no network."""
    if source_set is None:
        source_set = frozen_source_set()
    by_input = {}
    for segment, vector in source_set:
        by_input[_canon_input(vector)] = (segment, vector)
    lines = []
    for index, example in enumerate(examples, start=1):
        ex_input = example.get("input")
        ex_expected = example.get("expected")
        stem = "example-%02d" % index
        try:
            key = _canon(ex_input)
        except (TypeError, ValueError):
            key = "!" + stem
        hit = by_input.get(key)
        if hit is None:
            # no frozen vector has this input: the source-vector
            # requirement is the refusal (instructions §4.3, §4.4)
            line = {
                "verdict": "REFUSE",
                "gate_version": None,
                "transform": name,
                "segment": None,
                "check": "pin_source",
                "vector_id": "intake/%s/%s" % (name, stem),
                "input": ex_input,
                "expected": {"backed_by": "one frozen source vector "
                                          "with exactly this input"},
                "actual": ex_expected,
                "source": INTAKE_SPEC_SOURCE,
                "reason_code": "no_source_vector_backs_the_example",
                "reason_human": (
                    "REFUSE pin_source: example %s of proposal %s names "
                    "no input of the frozen source vectors, and the "
                    "source-first rule makes the gate's frozen vectors "
                    "the only admissible source (QUALITY_GATE.md §2.6 "
                    "line 142, §4 line 190)." % (stem, name)),
            }
        elif _expected_agrees(hit[1]["expected"], ex_expected):
            line = {
                "verdict": "ACCEPT",
                "gate_version": None,
                "transform": name,
                "segment": hit[0],
                "check": hit[1]["check"],
                "vector_id": "%s/%s/%s" % (hit[0], name, stem),
                "input": ex_input,
                "expected": hit[1]["expected"],
                "actual": ex_expected,
                "source": hit[1]["source"],
                "reason_code": "matches_source",
                "reason_human": (
                    "ACCEPT %s: example %s of proposal %s quotes frozen "
                    "vector %s exactly (input and expected agree "
                    "byte-for-byte on the canonical serialization); "
                    "citation: %s."
                    % (hit[1]["check"], stem, name, hit[1]["vector_id"],
                       hit[1]["source"]["citation"])),
            }
        else:
            line = {
                "verdict": "REFUSE",
                "gate_version": None,
                "transform": name,
                "segment": hit[0],
                "check": hit[1]["check"],
                "vector_id": "%s/%s/%s" % (hit[0], name, stem),
                "input": ex_input,
                "expected": hit[1]["expected"],
                "actual": ex_expected,
                "source": hit[1]["source"],
                "reason_code": hit[1]["reason_code"],
                "reason_human": (
                    "REFUSE %s: example %s of proposal %s matches frozen "
                    "vector %s on its input but its expected disagrees "
                    "with the quoted value; a self-copied or shifted "
                    "expectation is refused with the vector's own "
                    "reason code (spec §2.6 line 142)."
                    % (hit[1]["check"], stem, name,
                       hit[1]["vector_id"])),
            }
        lines.append(line)
    return lines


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


# ============================================= lot 5: property & pin
# Docs: docs/gate/property/<segment>.json hold the property vectors.
# The runner loads them AFTER every segments/*.json vector, emits one
# line per declared check per input, then exactly one python_pin line.
# Same 12 keys, same serialization, same exit codes. Oracle vectors are
# never judged here and property vectors never by judge_verdict
# (instructions §4.2 "Judge isolation").

def load_properties():
    out = []
    pdir = GATE_DIR / "property"
    if not pdir.is_dir():
        return out
    for path in sorted(pdir.glob("*.json"), key=lambda p: p.name):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise GateError("unreadable property file %s: %s" % (path, exc))
        for key in ("segment", "vectors"):
            if key not in doc:
                raise GateError("property file %s lacks key %r"
                                % (path.name, key))
        out.append((path, doc["segment"], doc["vectors"]))
    return out


def _hex_bytes(seed, i):
    return hashlib.sha256(("%s:%d" % (seed, i)).encode("utf-8")).digest()


def fuzz_inputs(vector):
    """Deterministic expansion: input i (1-based) derives from
    SHA-256("<seed>:<i>") in counter mode — the `random` module is
    banned by §4.1 and its reproducibility note only fixes random()
    across versions; SHA-256 is fixed by FIPS 180-4. byte0 picks the
    mutation kind, bytes 1..4 a 32-bit value, per the expansion prose
    stored in the property file."""
    kinds = vector["mutation_kinds"]
    n = int(vector["count"])
    out = []
    for i in range(1, n + 1):
        d = _hex_bytes(vector["seed"], i)
        kind = kinds[d[0] % len(kinds)]
        val = int.from_bytes(d[1:5], "big")
        out.append((i, kind, _mutate(vector["family"], kind, val,
                                     vector["seed_request"])))
    return out


def _mutate(family, kind, val, req):
    """Closed mutation table (prose mirror in every property file)."""
    import copy
    r = copy.deepcopy(req)
    if family == "money":
        # quantity: adjusted exponent of the mutated decimal
        if kind == "exp_pos_beyond":
            v = "1e%d" % (16 + val % 999_999_984)
            rel = "beyond"
        elif kind == "exp_neg_beyond":
            v = "1e-%d" % (16 + val % 999_999_984)
            rel = "beyond"
        elif kind == "exp_at_bound":
            v = "1e15" if val % 2 else "1e-15"
            rel = "at"
        else:  # exp_inside
            e = val % 14
            v = "1e%d" % e if val & 16 else "1e-%d" % e
            rel = "inside"
        field = r.pop("__mutate_field__", "total")
        if field == "advance_paid":
            r["advances"][0]["paid"] = v
        else:
            r[field] = v
        return r, rel, e_abs(v)
    if family == "seats":
        lists = max(1, len(r.get("votes", {})))
        if kind == "seats_huge":
            s = 10_000 + val % 9_990_000
            rel = "beyond" if s * lists > 50_000 else "inside"
        elif kind == "seats_at_bound":
            s = 50_000 // lists
            rel = "at" if s * lists == 50_000 else "inside"
        else:  # seats_inside
            s = 1 + val % 200
            rel = "inside"
        r["seats"] = s
        return r, rel, s * lists
    if family == "regex":
        if kind == "catastrophic":
            p = "((a|aa)+)+b"
            t = "a" * (40 + val % 1000) + "!"
            rel, q = "inside", len(t)
        elif kind == "alt_nested":
            p = "(?:(?:x|xx)+)+y"
            t = "x" * (36 + val % 2000) + "z"
            rel, q = "inside", len(t)
        elif kind == "text_at_cap":
            p = r.get("pattern", "x+")
            t = "x" * 65536
            rel, q = "at", 65536
        elif kind == "text_beyond_cap":
            p = r.get("pattern", "x+")
            t = "x" * (65537 + val % 1024)
            rel, q = "beyond", len(t)
        else:  # plain_literal
            p = "abc"
            t = "z" * (1 + val % 4096)
            rel, q = "inside", len(t)
        r["pattern"], r["text"] = p, t
        return r, rel, q
    if family == "redlines":
        if kind == "catastrophic":
            pat = "(?:(?:x|xx)+)+y"
            t = "x" * (36 + val % 1200) + "z"
            rel, q = "inside", (36 + val % 1200) * len(pat)
        elif kind == "backref":
            pat = "(a)\\1" + "b" * (val % 20)
            t = "aab" * (1 + val % 40)
            rel, q = "inside", len(t) * len(pat)
        elif kind == "lookaround":
            pat = "(?=a)" + "x" * (val % 50)
            t = "ax" * (1 + val % 40)
            rel, q = "inside", len(t) * len(pat)
        elif kind == "product_beyond":
            # pattern stays under redlines' 200-char rule cap; the text
            # stays under the framework's body cap (an 8 MB body is a
            # 413, not the 400 this bound must produce) — 65 536 x 180
            # = 11 796 480 > the 10 000 000 product bound.
            pat = "(?:ab)+c" + "d" * (150 + val % 40)
            t = "ab" * 32768
            rel, q = "beyond", len(t) * len(pat)
        else:  # plain
            pat = "needle%d" % (val % 8)
            t = "hay " * (1 + val % 400)
            rel, q = "inside", len(t) * len(pat)
        r = {"text": t, "rules": {"forbid_regex": [pat]}}
        return r, rel, q
    raise GateError("unknown fuzz family %r" % family)


def e_abs(dec):
    """absolute adjusted exponent of a decimal string — pure numeric
    text, no clock, no locale (Decimal is deterministic parsing)."""
    from decimal import Decimal
    return abs(Decimal(str(dec)).adjusted())


def judge_property_status(vector, segment, status):
    """§4.1: ACCEPT only on 400 or the route's documented success 200;
    REFUSE on 5xx and on every other status (404/413/422/429…)."""
    allowed = vector["expected"]["allowed_statuses"]
    accepted = status in allowed
    verdict = "ACCEPT" if accepted else "REFUSE"
    return {
        "verdict": verdict,
        "gate_version": None,
        "transform": vector["transform"],
        "segment": segment,
        "check": "property_status",
        "vector_id": vector["vector_id"] + "#status",
        "input": vector["input"],
        "expected": vector["expected"],
        "actual": {"status": status},
        "source": vector["source"],
        "reason_code": ("documented_status" if accepted
                        else vector["reason_code"]),
        "reason_human": (
            "ACCEPT property_status: %s of %s: HTTP %d is 400 or the "
            "documented 200 (§2.3 line 112)." % (
                vector["transform"].replace("_", " "),
                vector["vector_id"], status) if accepted else
            "REFUSE property_status: %s: HTTP %d is neither 400 nor "
            "the documented 200." % (vector["vector_id"], status)),
    }


def judge_property_deadline(vector, segment, status):
    """§4.2: the budget is an input-size bound checked before
    execution. Beyond-bound inputs ACCEPT only as 400 refusals;
    at/inside-bound inputs ACCEPT 400 or the documented 200. The gate
    reads no clock."""
    rel = vector["expected"]["relation"]
    allowed = [400] if rel == "beyond" else [400, 200]
    accepted = status in allowed
    verdict = "ACCEPT" if accepted else "REFUSE"
    return {
        "verdict": verdict,
        "gate_version": None,
        "transform": vector["transform"],
        "segment": segment,
        "check": "property_deadline",
        "vector_id": vector["vector_id"] + "#deadline",
        "input": vector["input"],
        "expected": dict(vector["expected"], allowed_statuses=allowed),
        "actual": {"status": status},
        "source": vector["source"],
        "reason_code": ("budget_" + rel + "_" +
                        ("refused" if status == 400 else "answered")
                        if accepted else vector["reason_code"]),
        "reason_human": (
            "ACCEPT property_deadline: input size %r %s the bound "
            "%r and HTTP %d respects the deterministic budget "
            "(§4.1 line 196, no clock)." % (
                vector["expected"].get("quantity_value"), rel,
                vector["expected"].get("bound"), status)
            if accepted else
            "REFUSE property_deadline: %s: input %s bound %r answered "
            "HTTP %d." % (vector["vector_id"], rel,
                          vector["expected"].get("bound"), status)),
    }


# ------------------------------------------------------------ pin line
def python_pin_line(root):
    """§4.3: text checks of hashed files; one line, after every
    vector line. The facts below are exactly what the runner verified;
    a broken tree is a REFUSE, never a partial ACCEPT."""
    from pathlib import Path as _P
    root = _P(root)
    facts = {}
    docker = (root / "Dockerfile").read_text(encoding="utf-8")
    wf = _P(root) / ".github" / "workflows" / "catalogue-examples.yml"
    wf_text = wf.read_text(encoding="utf-8")
    lock_p = root / "requirements.lock"
    lock = lock_p.read_text(encoding="utf-8") if lock_p.is_file() else ""
    digest = None
    patch = None
    for line in docker.splitlines():
        s = line.strip()
        if s.startswith("FROM ") and "@sha256:" in s:
            digest = "sha256:" + s.split("@sha256:")[1].split()[0]
        m = re.match(r"^#\s*gate-interpreter-patch:\s*([0-9.]+)\s*$", s)
        if m:
            patch = m.group(1)
    wf_digest = None
    m = re.search(r"image:\s*python@sha256:([0-9a-f]{64})", wf_text)
    if m:
        wf_digest = "sha256:" + m.group(1)
    installs_lock = bool(re.search(
        r"^RUN\s+pip\s+install\s+.*--require-hashes\s+-r\s+"
        r"requirements\.lock", docker, re.M))
    lock_ok = bool(lock)
    reqs = 0
    # blocks: a requirement starts at a non-space line (pip-compile 7
    # writes no blank line between pins)
    for block in re.split(r"\n(?=\S)", lock):
        head = block.split(" #", 1)[0].strip()
        if not head or head.startswith("#"):
            continue
        if ">=" in head:
            lock_ok = False
        if "==" in head.split("\\", 1)[0]:
            reqs += 1
            if "--hash=sha256:" not in block:
                lock_ok = False
    lock_ok = lock_ok and reqs > 0
    expected = {
        "dockerfile_digest_named": digest is not None,
        "workflow_container_same_digest": (wf_digest is not None and
                                           wf_digest == digest),
        "lock_installed_with_require_hashes": installs_lock,
        "lock_lines_pinned_with_hashes": lock_ok,
        "patch": patch,
    }
    facts = dict(expected)
    ok = all(v is True for k, v in expected.items() if k != "patch") \
        and patch == PINNED_PATCH
    return {
        "verdict": "ACCEPT" if ok else "REFUSE",
        "gate_version": None,
        "transform": None,
        "segment": None,
        "check": "python_pin",
        "vector_id": "pin/interpreter/pinned-image-digest",
        "input": {"files": ["Dockerfile",
                            ".github/workflows/catalogue-examples.yml",
                            "requirements.lock"]},
        "expected": expected,
        "actual": facts,
        "source": {
            "citation": "QUALITY_GATE.md @ 43953ae8, §2.5 line 132 and "
                        "§4.1 line 196",
            "url": "docs/research/QUALITY_GATE.md@43953ae8",
            "quote": "pin the interpreter patch and the dependency "
                     "hashes; generate pins on that interpreter; fail "
                     "if the pin was written on another … the image is "
                     "pinned to the 3.13 patch mechacut.studio runs "
                     "(… the digest is the pin, the tag 3.13-slim is "
                     "not). Dependency versions are hashes, not >= "
                     "ranges.",
            "opened_on": "2026-12-13",
            "silent_on": ["the patch VALUE itself — fixed by the "
                          "production build record on #650 "
                          "(comment 7666705811): 3.13.18; the spec "
                          "text's 3.13.12 probe is contradicted by "
                          "that record (discrepancy reported in the "
                          "PR)",
                          "the digest bytes — registry/build-record "
                          "answer, not a source sentence"],
        },
        "reason_code": "pinned_tree" if ok else "pin_broken",
        "reason_human": ("ACCEPT python_pin: Dockerfile names "
                         "%s@%s, the workflow container names the same "
                         "digest, the lock installs with "
                         "--require-hashes, every lock line is == "
                         "with sha256 hashes, the patch comment says "
                         "%s." % ("python", str(digest), PINNED_PATCH)
                         if ok else
                         "REFUSE python_pin: %r" % (expected,)),
    }


PINNED_PATCH = "3.13.18"


def run(caller=live_caller, root=ROOT, out_path=None):
    """Judge every vector. Returns (verdict_bytes, exit_code).
    Raises GateError before writing anything on a gate fault.

    Computation order (Klicky's ruling of 2026-12-13 on question
    7673759840): every gate fault the base run() raises on a tree
    still happens — with the same GateError — BEFORE any fault this
    lot adds, so the two base loops (segments, then properties) run
    first. Writing order stays the one instructions §6 fixes: the
    lot-6 block is assembled between the oracle lines and the
    property lines after all computations. Computing order and
    writing order are deliberately different things."""
    routes = route_table()
    gv = gate_version(root)
    any_refuse = False
    frozen_by_transform = {}   # transform -> [(vector_id, verdict)]

    # ============ base loop 1: the segments (oracle) lines
    oracle_lines = []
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
            frozen_by_transform.setdefault(
                vector["transform"], []).append(
                    (vector["vector_id"], verdict["verdict"]))
            oracle_lines.append(serialize(verdict))

    # ============ base loop 2: the property lines (unchanged body)
    prop_lines = []
    for _path, segment, vectors in load_properties():
        for vector in vectors:
            name = vector["transform"]
            if name not in routes:
                raise GateError("unknown transform %r in %s"
                                % (name, vector["vector_id"]))
            route_path, route_segment = routes[name]
            if route_segment != segment:
                raise GateError(
                    "segment mismatch: property file says %r, "
                    "routing.TABLE says %r for %s"
                    % (segment, route_segment, vector["vector_id"]))
            checks = vector["check"]
            if isinstance(checks, str):
                checks = [checks]
            if "seed" in vector:          # fuzz vector: expand
                for (i, _kind, (inp, rel, q)) in fuzz_inputs(vector):
                    stem = "%s#%04d" % (vector["vector_id"], i)
                    status, _ = caller(route_path, inp)
                    for chk in checks:
                        if chk == "property_status":
                            v = dict(vector, input=inp, vector_id=stem,
                                     expected={"allowed_statuses":
                                               [200, 400]})
                            line = judge_property_status(v, segment,
                                                         status)
                        else:
                            v = dict(vector, input=inp, vector_id=stem,
                                     expected={"relation": rel,
                                               "bound": vector["bound"],
                                               "quantity":
                                                   vector["quantity"],
                                               "quantity_value": q})
                            line = judge_property_deadline(v, segment,
                                                           status)
                        line["gate_version"] = gv
                        if line["verdict"] == "REFUSE":
                            any_refuse = True
                        prop_lines.append(serialize(line))
            else:                         # seed vector: its own input
                status, _ = caller(route_path, vector["input"])
                for chk in checks:
                    if chk == "property_status":
                        line = judge_property_status(vector, segment,
                                                     status)
                    elif chk == "property_deadline":
                        line = judge_property_deadline(vector, segment,
                                                       status)
                    else:
                        raise GateError("unknown property check %r in %s"
                                        % (chk, vector["vector_id"]))
                    line["gate_version"] = gv
                    if line["verdict"] == "REFUSE":
                        any_refuse = True
                    prop_lines.append(serialize(line))

    # ============ lot-6 computations (every fault here is new, hence
    # runs only after every base fault above has been raised)
    check_frozen_inputs()

    pair_lines = []
    for _path, segment, vectors in load_pairs():
        for vector in vectors:
            name = vector["transform"]
            if name not in routes:
                raise GateError("unknown transform %r in %s"
                                % (name, vector["vector_id"]))
            route_path, route_segment = routes[name]
            if route_segment != segment:
                raise GateError(
                    "segment mismatch: pair file says %r, "
                    "routing.TABLE says %r for %s"
                    % (segment, route_segment, vector["vector_id"]))
            status, body = caller(route_path, vector["input"])
            verdict = judge_verdict(vector, segment, status, body)
            verdict["gate_version"] = gv
            if verdict["verdict"] == "REFUSE":
                any_refuse = True
            frozen_by_transform.setdefault(
                vector["transform"], []).append(
                    (vector["vector_id"], verdict["verdict"]))
            pair_lines.append(serialize(verdict))

    fix_lines = []
    for _path, segment, vectors in load_intake():
        for vector in vectors:
            name = vector["transform"]
            if name not in routes:
                raise GateError("unknown transform %r in %s"
                                % (name, vector["vector_id"]))
            route_path, route_segment = routes[name]
            if route_segment != segment:
                raise GateError(
                    "segment mismatch: intake file says %r, "
                    "routing.TABLE says %r for %s"
                    % (segment, route_segment, vector["vector_id"]))
            status, body = caller(route_path, vector["input"])
            verdict = judge_verdict(vector, segment, status, body)
            verdict["gate_version"] = gv
            if verdict["verdict"] == "REFUSE":
                any_refuse = True
            fix_lines.append(serialize(verdict))

    rec_lines = []
    for line in judge_recipe_lines(derive_recipe_map(root),
                                   frozen_by_transform, gv):
        if line["verdict"] == "REFUSE":
            any_refuse = True
        rec_lines.append(serialize(line))

    # ============ written order: instructions §6
    lines = oracle_lines + pair_lines + fix_lines + rec_lines \
        + prop_lines
    pin = python_pin_line(root)
    pin["gate_version"] = gv
    if pin["verdict"] == "REFUSE":
        any_refuse = True
    lines.append(serialize(pin))
    data = b"".join(line + b"\n" for line in lines)
    if out_path is not None:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
    return data, (1 if any_refuse else 0)


# ============================================ lot 6: the commit path rule
# Spec §4.5 mechanism 5 line 360: intake commits land "only under
# docs/proposals/ and kit files, never under docs/gate/ or .github/.
# A server-side check of the commit path list is part of the gate."
# The rule is pure and its result NEVER enters a verdict file: the
# path list depends on the event, the verdict bytes on the tree
# (§4.1). CI feeds it the changed paths of a pull request (§9).

def commit_path_rule(paths):
    """Return (ok, naming). Fails exactly when the list mixes a path
    under docs/proposals/ with a path under docs/gate/ or .github/."""
    proposals = [p for p in paths if p.startswith("docs/proposals/")]
    locked = [p for p in paths
              if p.startswith("docs/gate/") or p.startswith(".github/")]
    if proposals and locked:
        return False, ("intake commits land only under docs/proposals/ "
                       "and kit files; this list mixes %s with %s"
                       % (proposals[0], locked[0]))
    return True, "no docs/proposals/ path shares this change with a " \
                 "docs/gate/ or .github/ path"


def main_cli(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--check-paths" in argv:
        path = argv[argv.index("--check-paths") + 1]
        try:
            with open(path, encoding="utf-8") as fh:
                paths = [ln.strip() for ln in fh if ln.strip()]
        except OSError as exc:
            sys.stderr.write("cannot read path list: %s\n" % exc)
            return 2
        ok, naming = commit_path_rule(paths)
        sys.stdout.write(("PATH-RULE PASS: " if ok
                          else "PATH-RULE FAIL: ") + naming + "\n")
        return 0 if ok else 1
    if "--out" not in argv:
        sys.stderr.write("usage: gate.py --out PATH | --check-paths FILE\n")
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
