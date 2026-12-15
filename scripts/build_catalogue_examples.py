"""Capture one exact example per transform from the live handlers.

Writes docs/launch/examples.json. Results are the response body bytes
decoded as UTF-8. Nothing in the result text is typed by hand.
"""

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import main  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import catalogue_examples as cat  # noqa: E402
import routing  # noqa: E402

main.RATE_LIMIT = 10 ** 9
CLIENT = TestClient(main.app)
CORPUS = ROOT / "corpus"

# Case-sensitive on purpose: "nist" is inside "deterministic", and a
# French "en 2027" is not an EN standard. A citation counts only when
# this transform's own text contains it.
CITE = re.compile(
    r"\bRFC\s*\d+(?:\s*§\s*[\d.]+)?"
    r"|\bISO(?:/IEC)?\s+\d{3,}(?:[-:]\d+)?"
    r"|\bIEC\s+\d{3,}(?:[-:]\d+)?"
    r"|\bIEEE\s+\d+(?:\.\d+)?"
    r"|\bWCAG\s+[\d.]+"
    r"|\bNIST(?:\s+[A-Z0-9.\-]+)?"
    r"|\bSPDX\b"
    r"|\bEN\s+\d{5}(?:[-:]\d+)?"
    r"|\bDirective(?:\s+\(EU\))?\s+\d{4}/\d+"
    r"|\bEIP-\d+"
    r"|\bPEP\s+\d+"
    r"|(?:[Aa]rt(?:icle|\.)|[Aa]rticle)\s+[0-9IVX][0-9IVX.\-]*"
    r"|\bL\.\s*\d{3}-\d+"
    r"|\bL\d{3}-\d+"
    r"|§\s*\d+(?:\.\d+)*"
    r"|\bBGB\b"
    r"|\bFSIS\b"
    r"|\bUSDA\b"
    r"|\bCGPM\b"
    r"|\bCVSS:4\.0"
    r"|\b\d{3,5}\s*§\s*[\d.]+"
)

SOURCE_KEYS = {
    "source", "rule", "cite", "citation", "law", "rfc", "regulation",
    "formula", "standard", "statute", "spec",
}


def _walk_sources(obj, found, depth=0):
    if depth > 6 or len(found) > 4:
        return
    if isinstance(obj, dict):
        for key, val in obj.items():
            lk = str(key).lower()
            if isinstance(val, str) and val.strip() and (
                    lk in SOURCE_KEYS or lk.endswith(
                        ("_source", "_rule", "_cite", "_law"))):
                found.append(val.strip())
            else:
                _walk_sources(val, found, depth + 1)
    elif isinstance(obj, list):
        for item in obj[:12]:
            _walk_sources(item, found, depth + 1)


def _first_cite(text):
    if not text:
        return None
    found = list(CITE.finditer(text))
    if not found:
        return None
    return max(found, key=lambda m: len(m.group(0))).group(0).strip()


SKIP_CODE = {"routing.py", "main.py", "sayings.py", "payments.py",
              "catalogue_examples.py"}


