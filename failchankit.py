"""failchankit — /agent/fail-channel : le resultat d'un tools/call MCP
juge PAR LE CANAL qu'il emprunte — quel echec le modele peut-il
voir, et lequel est enterre sous un faux succes ?

Douleur mesuree, publiee (state Nov-2026) :
- 44 % des serveurs MCP OMETTENT isError:true sur un echec — le modele
  lit « Database connection failed » comme un RESULTAT REUSSI et le
  rend a l'utilisateur comme un fait (navalerakesh.github.io 14-mar-2026,
  table des 5 violations observees).
- ~30 % renvoient une string nue au lieu de content[] ; ~15 % un objet
  content ; ~20 % du HTML/JSON brut dans text (meme source).
- theaugmenteddev.com 27-nov-2026 : « A protocol error is not a tool
  result » — throw et le modele ne le verra JAMAIS s'il est confondu ;
  la table des enveloppes (unknown tool / missing field / refund already
  posted / uncaught exception) est rejouee en golds ci-dessous.
- particula.tech : les deux canaux (is_error Anthropic, isError MCP
  2026-07-28) ne portent QUE les echecs que l'outil AVOUE — un succes
  autour d'un contenu stale/tronque/mauvaise-devise n'est sur AUCUN
  canal et le retry-wrapper ne se declenche jamais.

Spec ancree : modelcontextprotocol 2026-07-28, section Error Handling.
Deux mecanismes NON interchangeables :
1. Protocol errors (JSON-RPC {-32602, unknown tool, malformed, server
   error}) — issues de STRUCTURE, le modele a peu de prise.
2. Tool execution errors (result + isError:true) — feedback actionnable,
   le modele peut s'auto-corriger et repeter.

Contrat ICI, sur UN resultat colle (jamais un fetch, jamais un launch) :
- classifier le canal (jsonrpc_error / tool_error / silent_failure /
  malformed_envelope / empty_result / clean_success).
- lever le LIEUR (isError absent ou false autour d'un corps qui dit
  echec) : c'est le 44 %, la promesse fausse du transport.
- rendre le verdict avec cannel LISIBLE et guidance de reprise.

Frontiere JUREE : statique sur le RESULTAT colle — on lit le corps qu'on
nous donne, jamais on n'appelle le serveur. Freres : mcpaudit lit LE
LISTING (schema), mcpsurface l'empreinte, retrybudget DECIDE de re-tenter
sur une classe DEJA nommee — celui-ci NOMME la classe depuis le resultat
brut, en amont du retrybudget. La chaine est failchan -> retrybudget.

Lois fermees :
- SEUILS NOMMES : isError present et vrai = tool_error ; enveloppe
  JSON-RPC {error:{code,message}} = jsonrpc_error ; content[] absent ou
  content objet/scalaire = malformed_envelope ; content[] present, texte
  blanc partout = empty_result ; un bloc texte matche le marqueur d'echec
  = silent_failure SI isError absent/faux, tool_error SI vrai ; sinon
  clean_success.
- MARQUEUR d'echec : table close de mots deterministes (jamais un LM,
  jamais une chaine libre) — voir FAIL_MARKERS.
"""

import re

FAIL_MARKERS = (
    "error", "failed", "failure", "cannot", "invalid", "refused",
    "denied", "exception", "timeout", "timed out", "unavailable",
    "unauthorized", "forbidden", "not found", "unknown", "missing",
    "malformed", "aborted", "rejected", "exceeded", "overflow",
    "permission", "quota", "rate limit", "connection reset",
    "syntaxerror", "valueerror", "typeerror", "keyerror",
    "null", "none", "no result", "échec", "erreur", "echoue",
    "refusé", "refuse", "échec", "falha", "erro", "recusado",
)

_MARKER_RE = re.compile(
    r"(" + "|".join(re.escape(m) for m in FAIL_MARKERS) + r")",
    re.IGNORECASE,
)

# A fixed list of NEGATED failure markers: the body states there is NO
# failure, so it is a clean success even when a raw marker substring would
# match ("no error" contains "error"). Word-boundary, case-insensitive,
# deterministic — no model, no scoring (K5, Vince 7434248552).
_NEGATIONS = (
    "no error", "no errors", "not failed",
    "without error", "without errors", "no failure", "not an error",
    "no exception", "not a failure", "no problem", "no problems",
)
_NEGATION_RE = re.compile(
    r"\b(" + "|".join(re.escape(n) for n in _NEGATIONS) + r")\b",
    re.IGNORECASE,
)


class FailChanError(ValueError):
    def __init__(self, field, message, expected):
        super().__init__(f"{field} {message}")
        self.field = field
        self.message = message
        self.expected = expected


def _is_jsonrpc_error(result):
    """Enveloppe JSON-RPC error : {jsonrpc, error:{code,message}}."""
    if not isinstance(result, dict):
        return False
    err = result.get("error")
    if not isinstance(err, dict):
        return False
    return "code" in err and "message" in err


def _content_blocks(result):
    """content[] si present et list ; None si absent ; -1 si malforme."""
    if not isinstance(result, dict):
        return None
    content = result.get("content")
    if content is None:
        return None
    if not isinstance(content, list):
        return -1
    return content


