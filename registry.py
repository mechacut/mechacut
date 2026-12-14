"""registry — bundle 90; chantier 5 lot 5.2. Le registre public des
propositions d'outils, et l'écrivain opt-in des récépissés.

Doctrine : le registre vit dans GIT (docs/proposals/registry.jsonl,
append-only), pas dans une base. La PORTE (/api/v1/agent/propose) lit
et n'écrit jamais : stored:false sur chaque chemin, rien sous /app.
Depuis le lot 5.2, un CHEMIN SÉPARÉ, /proposals/store, peut stocker un
récépissé : il juge avec la porte (lecture seule, une fois), puis ouvre
un pull request qui AJOUTE un seul fichier sous
docs/proposals/store/<name>--<record sha>.json — jamais registry.jsonl,
jamais master, jamais une autre arborescence (check de chemins serveur
avant tout réseau). Le banc humain reste seul à commiter la ligne de
registre et la ligne VERDICTS.md : un récépissé stocké n'est jamais une
admission. Les compteurs du cap quotidien gardent l'IP en mémoire
uniquement, jusqu'à minuit UTC, jamais sur disque. Les états sont un
vocabulaire fermé : proposed | en-banc | accepted | shipped | refuse.
Les dates sont DITES par les lignes (arrival) ; l'horloge serveur n'est
lue qu'ici, à l'arrivée d'un store, une fois par requête.
"""
import base64
import hashlib
import json
import os
import re
import threading
from pathlib import Path

REGISTRY_PATH = Path(__file__).resolve().parent / \
    "docs" / "proposals" / "registry.jsonl"
STATUSES = ("proposed", "en-banc", "accepted", "shipped", "refuse")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,39}$")


def load():
    if not REGISTRY_PATH.exists():
        return []
    out = []
    for line in REGISTRY_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        if not _NAME_RE.match(e.get("name", "")):
            raise ValueError("registry_corrupt: bad name %r" % e.get("name"))
        if e.get("status") not in STATUSES:
            raise ValueError("registry_corrupt: status %r outside %s"
                             % (e.get("status"), "|".join(STATUSES)))
        if not _DATE_RE.match(str(e.get("arrival", ""))):
            raise ValueError("registry_corrupt: arrival must be YYYY-MM-DD")
        out.append(e)
    return out


def query(name=None, status=None, latest=None):
    if latest is not None:
        if isinstance(latest, bool) or not isinstance(latest, int) \
                or not 1 <= latest <= 100:
            raise ValueError("latest_grammar: integer 1..100 (window of "
                             "ARRIVALS, newest last)")
    if status is not None and status not in STATUSES:
        raise ValueError("status_grammar: %r outside proposed|en-banc|"
                         "accepted|shipped|refuse" % status)
    if name is not None and not _NAME_RE.match(name):
        raise ValueError("name_grammar: %r is not a tool name" % name)
    all_ = load()
    total = len(all_)
    entries = all_
    if name:
        entries = [e for e in entries if e["name"] == name]
        verdict = "FOUND" if entries else "NOT-IN-REGISTRY"
    elif status:
        entries = [e for e in entries if e["status"] == status]
        verdict = "FILTERED"
    elif latest is not None:
        entries = entries[-latest:]
        verdict = "LATEST"
    else:
        verdict = "LISTED"
    counts = {"shown": len(entries), "total": total}
    if not (name or status or latest):
        st = {s: 0 for s in STATUSES}
        for e in entries:
            st[e["status"]] += 1
        counts["status"] = st
    return {"verdict": verdict, "entries": entries, "counts": counts,
            "registry": "docs/proposals/registry.jsonl",
            "statuses": list(STATUSES)}


# --------------------------------------------------------------------------
# Chantier 5 lot 5.2 — the proposal store. A separate, opt-in WRITER:
# it judges with the door (read-only, once) and opens one pull request
# that adds one file under docs/proposals/store/. The door never calls
# this; nothing here writes locally; the token is read at call time from
# the environment and sent only in the Authorization header.
# --------------------------------------------------------------------------

GITHUB_API = "https://api.github.com"     # the only host (§3.4)
STORE_REPO = "mechacut/mechacut"
STORE_BASE = "master"
BRANCH_PREFIX = "proposals/"
RECORD_DIR = "docs/proposals/store/"      # a subdir: top level is for
#                                           reviewed blobs (VERDICTS.md)
RECORD_SCHEMA = 1
TOKEN_ENV = "MECHACUT_PROPOSAL_TOKEN"
IP_DAY_CAP = 20
DAY_TOTAL_CAP = 200
_API_VERSION = "2022-11-28"
_TIMEOUT_TOTAL = 10.0                     # fixed timeouts (§3.4)
_TIMEOUT_CONNECT = 5.0

