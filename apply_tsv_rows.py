#!/usr/bin/env python3
"""Apply chantier3_rows.tsv to SOURCES_TABLE.tsv (run from the repo root, on b4afec2).
37 rows are replaced in place (same position); the 3 prior-price rows
(money_bogo, money_discount, recipe_soldes2) are kept and each gets a second row
right after it.  Expected result: 267 lines, sha256 c08fdb0d57a024dacc2c68e7210cf4e52b7c976fb4623c67ef2765d55c274a18"""
import hashlib
SECOND = {"money_bogo", "money_discount", "recipe_soldes2"}
new = [l.rstrip("\n") for l in open("chantier3_rows.tsv", encoding="utf-8") if l.strip()]
assert len(new) == 40 and all(len(l.split("\t")) == 15 for l in new)
by = {}
for l in new:
    by.setdefault(l.split("\t")[0], []).append(l)
base = [l.rstrip("\n") for l in open("SOURCES_TABLE.tsv", encoding="utf-8")]
out, seen = [], set()
for l in base:
    n = l.split("\t")[0]
    if n in by and n in SECOND:
        out.append(l); out.append(by[n][0]); seen.add(n)
    elif n in by:
        assert len(by[n]) == 1, n
        out.append(by[n][0]); seen.add(n)
    else:
        out.append(l)
assert seen == set(by), set(by) - seen
data = "\n".join(out) + "\n"
open("SOURCES_TABLE.tsv", "w", encoding="utf-8").write(data)
print(len(out), "lines", hashlib.sha256(data.encode()).hexdigest())
