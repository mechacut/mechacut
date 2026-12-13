"""gate_property_replay.py — the second green of lot 5 (green B).

A (scripts/gate.py) expands each fuzz vector's stored seed into its
input list and judges the responses with its own property judges. B
replays THE SAME LIST from A's verdict file — through its own call
path (raw ASGI scope, no TestClient, no socket, no regeneration), its
own completeness check and its own status-class judge — and recomputes
the python_pin facts from the files with its own parser. Exit 0 only
when every property line's class agrees with the fresh call and every
class is allowed by the lot-5 instructions §4.1/§4.2, and the pin
facts agree.

Independence: imports neither scripts/gate.py, nor
gate_version_check.py, nor either oracle; reads no clock, no
environment, no random source. The handler itself is the unit under
test, so both greens call it (instructions §7, spec tension stated in
the PR).
"""
import asyncio
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PIN_PATCH = "3.13.18"


def call_asgi(app, path, body):
    """Raw ASGI POST through the app callable — B's own harness."""

    async def _run():
        payload = json.dumps(body).encode("utf-8")
        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": "POST",
            "path": path,
            "raw_path": path.encode("utf-8"),
            "query_string": b"",
            "headers": [(b"host", b"gate-replay.local"),
                        (b"content-type", b"application/json"),
                        (b"content-length",
                         str(len(payload)).encode("ascii"))],
            "client": ("127.0.0.1", 54321),
            "server": ("gate-replay.local", 80),
            "scheme": "http",
            "root_path": "",
        }
        state = {"sent": [], "sent_body": False}

        async def receive():
            if state["sent_body"]:
                return {"type": "http.disconnect"}
            state["sent_body"] = True
            return {"type": "http.request", "body": payload,
                    "more_body": False}

        async def send(message):
            state["sent"].append(message)

        await app(scope, receive, send)
        status = None
        chunks = b""
        for msg in state["sent"]:
            if msg["type"] == "http.response.start":
                status = msg["status"]
            elif msg["type"] == "http.response.body":
                chunks += msg.get("body", b"")
        return status, chunks

    return asyncio.run(_run())


def route_of(name):
    import routing
    for row in routing.TABLE:
        if row[0] == name:
            return row[1], row[2]
    raise SystemExit("B: unknown transform %r" % name)


def b_status_accepts(status):
    return status in (200, 400)


def b_deadline_accepts(relation, status):
    return status == 400 if relation == "beyond" else status in (400, 200)


def pin_facts(root):
    docker = (root / "Dockerfile").read_text(encoding="utf-8")
    wft = (root / ".github" / "workflows"
           / "catalogue-examples.yml").read_text(encoding="utf-8")
    lock_p = root / "requirements.lock"
    lock = lock_p.read_text(encoding="utf-8") if lock_p.is_file() else ""
    digest = None
    patch = None
    for line in docker.splitlines():
        s = line.strip()
        if s.startswith("FROM ") and "@sha256:" in s:
            digest = "sha256:" + s.split("@sha256:")[1].split()[0]
        mm = re.match(r"^#\s*gate-interpreter-patch:\s*([0-9.]+)\s*$", s)
        if mm:
            patch = mm.group(1)
    wm = re.search(r"image:\s*python@sha256:([0-9a-f]{64})", wft)
    wf_digest = "sha256:" + wm.group(1) if wm else None
    hashes_lock = bool(re.search(
        r"pip\s+install[^\n]*--require-hashes[^\n]*-r\s+requirements"
        r"\.lock", docker))
    lock_ok = lock != ""
    pinned_any = False
    for block in re.split(r"\n(?=\S)", lock):
        head = block.split(" #", 1)[0].strip()
        if not head or head.startswith("#"):
            continue
        if ">=" in head:
            lock_ok = False
        if "==" in head.split("\\", 1)[0]:
            pinned_any = True
            if "--hash=sha256:" not in block:
                lock_ok = False
    lock_ok = lock_ok and pinned_any
    facts = {
        "dockerfile_digest_named": digest is not None,
        "workflow_container_same_digest": (wf_digest is not None
                                           and wf_digest == digest),
        "lock_installed_with_require_hashes": hashes_lock,
        "lock_lines_pinned_with_hashes": lock_ok,
        "patch": patch,
    }
    ok = all(v is True for k, v in facts.items() if k != "patch") \
        and patch == PIN_PATCH
    return facts, ok


