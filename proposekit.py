"""proposekit — bundle 87 + chantier 5 lot 5.1. La porte du SKILL-NETWORK,
jugée en exécutant.

Un agent propose un CONTRAT (jamais du code) ; le juge route contre
l'existant ET exécute chaque exemple sur chaque candidat executable (in
process, TOOL_RUN, jamais HTTP, jamais le limiter, jamais le réseau).
DUPLICATE-OF seulement si un candidat reproduit CHAQUE exemple (§4.5) ;
sinon le record des différences dit qui a répondu quoi (§4.6) ; la gate
du chantier 4 reste le dernier mot avant ELIGIBLE (§4.7, inchangée).
Zero exemple ou expected tous vides -> NEEDS_EXAMPLES, 200, sans gate ni
exécution (§4.1). Rien n'est stocké : `stored` reste false sur chaque
chemin. Les seuils sont dans la réponse, jamais cachés sous un silence.
"""
import copy
import hashlib
import json
import re

SUSPECT_MIN_SCORE = 8
SUSPECT_MIN_MATCHED = 2
NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,39}$")


class ProposeError(ValueError):
    pass


GATE_REFUSE = "GATE-REFUSE"  # lot 6 §5.1: the verdict token that names
#                              a gate refusal — never HTTP 500 (§5.5)
NEEDS_EXAMPLES = "NEEDS_EXAMPLES"  # lot 5.1 §4.1: nothing executable was
#                                   # offered; a 200 that says the rule,
#                                   # not a 400 that hides it

# §4.2 [choice]: candidates that are NEVER executed, with the evidence for
# each. Recursion and the recipe forbidden pair mirror main.py; the
# network set is the static transitive closure of the TOOL_RUN handlers
# over httpx/socket leaves (auditor.py:206, rates.py:67 — payments.py:293
# is the x402 middleware, reachable from no TOOL_RUN handler). The
# delivery note repeats the chain and §6.6 proves it with the network
# denied.
NEVER_EXECUTORS = {
    "agent_propose": "recursion_guard",           # the door itself
    "batch": "recipe_forbidden",                  # main.py:7504
    "pipeline": "recipe_forbidden",               # main.py:7504
    "integrity_verify": "network_tool",           # main.run_verify->auditor.py:206
    "money_rates": "network_tool",                # main.run_rates->rates.money_rates->rates.py:67
}


