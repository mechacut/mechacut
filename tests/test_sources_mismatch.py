# -*- coding: utf-8 -*-
"""One example from the cited source for each corrected mismatch.

The example is the source's own where the source gives one. Where it
does not, the example is the one the mismatch row itself states.
"""
import struct

from fastapi.testclient import TestClient

import checkers
import main
import repair

client = TestClient(main.app)


def post(path, body):
    r = client.post(path, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_intent_check_type_json_schema_6_1_1():
    # JSON Schema Validation 2020-12 §6.1.1: the instance type must be
    # the type named by "type". places is an integer; email is a string.
    bad_places = post("/api/v1/intent/check", {
        "tool": "num_round", "args": {"places": "abc"}})
    assert bad_places["ok"] is False
    assert any(p["field"] == "places" for p in bad_places["problems"])
    bad_email = post("/api/v1/intent/check", {
        "tool": "validate_email", "args": {"email": 42}})
    assert bad_email["ok"] is False
    # a value of the declared type is unchanged: still ok
    ok = post("/api/v1/intent/check", {
        "tool": "num_round", "args": {"value": "1.25", "places": 2}})
    assert ok["ok"] is True


def test_csv_fix_rfc4180_crlf():
    # RFC 4180 §2, the sample records delimited by CRLF.
    body = post("/api/v1/csv/fix", {"csv": "aaa,bbb,ccc\r\nzzz,yyy,xxx\r\n"})
    assert body["output"] == "aaa,bbb,ccc\r\nzzz,yyy,xxx\r\n"


def test_json_canonical_rfc8785_appendix_b():
    # RFC 8785 Appendix B. 1e-06 is 0.000001; an integral 1.0 is "1".
    # style=pretty is not canonical (§3.2.1).
    one = struct.unpack(">d", bytes.fromhex("3eb0c6f7a0b5ed8d"))[0]
    tiny = struct.unpack(">d", bytes.fromhex("3eb0c6f7a0b5ed8c"))[0]
    text = repair.json_canonical({"n": [1.0, one, tiny]})
    assert text == '{"n":[1,0.000001,9.999999999999997e-7]}'
    r = client.post("/api/v1/json/canonical",
                    json={"input": {"b": 1}, "style": "pretty"})
    assert r.status_code == 400


def test_list_dedupe_rfc3986_and_rfc5321():
    # RFC 3986 §6.2.2.1 lowercases scheme and host. §6.1 forbids merging
    # a different fragment or a different trailing slash.
    urls = post("/api/v1/list/dedupe", {"mode": "url", "items": [
        "https://Example.com/a", "HTTPS://example.com/a",
        "https://example.com/a/", "https://example.com/a#f"]})
    assert urls["output"] == [
        "https://Example.com/a", "https://example.com/a/",
        "https://example.com/a#f"]
    assert urls["removed"] == 1
    # RFC 5321 §2.4: the local-part is case sensitive.
    mail = post("/api/v1/list/dedupe", {"mode": "email", "items": [
        "Local@Example.com", "local@example.com"]})
    assert mail["removed"] == 0


def test_date_deemed_cpr_6_26_email_before_and_after():
    # CPR 6.26 row 5, read from the rule (the PD examples were not
    # opened). 2026-11-20 is a Friday and a business day in England
    # and Wales. Before 4.30p.m. is that day; 4.30p.m. is not before.
    early = post("/api/v1/date/deemed", {
        "sent": "2026-11-20", "method": "email",
        "part": "england-and-wales", "sent_time": "16:29"})
    assert early["deemed_receipt"] == "2026-11-20"
    late = post("/api/v1/date/deemed", {
        "sent": "2026-11-20", "method": "email",
        "part": "england-and-wales", "sent_time": "16:30"})
    assert late["deemed_receipt"] == "2026-11-23"


def test_color_check_wcag_unrounded_ratio():
    # WCAG 2.2 contrast ratio, compared unrounded. The pair below is
    # the one the mismatch names: a true ratio of 4.4996 must not pass
    # AA just because it prints as 4.500. Black on white is the
    # definition's own 21:1.
    classic = post("/api/v1/color/check",
                   {"color": "#000000", "against": "#ffffff"})
    assert classic["contrast"]["ratio"] == 21
    assert classic["contrast"]["AA_normal"] is True
    # 4.4996 rounded to three decimals is 4.500 and used to pass.
    ratio = 4.4996
    # Solve (1+0.05)/(L+0.05) = ratio with the lighter channel white,
    # then find an sRGB grey whose relative luminance is that L.
    # Direct: feed the checker two colours whose luminances we measured.
    # #278196 on white: the unrounded ratio is just under 4.5 and the
    # printed ratio is 4.5. AA uses the unrounded ratio, so it fails.
    out = checkers.color_check("#278196", "#ffffff")
    assert out["contrast"]["ratio"] == 4.5
    assert out["contrast"]["AA_normal"] is False


def test_validate_email_rfc5321_address_literal_and_quoted():
    # RFC 5321 §4.1.2 address-literal. The familiar example is [192.0.2.1].
    ok = post("/api/v1/validate/email", {"email": "user@[192.0.2.1]"})
    assert ok["valid"] is True
    assert ok["domain"] == "[192.0.2.1]"
    # A quoted-string, not merely a pair of quotes. An unescaped quote
    # inside is not qtextSMTP.
    bad = client.post("/api/v1/validate/email",
                      json={"email": '"foo"bar"@example.com'})
    assert bad.status_code == 400
    good = post("/api/v1/validate/email",
                {"email": '"Joe Smith"@example.com'})
    assert good["local"] == '"Joe Smith"'
    # The 64-octet local-part limit stays (§4.5.3.1.1).
    long = client.post("/api/v1/validate/email",
                       json={"email": ("a" * 65) + "@example.com"})
    assert long.status_code == 400


def test_md_render_commonmark_html_block():
    # CommonMark 0.30 §4.6 example: a raw HTML block is not escaped,
    # and emphasis inside it is not parsed.
    html = post("/api/v1/md/render", {"markdown":
                "<div>\n*foo*\n</div>\n"})["html"]
    assert "<div>" in html and "*foo*" in html
    assert "&lt;div&gt;" not in html
    # A non-HTML paragraph is unchanged.
    plain = post("/api/v1/md/render", {"markdown": "say *hi* now"})["html"]
    assert "<em>hi</em>" in plain


def test_text_chunk_uax29_sb8():
    # UAX #29 SB8, the annex example shape: "e.g. this" is not a break.
    body = post("/api/v1/text/chunk", {
        "text": "Use e.g. this one. Then stop.",
        "budget": 8, "unit": "sentence"})
    assert [c["text"] for c in body["chunks"]] == [
        "Use e.g. this one.", "Then stop."]


def test_text_count_uax29_words_and_sentences():
    # Default UAX #29 boundaries: "don't 3.14 e-mail" gives 4 segments with a letter or number; "Use e.g. this one. Then stop." gives 2 sentences (SB8).
    words = post("/api/v1/text/count", {"text": "don't 3.14 e-mail"})
    assert words["words"] == 4
    sents = post("/api/v1/text/count",
                 {"text": "Use e.g. this one. Then stop."})
    assert sents["sentences"] == 2


def test_text_novel_words_uax29_greek():
    # UAX #29 AHLetter includes Greek. A new Greek word is a word.
    body = post("/api/v1/text/novel-words", {"items": [{
        "title": "note",
        "description": "note λόγος"}]})
    # The word is detected. The echoed form is casefolded, as before
    # (final sigma ς casefolds to σ).
    assert "λογοσ" in body["items"][0]["novel_words"]


def test_json_query_rfc9535_descendant():
    # RFC 9535 §2.5.2.3 Table 16, the $..j example (object key order:
    # the section does not stipulate it; this handler uses key order,
    # which visits "o" before "a").
    data = {"o": {"j": 1, "k": 2},
            "a": [5, 3, [{"j": 4}, {"k": 6}]]}
    body = post("/api/v1/json/query", {"data": data, "path": "$..j"})
    assert [r["value"] for r in body["results"]] == [1, 4]
    assert [r["path"] for r in body["results"]] == [
        "$.o.j", "$.a[2][0].j"]
    # A child query the grammar already had stays the same shape.
    child = post("/api/v1/json/query", {
        "data": {"users": [{"email": "a@x.io"}, {"email": "b@x.io"}]},
        "path": "$.users[*].email"})
    assert [r["path"] for r in child["results"]] == [
        "$.users[0].email", "$.users[1].email"]


def test_color_palette_css_color_4_rounding_and_missing_hue():
    # CSS Color 4 §7.1: hsl(60, 100%, 25%) is 127.5 before the 8-bit
    # step, and that step rounds towards +∞, so 128.
    assert checkers._hsl_to_rgb(60 / 360.0, 1.0, 0.25) == (128, 128, 0)
    # §7: hue of an achromatic color is missing. Complementary does not
    # invent a chromatic partner. #808080 stays #808080.
    grey = post("/api/v1/color/palette",
                {"color": "#808080", "scheme": "complementary", "steps": 2})
    assert grey["swatches"] == ["#808080", "#808080"]
    # Hue + 180° of pure red is cyan. CSS Color 4's own red example.
    red = post("/api/v1/color/palette",
               {"color": "#ff0000", "scheme": "complementary", "steps": 2})
    assert red["swatches"][1] == "#00ffff"


def test_json_canonical_utf16_key_order():
    # RFC 8785 §3.2.3 sample: emoji (U+1F600) precedes U+FB33.
    text = repair.json_canonical({
        "\u20ac": "Euro Sign",
        "\r": "Carriage Return",
        "\ufb33": "Hebrew Letter Dalet With Dagesh",
        "1": "One",
        "\U0001f600": "Emoji: Grinning Face",
        "\u0080": "Control",
        "\u00f6": "Latin Small Letter O With Diaeresis",
    })
    assert text.index("Emoji") < text.index("Hebrew")


def test_list_dedupe_percent_and_empty_path():
    # RFC 3986 §6.2.2.1 "%3a" versus "%3A", and §6.2.3 empty path ≡ "/".
    body = post("/api/v1/list/dedupe", {"mode": "url", "items": [
        "http://example.com/a%3a", "http://example.com/a%3A",
        "http://example.com", "http://example.com/",
        "http://example.com:/", "http://example.com:80/"]})
    assert body["output"] == ["http://example.com/a%3a", "http://example.com"]
    assert body["removed"] == 4


def test_validate_email_only_ipv6_tag():
    bad = client.post("/api/v1/validate/email",
                      json={"email": "user@[x-tag:abc]"})
    assert bad.status_code == 400
    ok = post("/api/v1/validate/email", {"email": "user@[ipv6:2001:db8::1]"})
    assert ok["valid"] is True


def test_date_deemed_proclaimed_bank_holidays():
    # gov.uk bank-holidays.json: 2026-12-28 is a substitute Boxing Day,
    # 2027-01-01 is New Year's Day, 2026-07-13 is the Boyne substitute.
    late = post("/api/v1/date/deemed", {
        "sent": "2026-12-24", "method": "email",
        "part": "england-and-wales", "sent_time": "17:00"})
    assert late["deemed_receipt"] == "2026-12-29"
    nye = post("/api/v1/date/deemed", {
        "sent": "2026-12-31", "method": "email",
        "part": "england-and-wales", "sent_time": "17:00"})
    assert nye["deemed_receipt"] == "2027-01-04"
    post_day = post("/api/v1/date/deemed", {
        "sent": "2026-12-30", "method": "first_class_post",
        "part": "england-and-wales"})
    assert post_day["deemed_receipt"] == "2027-01-04"
    ni = post("/api/v1/date/deemed", {
        "sent": "2026-07-10", "method": "email",
        "part": "northern-ireland", "sent_time": "17:00"})
    assert ni["deemed_receipt"] == "2026-07-14"


def test_text_count_thai_and_han_are_words():
    # UAX #29: a segment that contains a letter counts, including Thai and Han.
    assert post("/api/v1/text/count", {"text": "สวัสดีครับ"})["words"] == 7
    han = post("/api/v1/text/count", {"text": "日本語のテキストです。"})
    assert han["words"] >= 2


def test_money_baggage_into_the_cabin():
    # Regulation (EU) 2026/2202 Art. 1(16) / Reg. 261/2004 Art. 11a(1):
    # "into the cabin and at no extra cost".
    body = post("/api/v1/money/baggage", {
        "flight_date": "2027-11-02", "regime": "EU",
        "bag": "40x30x15"})
    assert body["personal_law"]["verdict"] == (
        "FREE into the cabin at no extra cost")
