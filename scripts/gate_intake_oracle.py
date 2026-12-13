#!/usr/bin/env python3
"""gate_intake_oracle — the second green for lot 6 (instructions §10).

Independent recomputation, by design:
  * the ISBN-13 check digit is recomputed with this file's own
    arithmetic from the quoted rule (ISBN Users' Manual 7th ed.,
    Appendix 1 A1.1: alternate weights 1 and 3; check = 10 minus the
    remainder of the weighted sum over 10, 0 when that difference is
    10; equivalently the full 13 digits' weighted sum is divisible
    by 10 when valid);
  * the door fixtures are re-judged with this file's own matching
    against the frozen source files;
  * the recipe-to-brick map is derived with a plain-text scan
    (regex over main.py), deliberately NOT the runner's syntax-tree
    walk;
  * the lot-6 block of the runner's verdict file is checked for
    completeness and the order of instructions §6.

It imports none of scripts/gate.py, scripts/gate_version_check.py,
scripts/gate_dates_oracle.py, scripts/gate_numbers_oracle.py,
scripts/gate_property_replay.py. It calls no handler, opens no
socket, reads no clock, no environment, no random source. Exit 0
only when everything agrees; a disagreement prints its id and exits
non-zero.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BANNED_IMPORTS = ("scripts/gate.py", "scripts/gate_version_check.py",
                  "scripts/gate_dates_oracle.py",
                  "scripts/gate_numbers_oracle.py",
                  "scripts/gate_property_replay.py")


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def isbn_valid(value, scheme):
    """Own arithmetic, from the quoted rule; only the scheme this pair
    uses (isbn13, the ISO 2108 thirteen-digit form)."""
    if scheme != "isbn13":
        return None
    body = re.sub(r"[^0-9Xx]", "", value)
    if len(body) != 13 or not body[:12].isdigit() or \
            body[12] not in "0123456789":
        return False
    total = 0
    for i in range(13):
        weight = 1 if i % 2 == 0 else 3
        total += int(body[i]) * weight
    return total % 10 == 0


def load_frozen():
    """[(segment, vector)] for docs/gate/segments/ and docs/gate/pairs/
    in filename order — this file's own loader."""
    out = []
    for sub in ("segments", "pairs"):
        d = ROOT / "docs" / "gate" / sub
        for p in sorted(d.glob("*.json"), key=lambda x: x.name):
            doc = json.loads(p.read_text(encoding="utf-8"))
            for v in doc["vectors"]:
                out.append((doc["segment"], v))
    return out


def judge_example(example, frozen):
    """This file's own matching: the example is backed only by a frozen
    vector with the byte-identical canonical input AND the byte-
    identical canonical expected (extra or missing keys disagree;
    true is not 1). Returns (verdict, check, reason_code, segment,
    vector_id)."""
    ci = canon(example["input"])
    ce = canon(example.get("expected"))
    for segment, v in frozen:
        if canon(v["input"]) == ci:
            if canon(v["expected"]) == ce:
                return ("ACCEPT", v["check"], "matches_source",
                        segment, v["vector_id"])
            return ("REFUSE", v["check"], v["reason_code"],
                    segment, v["vector_id"])
    return ("REFUSE", "pin_source",
            "no_source_vector_backs_the_example", None, None)