def _index_code():
    """path -> (file, line, citation) from the kit that implements it.

    routing.py lists every path, so a citation nearest a path there
    belongs to a neighbour. Only a file other than the router, the
    HTTP shell, and the saying table counts, and only its own first
    citation.
    """
    by_path = {}
    for path in ROOT.glob("*.py"):
        if path.name in SKIP_CODE or path.name.startswith("test"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        first = None
        for i, line in enumerate(text.splitlines(), 1):
            m = CITE.search(line)
            if m and i <= 250:
                first = (i, m.group(0).strip())
                break
        if not first:
            continue
        pos = text.find('"/api/v1/')
        early = pos != -1 and text.count("\n", 0, pos) < 40
        for m in re.finditer(r'"(/api/v1/[^"]+)"', text):
            api = m.group(1)
            here = text.count("\n", 0, m.start())
            prev = by_path.get(api)
            # Prefer the file that names the path in its opening.
            rank = (0 if here < 40 else 1, here)
            if prev is None or rank < prev[0]:
                by_path[api] = (rank, path.name, first[0], first[1])
    return {api: (rec[1], rec[2], rec[3]) for api, rec in by_path.items()}


_SOURCES = None


def _sources_table():
    """transform name -> official source(s) named in SOURCES_TABLE.tsv."""
    global _SOURCES
    if _SOURCES is None:
        _SOURCES = {}
        with open(ROOT / "SOURCES_TABLE.tsv", encoding="utf-8",
                  newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                cite = (row.get("short_cite") or "").strip()
                if not cite:
                    continue
                cites = _SOURCES.setdefault(row["transform"], [])
                if cite not in cites:
                    cites.append(cite)
    return _SOURCES


def _source_for(name, path, purpose, description, payload, response_text):
    # The official source is the one SOURCES_TABLE.tsv names for this
    # transform. It is the catalogue's source of truth for every name.
    cites = _sources_table().get(name)
    if cites:
        return "; ".join(cites), "sources_table"
    cite = _first_cite(response_text or "")
    if cite:
        return cite, "response"
    for label, text in (("purpose", purpose), ("description", description)):
        cite = _first_cite(text or "")
        if cite:
            return cite, label
    return "no source rule is cited by this transform", "none"


def _call(method, path, body=None, query=None):
    if method == "GET":
        r = CLIENT.get(path, params=query or {})
    else:
        r = CLIENT.post(path, json=body)
    try:
        text = r.content.decode("utf-8")
    except UnicodeDecodeError:
        text = r.text
    payload = None
    try:
        payload = r.json()
    except Exception:
        payload = None
    return r.status_code, text, payload


def _record(name, path, method, body, query, status, text, payload,
            purpose, description):
    source, kind = _source_for(
        name, path, purpose, description, payload, text)
    return {
        "name": name,
        "method": method,
        "path": path,
        "body": body,
        "query": query,
        "status": status,
        "result": text,
        "source": source,
        "source_kind": kind,
    }


HAND = {}


def _hand(name, method, path, body=None, query=None):
    HAND[name] = {"method": method, "path": path, "body": body, "query": query}


def _install_hands():
    _hand("net_ratelimit", "POST", "/api/v1/net/ratelimit",
          {"headers": {"Retry-After": "120"},
           "now": "2026-11-24T10:00:00+00:00", "status": 429})
    _hand("number_words_pair", "POST", "/api/v1/number/words-pair",
          {"text": "Pay within Thirty (30) days."})
    _hand("date_window", "POST", "/api/v1/date/window",
          {"event": "2026-06-01", "direction": "before",
           "min_days": 180, "max_days": 270})
    _hand("date_deemed", "POST", "/api/v1/date/deemed",
          {"sent": "2026-11-20", "method": "registered"})
    _hand("text_fold_report", "POST", "/api/v1/text/fold-report",
          {"values": ["Hermès", "Hermes"]})
    _hand("text_novel_words", "POST", "/api/v1/text/novel-words",
          {"items": [{"title": "Mechacut ships doom-check",
                      "description": "Mechacut ships doom-check today"}]})
    _hand("address_parse", "POST", "/api/v1/address/parse",
          {"text": "Hauptstraße 12, 10827 Berlin, Germany"})
    _hand("date_civil", "POST", "/api/v1/date/civil",
          {"instant": "2026-12-31T23:30:00+00:00", "timezone": "Asia/Tokyo"})
    _hand("proposals_registry", "GET", "/api/v1/agent/proposals",
          query={"name": "money_split"})
    _hand("agent_propose", "POST", "/api/v1/agent/propose",
          {"name": "money_split",
           "purpose": "cent exact split of a shared bill with closed remainder rules",
           "examples": [{"input": {"bill": "57.30", "pct": 15},
                         "expected": {"tip": "8.60"}}]})
    _hand("net_ip", "POST", "/api/v1/net/ip", {"value": "8.8.8.8"})
    _hand("mecha_scientific_calc", "POST", "/api/v1/mecha/scientific-calc",
          {"expr": "sin(30 deg)"})
    _hand("money_interest", "POST", "/api/v1/money/interest",
          {"principal": "1000", "annual_rate_pct": "5", "years": "1",
           "compounds_per_year": 1})
    _hand("money_basispoints", "POST", "/api/v1/num/basis-points",
          {"op": "diff", "from_rate": "10", "to_rate": "11"})
    _hand("money_vatnetgross", "POST", "/api/v1/money/vat-net-gross",
          {"amount": "120", "rate": "20", "direction": "gross_to_net"})
    _hand("money_split_basket", "POST", "/api/v1/money/split-basket",
          {"total_charged": "454.00",
           "baskets": [{"id": "A", "subtotal": "200.00"},
                       {"id": "B", "subtotal": "327.00"}]})
    _hand("money_settle", "POST", "/api/v1/money/settle",
          {"advances": [{"who": "A", "paid": "100.00",
                          "split_between": ["A", "B"]},
                         {"who": "C", "paid": "100.00",
                          "split_between": ["C", "D"]}],
           "participants": ["A", "B", "C", "D"], "mode": "net"})
    _hand("money_flight_comp", "POST", "/api/v1/money/flight_comp",
          {"delay_min": "250", "distance_km": "7000", "event": "delay",
           "flight_date": "2027-11-05", "intra_eu": "yes",
           "regime": "EU"})
    # seat_allocation_es/be have no corpus file for their own paths;
    # the bodies below are the exact requests of the previously
    # published examples, re-captured fresh by this run.
    _hand("seat_allocation_es", "POST", "/api/v1/vote/seats-es",
          {"seats": 8,
           "votes": {"A": 168000, "B": 104000, "C": 72000,
                     "D": 64000, "E": 40000, "F": 32000},
           "valid_votes": 480000})
    _hand("seat_allocation_be", "POST", "/api/v1/vote/seats-be",
          {"seats": 1, "votes": {"A": 100, "B": 100},
           "valid_votes": 200})
    _hand("money_interest_eu", "POST", "/api/v1/money/interest-eu",
          {"drawdowns": [{"amount": "1000", "t_years": "0"}],
           "repayments": [{"amount": "1120", "t_years": "1"}],
           "charges": [{"amount": "10", "t_years": "0"}],
           "interval_basis": "12_equal_months"})
    _hand("money_amortize_eu", "POST", "/api/v1/money/amortize-eu",
          {"drawdowns": [{"amount": "1000", "t_years": "0"}],
           "repayments": [{"amount": "560", "t_years": "0.5"},
                          {"amount": "560", "t_years": "1"}],
           "charges": [],
           "interval_basis": "12_equal_months"})
    _hand("money_interest_us", "POST", "/api/v1/money/interest-us",
          {"amount_financed": "1000",
           "unit_periods_per_year": 12,
           "method": "actuarial",
           "payments": [{"amount": "88.848788678", "unit_periods": str(k)}
                        for k in range(1, 13)]})
    _hand("money_amortize_us", "POST", "/api/v1/money/amortize-us",
          {"amount_financed": "1000",
           "unit_periods_per_year": 12,
           "method": "actuarial",
           "unit_period_rate": "0.01",
           "payments": [{"amount": "88.85", "unit_periods": "1"},
                        {"amount": "88.85", "unit_periods": "2"}]})
    _hand("web_cache", "POST", "/api/v1/web/cache",
          {"header": "max-age=60"})
    _hand("table_peek", "POST", "/api/v1/table/peek",
          {"rows": [{"a": "1", "b": "x"}, {"a": "2", "b": "y"}]})
    _hand("schedule_overlap", "POST", "/api/v1/schedule/overlap",
          {"intervals": [
              {"start": "2026-11-23T09:00", "end": "2026-11-23T11:00",
               "label": "A"},
              {"start": "2026-11-23T10:00", "end": "2026-11-23T12:00",
               "label": "B"}]})
    _hand("text_redact", "POST", "/api/v1/text/redact",
          {"text": "write jane@acme.dev"})
    _hand("geo_distance", "POST", "/api/v1/geo/distance",
          {"a": {"lat": 48.8566, "lon": 2.3522},
           "b": {"lat": 51.5074, "lon": -0.1278}})
    _hand("semver_parse", "POST", "/api/v1/semver/parse",
          {"version": "1.2.3-alpha.1+build.7"})
    _hand("semver_satisfies", "POST", "/api/v1/semver/satisfies",
          {"version": "1.2.3", "range": "^1.0.0"})
    _hand("validate_email", "POST", "/api/v1/validate/email",
          {"email": "Josie.Tardy@Sub.Domain.FR"})
    _hand("text_case", "POST", "/api/v1/text/case",
          {"text": "Mechanically Inclined", "op": "kebab"})
    _hand("recipe_clean_json", "POST", "/api/v1/recipe/clean-json",
          {"text": "{\"a\": 1}\n{\"a\": 2}"})
    _hand("recipe_data_trio", "POST", "/api/v1/recipe/data-trio",
          {"csv": "name,n\na,1\n", "json_text": "{}",
           "urls": ["http://a.com"]})
    _hand("recipe_invoice_due", "POST", "/api/v1/recipe/invoice-due",
          {"line_items": [{"desc": "a", "qty": 2, "unit_price": "10.50"}],
           "vat_percent": "20", "invoice_date": "2026-03-04",
           "terms": "net 30", "jurisdiction": "GB"})
    _hand("recipe_biblio_verify", "POST", "/api/v1/recipe/biblio-verify",
          {"refs": ["Smith J. Nature. 2020. doi:10.1038/nature12373."]})
    _hand("text_claimsweep", "POST", "/api/v1/text/claimsweep",
          {"text": "No model in this bench says it is unsure."})
    _hand("text_normalize", "POST", "/api/v1/text/normalize",
          {"text": "café", "form": "NFD"})
    _hand("integrity_verify", "POST", "/api/v1/integrity/verify",
          {"base_url": "http://example.com",
           "pins": [{"path": "/"}]})
    ics = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"
           "PRODID:-//mechacut//EN\r\nBEGIN:VEVENT\r\n"
           "UID:pin@mechacut\r\nDTSTAMP:20260101T120000Z\r\n"
           "DTSTART:20260101T090000Z\r\nSUMMARY:pin\r\n"
           "END:VEVENT\r\nEND:VCALENDAR\r\n")
    _hand("validate_json", "POST", "/api/v1/validate",
          {"payload": {"age": 44},
           "schema": {"type": "object", "required": ["age"],
                      "properties": {"age": {"type": "integer"}}}})
    _hand("ics_parse", "POST", "/api/v1/ics/parse", {"ics": ics})
    import base64
    payload = json.dumps({"sub": "42", "iat": 1700000000,
                          "exp": 1700003600}).encode()
    mid = base64.urlsafe_b64encode(payload).rstrip(b"=").decode()
    tok = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." + mid + ".sig"
    _hand("jwt_decode", "POST", "/api/v1/jwt/decode", {"token": tok})
    enc = CLIENT.post("/api/v1/eth/abi-encode", json={
        "types": ["address", "uint256"],
        "values": ["0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed", "1000"]
    }).json()
    _hand("eth_abi_decode", "POST", "/api/v1/eth/abi-decode",
          {"types": ["address", "uint256"], "data": enc["calldata"]})
    logs = [{"address": "0xA0b86991c6218b36cdd17F0aC7A5f2f3c2E2Ba71",
             "topics": ["0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a1"
                        "1628f55a4df523b3ef",
                        "0x000000000000000000000000" + "ef" * 20,
                        "0x000000000000000000000000" + "ab" * 20],
             "data": "0x" + "0" * 60 + "03e8"}]
    _hand("eth_receipt", "POST", "/api/v1/eth/receipt",
          {"logs": logs,
           "expect": {"from": "0x" + "EF" * 20, "to": "0x" + "AB" * 20,
                      "value": "1000"}})


def _corpus_by_path():
    grouped = {}
    for f in sorted(CORPUS.glob("*.json")):
        req = json.loads(f.read_text(encoding="utf-8"))
        grouped.setdefault(req["path"], []).append(req)
    return grouped


def _pick_corpus(reqs, purpose, description):
    best = None
    errors = []
    for req in reqs:
        method = req.get("method", "POST").upper()
        try:
            status, text, payload = _call(
                method, req["path"], req.get("body"), req.get("query"))
        except Exception as exc:
            errors.append("%s %s" % (req.get("name", req["path"]), exc))
            continue
        if status >= 500:
            errors.append("%s %s" % (req.get("name", req["path"]), status))
            continue
        rank = (0 if status == 200 else 1, len(text))
        if best is None or rank < best[0]:
            best = (rank, method, req.get("body"), req.get("query"),
                    status, text, payload)
    return best, errors


def main_cli():
    global CODE_INDEX
    CODE_INDEX = _index_code()
    _install_hands()
    specs = {t["name"]: t.get("description", "") for t in main.all_specs()}
    by_path = _corpus_by_path()
    examples = {}
    broken = []
    missing = []
    for name, path, pack, purpose, _tags in routing.TABLE:
        description = specs.get(name, "")
        chosen = None
        if path in by_path:
            chosen, errors = _pick_corpus(by_path[path], purpose, description)
            broken.extend(errors)
        # A hand pins the exact request this lot asked for: when it
        # answers 200 it wins over a corpus pick; it stays the fallback
        # when the corpus has nothing for the path.
        if name in HAND:
            h = HAND[name]
            status, text, payload = _call(
                h["method"], h["path"], h["body"], h["query"])
            if status >= 500:
                broken.append("%s %s" % (name, status))
            elif status == 200 or chosen is None:
                chosen = ((0 if status == 200 else 1, len(text)),
                          h["method"], h["body"], h["query"],
                          status, text, payload)
        if chosen is None:
            missing.append(name)
            continue
        _rank, method, body, query, status, text, payload = chosen
        examples[name] = _record(
            name, path, method, body, query, status, text, payload,
            purpose, description)
        print("%s %s %d %d" % (name, status, len(text), len(examples)))
    out = {
        "generated_by": "scripts/build_catalogue_examples.py",
        "master": "captured from the handlers on this branch, which match "
                  "master transform output",
        "examples": examples,
    }
    dest = cat.EXAMPLES_PATH
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    stats = {
        "captured": len(examples),
        "missing": missing,
        "broken": broken,
        "source_none": sorted(
            n for n, ex in examples.items() if ex["source_kind"] == "none"),
        "non_200": sorted(
            "%s:%s" % (n, ex["status"]) for n, ex in examples.items()
            if ex["status"] != 200),
    }
    (ROOT / "docs" / "launch" / "example_stats.json").write_text(
        json.dumps(stats, indent=1) + "\n", encoding="utf-8")
    print("wrote", dest, "captured", len(examples),
          "missing", missing, "broken", len(broken))
    return 0


if __name__ == "__main__":
    CODE_INDEX = {}
    sys.exit(main_cli())
