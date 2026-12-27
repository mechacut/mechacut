# -*- coding: utf-8 -*-
"""Bundle 87 — agent/propose : la porte du réseau, jugée sans rien stocker.

Golds tracés MAIN (thresholds suspect_min_score=8, suspect_min_matched=2,
sondés sur le routeur vivant 24-11) :

  G1 money_split                      -> nom déclencheur, exemples non
                                         reproduits -> GATE-REFUSE (5.1)
  G2 expense_split_daily + « split a restaurant bill evenly among people »
                                      -> executé non reproduit, gold
                                         porté -> ELIGIBLE (5.1)
  G3 money_tip + « how much to leave as gratuity given party size and
     total » (top1 score 6, 2 matched) -> ELIGIBLE + blob prêt au commit
  G4 « Money-Tip! »                   -> 400 bad_name, grammaire dite
  G5 purpose « tip »                  -> 400 purpose_grammar (20..140)
  G6 examples vides                   -> 200 NEEDS_EXAMPLES
  G7 as_of fourni                     -> blob daté PAR ARGUMENT, sinon
                                         undated — pas d'horloge murale
"""
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


def _p(body):
    r = client.post("/api/v1/agent/propose", json=body)
    return r.status_code, r.json()


EX = [{"input": {"bill": "57.30", "pct": 15}, "expected": {"tip": "8.60"}}]
# lot 6 §5.6: the door now refuses examples no frozen vector backs.
# g2/g3/g7 send the exact input and expected of the frozen accept
# vector checks/id_checkdigit/isbn13-accept so they keep measuring
# what they were written to measure; their assertions do not change.
FROZEN_EX = [{"input": {"value": "9780306406157", "scheme": "isbn13"},
              "expected": {"checksum_valid": True}}]


def test_g1_exact_duplicate():
    # lot 5.1 §4.5: a name match is a TRIGGER, not a verdict. The
    # examples of this payload execute and no candidate reproduces
    # them, so the gate has the last word (unbacked gold -> refusal).
    s, b = _p({"name": "money_split", "purpose": "cent exact split of a "
               "shared bill with closed remainder rules", "examples": EX})
    assert s == 200
    assert b["verdict"] == "GATE-REFUSE"
    c0 = [c for c in b["differences"]["candidates"]
          if c["tool"] == "money_split"][0]
    assert c0["name_in_catalogue"] is True
    assert c0["examples"][0]["error_token"] == \
        "tool_error:invalid_input:total"
    assert b["blob"] is None and b["stored"] is False


def test_g2_suspect_names_evidence():
    # lot 5.1 §4.7: SUSPECT-DUPLICATE is no longer a final verdict —
    # the suspect is executed, does not reproduce, and the backed gold
    # lets the gate answer ELIGIBLE with the blob.
    s, b = _p({"name": "expense_split_daily", "purpose": "split a "
               "restaurant bill evenly among people",
               "examples": FROZEN_EX})
    assert s == 200
    assert b["verdict"] == "ELIGIBLE"
    top = [c for c in b["differences"]["candidates"]
           if c["tool"] == "money_split"][0]
    assert top["score"] >= 8 and len(top["matched"]) >= 2
    assert not top["reproduces_all"]
    assert b["blob"]["name"] == "expense_split_daily"


def test_g3_eligible_gets_blob_and_no_storage():
    # money_tip (exemple G3 d'origine) est DÉSORMAIS BÂTI (bundle170) —
    # re-proposer son nom rend DUPLICATE-OF, correctement. L'exemple du
    # chemin ELIGIBLE emploie un gap encore ouvert : poker_pot_odds.
    s, b = _p({"name": "poker_pot_odds", "purpose": "compute pot odds "
               "from bet size and chips already in the pot",
               "examples": FROZEN_EX,
               "why": "players hand-calculate odds and models drop decimals"})
    assert s == 200
    assert b["verdict"] == "ELIGIBLE"
    assert b["stored"] is False
    assert b["blob"]["name"] == "poker_pot_odds"
    assert b["blob"]["undated"] is True
    assert b["thresholds"] == {"suspect_min_score": 8,
                               "suspect_min_matched": 2}
    assert "sha256" in b


def test_g4_bad_name_grammar_said():
    s, b = _p({"name": "Money-Tip!", "purpose": "how much to leave as "
               "gratuity given party size and total", "examples": EX})
    assert s == 400
    assert "bad_name" in str(b)


def test_g5_purpose_too_short():
    s, b = _p({"name": "money_tip", "purpose": "tip", "examples": EX})
    assert s == 400
    assert "purpose_grammar" in str(b)


def test_g6_empty_examples_refused():
    s, b = _p({"name": "money_tip", "purpose": "how much to leave as "
               "gratuity given party size and total", "examples": []})
    assert s == 200 and b["verdict"] == "NEEDS_EXAMPLES"
    assert b["blob"] is None and b["stored"] is False
    assert "gate" not in b
    assert "examples" in str(b)


def test_g7_as_of_is_an_argument():
    s, b = _p({"name": "poker_pot_odds", "purpose": "compute pot odds "
               "from bet size and chips already in the pot",
               "examples": FROZEN_EX,
               "as_of": "2026-11-24"})
    assert s == 200
    assert b["blob"]["as_of"] == "2026-11-24"
    assert b["blob"]["undated"] is False


def test_b87_surfaces_live():
    r = client.get("/SKILL-KIT.md")
    assert r.status_code == 200
    t = r.text
    assert "/api/v1/agent/propose" in t and "golds" in t.lower()
    names = [x["name"] for x in client.post(
        "/mcp/full", json={"jsonrpc": "2.0", "id": 1,
                      "method": "tools/list"}).json()["result"]["tools"]]
    assert "agent_propose" in names
