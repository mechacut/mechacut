"""Lot 7 — the canary program.

Runs the reviewed runner INSIDE the production image, over the files
that live in the image at the same relative paths (/app), and writes:

  <outdir>/verdict.jsonl   the runner's verdict bytes (the whole
                           439-line file, §5 [choice]: oracle, pairs,
                           fixtures, recipes, property, python_pin)
  <outdir>/result.json     what the canary measured: runner exit,
                           SHA-256 of the verdict file, the gate hash
                           recomputed from the image's files, the
                           baked gate hash read from the image.

Purity (§0 rule 6): no clock, no environment read for a decision, no
random source, no network beyond the image itself — this program runs
inside that image. It never falls back to files outside the image:
whatever is missing here is reported, and the run fails closed.

Usage (inside the image, cwd = the image's /app):
    python3 scripts/gate_canary.py OUTDIR
Exit code mirrors the runner's: 0 all-accept, 1 a refusal, 2 a gate
fault (including a missing file the runner needs).
[choice, lot 7 instructions §5 — names and place: this program lives
under scripts/, beside the runner, protected by CODEOWNERS, outside
the hashed set.]
"""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(".").resolve()


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: gate_canary.py OUTDIR\n")
        return 2
    outdir = Path(argv[1])
    outdir.mkdir(parents=True, exist_ok=True)
    verdict_path = outdir / "verdict.jsonl"
    result_path = outdir / "result.json"

    # Import the runner the image carries, from the image. sys.path is
    # anchored to THIS file's directory: if scripts/gate.py is absent
    # from the image, the import fails and the canary fails closed —
    # no checkout fallback exists (§5).
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    result = {"verdict_path": str(verdict_path)}
    try:
        import gate  # noqa: E402  (the runner inside this image)
    except Exception as exc:                       # missing/broken
        result["runner_exit"] = 2
        result["runner_error"] = "%s: %s" % (type(exc).__name__, exc)
        result["verdict_sha256"] = None
        result["lines"] = None
        result["gate_hash_recomputed"] = None
        result["gate_hash_baked"] = _read_baked()
        result_path.write_text(_dump(result), encoding="utf-8")
        sys.stderr.write("canary: no runner inside the image: %s\n" % exc)
        return 2

    exit_code = 2
    try:
        # the runner prints the verdict bytes to stdout as well; the
        # canary keeps only the file, so the print is swallowed here.
        sink = os.devnull
        real = sys.stdout
        sys.stdout = open(sink, "w")
        try:
            _data, exit_code = gate.run(caller=gate.live_caller,
                                        root=ROOT,
                                        out_path=verdict_path)
        finally:
            sys.stdout.close()
            sys.stdout = real
    except gate.GateError as exc:
        result["runner_exit"] = 2
        result["runner_error"] = str(exc)
    except Exception as exc:
        result["runner_exit"] = 2
        result["runner_error"] = "%s: %s" % (type(exc).__name__, exc)

    result["runner_exit"] = exit_code
    result["verdict_sha256"] = (sha256_file(verdict_path)
                                if verdict_path.is_file() else None)
    result["lines"] = (len(verdict_path.read_bytes().splitlines())
                       if verdict_path.is_file() else None)
    try:
        result["gate_hash_recomputed"] = gate.gate_version(ROOT)
        # §11.7: a hashed-set file missing from the image must be
        # REPORTED by the canary, not silently shrunk into a shorter
        # verdict — the count is part of the result, measured here.
        result["hashed_file_count"] = len(
            [p for p in gate._versioned_files(ROOT) if p.is_file()])
    except Exception as exc:
        result["gate_hash_recomputed"] = None
        result["gate_hash_error"] = "%s: %s" % (type(exc).__name__,
                                                exc)
    result["gate_hash_baked"] = _read_baked()
    result_path.write_text(_dump(result), encoding="utf-8")
    sys.stdout.write("canary: exit=%s verdict_sha256=%s lines=%s "
                     "recomputed=%s baked=%s\n"
                     % (result["runner_exit"],
                        result["verdict_sha256"],
                        result["lines"],
                        result["gate_hash_recomputed"],
                        result["gate_hash_baked"]))
    return exit_code


def _read_baked():
    """The baked gate hash the build wrote beside the app (§4). An
    unreadable baked file is reported as None, never guessed."""
    try:
        return (ROOT / "gate_baked_version").read_text(
            encoding="utf-8").strip()
    except Exception:
        return None


def _dump(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
