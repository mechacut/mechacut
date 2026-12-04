"""provenancekit — /pdf/provenance-audit : l'AUDITEUR de provenance d'un
PDF. Ce n'est PAS un détecteur d'IA — c'est un juge de CONTRADICTIONS
entre des CHAMPS DE MÉTADONNÉES DÉJÀ EXTRAITS.

La question « ce document a-t-il été généré par IA ? » n'a AUCUNE
signature binaire au niveau PDF (un export Word et un rendu d'interface
partagent la même couche texte). Tout scoreur qui le promet vend un
mirage. La seule question qu'on PEUT trancher de façon déterministe est :
« le document raconte-t-il la vérité SUR SA PROPRE provenance ? ».

Ce module PREND des métadonnées FOURNIES ({producer, creator, title,
author, creation_date, mod_date, pdf_version, linearized, encrypted}),
JAMAIS le binaire, JAMAIS le texte, et juge les contradictions entre ces
champs. Verdict fermé : MATCH | MISMATCH | NON_VERIFIE.

Deux axes de triche réelle attrapés :
  1. le COPIER-COLLER HTML — un producer de moteur de rendu web
     (Skia/PDFium, Chromium, wkhtmltopdf, WeasyPrint, Playwright…) marié
     à un creator d'éditeur bureautique (Microsoft Word, LibreOffice,
     Google Docs…) = MISMATCH : c'est un re-render, pas un export natif ;
  2. la date impossible — creation_date > mod_date = un document ne peut
     pas avoir été créé APRÈS sa dernière modification.

L'étudiant honnête ({producer == creator, dates cohérentes}) n'est JAMAIS
accusé : verdict MATCH. La soumission vide ({}) = NON_VERIFIE, rien à
juger, jamais un soupçon par défaut.

SÉPARATION OBLIGATOIRE dans la réponse : les champs MALLEABLES
(creator/title/author/dates — éditables en 10 s, valeur indicative) sont
rendus séparément des champs STRUCTURELS (producer/pdf_version/linearized/
encrypted — durs à maquiller). Ils ne se mélangent jamais.

CA EXISTE DEJA (différenciation honnête, re-vérifiée 30-11) : en interne
pdf_provenance (b125) est EXTRACTEUR — il LIT des bytes et restitue les
champs brute. Celui-ci est AUDITEUR — il reçoit les champs DÉJÀ extraits
et juge entre eux (producer-vs-creator, creation-vs-mod). Aucun recouvrement
de contrat : l'un ne peut pas vérifier une provenance (il la lit), l'autre
ne lit pas de bytes (il n'a pas leur contexte). Externe : les détecteurs
vendus (Turnitin/GPTZero) rendent un score de « suspicion IA » — ce n'est
ni notre plan (pas de probabilité), ni notre verdict (on ne juge jamais
l'auteur, seulement la cohérence de ce que le document dit de lui-même).

Statique, zéro fetch, zéro LM, zéro horloge.
"""

import re
from datetime import datetime, timedelta, timezone

# Table fermée de MOTEURS DE RENDU (producteurs de re-render web).
_RENDERERS = {
    "skia", "pdfium", "chromium", "chrome", "wkhtmltopdf", "weasyprint",
    "playwright", "puppeteer", "cairo", "pango", "quartz", "ghostscript",
    "headless", "selenium", "librehtml", "prince", "dompdf", "mpdf",
    "tcpdf", "xhtml2pdf", "reportlab", "fpdf", "prawn", "itext",
}

# Table fermée d'ÉDITEURS BUREAUTIQUES (créateurs d'export natif).
_EDITORS = {
    "microsoft word", "microsoft® word", "libreoffice",
    "libreoffice writer", "openoffice", "apache openoffice", "google docs",
    "google workspace", "apple pages", "wps office", "staroffice",
    "abiword", "scrivener", "wordperfect",
}

# Mots forts de monologue d'éditeur dans un producer (sans être le renderer).
_EDITOR_HINTS = (
    "word", "libreoffice", "openoffice", "pages", "writer", "docs",
    "wps", "comments",
)


class ProvAuditError(Exception):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field
        self.message = message


