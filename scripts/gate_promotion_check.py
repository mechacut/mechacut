"""Lot 7 — the promotion check.

Decides, from the canary's own result file and the CI verdict file of
the SAME tree, whether a deploy may be promoted. It promotes nothing,
deploys nothing and calls no platform (§6): it prints `promote`, or
`do not promote` followed by the numbered conditions that failed, and
exits 0 or 1.

Conditions (all four must hold):
  1  the canary run exited 0;
  2  the SHA-256 of the canary verdict file equals the SHA-256 of the
     CI verdict file of the same tree — both recomputed here from the
     bytes, not trusted from the result file;
  3  the gate hash recomputed inside the image equals the baked gate
     hash the image carries;
  4  the gate hash recomputed inside the image equals the
     `gate_version` the CI verdict lines carry.

Purity (§0 rule 6): no clock, no environment read for a decision, no
random source, no network. A missing or unreadable input file is a
named `do not promote`, never an ignored error.

Usage:
    python3 scripts/gate_promotion_check.py RESULT_JSON CI_VERDICT \
        CANARY_VERDICT
[choice, lot 7 instructions §3 — place: under scripts/, CODEOWNERS
protected, outside the hashed set.]
"""
import hashlib
import json
import sys
from pathlib import Path


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv):
    if len(argv) != 4:
        sys.stderr.write("usage: gate_promotion_check.py RESULT_JSON "
                         "CI_VERDICT CANARY_VERDICT\n")
        return 1
    result, failed = _load_result(argv[1])
    if result is None:
        print("do not promote: canary-result-unreadable (%s)" % failed)
        return 1
    ci_sha = _ci_sha(argv[2])
    canary_sha = _canary_sha(argv[3], result)
    ci_gv = _ci_gate_version(argv[2])
    if ci_sha is None:
        _note(failed, "ci-verdict-unreadable")
    if ci_gv is None:
        _note(failed, "ci-verdict-gate-version-unreadable")
    if canary_sha is None:
        _note(failed, "canary-verdict-missing")

    if result.get("runner_exit") != 0:
        _note(failed, "condition-1")
    if not (ci_sha and canary_sha and ci_sha == canary_sha):
        _note(failed, "condition-2")
    if not (result.get("gate_hash_recomputed")
            and result.get("gate_hash_baked")
            and result["gate_hash_recomputed"]
            == result["gate_hash_baked"]):
        _note(failed, "condition-3")
    if not (result.get("gate_hash_recomputed") and ci_gv
            and result["gate_hash_recomputed"] == ci_gv):
        _note(failed, "condition-4")

    if failed:
        print("do not promote: %s" % " ".join(failed))
        return 1
    print("promote")
    return 0


def _load_result(path):
    """Returns (dict, failed_list). Unreadable or malformed result is
    a do-not-promote, never a crash that a caller might swallow."""
    failed = []
    try:
        obj = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(obj, dict):
            raise ValueError("not an object")
        return obj, failed
    except Exception as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)


def _canary_sha(path, result):
    """Recompute the canary verdict hash from the file handed to the
    check, and cross-check it against the hash the canary reported.
    A disagreement between the two is itself a do-not-promote
    (§6: a verdict that cannot be read is never ignored)."""
    reported = result.get("verdict_sha256")
    if reported is None:
        return None
    try:
        if sha256_file(path) != reported:
            return None
        return reported
    except Exception:
        return None


def _ci_sha(path):
    try:
        return sha256_file(path)
    except Exception:
        return None


def _ci_gate_version(path):
    """The gate_version the CI verdict lines carry: field of the
    first line (§6 condition 4 — the file's own claim, read from the
    bytes, not from a note)."""
    try:
        raw = Path(path).read_bytes().splitlines()[0]
        return json.loads(raw.decode("utf-8"))["gate_version"]
    except Exception:
        return None


def _note(failed, name):
    if name not in failed:
        failed.append(name)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
