# -*- coding: utf-8 -*-
"""Lot KITS-B — regressions independent oracle (eth / security / agent / pdf / units).

Chaque attendu est CALCULE A LA MAIN depuis une source externe
(EIP-55, PDF §7.3.4, SWHID v1.2, Eircode Address File Product Guide,
King Arthur, serverdex chars/4), jamais recopie de la sortie du module.
"""
import json
import struct
import zlib
from math import ceil

import pytest

import allowkit
import archikit
import contexttaxkit
import densitykit
import eth
import evalkit
import mclistkit
import pdftext
import pngkit
import redlines
import tooltrimkit
import units


# ---- 1. agent_contexttax : additivite avec une cle escappee ----
def test_contexttax_escaped_key_additivity():
    # Oracle : json.dumps echappe le guillemet, donc len(json.dumps(k)) est
    # la bonne mesure de char, pas len(k)+3.
    tool = {"name": "t", "a\"b": 1}
    canon = json.dumps(tool, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False)
    out = contexttaxkit.context_tax([tool])
    assert out["total_chars"] == len(canon)
    assert out["total_chars"] > 0


def test_contexttax_window_bool_rejected():
    with pytest.raises(contexttaxkit.ContextTaxError):
        contexttaxkit.context_tax([{"name": "t"}], window=True)


# ---- 2. agent_mcplist : meme garde int strict (bool != int) ----
def test_mcplist_declared_count_bool_rejected():
    with pytest.raises(mclistkit.ListError):
        mclistkit.mcp_list_completeness(
            [{"tools": [{"name": "a"}]}], declared_count=True)


# ---- 3. agent_tooltrim : les champs fold = ceil(total/4), pas la somme ----
def test_tooltrim_fold_estimate_ceil_total_div4():
    tools = [{"name": "tool_%03d" % i} for i in range(130)]
    out = tooltrimkit.tool_trim(tools, budget=1)
    pf = out["plan_folded"]
    assert pf["tools"] > 0
    assert pf["token_estimate"] == ceil(pf["chars"] / 4)


# ---- 4. check_allowlist : AMBIGUOUS, pas tranche par l'ordre des lignes ----
def test_allowlist_ambiguous_ceilings_both_orders():
    rules_a = [{"subject": "*", "action": "pay", "allow": True,
                "max_amount": "10"},
               {"subject": "*", "action": "pay", "allow": True,
                "max_amount": "1000"}]
    rules_b = [{"subject": "*", "action": "pay", "allow": True,
                "max_amount": "1000"},
               {"subject": "*", "action": "pay", "allow": True,
                "max_amount": "10"}]
    for rules in (rules_a, rules_b):
        out = allowkit.allow_check(rules, [{"subject": "x", "action": "pay",
                                            "amount": "50"}])
        assert out["verdicts"][0]["verdict"] == "AMBIGUOUS"


def test_allowlist_allow_truthy_string_rejected():
    with pytest.raises(allowkit.AllowError):
        allowkit.allow_check([{"subject": "*", "action": "*", "allow": "yes"}],
                             [{"subject": "x", "action": "*"}])


# ---- 5. check_redlines : typage, premier hit, quantificateurs bornes ----
def test_redlines_max_bytes_type_rejected():
    with pytest.raises(ValueError):
        redlines.check_redlines("hello", {"max_bytes": [1]})


def test_redlines_forbid_words_type_rejected():
    with pytest.raises(ValueError):
        redlines.check_redlines("pricing", {"forbid_words": "pricing"})


def test_redlines_first_violation_only():
    out = redlines.check_redlines("one two", {"forbid_words": ["one", "two"]})
    assert out["violations"] == 1
    assert out["first_violation"]["rule"] == "forbid_words:one"


def test_redlines_nested_quantifier_rejected():
    with pytest.raises(ValueError):
        redlines.check_redlines("a" * 27 + "!", {"forbid_regex": ["(a+)+$"]})


# ---- 6. crypto_address : ne retirer 0x que s'il est present ----
def test_crypto_address_no_prefix_checksum():
    # EIP-55 exemple 0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed ; sans
    # prefixe le 38-hex sautait le premier octet « 5a ».
    out = eth.eth_address("5aaeb6053f3e94c9b9a09f33669435e7ef1beaed")
    assert out["checksummed"] == "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"