def derive_recipes_text():
    """Plain-text derivation (not the runner's AST walk): scan main.py
    lines; a route block starts at an @-decorator carrying the path
    and runs until the next top-level def/call block; every
    identifier followed by '(' inside the block that names a
    module-level function is an edge; TOOL_RUN lines map names."""
    src = (ROOT / "main.py").read_text(encoding="utf-8").splitlines()
    top_def = {}
    for i, ln in enumerate(src):
        m = re.match(r"def (\w+)\(", ln)
        if m:
            top_def[m.group(1)] = i
    # module-level defs only: line starts at column 0 (def at indent 0)
    run_of = {}
    name_of = {}
    in_tool_run = False
    for i, ln in enumerate(src):
        if re.match(r"TOOL_RUN\s*=\s*\{", ln):
            in_tool_run = True
            continue
        if in_tool_run:
            if ln.startswith("}"):
                in_tool_run = False
                continue
            m = re.match(r'\s*"(\w+)":\s*(\w+)\s*,?\s*$', ln)
            if m:
                run_of[m.group(1)] = m.group(2)
                name_of.setdefault(m.group(2), []).append(m.group(1))
    # recipe name -> path via routing.TABLE text (routing.py is data
    # here, read as text: "name", "/path" pairs in order)
    rt = (ROOT / "routing.py").read_text(encoding="utf-8")
    pairs = re.findall(r'\(\s*"((?:recipe_)?\w+)"\s*,\s*"(/api/[^"]+)"',
                       rt)
    path_of = dict(pairs)

    def block(name):
        start = top_def[name]
        j = start + 1
        while j < len(src) and not re.match(r"(def |class |@|[A-Z_]+\s*=)",
                                            src[j]):
            j += 1
        return "\n".join(src[start:j])

    def closure(seed):
        seen, stack = {seed}, [seed]
        while stack:
            f = stack.pop()
            for m in re.finditer(r"\b(\w+)\(", block(f)):
                n = m.group(1)
                if n in top_def and n not in seen:
                    seen.add(n)
                    stack.append(n)
        return seen

    out = []
    for name, path in pairs:
        if not name.startswith("recipe_"):
            continue
        handler = run_of.get(name)
        if handler is None:
            # the catalogue key maps to itself for the six wrapper
            # recipes; find the def whose decorator carries the path
            handler = None
            for cand, i in top_def.items():
                prev = src[i - 1] if i else ""
                if path in prev or any(
                        path in src[k]
                        for k in range(max(0, i - 3), i)):
                    handler = cand
                    break
        if handler is None:
            out.append((name, None))
            continue
        reach = closure(handler)
        bricks = set()
        for f in reach:
            for key in name_of.get(f, []):
                if not key.startswith("recipe_"):
                    bricks.add(key)
        out.append((name, sorted(bricks)))
    return out


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: gate_intake_oracle.py VERDICT.jsonl\n")
        return 2
    lines = [json.loads(l) for l in
             open(argv[1], encoding="utf-8").read().splitlines()]
    bad = []

    frozen = load_frozen()

    # ---- 1. the pair vectors: own arithmetic, agree with expected
    #         and with A's pair lines.
    pair_lines = [l for l in lines
                  if l["check"] in ("segment_accept", "segment_reject")]
    pair_vectors = [v for _s, v in frozen
                    if v["check"] in ("segment_accept", "segment_reject")]
    if len(pair_lines) != 2 or len(pair_vectors) != 2:
        bad.append("checks/pair-count")
    for v in pair_vectors:
        own = isbn_valid(v["input"]["value"], v["input"].get("scheme"))
        want = v["expected"]["checksum_valid"]
        if own is not want:
            bad.append(v["vector_id"] + ":own-arithmetic")
        line = next((l for l in pair_lines
                     if l["vector_id"] == v["vector_id"]), None)
        if line is None or line["verdict"] != "ACCEPT" or \
                line["actual"].get("checksum_valid") != want:
            bad.append((v["vector_id"], "pair-line"))
    # pair lines must sit right after the 154 oracle lines
    idx = [i for i, l in enumerate(lines)
           if l["check"] in ("segment_accept", "segment_reject")]
    if idx[:2] != [154, 155]:
        bad.append("checks/pair-position")

    # ---- 2. re-judge each door fixture's examples with own matching.
    fixtures = []
    d = ROOT / "docs" / "gate" / "intake"
    for p in sorted(d.glob("*.json"), key=lambda x: x.name):
        doc = json.loads(p.read_text(encoding="utf-8"))
        fixtures.extend((doc["segment"], v) for v in doc["vectors"])
    for i, (segment, v) in enumerate(fixtures):
        line = next((l for l in lines
                     if l["vector_id"] == v["vector_id"]), None)
        if line is None or line["check"] != "pin_source":
            bad.append(v["vector_id"] + ":fixture-line-missing")
            continue
        judged = [judge_example(ex, frozen) for ex in
                  v["input"]["examples"]]
        all_accept = all(j[0] == "ACCEPT" for j in judged)
        if all_accept:
            # the door may answer ELIGIBLE or SUSPECT-DUPLICATE, both
            # named by A's expected verdict; a refusal token on a
            # backed proposal is a disagreement.
            if line["verdict"] != "ACCEPT":
                bad.append(v["vector_id"] + ":B-accept-A-refuse")
            elif line["actual"].get("verdict") == "GATE-REFUSE":
                bad.append(v["vector_id"] + ":door-refused-backed")
        else:
            if line["verdict"] != "ACCEPT":
                bad.append(v["vector_id"] + ":A-line-not-accept")
            if line["actual"].get("verdict") != "GATE-REFUSE":
                bad.append(v["vector_id"] + ":door-not-refused")
            # A's line is ACCEPT only when its actual agrees with the
            # fixture expected; check the refusing reason codes agree:
            for ex, j in zip(v["input"]["examples"], judged):
                if j[0] == "REFUSE" and j[2] != "matches_source":
                    inside = next(
                        (l for l in line["actual"].get("gate", {})
                         .get("lines", [])
                         if l.get("input") == ex["input"]), None)
                    if inside is None or \
                            inside.get("reason_code") != j[2]:
                        bad.append("%s:reason-code-%s"
                                   % (v["vector_id"], j[2]))

    # ---- 3. the recipe map, derived by this file's own method.
    a_recipes = [l for l in lines
                 if l["check"] == "pin_source"
                 and l["vector_id"].endswith("/bricks")]
    derived = derive_recipes_text()
    if len(derived) != 16 or len(a_recipes) != 16:
        bad.append("recipes/count:%d/%d" % (len(derived), len(a_recipes)))
    frozen_by_transform = {}
    for l in lines:
        if l["check"] in ("oracle_vector", "segment_accept",
                          "segment_reject"):
            frozen_by_transform.setdefault(l["transform"], []).append(
                l["verdict"])
    for (name, bricks), line in zip(derived, a_recipes):
        if name != line["transform"]:
            bad.append("recipes/order:%s" % name)
            continue
        if bricks is None:
            bad.append("recipes/dynamic-dispatch:%s" % name)
            continue
        if bricks != line["input"]["bricks"]:
            bad.append("recipes/bricks:%s %s vs %s"
                       % (name, bricks, line["input"]["bricks"]))
            continue
        refusing = any("REFUSE" in frozen_by_transform.get(b, [])
                       for b in bricks)
        want = "REFUSE" if refusing else "ACCEPT"
        if line["verdict"] != want:
            bad.append("recipes/verdict:%s" % name)

    # ---- 4. the lot-6 block is complete and in §6 order: 154 oracle,
    #         2 pairs, 2 fixtures, 16 recipes, then property lines,
    #         python_pin last.
    order = [l["check"] for l in lines]
    if set(order[:154]) != {"oracle_vector"} or \
            order[154:156] != ["segment_accept", "segment_reject"] or \
            order[156:158] != ["pin_source", "pin_source"] or \
            set(order[158:174]) != {"pin_source"} or \
            set(order[174:-1]) != {"property_status",
                                   "property_deadline"} or \
            order[-1] != "python_pin":
        bad.append("block/order")

    if bad:
        for b in bad:
            print("B-DIFF", b)
        return 1
    print("B: 2 pairs, 2 fixtures, 16 recipes, 0 disagreements")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