def _text_of(block):
    """Texte d'un bloc de contenu (text ou autre type lisible)."""
    if not isinstance(block, dict):
        return ""
    if "text" in block:
        t = block["text"]
        return t if isinstance(t, str) else str(t)
    # type image/resource : rien de lisible en texte
    return ""


def _match_marker(text):
    """Le marqueur d'echec LITTERAL le plus precoce du corps (table close,
    jamais un LM) — retourne le marqueur matché, ou None."""
    m = _MARKER_RE.search(text)
    return m.group(0).lower() if m else None


def _match_negation(text):
    """Une negation LITTERALE d'echec (« no error », « not failed ») —
    retourne la phrase matchée en minuscule (nom canonique de la table),
    ou None. Seul un corps qui NIE un echec est un succes propre (K5)."""
    m = _NEGATION_RE.search(text)
    return m.group(0).lower() if m else None


def _is_empty_structured(sc):
    """structuredContent present ET vide = la requete a COURU et a rendu
    un vrai vide (found_none). Absent/None = aucune trace (failed_to_look).
    Un structuredContent NON vide ici ne se produit pas au point d'appel
    (on n'entre que quand le texte est blanc) — mais on reste sûr : seule
    une collection vide ou une string vide compte comme found_none."""
    if sc is None:
        return False
    if isinstance(sc, dict):
        # {} nu, ou une unique clé portant une collection vide
        if not sc:
            return True
        if len(sc) == 1:
            only = next(iter(sc.values()))
            return isinstance(only, (list, dict)) and len(only) == 0
        return False
    if isinstance(sc, (list, tuple, str)):
        return len(sc) == 0
    return False


def agent_fail_channel(result):
    if not isinstance(result, dict):
        raise FailChanError(
            "result", "must be the tools/call result object, verbatim",
            "the result dict as the MCP host surfaces it")

    # `channel` is NOT a field of the MCP tools/call result — any key pasted
    # with that name is ignored, never honored. The verdict comes from the
    # live shape (isError, content, error envelope) below, nothing else.

    # 1. JSON-RPC protocol error (structure-level)
    jrpc = _is_jsonrpc_error(result)
    if jrpc:
        code = result["error"].get("code")
        # -32602 = invalid params (model CAN fix args); others = structure
        return {
            "channel": "jsonrpc_error",
            "jsonrpc_code": code,
            "model_can_fix": code == -32602,
            "message": result["error"].get("message", ""),
            "lure": False,
        }

    content = _content_blocks(result)
    is_error = result.get("isError") if isinstance(result, dict) \
        else None

    # 2. malformed envelope : content objet/scalaire ou absent
    if content is None:
        # absent content && has bare text? treat as malformed (no isError)
        return {
            "channel": "malformed_envelope",
            "detail": "no content[] in the result",
            "model_can_fix": False,
            "lure": False,
        }
    if content == -1:
        return {
            "channel": "malformed_envelope",
            "detail": "content is not an array",
            "model_can_fix": False,
            "lure": False,
        }

    # 3. empty result — mais le VIDE a deux visages (spec 2026-07-28 +
    # openai-agents-python #1035 : un content[] vide est soit « j'ai
    # cherche et il n'y a RIEN » (structuredContent vide present = la
    # requete a COURU), soit « je n'ai PAS cherche » (aucune trace =
    # abandon silencieux). Le modele ne peut pas les distinguer seul ;
    # la distinction est un NOM, jamais un devin.
    texts = [_text_of(b) for b in content]
    joined = "\n".join(t for t in texts if t.strip())
    if not joined.strip():
        sc = result.get("structuredContent") if isinstance(result, dict) \
            else None
        empty_kind = "found_none" if _is_empty_structured(sc) else \
            "failed_to_look"
        return {
            "channel": "empty_result",
            "empty_kind": empty_kind,
            "detail": "content[] with no readable text",
            "model_can_fix": False,
            "lure": empty_kind == "failed_to_look",
            "lure_note": (None if empty_kind == "found_none" else
                          "no structuredContent and no readable text — "
                          "no evidence the query ran; do not invent the "
                          "next step from a void"),
        }

    # 4. classify by isError + error-detection
    if is_error is True:
        return {
            "channel": "tool_error",
            "model_can_fix": True,
            "lure": False,
            "text_preview": joined[:200],
        }

    # isError absent or false — does the body NEGATE a failure, or STATE one?
    # Negation wins: "no error" / "not failed" is a success, not a failure.
    negated = _match_negation(joined)
    if negated:
        return {
            "channel": "clean_success",
            "isError": is_error,
            "rule": "negation:" + negated,
            "model_can_fix": True,
            "lure": False,
            "text_preview": joined[:200],
        }

    marker = _match_marker(joined)
    if marker:
        return {
            "channel": "silent_failure",
            "isError": is_error,
            "rule": "marker:" + marker,
            "model_can_fix": False,
            "lure": True,
            "lure_note": ("isError is absent/false but the body reads as "
                          "an error — the model will treat it as success"),
            "text_preview": joined[:200],
        }

    return {
        "channel": "clean_success",
        "isError": is_error,
        "rule": "no-marker",
        "model_can_fix": True,
        "lure": False,
    }