def _norm(s):
    if s is None:
        return None
    return str(s).strip().lower()


def _classify(producer):
    """producer -> 'renderer' | 'editor' | None, sur tables fermées."""
    p = _norm(producer)
    if not p:
        return None
    for r in _RENDERERS:
        if r in p:
            return "renderer"
    for e in _EDITORS:
        if e in p:
            return "editor"
    return None


def _is_editor_name(creator):
    c = _norm(creator)
    if not c:
        return False
    for e in _EDITORS:
        if e in c:
            return True
    # a LibreOffice native export carries the component app as creator
    if c in ("writer", "impress", "calc", "draw", "base", "math"):
        return True
    return False


def _utc_offset(spec):
    """'Z', '+02:00', '+0200', "+02'00'" -> timezone; else UTC."""
    if spec in (None, "", "Z", "z"):
        return timezone.utc
    sign = -1 if spec[0] == "-" else 1
    body = spec[1:].replace(":", "").replace("'", "")
    hh = int(body[:2])
    mm = int(body[2:4]) if len(body) >= 4 else 0
    return timezone(sign * timedelta(hours=hh, minutes=mm))


def _mk_dt(y, mo, d, hh, mi, ss, tz):
    try:
        return datetime(y, mo, d, hh, mi, ss, tzinfo=tz)
    except ValueError:
        return None


def _parse_iso_dt(v):
    m = re.match(
        r"^(\d{4})-(\d{2})-(\d{2})"
        r"(?:[Tt ](\d{2}):(\d{2})(?::(\d{2}))?(Z|[+-]\d{2}:?\d{2})?)?$",
        v)
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    hh = int(m.group(4)) if m.group(4) else 0
    mi = int(m.group(5)) if m.group(5) else 0
    ss = int(m.group(6)) if m.group(6) else 0
    tz = _utc_offset(m.group(7)) if m.group(7) else timezone.utc
    return _mk_dt(y, mo, d, hh, mi, ss, tz)


def _parse_pdf_dt(v):
    m = re.match(
        r"^D:(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})"
        r"(Z|[+-]\d{2}'?\d{2}'?)?$",
        v, re.IGNORECASE)
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    hh, mi, ss = int(m.group(4)), int(m.group(5)), int(m.group(6))
    tz = _utc_offset(m.group(7)) if m.group(7) else timezone.utc
    return _mk_dt(y, mo, d, hh, mi, ss, tz)


def _parse_dt(s):
    """Date -> timezone-aware datetime (UTC) comparable, or None.
    Parce les formes ISO (YYYY-MM-DD[Thh:mm[:ss]][Z|±hh[:mm]]) ET le format
    PDF natif (D:YYYYMMDDHHmmSS[Z|±hh'mm']); l'offset UTC est APPLIQUÉ,
    jamais ignoré."""
    if s is None:
        return None
    v = str(s).strip()
    if not v:
        return None
    if v[:2].upper() == "D:":
        return _parse_pdf_dt(v)
    return _parse_iso_dt(v)


