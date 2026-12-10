"""Chantier 3 - the 40 "no norm found" transforms of SOURCES_TABLE.tsv.

* 3 MISMATCH fixed (behaviour tests live in test_bundle78.py for
  invoice_validate_totals, in test_bundle170_tip.py for money_tip and here
  for recipe_consistency_check).
* 1 MATCH (recipe_invoice) and the 3 aligned rows carry the EN 16931-1 /
  Quebec sentences verbatim.
* 36 no-norm rows: exactly one category each.
    1 = calcul qui se verifie par lui-meme
    2 = operation a cote d'une norme qui ne la decrit pas (norm named, URL)
    3 = choix maison: liste, seuil ou vocabulaire Mechacut
Base: master b4afec2; branch lot/chantier3-no-norm.
"""
import csv
import io
from pathlib import Path

import main

ROOT = Path(__file__).resolve().parent.parent

with open(ROOT / "SOURCES_TABLE.tsv", encoding="utf-8", newline="") as fh:
    ROWS = list(csv.DictReader(io.StringIO(fh.read()), delimiter="\t",
                               quoting=csv.QUOTE_NONE))

# (transform, category, file, text of the cited line)
NO_NORM = [
    ('ledger_summary', 1, 'money.py', 'bal = bal + net'),
    ('money_split', 1, 'money.py', 'floors = [r.quantize(Decimal(1), rounding=ROUND_FLOOR) for r in raw]'),
    ('money_split_basket', 1, 'money.py', 'floors = [r.quantize(Decimal(1), rounding=ROUND_FLOOR) for r in raw]'),
    ('money_crossover', 1, 'crosskit.py', 'def run_crossover(args):'),
    ('money_points', 1, 'pointskit.py', 'def run_points(args):'),
    ('recipe_shop_reste', 1, 'ficheskit.py', 'def shop_reste(args):'),
    ('check_refs', 1, 'check.py', 'def check_refs(text, sources, kinds=None, case="fold"):'),
    ('text_select', 1, 'extract.py', 'def select_chunks(chunks, query, k=3, unit="word"):'),
    ('recipe_contact_verify', 1, 'main.py', 'def run_recipe_contact_verify(args: dict):'),
    ('batch', 2, 'main.py', 'def run_batch(args: dict):'),
    ('reshape_json', 2, 'reshape.py', 'def reshape(inp, mapping):'),
    ('csv_diff', 2, 'tables.py', 'def csv_diff(left, right, key):'),
    ('money_prorate', 2, 'money.py', 'def money_prorate(amount, cycle_start, cycle_end, service_start, service_end,'),
    ('money_settle', 2, 'settlementkit.py', 'def money_settle(advances, participants=None, share_mode="equal",'),
    ('money_bogo', 2, 'bogokit.py', 'def run_bogo(args):'),
    ('money_discount', 2, 'discountkit.py', 'def _step(step, price, qty):'),
    ('recipe_soldes2', 2, 'ficheskit.py', 'def soldes2(args):'),
    ('integrity_verify', 2, 'auditor.py', 'stable = len(observed) > 1 and len(set(observed)) == 1'),
    ('check_allowlist', 2, 'allowkit.py', 'def allow_check(rules, requests, default_deny=True):'),
    ('agent_toolcallboundary', 2, 'toolcallkit.py', 'def toolcall_boundary(text):'),
    ('intent_card', 3, 'intake.py', 'def build_card(utterance, schemas, route_fn, top_tools=3):'),
    ('intent_reflect', 3, 'reflectkit.py', 'def run_reflect(body):'),
    ('table_peek', 3, 'tables.py', 'def table_peek(rows):'),
    ('agent_modelid', 3, 'modelidkit.py', 'GRAMMAR = "org/name[:variant|#variant]"'),
    ('agent_resultcliff', 3, 'cliffkit.py', 'out["margin"] = cliff - n'),
    ('money_aging', 3, 'money.py', 'def money_aging(invoices, as_of, buckets=None):'),
    ('check_constraints', 3, 'check.py', 'def check_constraints(text, constraints, case="fold"):'),
    ('check_partial', 3, 'partialkit.py', 'def check_partial(data, expect):'),
    ('check_redlines', 3, 'redlines.py', 'def check_redlines(text, rules):'),
    ('check_target', 3, 'lockkit.py', 'def verdict(target, known, name, value):'),
    ('loop_doom_check', 3, 'loopkit.py', 'def loop_doom_check(calls, doom_min=3, cycles_min=2, storm_min=4):'),
    ('proposals_registry', 3, 'registry.py', 'def query(name=None, status=None, latest=None):'),
    ('text_claimsweep', 3, 'claimsweep.py', 'def sweep(text):'),
    ('extract_facts', 3, 'extract.py', 'def extract_facts(text, context_chars=30, group=None):'),
    ('recipe_facts', 3, 'extract.py', 'def recipe_facts(text, kinds=None, total=True):'),
    ('logic_rules', 3, 'rules.py', 'def logic_rules(facts, rules):'),
]

