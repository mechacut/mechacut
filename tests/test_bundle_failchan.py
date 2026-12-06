# -*- coding: utf-8 -*-
"""Bundle failchan — /agent/fail-channel : le canal d'echec d'un
resultat tools/call MCP, juge SANS lancer le serveur.

Golds traces MAIN avant l'impl, depuis les tables PUBLIEES :
- navalerakesh.github.io 14-mar-2026 (44 % omettent isError:true ;
  30 % string nue ; 15 % content objet) :
    {"content":[{"type":"text","text":"Database connection failed"}]}
    sans isError -> SILENT FAILURE (le modele le lit comme succes).
    {"content":[{"type":"text","text":"Error"}],"isError":false}
    -> SILENT FAILURE (isError false autour d'un corps qui dit echec).
    string nue "invalid" -> malformed_envelope (pas content[]).
- theaugmenteddev.com 27-nov-2026 (table des enveloppes) :
    unknown tool / bad JSON -> JSON-RPC {-32602} = jsonrpc_error,
    model_can_fix True (le -32602 est un appel corriger).
    refund already posted -> result + isError:false + texte doux
    "Already done" -> clean_success (un vrai succes qui annule,
    pas une erreur : le corps ne matche PAS le marqueur).
    uncaught exception / proxy 500 -> jsonrpc_error code server.
    missing field -> result + isError:true = tool_error.
- spec 2026-07-28 : protocol vs tool-execution, deux canaux.

Cas de frontiere nommes :
- empty content (aucun texte) -> empty_result, pas un echec devine.
- isError:true -> tool_error, model_can_fix True (le modele lit le
  message et peut re-plansifier).
- JSON-RPC {error:{code:-32602}} -> jsonrpc_error model_can_fix True.
- JSON-RPC {error:{code:-32000}} (serveur) -> model_can_fix False.
- result non-dict -> refus par le nom du champ.
"""
import main
import pytest
import failchankit
import routing
from fastapi.testclient import TestClient

client = TestClient(main.app)


def _c(result):
    r = client.post("/api/v1/agent/fail-channel", json={"result": result})
    return r.status_code, r.json()


def test_silent_failure_44pct():
    # navalerakesh : "Database connection failed" sans isError
    s, b = _c({"content": [{"type": "text",
                            "text": "Database connection failed"}]})
    assert s == 200
    assert b["channel"] == "silent_failure"
    assert b["lure"] is True
    assert b["isError"] is None


def test_silent_failure_isError_false():
    # "Error" avec isError:false explicite — le flag ne suffit pas, le corps
    # est lu (K5, Vince 7434248552) ; marqueur LITTERAL => silent_failure.
    s, b = _c({"content": [{"type": "text", "text": "Error"}],
               "isError": False})
    assert s == 200
    assert b["channel"] == "silent_failure"
    assert b["lure"] is True
    assert b["rule"] == "marker:error"


def test_isError_false_no_error_golden():
    # le golden audite {isError:false, "no error"} -> clean_success : le
    # corps NIE l'echec, pas de silent_failure
    s, b = _c({"content": [{"type": "text", "text": "no error"}],
               "isError": False})
    assert s == 200
    assert b["channel"] == "clean_success"
    assert b["rule"] == "negation:no error"


@pytest.mark.parametrize("marker", failchankit.FAIL_MARKERS)
def test_marker_table_silent_failure(marker):
    # chaque marqueur de la table close -> silent_failure, rule nomme.
    out = failchankit.agent_fail_channel(
        {"content": [{"type": "text", "text": marker}], "isError": False})
    assert out["channel"] == "silent_failure"
    assert out["rule"] == "marker:" + marker


@pytest.mark.parametrize("negation", failchankit._NEGATIONS)
def test_negation_table_clean_success(negation):
    # chaque negation -> clean_success, rule nomme (le corps est lu).
    out = failchankit.agent_fail_channel(
        {"content": [{"type": "text", "text": negation}], "isError": False})
    assert out["channel"] == "clean_success"
    assert out["rule"] == "negation:" + negation


def test_no_errors_found_is_clean_success():
    # « no errors found » est couvert par « no errors » (word-boundary).
    out = failchankit.agent_fail_channel(
        {"content": [{"type": "text", "text": "no errors found"}],
         "isError": False})
    assert out["channel"] == "clean_success"
    assert out["rule"] == "negation:no errors"