def provenance_audit(fields):
    """fields: dict de champs de métadonnées FOURNIS (jamais de bytes).
    Retourne {verdict, reason, issues[], malleable{}, structural{},
    note}. Verdict ∈ {MATCH, MISMATCH, NON_VERIFIE}."""
    if not isinstance(fields, dict):
        raise ProvAuditError("fields", "fields must be a JSON object of "
                                       "already-extracted PDF metadata "
                                       "fields, never the document bytes")
    # on ne lit que les clés connues ; tout le reste est refusé par nom
    known = {"producer", "creator", "title", "author", "creation_date",
             "mod_date", "pdf_version", "linearized", "encrypted"}
    unknown = [k for k in fields if k not in known]
    if unknown:
        raise ProvAuditError("fields", "unknown field(s) refused by name: "
                                       "%s — provide only the metadata "
                                       "fields the door lists" %
                                       ", ".join(sorted(unknown)))

    producer = fields.get("producer")
    creator = fields.get("creator")
    title = fields.get("title")
    author = fields.get("author")
    creation_date = fields.get("creation_date")
    mod_date = fields.get("mod_date")
    pdf_version = fields.get("pdf_version")
    linearized = fields.get("linearized")
    encrypted = fields.get("encrypted")

    # — champs malleables vs structurels, séparation obligatoire —
    malleable = {}
    for k in ("title", "author", "creation_date", "mod_date"):
        if k in fields and fields[k] is not None:
            # creator est jugé structurellement ci-dessous mais il est
            # AUSSI malleable : on le liste ici comme indicatif.
            malleable[k] = fields[k]
    if creator is not None:
        malleable["creator"] = creator
    structural = {}
    for k in ("producer", "pdf_version", "linearized", "encrypted"):
        if k in fields and fields[k] is not None:
            structural[k] = fields[k]

    issues = []
    # Axe 1 : renderer-vs-editor (le re-render du copier-coller).
    # producer est structurel, creator est éditeur déclaré.
    prod_class = _classify(producer)
    creator_is_editor = _is_editor_name(creator)
    if prod_class == "renderer" and creator_is_editor:
        issues.append({
            "kind": "renderer_vs_editor",
            "detail": ("producer names a web/render engine (%s) while "
                       "creator claims an office editor (%s) — a "
                       "re-rendered PDF (copier-collé), not a native "
                       "export" % (producer, creator)),
        })
    elif prod_class == "editor" and creator is not None \
            and not creator_is_editor and _norm(creator) not in (
                "", "unknown", "n/a", "null"):
        # producer dit « Word » mais creator ne le dit pas : contradiction.
        issues.append({
            "kind": "producer_creator_divergence",
            "detail": ("producer names an office editor (%s) but creator "
                       "does not match (%s)" % (producer, creator)),
        })

    # Axe 2 : date impossible (création APRÈS modification).
    c_dt = _parse_dt(creation_date)
    m_dt = _parse_dt(mod_date)
    # D3 (audit Cursor 04-12): une date FOURNIE mais illisible n'est
    # pas une date absente — l'appeler. « garbage »/« garbage » ne
    # peut plus finir MATCH : l'audit dit NON_VERIFIE, date_unparsed.
    for _label, _raw, _parsed in (("creation_date", creation_date, c_dt),
                                  ("mod_date", mod_date, m_dt)):
        if _raw not in (None, "") and _parsed is None:
            issues.append({
                "kind": "date_unparsed",
                "detail": ("%s %r is not a date this audit can read "
                           "(ISO or PDF D: forms only)" % (_label, _raw)),
            })
    if c_dt is not None and m_dt is not None:
        if c_dt > m_dt:
            issues.append({
                "kind": "date_impossible",
                "detail": ("creation_date (%s) is after mod_date (%s) — a "
                           "document cannot be created after its last "
                           "modification" % (creation_date, mod_date)),
            })

    # verdict
    _unparsed_only = bool(issues) and all(
        i["kind"] == "date_unparsed" for i in issues)
    if issues and not _unparsed_only:
        verdict = "MISMATCH"
        # chaque issue a une raison ; on concatène les kinds, borné.
        reasons = "; ".join(i["kind"] for i in issues)
    elif not any(v is not None and v != "" for v in fields.values()):
        verdict = "NON_VERIFIE"
        reasons = ("no metadata provided — nothing to judge, never a "
                   "suspicion by default")
    elif _unparsed_only:
        verdict = "NON_VERIFIE"
        reasons = ("date_unparsed — les dates fournies sont illisibles, "
                   "la coherence n'est pas jugeable, pas declaree bonne")
    else:
        verdict = "MATCH"
        reasons = ("producer/creator and date order are coherent; "
                   "absence of contradiction is not proof of authorship, "
                   "only of self-consistency")

    note = ("ce rapport décrit la provenance qu'un document donne de "
            "lui-même, jamais son auteur ; l'absence de contradiction ne "
            "prouve ni l'absence d'IA ni l'honnêteté de l'auteur")

    return {
        "verdict": verdict,
        "reason": reasons,
        "issues": issues,
        "malleable": malleable,
        "structural": structural,
        "note": note,
    }


__all__ = ["ProvAuditError", "provenance_audit"]
