"""Rejeu offline des HTTP 400 `mecha_scientific_calc` du pilot Run 5.

Lit un JSONL de payloads (une ligne = {"args": {...}, "msg": "..."}, tel
qu'extrait de `pilot5/mechacut-status.jsonl` de la branche
`pilot-run5-reasoning200-artifacts` du dépôt bench) et rejoue chaque
`args` contre `mecha_scientific.mechacalculator` dans CE processus —
chemin réel du moteur (garde de ressources + child spawn tué au mur
d'horloge, EVAL_TIMEOUT_S intact). Aucune estimation : chaque ligne de
sortie est une exécution réelle.

Usage :
    python3 scripts/replay_run5_400.py --payloads run5-400.jsonl \
        --out replay-before.jsonl [--only BUCKET] [--workers N]

Sortie : un JSONL {i, status: "ok"|"err", kind|code, message[:240]}
+ table de catégories sur stdout. `--only` filtre sur un sous-ensemble
(i-liste séparée par des virgules) pour re-confirmer un lot précis.
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from collections import Counter
from concurrent.futures import ThreadPoolExecutor


def _one(rec):
    import mecha_scientific as MS
    a = rec["args"]
    try:
        out = MS.mechacalculator(expr=a.get("expr"),
                                 decimal_places=a.get("decimal_places", 20),
                                 complex_mode=bool(a.get("complex_mode")))
    except Exception as e:  # moteur ne doit jamais lever — capture dure
        return {"i": rec["i"], "status": "crash",
                "code": type(e).__name__, "message": str(e)[:240]}
    if isinstance(out, dict) and out.get("error"):
        return {"i": rec["i"], "status": "err", "code": out.get("error"),
                "message": str(out.get("message", ""))[:240]}
    return {"i": rec["i"], "status": "ok",
            "kind": out.get("kind") if isinstance(out, dict) else "?",
            "message": json.dumps(out, ensure_ascii=False)[:240]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payloads", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default=None,
                    help="indices séparés par des virgules")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    recs = [json.loads(l) for l in open(a.payloads, encoding="utf-8")]
    if a.only:
        keep = {int(x) for x in a.only.split(",")}
        recs = [r for r in recs if r["i"] in keep]
    cnt = Counter()
    with open(a.out, "w", encoding="utf-8") as f:
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            for r in ex.map(_one, recs):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush()
                cnt[r["status"] if r["status"] != "err" else
                    "err:" + str(r.get("code"))] += 1
                print("done %d/%d" % (len(cnt), len(recs)), end="\r",
                      file=sys.stderr)
    print()
    for k, v in cnt.most_common():
        print("%-28s %4d" % (k, v))


if __name__ == "__main__":
    main()
