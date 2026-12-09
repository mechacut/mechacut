"""Closed-subset Markdown -> HTML (Bundle 7, TOOLS-50 #48).

Deliberately NOT a full CommonMark implementation and not a third-party
parser: this is the contract the server states and keeps forever. A
model that needs more composes more calls; a model that needs exactly
this gets byte-stable HTML out of it. Unknown constructs are escaped
text, never surprises.
"""

import html as _html
import re
import unicodedata


class RenderError(Exception):
    pass


_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^()\s]+)(?:\s+\"([^\"]*)\")?\)")
_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^()\s]+)(?:\s+\"([^\"]*)\")?\)")


def _safe_url(url):
    u = url.strip()
    low = u.lower()
    if low.startswith(("javascript:", "vbscript:", "data:")) and \
            not low.startswith("data:image/"):
        raise RenderError("url scheme refused: %r" % u[:30])
    return _html.escape(u, quote=True)


_HTML_TAG = re.compile(r"<[A-Za-z][A-Za-z0-9-]*(?:\s+[A-Za-z_:][A-Za-z0-9_.:-]*(?:\s*=\s*(?:[^\s\"'=<>`]+|'[^']*'|\"[^\"]*\"))?)*\s*/?>" r"|</[A-Za-z][A-Za-z0-9-]*\s*>" r"|<!---->|<!--(?!>|->)(?:(?!--).)*?[^-]-->" r"|<\?.*?\?>" r"|<![A-Za-z][^>]*>" r"|<!\[CDATA\[.*?\]\]>", re.S)


def _inline(line):
    # CommonMark 0.30 §6.6: "Text between `<` and `>` that looks like an HTML tag is parsed as a raw HTML tag and will be rendered in HTML without escaping."
    # Characters outside those tags are escaped.
    parts = _HTML_TAG.split(line)
    tags = _HTML_TAG.findall(line)
    out = []
    for i, part in enumerate(parts):
        out.append(_inline_text(part))
        if i < len(tags):
            out.append(tags[i])
    return "".join(out)


def _is_unicode_space(ch):
    """Line edges count as whitespace. CommonMark 0.30 §6.2."""
    if ch is None:
        return True
    if ch in " \t\n\x0b\x0c\r":
        return True
    return unicodedata.category(ch).startswith("Z")


def _is_unicode_punct(ch):
    # CommonMark 0.30 §2.1: an ASCII punctuation character, or Unicode category Pc, Pd, Pe, Pf, Pi, Po or Ps.
    return ch is not None and (ch in "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~" or unicodedata.category(ch).startswith("P"))


def _left_flanking(before, after):
    # not followed by whitespace, and either not followed by punctuation
    # or preceded by whitespace or punctuation.
    if _is_unicode_space(after):
        return False
    if not _is_unicode_punct(after):
        return True
    return _is_unicode_space(before) or _is_unicode_punct(before)


def _right_flanking(before, after):
    if _is_unicode_space(before):
        return False
    if not _is_unicode_punct(before):
        return True
    return _is_unicode_space(after) or _is_unicode_punct(after)


def _can_open_strong(before, after):
    # Rule 6: a double __ opens strong emphasis when it is left-flanking
    # and either not right-flanking, or right-flanking and preceded by punctuation.
    left, right = _left_flanking(before, after), _right_flanking(before, after)
    if not left:
        return False
    return (not right) or _is_unicode_punct(before)


def _can_close_strong(before, after):
    # Rule 8: a double __ closes strong emphasis when it is right-flanking
    # and either not left-flanking, or left-flanking and followed by punctuation.
    left, right = _left_flanking(before, after), _right_flanking(before, after)
    if not right:
        return False
    return (not left) or _is_unicode_punct(after)


