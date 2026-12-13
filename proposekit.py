"""proposekit — bundle 87. La porte du SKILL-NETWORK, en sept grammes fermés.

Un agent propose un CONTRAT (jamais du code) ; le juge le route contre
l'existant et rend un verdict nommé. Rien n'est stocké ici : le blob est
pour git, le banc décide, l'humain publie. Les seuils sont dans la réponse,
jamais cachés sous un silence.
"""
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
    if not isinstance(examples, list) or not 1 <= len(examples) <= 10:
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

    import routing
    exact = _norm(name)
    dupes = [n for n, p, pk, pu, tg in routing.TABLE if _norm(n) == exact]
    hits = routing.route((purpose + " " + (why or "")).strip(), top=5)
    suspects = [h for h in hits
                if h["score"] >= SUSPECT_MIN_SCORE
                and len(h["matched"]) >= SUSPECT_MIN_MATCHED]

    checks = {"name_grammar": True, "purpose_grammar": True,
              "examples_count": len(examples),
              "suspect_min_score": SUSPECT_MIN_SCORE,
              "suspect_min_matched": SUSPECT_MIN_MATCHED}
    matches = dupes + [h["tool"] for h in suspects]
    matches_detail = [{"tool": h["tool"], "score": h["score"],
                       "matched": h["matched"]} for h in suspects[:3]]

    if dupes:
        verdict = "DUPLICATE-OF"
    elif suspects:
        verdict = "SUSPECT-DUPLICATE"
    else:
        verdict = "ELIGIBLE"

    # lot 6 §5.1: DUPLICATE-OF is answered as today, byte for byte,
    # without consulting the gate. On the other two paths the gate
    # speaks first: ELIGIBLE and SUSPECT-DUPLICATE both hand out a
    # commit-ready blob, and spec §5 item 6 (line 396) forbids
    # ELIGIBLE — or an unbacked commit-ready blob — without a gate
    # ACCEPT on every example (spec §2.6 line 142).
    gate_obj = None
    if verdict != "DUPLICATE-OF":
        gate_obj, accepted = _gate_assess(examples, name)
        if not accepted:
            verdict = GATE_REFUSE

    blob = {"name": name, "purpose": purpose,
            "examples": examples,
            "why": why or "", "source": source or "",
            "as_of": as_of or None,
            "undated": not as_of,
            "base_account": (acct or {}).get("account")}
    out = {"verdict": verdict,
           "matches": matches_detail or
           [{"tool": d, "score": None, "matched": ["exact-name"]}
            for d in dupes],
           "checks": checks,
           "thresholds": {"suspect_min_score": SUSPECT_MIN_SCORE,
                          "suspect_min_matched": SUSPECT_MIN_MATCHED},
           "blob": blob,
           "monetizable": acct is not None,
           "accountability": (
               "the Base account is the proposer's own; mechacut never "
               "custodies it and takes no responsibility for a "
               "well-formed but wrong address — a contract pays or it "
               "does not, it never guesses" if acct else
               "no account given: the contract is network-eligible but "
               "not monetizable — provide base_account (EIP-55 on Base) "
               "and re-propose"),
           "next_steps": [
               "commit the blob verbatim as docs/proposals/%s.json in "
               "github.com/Davincc77/mechacut" % name,
               "the bench replays its examples against any existing "
               "candidate; golds stay hand-traced — an accepted proposal "
               "ships as a bundle or is refused by name",
               "money follows admission, never causes it",
                "to make this contract payable: re-propose with base_account — a checksummed Base address of YOURS; a human-held key is never asked for and never stored" ],
           "stored": False}
    if verdict == "DUPLICATE-OF":
        out["blob"] = None
        out["next_steps"] = ["live with the existing tool: %s — a "
                             "duplicate proposal is not punished, it is "
                             "answered; divergent duplicates, though, "
                             "publish their diff to the bench" % dupes[0]]
    if gate_obj is not None:
        # lot 6 §5.2: the gate result rides on every response that
        # consulted the gate; every existing key keeps its value.
        out["gate"] = gate_obj
    if verdict == GATE_REFUSE and gate_obj is not None:
        # §5.1: no commit-ready blob on a refusal; §5.5: never 500.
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
                "never SUSPECT-DUPLICATE, never a 500)",
                "an example is backed only when it quotes a frozen "
                "vector exactly from docs/gate/segments/ or "
                "docs/gate/pairs/ (spec §4 line 190)."]
    return out