_store_lock = threading.Lock()
_store_today = None
_store_ip = {}
_store_total = 0


def canon_bytes(proposal: dict) -> bytes:
    """Deterministic identity of the proposal AS RECEIVED: sorted keys,
    compact separators, ensure_ascii=False. Same proposal, same path,
    forever."""
    return json.dumps(proposal, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def record_path(name: str, body_sha: str) -> str:
    return RECORD_DIR + name + "--" + body_sha + ".json"


def check_paths(paths, existing=()):
    """§3.3, pure and network-free: decide on the final path list.
    Returns a named violation or None."""
    if not isinstance(paths, list) or len(paths) != 1:
        return "path_check:single-file-only"
    p = paths[0]
    if (not isinstance(p, str) or not p or p.startswith("/")
            or "\\" in p or "\x00" in p):
        return "path_check:not-a-plain-relative-path"
    parts = p.split("/")
    if any(x in ("", ".") for x in parts):
        return "path_check:empty-or-dot-segment"
    if ".." in parts:
        return "path_check:dot-dot"
    norm = "/".join(x for x in parts if x != ".")
    if not norm.startswith(RECORD_DIR):
        return "path_check:outside-" + RECORD_DIR.rstrip("/")
    if norm in ("docs/gate", ".github") or norm.startswith(
            ("docs/gate/", ".github/")):
        return "path_check:gate-or-workflow-path"
    if norm == "docs/proposals/registry.jsonl":
        return "path_check:registry-never"
    if norm in set(existing):
        return "path_check:exists-on-base"
    return None


def _record_of(proposal, judged, today):
    body_sha = hashlib.sha256(canon_bytes(proposal)).hexdigest()
    rec = {
        "schema": RECORD_SCHEMA,
        "status": "proposed",
        "arrival": today,
        "proposal": {
            "name": proposal["name"],
            "purpose": proposal["purpose"],
            "examples": proposal["examples"],
            "why": proposal.get("why", ""),
            "source": proposal.get("source", ""),
            "as_of": proposal.get("as_of", ""),
            "base_account": proposal.get("base_account", ""),
        },
        "judgement": {k: judged[k] for k in sorted(judged)
                      if k in ("verdict", "checks", "thresholds",
                               "matches", "differences", "gate",
                               "blob", "sha256", "next_steps")},
        "record_sha256": body_sha,
        "path": record_path(proposal["name"], body_sha),
    }
    data = (json.dumps(rec, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False) + "\n").encode("utf-8")
    return rec, data, body_sha


def _reserve(ip, today):
    """Atomically reserve a slot for today. Returns None on success or a
    named refusal; a released slot never counts."""
    global _store_today, _store_ip, _store_total
    with _store_lock:
        if _store_today != today:
            _store_today = today
            _store_ip = {}
            _store_total = 0
        if _store_total >= DAY_TOTAL_CAP:
            return "daily_limit_global"
        if _store_ip.get(ip, 0) >= IP_DAY_CAP:
            return "daily_limit_ip"
        _store_ip[ip] = _store_ip.get(ip, 0) + 1
        _store_total += 1
        return None


def _release(ip):
    global _store_total
    with _store_lock:
        if _store_ip.get(ip, 0) > 0:
            _store_ip[ip] -= 1
            _store_total -= 1


def _as_of_ok(value):
    return value in ("", None) or bool(_DATE_RE.match(str(value)))


def _headers(token):
    return {"Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": _API_VERSION}


def store_proposal(proposal, judged, ip, today, client=None):
    """The whole writer. `client` is an httpx-compatible object (tests
    inject a recording mock). Returns (answer, http_status); it never
    raises to the caller and never writes locally."""
    if not _as_of_ok(proposal.get("as_of", "")):
        return ({"stored": False, "error": "store_as_of_grammar",
                 "expected": "as_of empty or YYYY-MM-DD for storage"},
                400)
    verdict = judged.get("verdict")
    if verdict != "ELIGIBLE":
        return ({"stored": False, "reason": "not_eligible",
                 "verdict": verdict}, 200)
    token = os.environ.get(TOKEN_ENV, "")
    if not token:
        return ({"stored": False, "error": "store_unavailable"}, 503)
    rec, data, body_sha = _record_of(proposal, judged, today)
    path = rec["path"]
    bad = check_paths([path])
    if bad:
        return ({"stored": False, "error": bad}, 400)
    limit = _reserve(ip, today)
    if limit:
        return ({"stored": False, "error": limit,
                 "limit": IP_DAY_CAP if limit == "daily_limit_ip"
                 else DAY_TOTAL_CAP}, 429)
    own = client is None
    if own:
        import httpx
        client = httpx.Client(
            base_url=GITHUB_API, headers=_headers(token),
            timeout=httpx.Timeout(_TIMEOUT_TOTAL,
                                  connect=_TIMEOUT_CONNECT),
            follow_redirects=False)
    api = "/repos/" + STORE_REPO
    try:
        try:
            r = client.get(api + "/commits/" + STORE_BASE)
            head = r.json()["sha"] if r.status_code == 200 else None
            if head is None:
                return ({"stored": False,
                         "error": "store_write_failed"}, 502)
            r = client.get(api + "/contents/" + path,
                           params={"ref": head})
            if r.status_code == 200:
                _release(ip)
                pr = client.get(api + "/pulls", params={
                    "head": BRANCH_PREFIX.strip("/") + ":"
                    + BRANCH_PREFIX + body_sha, "state": "all"})
                found = None
                if pr.status_code == 200 and pr.json():
                    found = {"number": pr.json()[0]["number"],
                             "url": pr.json()[0]["html_url"]}
                return ({"stored": True, "reason": "already_stored",
                         "record": {"path": path, "sha256": body_sha,
                                    "arrival": today,
                                    "schema": RECORD_SCHEMA},
                         "pull_request": found}, 200)
            if r.status_code != 404:
                return ({"stored": False,
                         "error": "store_write_failed"}, 502)
            branch = BRANCH_PREFIX + body_sha
            ref = "refs/heads/" + branch
            r = client.post(api + "/git/refs",
                            json={"ref": ref, "sha": head})
            if r.status_code not in (201, 422):
                return ({"stored": False,
                         "error": "store_write_failed"}, 502)
            msg = ("registry record: " + rec["proposal"]["name"] + " "
                   + body_sha + " " + today + " ELIGIBLE")
            r = client.put(api + "/contents/" + path, json={
                "branch": branch,
                "message": msg,
                "content": base64.b64encode(data).decode("ascii")})
            if r.status_code == 409:
                _release(ip)
                return ({"stored": True, "reason": "already_stored",
                         "record": {"path": path, "sha256": body_sha,
                                    "arrival": today,
                                    "schema": RECORD_SCHEMA},
                         "pull_request": None}, 200)
            if r.status_code != 201:
                return ({"stored": False,
                         "error": "store_write_failed"}, 502)
            title = "proposal record: " + rec["proposal"]["name"]
            body = "\n".join([
                "Chantier 5 lot 5.2 receipt, appended by "
                "/proposals/store. A receipt, never an admission: "
                "the bench adds the registry row and the VERDICTS.md "
                "row in its own pull request.",
                "",
                "- record: `" + path + "`",
                "- record sha256: `" + body_sha + "`",
                "- arrival: " + today + " (UTC calendar day)",
                "- door verdict: ELIGIBLE",
                "- gate_version: `" + str(
                    (judged.get("gate") or {}).get("gate_version")) + "`",
                "- schema: " + str(RECORD_SCHEMA),
            ])
            r = client.post(api + "/pulls", json={
                "title": title, "head": branch, "base": STORE_BASE,
                "body": body})
            if r.status_code == 422:
                pr = client.get(api + "/pulls", params={
                    "head": BRANCH_PREFIX.strip("/") + ":" + branch,
                    "state": "open"})
                if pr.status_code == 200 and pr.json():
                    found = {"number": pr.json()[0]["number"],
                             "url": pr.json()[0]["html_url"]}
                    return ({"stored": True, "record": {
                        "path": path, "sha256": body_sha,
                        "arrival": today, "schema": RECORD_SCHEMA},
                        "pull_request": found, "branch": branch}, 200)
                return ({"stored": False,
                         "error": "store_write_failed"}, 502)
            if r.status_code != 201:
                return ({"stored": False,
                         "error": "store_write_failed"}, 502)
            return ({"stored": True, "record": {
                "path": path, "sha256": body_sha, "arrival": today,
                "schema": RECORD_SCHEMA},
                "pull_request": {"number": r.json()["number"],
                                 "url": r.json()["html_url"]},
                "branch": branch}, 200)
        except Exception:
            # any transport-level failure is a named error, never a 500
            # and never a claim of storage
            return ({"stored": False,
                     "error": "store_write_failed"}, 502)
    finally:
        if own:
            client.close()