def _strong_underscores(text):
    """A run of exactly two underscores is one delimiter run. One left-to-right pass with a stack
    (CommonMark 0.30 §6.2 'process emphasis': a closer takes the nearest opener); linear in len(text)."""
    n = len(text)
    marks = {}
    stack = []
    i = 0
    while i < n:
        if text[i] != "_":
            i += 1
            continue
        j = i + 1
        while j < n and text[j] == "_":
            j += 1
        if j - i == 2:
            before = text[i - 1] if i else None
            after = text[j] if j < n else None
            if stack and _can_close_strong(before, after):
                oi = stack.pop()
                marks[oi] = "<strong>"
                marks[i] = "</strong>"
            elif _can_open_strong(before, after):
                stack.append(i)
        i = j
    if not marks:
        return text
    out, last = [], 0
    for k in sorted(marks):
        out.append(text[last:k])
        out.append(marks[k])
        last = k + 2
    out.append(text[last:])
    return "".join(out)


def _inline_text(line):
    out = _html.escape(line, quote=False)
    stash = []

    tok = "\ue000"
    while tok in line:
        tok += "\ue000"

    def keep(h):
        stash.append(h)
        return "%s%d%s" % (tok, len(stash) - 1, tok)
    # images before links (link syntax is a subset of image syntax)
    out = _IMG_RE.sub(
        lambda m: '<img alt="%s" src="%s"%s>' % (
            keep(m.group(1)), keep(_safe_url(m.group(2))),
            ' title="%s"' % keep(_html.escape(m.group(3), quote=True))
            if m.group(3) else ""), out)
    out = _LINK_RE.sub(
        lambda m: '<a href="%s"%s>%s</a>' % (
            keep(_safe_url(m.group(2))),
            ' title="%s"' % keep(_html.escape(m.group(3), quote=True))
            if m.group(3) else "", m.group(1)), out)
    # CommonMark 0.30 §6.1: "First, line endings are converted to spaces."
    out = re.sub(r"`([^`]+)`", lambda m: "<code>%s</code>" % keep(m.group(1).replace("\n", " ")), out)
    # CommonMark 0.30 §6.5: an autolink is a scheme, a colon, and zero or more characters other
    # than ASCII control characters, space, < and >, inside <>; its text is literal.
    out = re.sub(r"&lt;[A-Za-z][A-Za-z0-9+.-]{1,31}:(?:(?!&[lg]t;)[^\s\x00-\x1f<>])*&gt;", lambda m: "&lt;" + keep(m.group(0)[4:-4]) + "&gt;", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", out)
    # CommonMark 0.30 §6.2: "A delimiter run is either a sequence of one or
    # more * characters that is not preceded or followed by a non-backslash-escaped
    # * character, or a sequence of one or more _ characters that is not preceded
    # or followed by a non-backslash-escaped _ character."
    # A run of two _ that can open and close strong emphasis, whose content does
    # not begin or end with whitespace, is <strong>. A run of one _ keeps the
    # emphasis rule below, and a _ beside another _ is not its own run.
    out = _strong_underscores(out)
    out = re.sub(
        r"(?<![^\W_])(?<![^\W_]_)(?<![^\W_]__)(?<![^\W_]___)"
        r"_(?![\s_])([^_<]*?[^\s_<])_"
        r"(?![^\W_])(?!_[^\W_])(?!__[^\W_])(?!___[^\W_])",
        _em_if_flanking(out), out)
    return re.sub(re.escape(tok) + r"(\d+)" + re.escape(tok), lambda m: stash[int(m.group(1))], out)


def _em_if_flanking(text):
    """CommonMark 0.30 §6.2: a single _ opens only if the character before it is whitespace or
    punctuation (or the line edge), and closes only if the character after it is. A symbol such as
    the cent sign is neither, so `¢_a_¢` stays literal."""
    def edge(ch):
        return _is_unicode_space(ch) or _is_unicode_punct(ch)

    def f(m):
        i, j = m.start(), m.end()
        before = text[i - 1] if i else None
        after = text[j] if j < len(text) else None
        return "<em>%s</em>" % m.group(1) if edge(before) and edge(after) else m.group(0)
    return f


_FENCE = "```"

# CommonMark 0.30 §4.6 block tags. "search" is not in 0.30.
_HTML_BLOCK_TAGS = {
    "address", "article", "aside", "base", "basefont", "blockquote", "body",
    "caption", "center", "col", "colgroup", "dd", "details", "dialog", "dir",
    "div", "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form",
    "frame", "frameset", "h1", "h2", "h3", "h4", "h5", "h6", "head", "header",
    "hr", "html", "iframe", "legend", "li", "link", "main", "menu",
    "menuitem", "nav", "noframes", "ol", "optgroup", "option", "p", "param",
    "section", "source", "summary", "table", "tbody", "td", "tfoot", "th",
    "thead", "title", "tr", "track", "ul",
}
_HTML_TAG_OPEN = re.compile(
    r"""<[A-Za-z][A-Za-z0-9-]*
        (?:\s+[A-Za-z_:][-A-Za-z0-9_.:]*
           (?:\s*=\s*(?:[^"'=<>`\s]+|'[^']*'|"[^"]*"))?
        )*
        \s*/?>\s*$""", re.VERBOSE)
_HTML_TAG_CLOSE = re.compile(r"</[A-Za-z][A-Za-z0-9-]*\s*>\s*$")


def _html_block_open(raw, in_para):
    """CommonMark 0.30 §4.6 start condition, or None.

    "All types of HTML blocks except type 7 may interrupt a paragraph. Blocks of type 7 may not interrupt a paragraph."
    """
    if raw.startswith("\t"):
        return None
    indent = len(raw) - len(raw.lstrip(" "))
    if indent > 3:
        return None
    s = raw[indent:]
    low = s.lower()
    for tag in ("script", "pre", "style", "textarea"):
        if low.startswith("<" + tag):
            rest = s[1 + len(tag):]
            if rest == "" or rest[0] in " \t>":
                return ("1", tag)
    if low.startswith("<!--"):
        return ("2", None)
    if low.startswith("<?"):
        return ("3", None)
    if len(s) >= 3 and s.startswith("<!") and s[2].isascii() and s[2].isalpha():
        return ("4", None)
    if low.startswith("<![cdata["):
        return ("5", None)
    m = re.match(r"</?([A-Za-z][A-Za-z0-9-]*)", s)
    if m and m.group(1).lower() in _HTML_BLOCK_TAGS:
        after = s[m.end():]
        if after == "" or after[0] in " \t>" or after.startswith("/>"):
            return ("6", None)
    if not in_para and ((_HTML_TAG_OPEN.match(s) and not re.match(r"<(pre|script|style|textarea)(?![A-Za-z0-9-])", low)) or _HTML_TAG_CLOSE.match(s)):
        return ("7", None)
    return None


def _html_block_end(kind, raw):
    low = raw.lower()
    if kind[0] == "1":
        return any(t in low for t in ("</pre>", "</script>", "</style>", "</textarea>"))
    if kind[0] == "2":
        return "-->" in raw
    if kind[0] == "3":
        return "?>" in raw
    if kind[0] == "4":
        return ">" in raw
    if kind[0] == "5":
        return "]]>" in raw
    return False


def md_render(text, heading_ids=False):
    if not isinstance(text, str):
        raise RenderError("markdown must be a string")
    if len(text) > 262144:
        raise RenderError("markdown capped at 256 KB")
    lines = text.replace("\r\n", "\n").split("\n")
    # A trailing newline is the end of the last line, not an extra blank line.
    if text.endswith("\n") and lines and lines[-1] == "":
        lines.pop()
    out = []
    para = []
    fence = None
    fence_lang = ""
    fence_buf = []
    list_mode = None          # None | "ul" | "ol"

    def flush_para():
        if para:
            out.append("<p>" + _inline("\n".join(para)) + "</p>")
            para.clear()

    def flush_list():
        nonlocal list_mode
        if list_mode:
            out.append("</ul>" if list_mode == "ul" else "</ol>")
            list_mode = None

    def flush_fence():
        nonlocal fence, fence_buf, fence_lang
        if fence is not None:
            code = _html.escape("\n".join(fence_buf), quote=False)
            attr = ' class="language-%s"' % _html.escape(
                fence_lang, quote=True) if fence_lang else ""
            out.append("<pre><code%s>%s</code></pre>" % (attr, code))
            fence, fence_buf, fence_lang = None, [], ""

    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if fence is not None:
            if stripped.startswith(_FENCE):
                flush_fence()
            else:
                fence_buf.append(raw)
            i += 1
            continue
        if stripped.startswith(_FENCE):
            flush_para()
            fence = True
            fence_lang = stripped[3:].strip().split(" ")[0]
            i += 1
            continue

        # CommonMark 0.30 §4.4: a line indented four spaces is a code block.
        # An HTML block allows at most three spaces, so this does not steal one.
        if not para and (raw.startswith("    ") or raw.startswith("\t")) and raw.strip():
            flush_list()
            code_lines = []
            while i < len(lines):
                ln = lines[i]
                if not ln.strip():
                    j = i + 1
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    if j < len(lines) and (lines[j].startswith("    ") or lines[j].startswith("\t")):
                        code_lines.append("")
                        i += 1
                        continue
                    break
                if ln.startswith("    "):
                    code_lines.append(ln[4:])
                elif ln.startswith("\t"):
                    code_lines.append(ln[1:])
                else:
                    break
                i += 1
            code = "\n".join(code_lines)
            if not code.endswith("\n"):
                code += "\n"
            out.append("<pre><code>%s</code></pre>" % _html.escape(code, quote=False))
            continue

        # CommonMark 0.30 §4.6: "An HTML block is a group of lines that is treated as raw HTML (and will not be escaped in HTML output)."
        html_kind = _html_block_open(raw, bool(para))
        if html_kind:
            flush_para()
            flush_list()
            block = [raw]
            if not _html_block_end(html_kind, raw):
                i += 1
                while i < len(lines):
                    if html_kind[0] in ("6", "7") and not lines[i].strip():
                        break
                    block.append(lines[i])
                    ended = _html_block_end(html_kind, lines[i])
                    i += 1
                    if ended:
                        break
            else:
                i += 1
            out.append("\n".join(block))
            continue

        # tables: consecutive |...| lines, header + separator + rows
        if stripped.startswith("|") and stripped.endswith("|"):
            flush_para()
            flush_list()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|") and \
                    lines[i].strip().endswith("|"):
                cells = [c.strip() for c in
                         lines[i].strip()[1:-1].split("|")]
                rows.append(cells)
                i += 1
            body = rows
            sep = (len(rows) >= 2 and rows[1] and
                   all(re.match(r"^:?-{3,}:?$", c) for c in rows[1]))
            if sep:
                head, body = rows[0], rows[2:]
            else:
                head = None
            t = ["<table>"]
            if head:
                t.append("<thead><tr>" + "".join(
                    "<th>%s</th>" % _inline(c) for c in head)
                    + "</tr></thead>")
            t.append("<tbody>")
            for r in body:
                t.append("<tr>" + "".join("<td>%s</td>" % _inline(c)
                                          for c in r) + "</tr>")
            t.append("</tbody></table>")
            out.append("\n".join(t))
            continue

        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            flush_para()
            flush_list()
            lvl = len(m.group(1))
            content = _inline(m.group(2).strip())
            attr = ""
            if heading_ids:
                sid = unicodedata.normalize("NFKD", m.group(2))
                sid = "".join(ch for ch in sid
                              if not unicodedata.combining(ch))
                sid = re.sub(r"[^a-z0-9]+", "-", sid.lower()).strip("-")
                attr = ' id="%s"' % sid
            out.append("<h%d%s>%s</h%d>" % (lvl, attr, content, lvl))
            i += 1
            continue

        if stripped == "---" or stripped == "***" or stripped == "___":
            flush_para()
            flush_list()
            out.append("<hr>")
            i += 1
            continue

        if re.match(r"^ {0,3}>", raw):
            flush_para()
            flush_list()
            inner_lines = []
            while i < len(lines) and re.match(r"^ {0,3}>", lines[i]):
                inner_lines.append(re.sub(r"^ {0,3}> ?", "", lines[i]))
                i += 1
            inner_md = "\n".join(inner_lines)
            wrapped = md_render(inner_md if inner_md.endswith("\n") or not inner_md else inner_md + "\n")
            prefix = '<div class="markdown">'
            inner = wrapped[len(prefix):-len("</div>")] if wrapped.startswith(prefix) else wrapped
            if inner.startswith("<p>") and "\n" not in inner and inner.endswith("</p>"):
                out.append("<blockquote>" + inner + "</blockquote>")
            else:
                out.append("<blockquote>\n" + inner + "\n</blockquote>")
            continue

        m = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m:
            flush_para()
            if list_mode != "ol":
                flush_list()
                out.append("<ol>")
                list_mode = "ol"
            item = m.group(2)
            if _html_block_open(item, False):
                out.append("<li>\n%s\n</li>" % item)
            else:
                out.append("<li>%s</li>" % _inline(item))
            i += 1
            continue
        m = re.match(r"^[-*+]\s+(.*)$", stripped)
        if m:
            flush_para()
            if list_mode != "ul":
                flush_list()
                out.append("<ul>")
                list_mode = "ul"
            item = m.group(1)
            if _html_block_open(item, False):
                out.append("<li>\n%s\n</li>" % item)
            else:
                out.append("<li>%s</li>" % _inline(item))
            i += 1
            continue

        if not stripped:
            flush_para()
            flush_list()
            i += 1
            continue

        flush_list()
        para.append(stripped)
        i += 1

    flush_para()
    flush_list()
    flush_fence()
    # lenient by documented contract: an unclosed fence just closes at EOF
    return "<div class=\"markdown\">" + "\n".join(out) + "</div>"


_DOC_CSS = (
    "body{margin:0;background:#faf9f7;color:#111;font:15px/1.65 "
    "Georgia,'Times New Roman',serif}"
    ".sheet{max-width:720px;margin:0 auto;padding:48px 40px;background:#fff;"
    "box-shadow:0 1px 4px rgba(0,0,0,.12)}"
    "h1,h2,h3{font-family:Helvetica,Arial,sans-serif;line-height:1.25}"
    "h1{font-size:26px;margin:0 0 18px}h2{font-size:20px;margin:26px 0 10px}"
    "h3{font-size:16px;margin:20px 0 8px}"
    "code,pre{font:13px/1.5 ui-monospace,Menlo,monospace;background:#f2f1ee;"
    "border-radius:6px}pre{padding:10px 12px;overflow-x:auto}"
    "table{border-collapse:collapse;margin:14px 0}td,th{border:1px solid #ccc;"
    "padding:5px 9px;font-size:14px}"
    "blockquote{margin:14px 0;padding:2px 16px;border-left:3px solid #c9b458;"
    "color:#333}"
    "@media print{body{background:#fff}.sheet{max-width:none;margin:0;"
    "padding:0;box-shadow:none}@page{margin:18mm 16mm}}"
)


def md_document(body_html, title=None):
    """Standalone printable page: A4-friendly CSS, print rules — Ctrl-P
    makes the PDF, the bytes stay deterministic."""
    import html as _h
    t = _h.escape(title or "Document", quote=True)
    return ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<title>%s</title><style>%s</style></head><body><div class=\"sheet\">"
            "%s</div></body></html>" % (t, _DOC_CSS, body_html))
