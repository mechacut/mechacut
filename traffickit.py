"""traffickit — bundle 162_hermes.

Compteur de decouverte AGENTS de la porte. Ce qu'il stocke : par jour
(UTC) et par CLASSE declaree (curl, python, node, go, browser,
verifier, no-ua, other) le nombre de requetes, plus par SURFACE
(site, manifest, route, mcp, api, pay, autre). C'est tout.

Ce qu'il ne stocke pas : aucune IP, aucun string User-Agent brut,
aucun identifiant visiteur, aucun chemin individuel. La classe est un
mot du vocabulaire ferme ; le chemin n'est conserve que sous forme de
surface. Pas de sel necessaire — il n'y a rien a saler : le compteur
ne connait personne.

Limites dites : classe = UA DECLAREE (un agent qui se dit navigateur
est compte navigateur ; c'est le prix d'un compteur sans fingerprint,
et le fingerprint serait exactement la donnee qu'on refuse). Les
requetes ratees (429/404) comptent aussi : une visite ratee est une
visite.

Persistance : si TRAFFIC_FILE est monte (volume), l'etat survit aux
redeploys et l'historique date depuis le premier jour ; sinon le
fichier vit dans le conteneur et la redemarration remet a zero — le
champ « stored » le dit, sans simulation.
"""
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone

CLASSES = ("curl", "wget", "python", "node", "go", "java", "browser",
           "verifier", "cli", "no-ua", "other")

_UA_PATTERNS = (
    (re.compile(r"mechacut-verify", re.I), "verifier"),
    (re.compile(r"^curl/|^libcurl", re.I), "curl"),
    (re.compile(r"^wget/", re.I), "wget"),
    (re.compile(r"python-requests|python-httpx|aiohttp|httpx/\d|urllib",
                re.I), "python"),
    (re.compile(r"node-fetch|axios|undici|\bnode\b", re.I), "node"),
    (re.compile(r"go-http-client|^go$", re.I), "go"),
    (re.compile(r"okhttp|java/", re.I), "java"),
    (re.compile(r"Mozilla/5\.0 .*(Gecko|Safari|Edg|OPR)", re.I), "browser"),
    (re.compile(r"^(gh|aws-cli|terraform|httpie|postmanruntime)",
                re.I), "cli"),
)


def classify(ua):
    if not ua:
        return "no-ua"
    for rx, cls in _UA_PATTERNS:
        if rx.search(ua):
            return cls
    return "other"


# surface : le chemin n'est conserve QUE projete en l'une de ces cinq
# mots. Toute autre requete (scan, favicon, sonde) tombe dans « autre ».
_SURFACES = ("site", "manifest", "route", "mcp", "api", "pay", "autre")


def surface_of(path):
    if path in ("/", "/index.html"):
        return "site"
    if path.startswith("/SKILL") or path.startswith("/tools") \
            or path.startswith("/agent/") or path == "/llms.txt":
        return "manifest"
    if path.startswith("/route"):
        return "route"
    if path in ("/mcp", "/mcp/full"):
        return "mcp"
    if path.startswith("/api/v1/"):
        return "api"
    if path.startswith("/x402") or path.startswith("/pay"):
        return "pay"
    return "autre"


class Counter:
    def __init__(self, path=None):
        self.path = path
        self.lock = threading.Lock()
        self.days = {}
        self._since_flush = 0
        self.stored = False
        if path:
            try:
                with open(path, encoding="utf-8") as f:
                    raw = json.load(f)
                days = raw.get("days", {})
                if isinstance(days, dict) and len(days) <= 366:
                    self.days = {k: v for k, v in days.items()
                                 if re.match(r"^\d{4}-\d{2}-\d{2}$", k)}
                    self.stored = True
            except FileNotFoundError:
                self.stored = os.path.isdir(os.path.dirname(path) or ".")
            except Exception:
                pass

    def record(self, ua, path):
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        cls = classify(ua)
        surf = surface_of(path)
        with self.lock:
            b = self.days.setdefault(day, {"classes": {}, "surfaces": {}})
            b["classes"][cls] = b["classes"].get(cls, 0) + 1
            b["surfaces"][surf] = b["surfaces"].get(surf, 0) + 1
            if len(self.days) > 366:
                for k in sorted(self.days)[:-366]:
                    del self.days[k]
            self._since_flush += 1
            if self.stored and self._since_flush >= 10:
                self._since_flush = 0
                self._flush()

    def _flush(self):
        if not self.path:
            return
        payload = json.dumps({"version": 1, "days": self.days},
                             separators=(",", ":"))
        d = os.path.dirname(self.path) or "."
        fd, tmp = tempfile.mkstemp(dir=d)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(payload)
            os.replace(tmp, self.path)
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass

    def snapshot(self, days=90):
        with self.lock:
            keep = sorted(self.days)[-days:]
            return {"stored": self.stored,
                    "days": {k: self.days[k] for k in keep},
                    "note": ("requests per day by DECLARED UA class and "
                             "surface — no ip, no user-agent, no visitor "
                             "id of any kind; a class lie lands in the "
                             "wrong bucket, which is the price of not "
                             "fingerprinting; failed (429/404) requests "
                             "count — a refused visit is a visit")}


COUNTER = Counter(os.environ.get("TRAFFIC_FILE") or None)