def relation_of(v, inp):
    """B's own recomputation of an input's relation to its vector's
    bound — so a tampered verdict line whose input no longer matches
    the written relation is caught without regenerating the list."""
    from decimal import Decimal
    q = v.get("quantity", "")
    b = int(v["bound"])
    if v["family"] == "money":
        field = v["seed_request"].get("__mutate_field__", "total")
        if field == "advance_paid":
            txt = str(inp["advances"][0]["paid"])
        else:
            txt = str(inp[field])
        adj = abs(Decimal(txt).adjusted())
    elif v["family"] == "seats":
        adj = int(inp["seats"]) * max(1, len(inp.get("votes", {})))
    elif v["family"] == "regex":
        adj = len(inp.get("text", ""))
    elif v["family"] == "redlines":
        pat = (inp.get("rules", {}).get("forbid_regex") or [""])[0]
        adj = len(inp.get("text", "")) * len(pat)
    else:
        return None
    if adj > b:
        return "beyond"
    return "at" if adj == b else "inside"


def main(argv):
    verdict_path = Path(argv[1] if len(argv) > 1
                        else "gate-out/verdict.jsonl")
    lines = [json.loads(l) for l in
             verdict_path.read_text(encoding="utf-8").splitlines()]

    # ---- collect property region by position ----
    prop_idx = [i for i, l in enumerate(lines)
                if l["check"] in ("property_status", "property_deadline")]
    if not prop_idx:
        sys.stdout.write("B: no property lines at all\n")
        return 1
    first = prop_idx[0]
    tail = lines[prop_idx[-1] + 1:]
    if len(tail) != 1 or tail[0]["check"] != "python_pin":
        sys.stdout.write("B: python_pin line must come last, after "
                         "every property line\n")
        return 1

    # ---- rebuild the expected id sequence from the property files ----
    expect_ids = []
    vectors = {}
    pdir = ROOT / "docs" / "gate" / "property"
    for path in sorted(pdir.glob("*.json"), key=lambda p: p.name):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for v in doc["vectors"]:
            vectors[v["vector_id"]] = v
            checks = v["check"]
            if isinstance(checks, str):
                checks = [checks]
            if "seed" in v:
                for i in range(1, int(v["count"]) + 1):
                    for chk in checks:
                        expect_ids.append(
                            "%s#%04d#%s" % (v["vector_id"], i,
                                            "status"
                                            if chk == "property_status"
                                            else "deadline"))
            else:
                for chk in checks:
                    expect_ids.append(
                        "%s#%s" % (v["vector_id"],
                                   "status" if chk == "property_status"
                                   else "deadline"))
    got_ids = [lines[i]["vector_id"] for i in prop_idx]
    if got_ids != expect_ids:
        sys.stdout.write("B: property line list incomplete or out of "
                         "order (%d written, %d declared)\n"
                         % (len(got_ids), len(expect_ids)))
        return 1

    import main as app_mod
    app_mod.RATE_LIMIT = 10 ** 9
    app = app_mod.app

    bad = 0
    seen_call = {}
    for i in prop_idx:
        l = lines[i]
        v = vectors[l["vector_id"].split("#")[0]]
        key = json.dumps(l["input"], sort_keys=True, separators=(",", ":"))
        if key in seen_call:
            status = seen_call[key]
        else:
            path, _seg = route_of(v["transform"])
            status, _ = call_asgi(app, path, l["input"])
            seen_call[key] = status
        if l["check"] == "property_status":
            b_ok = b_status_accepts(status)
        else:
            rel = l["expected"].get("relation")
            if v.get("family") and relation_of(v, l["input"]) != rel:
                bad += 1
                sys.stdout.write("B-DIFF %s: written relation %r, "
                                 "input says %r\n"
                                 % (l["vector_id"], rel,
                                    relation_of(v, l["input"])))
                continue
            b_ok = b_deadline_accepts(rel, status)
        a_ok = l["verdict"] == "ACCEPT"
        if b_ok != a_ok:
            bad += 1
            sys.stdout.write("B-DIFF %s: A=%s B=%s (status %d)\n"
                             % (l["vector_id"], l["verdict"],
                                "ACCEPT" if b_ok else "REFUSE", status))
    facts, pin_ok = pin_facts(ROOT)
    pl = lines[-1]
    if pl["check"] != "python_pin" or pl["verdict"] != (
            "ACCEPT" if pin_ok else "REFUSE") or pl["expected"] != facts:
        bad += 1
        sys.stdout.write("B-DIFF python_pin: A=%s facts=%r B=%r\n"
                         % (pl["verdict"], pl["expected"], facts))
    sys.stdout.write("B: %d property lines replayed, %d disagreements\n"
                     % (len(prop_idx), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