# ---- 8. eth_selector : types canoniques, pas de non-ascii ----
def test_eth_selector_canonical():
    assert eth.eth_selector("transfer(address,uint256)")["selector"] \
        == "0xa9059cbb"


def test_eth_selector_rejects_noncanonical_and_nonascii():
    with pytest.raises(eth.EthError):
        eth.eth_selector("transfer(address,uint)")
    with pytest.raises(eth.EthError):
        eth.eth_selector("transfer(address,uint256\u00e9)")


# ---- 7. doc_text : octal §7.3.4, parens imbriques, b64 invalide ----
def test_pdf_literal_octal_escape():
    raw = b"(Hello \\(world\\) caf\\351)"
    data, _ = pdftext._pdf_string(raw, 0)
    assert data.decode("latin-1") == "Hello (world) caf\u00e9"


def test_pdf_literal_nested_parens():
    m = pdftext._TOK_RE.search(b"(Hello (world)) Tj")
    assert m is not None
    assert m.group("lit") == b"(Hello (world))"
    data, _ = pdftext._pdf_string(b"(Hello (world))", 0)
    assert data == b"Hello (world)"


def test_pdf_extract_text_invalid_b64_is_pdf_error():
    with pytest.raises(pdftext.PdfError):
        pdftext.extract_text("!!!!")


# ---- 9. eval_compare : strict ne repare pas une chaine scalaire ----
def test_eval_compare_strict_scalar_string_type():
    # "1.50" (chaine) vs 1.5 (nombre) : en strict c'est un desaccord de
    # forme (kind type), pas un OK — json.loads("1.50") == 1.5 etais un faux.
    out = evalkit.eval_compare("1.50", 1.5, strict_types=True)
    assert out["verdict"] == "WRONG"
    assert out["divergences"][0]["kind"] == "type"


# ---- 11. image_rightsize : refuser un cote < 1 (decode et cible) ----
def test_png_target_negative_side_rejected():
    img = {"w": 2, "h": 2, "depth": 8, "channels": 1,
           "rows": [[0, 0], [0, 0]]}
    with pytest.raises(pngkit.PngError):
        pngkit.rightsize(img, width=-5)


def test_png_decode_zero_width_rejected():
    def ck(t, d):
        cc = t + d
        return (struct.pack(">I", len(d)) + cc
                + struct.pack(">I", zlib.crc32(cc) & 0xffffffff))
    ihdr = struct.pack(">IIBBBBB", 0, 1, 8, 0, 0, 0, 0)  # width 0
    png = pngkit.PNG_SIG + ck(b"IHDR", ihdr) + ck(b"IEND", b"")
    with pytest.raises(pngkit.PngError):
        pngkit.decode(png)


# ---- 13. kitchen_density : l'oeuf est une piece, pas une cup ----
def test_density_egg_not_a_cup():
    with pytest.raises(densitykit.DensityError):
        densitykit.density({"ingredient": "egg (large, shelled)",
                            "amount": "1", "from": "cup", "to": "g"})


# ---- 14. pdf_provenance : la date doit exister ----
def test_pdf_date_impossible_day_returns_none():
    assert pdftext._pdf_date("D:20230229120000Z") is None
    assert pdftext._pdf_date("D:20230228120000Z") == "2023-02-28T12:00:00Z"


# ---- 15. swhid_compute : content sans content_b64 = 400 ----
def test_swhid_content_requires_content_b64():
    with pytest.raises(archikit.ArchError) as e:
        archikit.swhid_compute("content")
    assert "content_b64" in str(e.value)


# ---- 16. validate_postal : l'exception Eircode D6W ----
def test_postal_ie_d6w_exception():
    assert units.validate_postal("D6W FK12", "IE")["valid"] is True
    assert units.validate_postal("D6WFK12", "IE")["valid"] is True
    assert units.validate_postal("A65 F4E2", "IE")["valid"] is True
    assert units.validate_postal("A5W F4E2", "IE")["valid"] is False