def test_tool_error_isError_true():
    # spec : tool execution error
    s, b = _c({"content": [{"type": "text", "text": "missing field x"}],
               "isError": True})
    assert s == 200
    assert b["channel"] == "tool_error"
    assert b["model_can_fix"] is True


def test_jsonrpc_invalid_params():
    # -32602 = invalid params, modele PEUT corriger les args
    s, b = _c({"jsonrpc": "2.0", "id": 3,
               "error": {"code": -32602,
                         "message": "Unknown tool: invalid_tool_name"}})
    assert s == 200
    assert b["channel"] == "jsonrpc_error"
    assert b["jsonrpc_code"] == -32602
    assert b["model_can_fix"] is True


def test_jsonrpc_server_error():
    # code serveur -32000 : structure, modele a peu de prise
    s, b = _c({"jsonrpc": "2.0", "error":
              {"code": -32000, "message": "server error"}})
    assert s == 200
    assert b["channel"] == "jsonrpc_error"
    assert b["model_can_fix"] is False


def test_clean_success():
    # "Already done; do not call again" = vrai succes, pas une erreur
    s, b = _c({"content": [{"type": "text", "text":
                            "Already done; do not call again"}],
               "isError": False})
    assert s == 200
    assert b["channel"] == "clean_success"


def test_empty_result():
    s, b = _c({"content": []})
    assert s == 200
    assert b["channel"] == "empty_result"
    # content[] seul, SANS structuredContent = aucune trace de recherche
    assert b["empty_kind"] == "failed_to_look"
    assert b["lure"] is True


def test_empty_result_found_none_sc_empty_list():
    # structuredContent present, vide = la requete A COURU, 0 resultats.
    # openai-agents-python #1035 : [] n'est PAS une erreur, c'est un vide
    # legitime (modele doit l'accepter comme « il n'y a rien »).
    s, b = _c({"content": [], "structuredContent": {"result": []}})
    assert s == 200
    assert b["channel"] == "empty_result"
    assert b["empty_kind"] == "found_none"
    assert b["lure"] is False
    assert b["lure_note"] is None


def test_empty_result_found_none_empty_dict():
    # {} nu : la requete a rendu un objet vide, pas une absence
    s, b = _c({"content": [], "structuredContent": {}})
    assert s == 200
    assert b["empty_kind"] == "found_none"
    assert b["lure"] is False


def test_empty_result_failed_to_look_sc_absent():
    # dev.to rulestack : « empty success poisons the run ». content[] vide
    # + AUCUN structuredContent = on ne sait PAS si la requete a couru.
    # lure:true — le modele ne doit PAS inventer l'etape suivante.
    s, b = _c({"content": [{"type": "text", "text": ""}]})
    assert s == 200
    assert b["channel"] == "empty_result"
    assert b["empty_kind"] == "failed_to_look"
    assert b["lure"] is True


def test_empty_result_found_none_nonempty_sc_not_possible():
    # frontier juree : on n'entre dans empty_result QUE si le texte est
    # blanc. Un structuredContent portant des donnees NON vides mais un
    # texte nul reste un failchan (le corps textuel est l'unite jugee) —
    # mais la regle _is_empty_structured ne le compte pas found_none.
    s, b = _c({"content": [], "structuredContent": {"result": [1, 2]}})
    assert s == 200
    assert b["channel"] == "empty_result"
    assert b["empty_kind"] == "failed_to_look"


def test_malformed_string():
    # result non-object est refuse PAR LE SCHEMA (extra=forbid / type dict)
    s, b = _c("invalid")
    assert s == 400
    assert b["error"] == "invalid_input"
    assert b["errors"][0]["field"] == "body.result"


def test_malformed_content_object():
    # 15 % : content objet au lieu d'array
    s, b = _c({"content": {"text": "hi"}})
    assert s == 200
    assert b["channel"] == "malformed_envelope"


def test_module_boundary_jured():
    # frontiere : statique, jamais de fetch/lancement
    out = failchankit.agent_fail_channel(
        {"content": [{"type": "text", "text": "ok"}], "isError": False})
    assert out["channel"] == "clean_success"


def test_isError_true_wins_over_unrecognized_channel_key():
    # `channel` is NOT a field of the tools/call result — a paste carrying a
    # stray "channel":"clean_success" key must NOT override the real verdict.
    # isError:true with an error body is tool_error, period.
    out = failchankit.agent_fail_channel(
        {"content": [{"type": "text", "text": "boom"}],
         "isError": True, "channel": "clean_success"})
    assert out["channel"] == "tool_error"
    assert out["model_can_fix"] is True