EN_RULES = ("BR-CO-10", "BR-CO-13", "BR-CO-14", "BR-CO-15", "BR-CO-17")
QUEBEC = ("any predetermined amount it contains that corresponds to a "
          "proportion of the price must be established on the basis of a "
          "price that excludes the Qu\u00e9bec sales tax and Canada\u2019s "
          "Goods and Services Tax;")


def _rows(name):
    return [r for r in ROWS if r["transform"] == name]


def test_table_shape():
    assert len(ROWS) == 266          # 263 rows + 3 second rows (bogo, discount, soldes2)
    assert all(len(r) == 15 for r in ROWS)
    assert len(NO_NORM) == 36
    assert sorted(c for _, c, _, _ in NO_NORM).count(1) == 9
    assert sorted(c for _, c, _, _ in NO_NORM).count(2) == 11
    assert sorted(c for _, c, _, _ in NO_NORM).count(3) == 16


def test_each_no_norm_row_has_exactly_one_category_and_a_real_line():
    for name, cat, fname, text in NO_NORM:
        rows = [r for r in _rows(name)
                if r["proposed_fix"].startswith("NO NORM row, category")]
        assert len(rows) == 1, name
        r = rows[0]
        assert r["proposed_fix"].startswith(
            "NO NORM row, category %d " % cat), name
        assert r["file"] == fname, name
        src = (ROOT / fname).read_text(encoding="utf-8").splitlines()
        assert src[int(r["line"]) - 1].strip() == text.strip(), (name, r["line"])
        if cat in (1, 3) and name not in ("money_split", "money_split_basket"):
            assert r["quote"].startswith(
                "No law or standard states this operation; the citation "
                "is the computation itself."), name
        if cat == 2:
            assert r["url"].startswith("https://"), name
            assert r["short_cite"] and r["short_cite"] in r["proposed_fix"], name
        assert r["match"].startswith(("formula", "verified")), name
        assert "not governed by" not in r["match"], name


def test_hamilton_rows_quote_the_definition():
    for name in ("money_split", "money_split_basket"):
        (r,) = [x for x in _rows(name)]
        assert r["url"] == "https://pure.iiasa.ac.at/id/eprint/752/1/PP-77-003.pdf"
        assert r["quote"].startswith("One such method, first proposed by "
                                     "Alexander Hamilton")


def test_three_prior_price_rows_keep_their_match_and_gain_a_second_row():
    for name in ("money_bogo", "money_discount", "recipe_soldes2"):
        rows = _rows(name)
        assert len(rows) == 2, name
        assert rows[0]["match"] == "MATCH" and "prior_price" in rows[0]["actual"]
        assert rows[1]["match"] == "formula"
        assert rows[1]["short_cite"] == "Directive 98/6/EC Article 6a"


def test_no_row_of_the_40_is_still_not_governed_by():
    names = {n for n, _, _, _ in NO_NORM} | {
        "invoice_validate_totals", "recipe_invoice",
        "recipe_consistency_check", "money_tip"}
    assert len(names) == 40
    for n in names:
        for r in _rows(n):
            assert not r["match"].startswith("not governed by"), n


def test_en16931_rows_quote_the_artefact_verbatim():
    for name in ("invoice_validate_totals", "recipe_invoice",
                 "recipe_consistency_check"):
        (r,) = _rows(name)
        assert r["match"] == "MATCH", name
        for rule in EN_RULES:
            assert "[%s]-" % rule in r["quote"], (name, rule)
        assert r["url"].endswith("/abstract/EN16931-model.sch"), name
    (r,) = _rows("invoice_validate_totals")
    assert "[BR-S-08]-" in r["quote"] and "[BR-DEC-23]-" in r["quote"]
    assert "round2(taxable * rate / 100)" in r["expected"]


def test_money_tip_row_quotes_quebec_91_8_1_b():
    (r,) = _rows("money_tip")
    assert r["quote"] == QUEBEC and r["match"] == "MATCH"
    assert r["section"] == "s. 91.8.1(b)"
    assert r["file"] == "tipkit.py"


def test_recipe_consistency_check_follows_en16931_through_the_totals_arm():
    """The recipe reports the verdict of invoice_validate_totals: the sum
    of per-line roundings (250 lines of 1.00 at 19.6 % -> 50.00) is
    CONTRADICTED, the one rounding per VAT category (49.00) is CONSISTENT
    ([BR-CO-17] tax = taxable x rate / 100, rounded to two decimals)."""
    lines = [{"qty": "1", "unit_price": "1.00", "tax_rate": "19.6"}
             for _ in range(250)]
    bad, err = main.run_recipe_consistency_check(
        {"lines": lines, "declared": {"tax": "50.00"}})
    assert err is None and bad["verdict"] == "CONTRADICTED"
    assert bad["totals"]["verdict"] == "CONTRADICTED"
    ok, err = main.run_recipe_consistency_check(
        {"lines": lines, "declared": {"tax": "49.00"}})
    assert err is None and ok["verdict"] == "CONSISTENT"
    tax = [c for c in ok["totals"]["checks"] if c["check"] == "tax"][0]
    assert tax["method"] == "category_sum" and tax["expected"] == "49.00"