def _gate_module():
    """Lot 6 [choice §5.4]: load scripts/gate.py by its file path in the
    repository tree, at call time, not as a module name — the runner is
    not a product module and test_image_modules keeps it out of the
    image. Absent or unreadable: None, the door fails closed (§5.5)."""
    try:
        import os
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "scripts", "gate.py")
        import importlib.util
        spec = importlib.util.spec_from_file_location("mechacut_gate",
                                                      path)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def _gate_assess(examples, name):
    """Run the frozen intake judge and answer the door's two facts:
    (gate_object, all_accepted). Unavailable or unreadable gate files
    answer (unavailable, False) — never an exception (§5.5)."""
    mod = _gate_module()
    if mod is None:
        return ({"available": False, "gate_version": None, "lines": []},
                False)
    try:
        gv = mod.gate_version(mod.ROOT)
        lines = mod.intake_judge(examples, name)
        for line in lines:
            line["gate_version"] = gv
    except Exception:
        return ({"available": False, "gate_version": None, "lines": []},
                False)
    return ({"available": True, "gate_version": gv, "lines": lines},
            all(l["verdict"] == "ACCEPT" for l in lines))


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _canon(obj):
    """The canonical serialization of gate.py:249-256, applied here to
    tool bodies and agreement: sorted keys, compact separators,
    ensure_ascii=False. Duplicated on purpose — the gate file is
    frozen (§1.5) and never imports the door."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def _tool_body(v):
    """Unwrap a TOOL_RUN result the way run_batch does (main.py:7507):
    success is a dict body; the error is a JSONResponse whose body bytes
    carry the named 400 payload."""
    raw = getattr(v, "body", None)
    if isinstance(raw, (bytes, bytearray)):
        try:
            return json.loads(raw.decode("utf-8")), True
        except Exception:
            return {"unparsed_error_body": True}, True
    return v, False


def _exec_example(runner, example):
    """Run one example through one candidate's TOOL_RUN function.
    Never raises; never returns a 500 to the door (§4.3)."""
    ex_in = example.get("input")
    ex_ex = example.get("expected") or {}
    try:
        out, err = runner(copy.deepcopy(ex_in))
    except Exception as e:  # noqa: BLE001 — §4.3 names the class, the
        #                    # door survives, the item is recorded dead
        return {"reproduced": False,
                "error_token": "tool_exception:%s" % type(e).__name__,
                "disagreements": [{"key": k, "expected": v,
                                   "observed": None}
                                  for k, v in ex_ex.items()],
                "body_sha256": None}
    if err is not None:
        ebody, _ = _tool_body(err)
        errs = (ebody.get("errors") or [{}]) if isinstance(ebody, dict) \
            else [{}]
        first = errs[0] if errs else {}
        token = "tool_error:%s:%s" % (ebody.get("error", "unspecified")
                                      if isinstance(ebody, dict)
                                      else "unspecified",
                                      first.get("field", "?"))
        return {"reproduced": False, "error_token": token,
                "disagreements": [{"key": k, "expected": v,
                                   "observed": None}
                                  for k, v in ex_ex.items()],
                "body_sha256": hashlib.sha256(_canon(ebody)).hexdigest()}
    body, was_resp = _tool_body(out)
    if not isinstance(body, dict):
        body = {"_non_object_body": True}
    disagreements = []
    for k, v in ex_ex.items():
        # true is not 1, 1 is not 1.0 — the canonical bytes decide,
        # exactly as the gate's _expected_agrees does (gate.py:303-314).
        if k not in body or _canon(body[k]) != _canon(v):
            disagreements.append({"key": k, "expected": v,
                                  "observed": body.get(k)})
    return {"reproduced": not disagreements,
            "error_token": None,
            "disagreements": disagreements,
            "body_sha256": hashlib.sha256(_canon(body)).hexdigest()}


def _candidates(name, purpose, why):
    """§4.2: exact normalized-name rows first (the trigger today keeps
    its shape), then router suspects with today's thresholds in router
    order, without repeats."""
    import routing
    exact = _norm(name)
    dupes = [n for n, p, pk, pu, tg in routing.TABLE if _norm(n) == exact]
    hits = routing.route((purpose + " " + (why or "")).strip(), top=5)
    suspects = [h for h in hits
                if h["score"] >= SUSPECT_MIN_SCORE
                and len(h["matched"]) >= SUSPECT_MIN_MATCHED]
    cand, seen = [], set()
    for d in dupes:
        if _norm(d) not in seen:
            seen.add(_norm(d))
            cand.append({"tool": d, "score": None,
                         "matched": ["exact-name"]})
    for h in suspects:
        if _norm(h["tool"]) not in seen:
            seen.add(_norm(h["tool"]))
            cand.append({"tool": h["tool"], "score": h["score"],
                         "matched": h["matched"]})
    return cand


def propose(name, purpose, why, examples, source,
              as_of, base_account=None):
    if not NAME_RE.match(name or ""):
        raise ProposeError(
            "bad_name: %r — grammar %s "
            "(lowercase snake_case, 3..40)" % (name, NAME_RE.pattern))
    if not isinstance(purpose, str) or not 20 <= len(purpose) <= 140:
        raise ProposeError("purpose_grammar: purpose must be a single "
                           "factual sentence of 20..140 characters — it "
                           "becomes the catalogue card and the router's "
                           "prey")
    if not isinstance(examples, list) or len(examples) > 10:
        raise ProposeError("examples_grammar: 1..10 traced examples, each "
                           "{input: object, expected: object} — golds "
                           "before code, always")
    for i, ex in enumerate(examples):
        if not isinstance(ex, dict) or not isinstance(ex.get("input"), dict) \
                or not isinstance(ex.get("expected"), dict):
            raise ProposeError("examples_grammar: example %d needs both "
                               "input and expected as objects" % i)
    if len(why or "") > 300:
        raise ProposeError("why_grammar: why is a pain quote, 300 "
                           "characters max")
    if len(source or "") > 200:
        raise ProposeError("source_grammar: source is one URL, 200 max")

    acct = None
    if base_account is not None and str(base_account).strip():
        import eth
        try:
            chk = eth.eth_address(str(base_account))
        except eth.EthError as e:
            raise ProposeError(
                "base_account_grammar: %s — the account is where a "
                "future split would go; we verify the EIP-55 checksum "
                "format, and we take NO responsibility for a wrong but "
                "well-formed address — that is the proposer's" % e)
        if not chk["valid_eip55"]:
            raise ProposeError(
                "base_account_grammar: checksum invalid — expected %r "
                "(mixed-case EIP-55; all-lowercase is accepted as the "
                "network-style variant)" % chk["checksummed"])
        acct = {"account": chk["checksummed"],
                "chain": "base", "asset": "USDC",
                "verified": "format EIP-55 (not custody, not solvency)"}

    # §4.1: nothing executable — zero examples, or every expected an
    # empty object. A 200 that says the rule; no candidate is routed,
    # no tool executed, the gate never consulted.
    checks = {"name_grammar": True, "purpose_grammar": True,
              "examples_count": len(examples),
              "suspect_min_score": SUSPECT_MIN_SCORE,
              "suspect_min_matched": SUSPECT_MIN_MATCHED}
    thresholds = {"suspect_min_score": SUSPECT_MIN_SCORE,
                  "suspect_min_matched": SUSPECT_MIN_MATCHED}
    accountability = (
        "the Base account is the proposer's own; mechacut never "
        "custodies it and takes no responsibility for a "
        "well-formed but wrong address — a contract pays or it "
        "does not, it never guesses" if acct else
        "no account given: the contract is network-eligible but "
        "not monetizable — provide base_account (EIP-55 on Base) "
        "and re-propose")
    executable = [ex for ex in examples if ex["expected"]]
    if not executable:
        return {"verdict": NEEDS_EXAMPLES,
                "matches": [],
                "checks": checks,
                "thresholds": thresholds,
                "blob": None,
                "monetizable": acct is not None,
                "accountability": accountability,
                "next_steps": [
                    "not executable: 1..10 examples {input, expected}, "
                    "each expected a non-empty object, hand-traced from "
                    "a primary source; the gate accepts only what a "
                    "frozen vector backs exactly (spec §4 line 190, "
                    "chantier 5 §4.1)"],
                "stored": False}

    cand = _candidates(name, purpose, why)
    base_out = {"matches": [{"tool": c["tool"], "score": c["score"],
                             "matched": c["matched"]} for c in cand],
                "checks": checks,
                "thresholds": thresholds}  # type: dict

    # §4.3: execute every example on every executable candidate,
    # in-process through TOOL_RUN — the way run_batch already does.
    try:
        import main as _main
        tool_run = getattr(_main, "TOOL_RUN", {})
    except Exception:
        tool_run = {}
    records = []
    reproducers = []
    for c in cand:
        never = NEVER_EXECUTORS.get(c["tool"])
        runner = tool_run.get(c["tool"])
        if never:
            reason = never
        elif runner is None:
            reason = "no_tool_run_entry"
        else:
            reason = None
        ex_records = []
        if reason is None:
            for i, ex in enumerate(examples):
                if not ex["expected"]:
                    ex_records.append({"example_index": i,
                                       "executed": False,
                                       "reason": "empty_expected",
                                       "reproduced": False,
                                       "disagreements": [],
                                       "error_token": None,
                                       "body_sha256": None})
                    continue
                r = _exec_example(runner, ex)
                r.update({"example_index": i, "executed": True})
                ex_records.append(r)
        else:
            for i, ex in enumerate(examples):
                ex_records.append({"example_index": i,
                                   "executed": False,
                                   "reason": reason,
                                   "reproduced": False,
                                   "disagreements": [],
                                   "error_token": None,
                                   "body_sha256": None})
        all_reproduced = all(r["reproduced"] for r in ex_records
                             if r.get("executed") and
                             examples[r["example_index"]]["expected"]) \
            and any(r.get("executed") for r in ex_records)
        rec = {"tool": c["tool"], "score": c["score"],
               "matched": c["matched"], "examples": ex_records,
               "reproduces_all": all_reproduced}
        if c["score"] is None:
            rec["name_in_catalogue"] = True
        records.append(rec)
        if all_reproduced:
            reproducers.append(rec)

    if reproducers:
        # §4.5: DUPLICATE-OF iff one executable candidate reproduced
        # every example. The gate is not consulted; no blob.
        names = ", ".join(r["tool"] for r in reproducers)
        out = {"verdict": "DUPLICATE-OF",
               "matches": [{"tool": r["tool"], "score": r["score"],
                            "matched": r["matched"],
                            "agreement": [
                                {"example_index": x["example_index"],
                                 "reproduced": True}
                                for x in r["examples"]]}
                           for r in reproducers],
               "checks": checks,
               "thresholds": thresholds,
               "blob": None,
               "monetizable": acct is not None,
               "accountability": accountability,
               "next_steps": [
                   "live with the existing tool: %s — a duplicate "
                   "proposal is not punished, it is answered; divergent "
                   "duplicates, though, publish their diff to the bench"
                   % names],
               "stored": False}
        return out

    # §4.6: the difference record; every response after execution that
    # is not DUPLICATE-OF carries it.
    if not records:
        differences = {"note": "no existing tool was triggered",
                       "candidates": []}
    else:
        differences = {"candidates": records}
    out = dict(base_out)
    out["verdict"] = None  # decided below
    out["blob"] = {"name": name, "purpose": purpose,
                   "examples": examples,
                   "why": why or "", "source": source or "",
                   "as_of": as_of or None,
                   "undated": not as_of,
                   "base_account": (acct or {}).get("account")}
    out["monetizable"] = acct is not None
    out["accountability"] = accountability
    out["next_steps"] = [
        "commit the blob verbatim as docs/proposals/%s.json in "
        "github.com/Davincc77/mechacut" % name,
        "the bench replays its examples against any existing "
        "candidate; golds stay hand-traced — an accepted proposal "
        "ships as a bundle or is refused by name",
        "money follows admission, never causes it",
        "to make this contract payable: re-propose with base_account — "
        "a checksummed Base address of YOURS; a human-held key is never "
        "asked for and never stored"]
    out["stored"] = False
    out["differences"] = differences

    # §4.7: the gate stays the last word before ELIGIBLE, exactly as
    # lot 6 — unchanged loading, unchanged fail-closed.
    gate_obj, accepted = _gate_assess(examples, name)
    out["gate"] = gate_obj
    if not accepted:
        out["verdict"] = GATE_REFUSE
        out["blob"] = None
        if gate_obj["available"]:
            naming = "; ".join("%s: %s (%s)"
                               % (l["vector_id"], l["reason_code"],
                                  l["check"])
                               for l in gate_obj["lines"]
                               if l["verdict"] != "ACCEPT")
            out["next_steps"] = [
                "the gate refused this proposal — " + naming,
                "an example is backed only when it quotes a frozen "
                "vector exactly: the same input and the same expected, "
                "byte for byte on the canonical serialization, from "
                "docs/gate/segments/ or docs/gate/pairs/. A handler "
                "output, a previous pin and master bytes are never a "
                "source (spec §4 line 190)."]
        else:
            out["next_steps"] = [
                "the gate is unavailable — the runner or its frozen "
                "files cannot be read, so nothing can be admitted "
                "against it; the door fails closed (never ELIGIBLE, "
                "never a 500)",
                "an example is backed only when it quotes a frozen "
                "vector exactly from docs/gate/segments/ or "
                "docs/gate/pairs/ (spec §4 line 190)."]
    else:
        out["verdict"] = "ELIGIBLE"
    return out
