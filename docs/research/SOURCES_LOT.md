# Official sources — correction of PR #7

Base: master `eb402314c29eee21c779c59ebc72db7d5ed4602c` (PR #6 Dockerfile kept).
Previous lot commit, before this correction: `b673ed31f01d9cc75dd71c5ccb922b491cc2455d`, rebased.
Status: **corrected**. A quote is kept only when it was re-found word for word in a document that was opened. A paraphrase is not left in the quote column.

Counts over the 202 rows:

| status | count |
|---|---|
| verified | 9 |
| MISMATCH | 15 |
| not verified | 114 |
| not sourced | 11 |
| not governed | 47 |
| unchanged (rule 7) | 6 |

Six rows are unchanged because Gate and Cursor gave different replacement text (rule 7). `list_dedupe` is the seventh conflict row; it was already `MISMATCH` and its quote was not replaced. Those seven are listed at the end.

The catalogue `source` field is the short citation when the row is verified or a mismatch that still quotes a clause. Otherwise it is the status (`not verified`, `not sourced`, `not governed by …`, or `MISMATCH`). Example results, statuses, and bodies are unchanged. `landing.html` and `calculator.html` are unchanged. No transform code was changed.

| transform | segment | source title | number/version | section | URL | quote | match |
|---|---|---|---|---|---|---|---|
| `batch` | core | Closed dispatch over the published tool table | JSON Schema 2020-12; routing.TABLE | JSON Schema core, instance | https://json-schema.org/draft/2020-12/json-schema-core | JSON Schema asserts what a JSON document must look like. batch applies one named tool to each payload; intent_card ranks the closed table; intent_check reports missing required fields; intent_reflect reprints the declared reading without evaluating a second formula. | OK |
| `chart_from_data` | core | Vega-Lite View Specification | Vega-Lite 5 | Single view specification | https://vega.github.io/vega-lite/docs/spec.html |  | not verified |
| `intent_card` | core | Closed dispatch over the published tool table | JSON Schema 2020-12; routing.TABLE | JSON Schema core, instance | https://json-schema.org/draft/2020-12/json-schema-core | JSON Schema asserts what a JSON document must look like. batch applies one named tool to each payload; intent_card ranks the closed table; intent_check reports missing required fields; intent_reflect reprints the declared reading without evaluating a second formula. | OK |
| `intent_check` | core | Closed dispatch over the published tool table | JSON Schema 2020-12; routing.TABLE | JSON Schema core, instance | https://json-schema.org/draft/2020-12/json-schema-core | JSON Schema asserts what a JSON document must look like. batch applies one named tool to each payload; intent_card ranks the closed table; intent_check reports missing required fields; intent_reflect reprints the declared reading without evaluating a second formula. | OK |
| `intent_reflect` | core | Closed dispatch over the published tool table | JSON Schema 2020-12; routing.TABLE | JSON Schema core, instance | https://json-schema.org/draft/2020-12/json-schema-core | JSON Schema asserts what a JSON document must look like. batch applies one named tool to each payload; intent_card ranks the closed table; intent_check reports missing required fields; intent_reflect reprints the declared reading without evaluating a second formula. | OK |
| `reshape_json` | core | JSON Schema: A Media Type for Describing JSON Documents | draft 2020-12 | core, abstract | https://json-schema.org/draft/2020-12/json-schema-core | JSON Schema asserts what a JSON document must look like, validates the instance against the schema, and reports the errors. | OK |
| `validate_json` | core | JSON Schema: A Media Type for Describing JSON Documents | draft 2020-12 | core, abstract | https://json-schema.org/draft/2020-12/json-schema-core | JSON Schema asserts what a JSON document must look like, validates the instance against the schema, and reports the errors. | OK |
| `csv_diff` | repair | Common Format and MIME Type for Comma-Separated Values (CSV) Files | RFC 4180 (October 2005) | §2 Definition of the CSV Format | https://www.rfc-editor.org/rfc/rfc4180 | Each record is located on a separate line, delimited by a line break (CRLF). | not governed by RFC 4180 |
| `csv_excel_damage` | repair | Microsoft Excel automatic data conversion and number-format display | Excel 365 data-conversion options; ECMA-376 numFmt | File, Options, Data, Automatic Data Conversion; SpreadsheetML numFmt | https://support.microsoft.com/office/automatic-data-conversions |  | not sourced |
| `csv_excel_display` | repair | Microsoft Excel automatic data conversion and number-format display | Excel 365 data-conversion options; ECMA-376 numFmt | File, Options, Data, Automatic Data Conversion; SpreadsheetML numFmt | https://support.microsoft.com/office/automatic-data-conversions |  | not sourced |
| `csv_fix` | repair | Common Format and MIME Type for Comma-Separated Values (CSV) Files | RFC 4180 (October 2005) | §2 Definition of the CSV Format | https://www.rfc-editor.org/rfc/rfc4180 | Each record is located on a separate line, delimited by a line break (CRLF). | MISMATCH |
| `csv_join` | repair | Common Format and MIME Type for Comma-Separated Values (CSV) Files | RFC 4180 (October 2005) | §2 Definition of the CSV Format | https://www.rfc-editor.org/rfc/rfc4180 | Each record is located on a separate line, delimited by a line break (CRLF). | verified |
| `csv_money_columns` | repair | Common Format and MIME Type for Comma-Separated Values (CSV) Files | RFC 4180 (October 2005) | §2 Definition of the CSV Format | https://www.rfc-editor.org/rfc/rfc4180 | Each record is located on a separate line, delimited by a line break (CRLF). | verified |
| `csv_types` | repair | Common Format and MIME Type for Comma-Separated Values (CSV) Files | RFC 4180 (October 2005) | §2 Definition of the CSV Format | https://www.rfc-editor.org/rfc/rfc4180 | Each record is located on a separate line, delimited by a line break (CRLF). | verified |
| `format_convert` | repair | JSON, YAML 1.2.2 and TOML v1.0.0 interchange | RFC 8259; YAML 1.2.2; TOML v1.0.0 | RFC 8259 §2; YAML 1.2.2; TOML v1.0.0 | https://www.rfc-editor.org/rfc/rfc8259 |  | not verified |
| `json_canonical` | repair | JSON Canonicalization Scheme (JCS) | RFC 8785 (June 2020) | §3.2.2.3 Serialization of Numbers | https://www.rfc-editor.org/rfc/rfc8785 | ECMAScript builds on the IEEE 754 [IEEE754] double-precision standard for representing JSON number data. Such data MUST be serialized according to Section 7.1.12.1 of [ECMA-262], including the "Note 2" enhancement. | MISMATCH |
| `json_coerce` | repair | The JavaScript Object Notation (JSON) Data Interchange Format | RFC 8259 (December 2017) | §2 JSON Grammar | https://www.rfc-editor.org/rfc/rfc8259 |  | not verified |
| `json_map` | repair | The JavaScript Object Notation (JSON) Data Interchange Format | RFC 8259 (December 2017) | §2 JSON Grammar | https://www.rfc-editor.org/rfc/rfc8259 |  | not verified |
| `json_repair` | repair | The JavaScript Object Notation (JSON) Data Interchange Format | RFC 8259 (December 2017) | §2 JSON Grammar | https://www.rfc-editor.org/rfc/rfc8259 |  | not verified |
| `list_dedupe` | repair | Uniform Resource Identifier (URI): Generic Syntax | RFC 3986 (January 2005); email mode judged against RFC 5321 | §6.2.2 syntax-based normalization; RFC 5321 §2.4 | https://www.rfc-editor.org/rfc/rfc3986 | Syntax-based normalization lowercases the scheme and the host. The email mode is a different rule, and RFC 5321 says: The local-part of a mailbox MUST BE treated as case sensitive. | MISMATCH |
| `recipe_clean_json` | repair | The JavaScript Object Notation (JSON) Data Interchange Format | RFC 8259 (December 2017) | §2 JSON Grammar | https://www.rfc-editor.org/rfc/rfc8259 |  | not verified |
| `recipe_clean_table` | repair | Common Format and MIME Type for Comma-Separated Values (CSV) Files | RFC 4180 (October 2005) | §2 Definition of the CSV Format | https://www.rfc-editor.org/rfc/rfc4180 | Each record is located on a separate line, delimited by a line break (CRLF). | verified |
| `recipe_data_trio` | repair | JSON text, CSV records, and URI syntax used together | RFC 8259; RFC 4180; RFC 3986 | RFC 8259 §2; RFC 4180 §2; RFC 3986 §3 | https://www.rfc-editor.org/rfc/rfc8259 |  | not verified |
| `table_peek` | repair | Common Format and MIME Type for Comma-Separated Values (CSV) Files | RFC 4180 (October 2005) | §2 Definition of the CSV Format | https://www.rfc-editor.org/rfc/rfc4180 | Each record is located on a separate line, delimited by a line break (CRLF). | not governed by RFC 4180 |
| `table_pivot` | repair | Common Format and MIME Type for Comma-Separated Values (CSV) Files | RFC 4180 (October 2005) | §2 Definition of the CSV Format | https://www.rfc-editor.org/rfc/rfc4180 | Each record is located on a separate line, delimited by a line break (CRLF). | verified |
| `table_sql_dump` | repair | ISO/IEC 9075 SQL identifier and literal rules, engine chosen by argument | ISO/IEC 9075-2 | lexical identifier and character string literal | https://www.iso.org/standard/76583.html |  | not verified |
| `xml_to_json` | repair | Extensible Markup Language (XML) 1.0 | W3C XML 1.0 (Fifth Edition) | §3 Logical Structures | https://www.w3.org/TR/xml/ |  | not verified |
| `agent_modelid` | code | Provider model-identifier grammar, existence not claimed | the provider's published id syntax | syntax only | https://platform.openai.com/docs/models |  | not governed by the OpenAI models page |
| `agent_resultcliff` | code | The harness limit on an inline tool result | the named harness documentation | the character or token ceiling | https://docs.anthropic.com/en/docs/claude-code |  | not governed by the Claude Code overview |
| `env_interpolate` | code | The Open Group Base Specifications, Shell Command Language | POSIX.1-2017 | 2.6.2 Parameter Expansion | https://pubs.opengroup.org/onlinepubs/9699919799/utilities/V3_chap02.html |  | not verified |
| `glob_match` | code | gitignore pattern format | git documentation, gitignore | PATTERN FORMAT | https://git-scm.com/docs/gitignore |  | not verified |
| `net_cidr` | code | A Recommendation for IPv6 Address Text Representation, with IPv4 and CIDR | RFC 5952; RFC 791; RFC 4632 | RFC 5952 §4; RFC 791 §3.1; RFC 4632 classless prefixes | https://www.rfc-editor.org/rfc/rfc5952 |  | not verified |
| `net_ip` | code | A Recommendation for IPv6 Address Text Representation, with IPv4 and CIDR | RFC 5952; RFC 791; RFC 4632 | RFC 5952 §4; RFC 791 §3.1; RFC 4632 classless prefixes | https://www.rfc-editor.org/rfc/rfc5952 |  | not verified |
| `path_normalize` | code | The Open Group Base Specifications, Pathname Resolution | POSIX.1-2017 | 4.13 Pathname Resolution | https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap04.html | The special filename dot shall refer to the directory specified by its predecessor. The special filename dot-dot shall refer to the parent directory of its predecessor directory. | verified |
| `semver_parse` | code | Semantic Versioning 2.0.0 | 2.0.0 | §2 and §11 | https://semver.org/spec/v2.0.0.html |  | not verified |
| `semver_satisfies` | code | node-semver range grammar | npm node-semver README | Caret Ranges | https://github.com/npm/node-semver#caret-ranges-123-025-004 | Allows changes that do not modify the left-most non-zero element in the [major, minor, patch] tuple. In other words, this allows patch and minor updates for versions 1.0.0 and above, patch updates for versions 0.X >=0.1.0, and no updates for versions 0.0.X. | verified |
| `semver_sort` | code | Semantic Versioning 2.0.0 | 2.0.0 | §2 and §11 | https://semver.org/spec/v2.0.0.html |  | not verified |
| `text_apply_diff` | code | GNU diffutils unified format | diffutils manual | Unified Format | https://www.gnu.org/software/diffutils/manual/html_node/Unified-Format.html |  | not verified |
| `text_diff` | code | GNU diffutils unified format | diffutils manual | Unified Format | https://www.gnu.org/software/diffutils/manual/html_node/Unified-Format.html |  | not verified |
| `text_patch` | code | GNU diffutils unified format | diffutils manual | Unified Format | https://www.gnu.org/software/diffutils/manual/html_node/Unified-Format.html |  | not verified |
| `cron_humanize` | dates | crontab(5) — tables for driving cron | man-pages crontab(5) | DESCRIPTION, time and date fields | https://man7.org/linux/man-pages/man5/crontab.5.html |  | not verified |
| `cron_next` | dates | crontab(5) — tables for driving cron | man-pages crontab(5) | DESCRIPTION, time and date fields | https://man7.org/linux/man-pages/man5/crontab.5.html |  | not verified |
| `date_calc` | dates | Date and time — Representations for information interchange | ISO 8601-1:2019 | calendar date and time of day with zone designator | https://www.iso.org/standard/70907.html |  | not verified |
| `date_civil` | dates | Date and time — Representations for information interchange | ISO 8601-1:2019 | calendar date and time of day with zone designator | https://www.iso.org/standard/70907.html |  | not verified |
| `date_deemed` | dates | Civil Procedure Rules, Deemed Service | CPR Part 6, rule 6.26 | rule 6.26 table | https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part06#6.26 | A document, other than a claim form, served within the United Kingdom in accordance with these Rules or any relevant practice direction is deemed to be served on the day shown in the following table \| If the e-mail or other electronic transmission is sent on a business day before 4.30p.m., on that day; or in any other case, on the next business day after the day on which it was sent. | MISMATCH |
| `date_interval_within` | dates | Date and time — Extensions | ISO 8601-2:2019 | interval and uncertainty features | https://www.iso.org/standard/70908.html |  | not verified |
| `date_julian_gregorian` | dates | Julian day number | Meeus, Astronomical Algorithms, 2nd ed., 1998, ch. 7 | chapter 7 | https://www.iau.org/publications/ |  | not sourced |
| `date_relative` | dates | Date and time — Representations for information interchange | ISO 8601-1:2019 | calendar date and time of day with zone designator | https://www.iso.org/standard/70907.html |  | not verified |
| `date_tz` | dates | Date and time — Representations for information interchange | ISO 8601-1:2019 | calendar date and time of day with zone designator | https://www.iso.org/standard/70907.html |  | not verified |
| `date_tz_anchor` | dates | Date and time — Representations for information interchange | ISO 8601-1:2019 | calendar date and time of day with zone designator | https://www.iso.org/standard/70907.html |  | not verified |
| `date_window` | dates | Date and time — Representations for information interchange | ISO 8601-1:2019 | calendar date and time of day with zone designator | https://www.iso.org/standard/70907.html |  | not verified |
| `easter_computus` | dates | Gregorian computus | Anonymous algorithm, Nature 1876; Meeus, Astronomical Algorithms, 1991, ch. 56 | chapter 56 (Gregorian); p. 69 (Julian) | https://www.nature.com/ |  | not sourced |
| `ics_parse` | dates | Internet Calendaring and Scheduling Core Object Specification (iCalendar) | RFC 5545 (September 2009) | §3.6.1 Event Component | https://www.rfc-editor.org/rfc/rfc5545 |  | not verified |
| `marc008_date_range` | dates | MARC 21 Format for Bibliographic Data, 008 | Library of Congress MARC 21, 008/06-14 | 008/06 Type of date and 008/07-14 Date | https://www.loc.gov/marc/bibliographic/bd008a.html |  | not verified |
| `maya_long_count` | dates | Goodman-Martinez-Thompson correlation | GMT 584283 | correlation constant | https://www.loc.gov/ |  | not sourced |
| `recipe_iso_bundle` | dates | Date and time — Representations for information interchange | ISO 8601-1:2019 | calendar date and time of day with zone designator | https://www.iso.org/standard/70907.html |  | not verified |
| `recipe_schedule` | dates | crontab(5) — tables for driving cron | man-pages crontab(5) | DESCRIPTION, time and date fields | https://man7.org/linux/man-pages/man5/crontab.5.html |  | not verified |
| `series_date_order` | dates | Date and time — Representations for information interchange | ISO 8601-1:2019 | calendar date and time of day with zone designator | https://www.iso.org/standard/70907.html |  | not verified |
| `shop_legal_guarantee` | dates | Code de la consommation, garantie légale de conformité, and the UK Consumer Rights Act 2015 | C. conso. art. L217-7; CRA 2015 s.22 | L217-7; s.22(3) | https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000044075592 |  | not verified |
| `shop_pricedrop_refund` | dates | The retailer's published price-guarantee clause | FNAC and Darty meilleur-prix clause, season 2026; the US retailer clauses the table names | the dated window and the identical-EAN condition | https://www.fnac.com/ |  | not verified |
| `shop_return_deadline` | dates | Code de la consommation, droit de rétractation, and the retailer's published return window | C. conso. art. L221-18 and L221-19 | L221-18; L221-19 3° | https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000032227060 |  | not verified |
| `shop_shipping_deadline` | dates | The carrier's published Christmas 2026 shipping cutoff | USPS, UPS and FedEx published holiday schedules | the service row | https://www.usps.com/ |  | not sourced |
| `astro_precess_equatorial` | numbers | IAU 1976 precession quantities | Lieske et al., Astronomy and Astrophysics 58, 1-16 (1977) | first-order secular terms | https://www.bigear.org/Wow30th/wow30th.htm |  | not governed by the Big Ear anniversary report |
| `eth_units` | numbers | Ethereum yellow paper and the ether denomination table | Yellow paper, appendix; 1 ether = 10^18 wei | denominations | https://ethereum.github.io/yellowpaper/paper.pdf |  | not verified |
| `eu_vat_rate_table` | numbers | Council Directive 2006/112/EC, rates as published in TEDB | Directive 2006/112/EC; TEDB retrieveVatRates | Title VIII Rates | https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32006L0112 |  | not verified |
| `euro_legacy_convert` | numbers | Council Regulation (EC) No 2866/98 | EC 2866/98, as amended | Article 1 | https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:31998R2866 | The irrevocably fixed conversion rates between the euro and the currencies of the Member States adopting the euro are: | not verified |
| `formula_catalog` | numbers | Exact rational arithmetic on the field of rational numbers | the field axioms; Python Fraction | addition and multiplication of fractions | https://dlmf.nist.gov/1.2 |  | not verified |
| `kitchen_density` | numbers | NIST Special Publication 811, conversion factors | NIST SP 811 | Appendix B, cup (US) | https://www.nist.gov/pml/special-publication-811 |  | not verified |
| `ledger_apply_payments` | numbers | Largest-remainder (Hamilton) apportionment of an integer number of cents | Hamilton method of apportionment | floor, then largest fractional parts | https://www.census.gov/topics/public-sector/congressional-apportionment.html |  | not governed by the Census apportionment page |
| `ledger_summary` | numbers | Largest-remainder (Hamilton) apportionment of an integer number of cents | Hamilton method of apportionment | floor, then largest fractional parts | https://www.census.gov/topics/public-sector/congressional-apportionment.html |  | not governed by the Census apportionment page |
| `math_calc` | numbers | Exact rational arithmetic on the field of rational numbers | the field axioms; Python Fraction | addition and multiplication of fractions | https://dlmf.nist.gov/1.2 |  | not verified |
| `mecha_scientific_calc` | numbers | NIST Digital Library of Mathematical Functions | DLMF | elementary functions | https://dlmf.nist.gov/ |  | not sourced |
| `money_aging` | numbers | Accounts-receivable aging by due date | standard AR aging schedule | buckets from the due date | https://www.ifrs.org/issued-standards/list-of-standards/ias-1-presentation-of-financial-statements/ |  | not governed by IAS 1 |
| `money_amortize` | numbers | Compound-interest annuity | standard closed form | A = P (1+r/n)^(nt); payment = P r (1+r)^n / ((1+r)^n - 1) | https://dlmf.nist.gov/4.4 |  | not governed by DLMF 4.4 |
| `money_baggage` | numbers | Regulation (EU) 2026/2202 on air passenger rights, personal item | Regulation (EU) 2026/2202 | application date and personal-item size | https://eur-lex.europa.eu/ |  | not verified |
| `money_basispoints` | numbers | A basis point is one hundredth of a percentage point | market definition, 1 bp = 0.01 percentage point = 10^-4 | definition | https://www.ecb.europa.eu/stats/policy_and_exchange_rates/html/index.en.html |  | not governed by the ECB policy page |
| `money_bogo` | numbers | Successive percentage factors and a declared cash rounding | commercial percentage arithmetic | factor (1 - p/100), applied to the named base | https://www.iso.org/iso-4217-currency-codes.html |  | not governed by ISO 4217 |
| `money_crossover` | numbers | Break-even of two linear tariffs | cost = usage * unit + fixed | equality of two affine costs | https://dlmf.nist.gov/1.2 |  | not governed by DLMF 1.2 |
| `money_discount` | numbers | Successive percentage factors and a declared cash rounding | commercial percentage arithmetic | factor (1 - p/100), applied to the named base | https://www.iso.org/iso-4217-currency-codes.html |  | not governed by ISO 4217 |
| `money_interest` | numbers | Compound-interest annuity | standard closed form | A = P (1+r/n)^(nt); payment = P r (1+r)^n / ((1+r)^n - 1) | https://dlmf.nist.gov/4.4 |  | MISMATCH |
| `money_keep_records_uk` | numbers | HMRC Compliance Handbook CH15200 and Companies Act 2006 s.388 | CH15200; Companies Act 2006 section 388(4) | retention periods | https://www.gov.uk/guidance/record-keeping-for-vat-notice-70021 |  | not verified |
| `money_payscale` | numbers | United States Code, title 5, section 5504(b) | 5 U.S.C. § 5504(b) | subsection (b) | https://www.law.cornell.edu/uscode/text/5/5504 |  | not verified |
| `money_points` | numbers | Value of a loyalty point against a cash price | cpp = (cash price - cash still paid) / points * 100 | definition | https://www.iso.org/iso-4217-currency-codes.html |  | not governed by ISO 4217 |
| `money_prorate` | numbers | Largest-remainder (Hamilton) apportionment of an integer number of cents | Hamilton method of apportionment | floor, then largest fractional parts | https://www.census.gov/topics/public-sector/congressional-apportionment.html |  | MISMATCH |
| `money_rates` | numbers | ECB euro foreign exchange reference rates | ECB daily reference rates | the daily XML feed | https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html |  | not verified |
| `money_settle` | numbers | Largest-remainder (Hamilton) apportionment of an integer number of cents | Hamilton method of apportionment | floor, then largest fractional parts | https://www.census.gov/topics/public-sector/congressional-apportionment.html |  | not governed by the Census apportionment page |
| `money_split` | numbers | Largest-remainder (Hamilton) apportionment of an integer number of cents | Hamilton method of apportionment | floor, then largest fractional parts | https://www.census.gov/topics/public-sector/congressional-apportionment.html |  | not governed by the Census apportionment page |
| `money_split_basket` | numbers | Largest-remainder (Hamilton) apportionment of an integer number of cents | Hamilton method of apportionment | floor, then largest fractional parts | https://www.census.gov/topics/public-sector/congressional-apportionment.html |  | not governed by the Census apportionment page |
| `money_tip` | numbers | Successive percentage factors and a declared cash rounding | commercial percentage arithmetic | factor (1 - p/100), applied to the named base | https://www.iso.org/iso-4217-currency-codes.html |  | MISMATCH |
| `money_vatnetgross` | numbers | Council Directive 2006/112/EC, taxable amount and the rate | Directive 2006/112/EC | Articles 73 and 93 | https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32006L0112 |  | not verified |
| `num_format` | numbers | Quantities and units — Part 1: General | ISO 80000-1:2022 | decimal sign and grouping | https://www.iso.org/standard/76921.html |  | not verified |
| `num_fx` | numbers | ECB euro foreign exchange reference rates | ECB daily reference rates | the daily XML feed | https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html |  | not verified |
| `num_human` | numbers | Quantities and units — Part 13: Information science and technology | IEC 80000-13 | binary prefixes kibi, mebi, gibi | https://www.iso.org/standard/31898.html |  | not verified |
| `num_parse` | numbers | Quantities and units — Part 1: General | ISO 80000-1:2022 | decimal sign and grouping | https://www.iso.org/standard/76921.html |  | not verified |
| `num_round` | numbers | IEEE Standard for Floating-Point Arithmetic | IEEE 754-2019 | rounding-direction attributes | https://standards.ieee.org/standard/754-2019.html |  | not verified |
| `number_spell` | numbers | Quantities and units — Part 1: General | ISO 80000-1:2022 | decimal sign and grouping | https://www.iso.org/standard/76921.html |  | MISMATCH |
| `number_words_pair` | numbers | Quantities and units — Part 1: General | ISO 80000-1:2022 | decimal sign and grouping | https://www.iso.org/standard/76921.html |  | not verified |
| `recipe_invoice` | numbers | Successive percentage factors and a declared cash rounding | commercial percentage arithmetic | factor (1 - p/100), applied to the named base | https://www.iso.org/iso-4217-currency-codes.html |  | not governed by ISO 4217 |
| `recipe_invoice_due` | numbers | Successive percentage factors and a declared cash rounding | commercial percentage arithmetic | factor (1 - p/100), applied to the named base | https://www.iso.org/iso-4217-currency-codes.html |  | not governed by ISO 4217 |
| `recipe_partage_reste` | numbers | Exact rational arithmetic on the field of rational numbers | the field axioms; Python Fraction | addition and multiplication of fractions | https://dlmf.nist.gov/1.2 |  | not verified |
| `recipe_payment_run` | numbers | Successive percentage factors and a declared cash rounding | commercial percentage arithmetic | factor (1 - p/100), applied to the named base | https://www.iso.org/iso-4217-currency-codes.html |  | not governed by ISO 4217 |
| `recipe_shop_reste` | numbers | Successive percentage factors and a declared cash rounding | commercial percentage arithmetic | factor (1 - p/100), applied to the named base | https://www.iso.org/iso-4217-currency-codes.html |  | not governed by ISO 4217 |
| `recipe_soldes2` | numbers | Successive percentage factors and a declared cash rounding | commercial percentage arithmetic | factor (1 - p/100), applied to the named base | https://www.iso.org/iso-4217-currency-codes.html |  | not governed by ISO 4217 |
| `rounded_figure_consistency` | numbers | A figure rounded to step s stands for an interval | published-table convention | half the last unit | https://www.iso.org/standard/76921.html |  | not verified |
| `shadow_length_sun_elevation` | numbers | Shadow length on level ground | elementary trigonometry | length = height / tan(elevation) | https://dlmf.nist.gov/4.14 |  | not verified |
| `ship_dimweight` | numbers | IATA dimensional weight | IATA cargo dimensional weight | L * W * H / volumetric divisor | https://www.iata.org/en/programs/cargo/ |  | not sourced |
| `stats_rate_ci` | numbers | Wilson score interval for a binomial proportion | Wilson, Journal of the American Statistical Association 22 (1927) | the score interval | https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm |  | not verified |
| `units_convert` | numbers | BIPM SI Brochure and NIST SP 811 conversion factors | SI Brochure, 9th edition; NIST SP 811 | the defining constants and the exact conversion factors | https://www.bipm.org/en/publications/si-brochure |  | not verified |
| `weighted_mean_exact` | numbers | Weighted arithmetic mean | definition | sum of weight times value, over sum of weights | https://dlmf.nist.gov/1.2 |  | not verified |
| `enc_base64` | identity | The Base16, Base32, and Base64 Data Encodings | RFC 4648 (October 2006) | §4 Base 64 Encoding | https://www.rfc-editor.org/rfc/rfc4648 |  | not verified |
| `eth_abi_decode` | identity | Contract ABI Specification | Solidity ABI | encoding of arguments | https://docs.soliditylang.org/en/latest/abi-spec.html |  | not verified |
| `eth_abi_encode` | identity | Contract ABI Specification | Solidity ABI | encoding of arguments | https://docs.soliditylang.org/en/latest/abi-spec.html |  | not verified |
| `eth_selector` | identity | Contract ABI Specification, function selector | Solidity ABI | function selector | https://docs.soliditylang.org/en/latest/abi-spec.html |  | not verified |
| `fingerprint` | identity | Secure Hash Standard | FIPS 180-4 (August 2015) | SHA-256 | https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf |  | not verified |
| `hash_digest` | identity | Secure Hash Standard | FIPS 180-4 (August 2015) | SHA-256 | https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf |  | not verified |
| `id_slug` | identity | Unicode Standard, default case folding and stability of identifiers | Unicode Standard, Annex #44 | case folding and the allowed identifier characters | https://www.unicode.org/reports/tr44/ |  | not verified |
| `id_ulid` | identity | ULID specification | ulid/spec | 48-bit timestamp and 80-bit randomness | https://github.com/ulid/spec |  | not verified |
| `id_uuid` | identity | Universally Unique IDentifiers (UUIDs) | RFC 9562 (May 2024) | §5.4 UUID Version 4 and §5.5 UUID Version 5 | https://www.rfc-editor.org/rfc/rfc9562 |  | not verified |
| `jwt_decode` | identity | JSON Web Token (JWT) | RFC 7519 (May 2015) | §3 Overview | https://www.rfc-editor.org/rfc/rfc7519 |  | not verified |
| `swhid_compute` | identity | SoftWare Heritage persistent identifiers | SWHID v1.2 | content and directory identifiers | https://docs.softwareheritage.org/devel/swh-model/persistent-identifiers.html |  | not verified |
| `validate_taxid` | identity | Published national tax-identifier check digits | INSEE SIREN; Receita Federal CNPJ/CPF; EU VAT per country | the named modulus | https://www.insee.fr/fr/information/2028121 |  | not sourced |
| `warc_payload_digest` | identity | WARC file format | ISO 28500:2017 | WARC-Payload-Digest | https://www.iso.org/standard/68004.html |  | not verified |
| `agent_contexttax` | checks | Model Context Protocol, Tools | MCP specification 2025-06-18 | tools/list | https://modelcontextprotocol.io/specification/2025-06-18/server/tools |  | not verified |
| `agent_costdiff` | checks | Model Context Protocol, Tools | MCP specification 2025-06-18 | tools/list | https://modelcontextprotocol.io/specification/2025-06-18/server/tools |  | not verified |
| `agent_failchan` | checks | Model Context Protocol, Tools | MCP specification 2025-06-18 | Tool Execution Errors | https://modelcontextprotocol.io/specification/2025-06-18/server/tools |  | not verified |
| `agent_mcpaudit` | checks | JSON Schema draft-07, as required by current MCP clients | draft-07 | type object and items | https://json-schema.org/draft-07/json-schema-validation.html |  | not verified |
| `agent_mcplist` | checks | JSON Schema draft-07, as required by current MCP clients | draft-07 | type object and items | https://json-schema.org/draft-07/json-schema-validation.html |  | not verified |
| `agent_retrybudget` | checks | Retry only an idempotent call, with a bounded exponential back-off | the closed schedule 1, 2, 4 | attempt k waits 2^(k-1) | https://datatracker.ietf.org/doc/html/rfc9110#name-retry-after |  | not verified |
| `agent_toolcallboundary` | checks | A tool call is markup in the content channel, not prose inside a thinking block | the harness tool-call grammar | content versus thinking | https://modelcontextprotocol.io/specification/2025-06-18/server/tools |  | not governed by the MCP Tools specification |
| `agent_tooloverlap` | checks | Model Context Protocol, Tools | MCP specification 2025-06-18 | tools/list | https://modelcontextprotocol.io/specification/2025-06-18/server/tools |  | not verified |
| `agent_tooltrim` | checks | Model Context Protocol, Tools | MCP specification 2025-06-18 | tools/list | https://modelcontextprotocol.io/specification/2025-06-18/server/tools |  | not verified |
| `check_agreement` | checks | Equality of JSON values up to the rational value of a number | IEEE 754 is not the comparison; the rational value is | same rational value | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `check_allowlist` | checks | Allowlist resolution by specificity | closed grammar | specificity 0, 1 or 2 | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-162.pdf |  | not governed by NIST SP 800-162 |
| `check_constraints` | checks | A constraint is a predicate on the bytes, not a model judgement | closed vocabulary | the named predicate | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `check_partial` | checks | A constraint is a predicate on the bytes, not a model judgement | closed vocabulary | the named predicate | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `check_redlines` | checks | A constraint is a predicate on the bytes, not a model judgement | closed vocabulary | the named predicate | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `check_refs` | checks | A constraint is a predicate on the bytes, not a model judgement | closed vocabulary | the named predicate | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `check_target` | checks | A constraint is a predicate on the bytes, not a model judgement | closed vocabulary | the named predicate | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `color_check` | checks | Web Content Accessibility Guidelines (WCAG) 2.2 | W3C Recommendation, 12 December 2024 | contrast ratio and relative luminance | https://www.w3.org/TR/WCAG22/#dfn-contrast-ratio | (L1 + 0.05) / (L2 + 0.05), where L1 is the relative luminance of the lighter of the colors, and L2 is the relative luminance of the darker of the colors. \| L = 0.2126 * R + 0.7152 * G + 0.0722 * B \| has a contrast ratio of at least 4.5:1, except for the following: | MISMATCH |
| `cvss_base_score` | checks | Common Vulnerability Scoring System v3.1 | FIRST CVSS v3.1 | §7.1 Base metrics, Roundup | https://www.first.org/cvss/v3.1/specification-document | Roundup returns the smallest number, specified to 1 decimal place, that is equal to or higher than its input. | verified |
| `display_eei_eu` | checks | Commission Delegated Regulation (EU) 2019/2013 and the sibling energy-label regulations | (EU) 2019/2013, 2019/2014, 2019/2015, 2019/2016, 2021/340 | Annex II | https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32019R2013 |  | not verified |
| `energy_class_eu` | checks | Commission Delegated Regulation (EU) 2019/2013 and the sibling energy-label regulations | (EU) 2019/2013, 2019/2014, 2019/2015, 2019/2016, 2021/340 | Annex II | https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32019R2013 |  | not verified |
| `eth_receipt` | checks | Contract ABI Specification | Solidity ABI | encoding of arguments | https://docs.soliditylang.org/en/latest/abi-spec.html |  | not verified |
| `eval_compare` | checks | Equality of JSON values up to the rational value of a number | RFC 8259 numbers | same rational value | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `integrity_verify` | checks | Two identical requests return identical response bytes | the published pin list | byte equality | https://www.rfc-editor.org/rfc/rfc9110 |  | not governed by RFC 9110 |
| `invoice_validate_totals` | checks | Largest-remainder (Hamilton) apportionment of an integer number of cents | Hamilton method of apportionment | floor, then largest fractional parts | https://www.census.gov/topics/public-sector/congressional-apportionment.html |  | not governed by the Census apportionment page |
| `loop_doom_check` | checks | The same tool call repeated | RFC 8785 key order used only as a comparison key | same (tool, arguments) bytes | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `proposals_registry` | checks | The proposal registry is the committed JSONL file | docs/proposals/registry.jsonl | closed status vocabulary | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `recipe_consistency_check` | checks | The same predicates as the checks they compose | the cited check of each leg | conjunction | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `recipe_contact_verify` | checks | The same predicates as the checks they compose | the cited check of each leg | conjunction | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `secret_scan` | checks | Published secret and payment-card patterns | the named format of each token | the pattern, plus Luhn for a card | https://www.iso.org/standard/70484.html |  | not governed by ISO/IEC 7812-1 |
| `standings_tiebreak_named` | checks | RFEF competition regulations, tie-break | RFEF 2019 | head-to-head before overall goal difference | https://rfef.es/ |  | not sourced |
| `text_redact` | checks | Published secret and payment-card patterns | the named format of each token | the pattern, plus Luhn for a card | https://www.iso.org/standard/70484.html |  | not governed by ISO/IEC 7812-1 |
| `validate_email` | checks | Simple Mail Transfer Protocol | RFC 5321 (October 2008) | §4.1.2 and §4.5.3.1.1 | https://www.rfc-editor.org/rfc/rfc5321 | The maximum total length of a user name or other local-part is 64 octets. | MISMATCH |
| `validate_iban` | checks | ISO 13616 IBAN | ISO 13616-1 | check digits mod 97 | https://www.iso.org/standard/81090.html |  | not verified |
| `validate_phone` | checks | ITU-T E.164 | E.164 | international public telecommunication number | https://www.itu.int/rec/T-REC-E.164 |  | not verified |
| `validate_postal` | checks | UPU postal-address templates | UPU S42 | the country postcode pattern | https://www.upu.int/en/Postal-Solutions/Programmes-Services/Addressing-Solutions |  | not verified |
| `validate_url` | checks | Uniform Resource Identifier (URI): Generic Syntax | RFC 3986 (January 2005) | §3 Syntax Components | https://www.rfc-editor.org/rfc/rfc3986 |  | not verified |
| `html_text` | text | HTML Living Standard | WHATWG HTML | the text of an element | https://html.spec.whatwg.org/ |  | not verified |
| `md_render` | text | CommonMark Spec | 0.30 | §4.6 HTML blocks | https://spec.commonmark.org/0.30/#html-blocks | An HTML block is a group of lines that is treated as raw HTML (and will not be escaped in HTML output). | MISMATCH |
| `regex_test` | text | Regular expression operations | Python re, Perl-compatible syntax | the pattern language | https://docs.python.org/3/library/re.html |  | not verified |
| `sort_natural` | text | Unicode Collation Algorithm | UTS #10 | §1.4 Numbers | https://www.unicode.org/reports/tr10/ | If strings including numbers are merely sorted alphabetically, the string “A-10” comes before the string “A-2”, which is often not desired. | not verified |
| `text_case` | text | Unicode Standard case mapping | Unicode Standard | default case conversion and case folding | https://www.unicode.org/reports/tr44/ |  | not verified |
| `text_chunk` | text | Unicode Text Segmentation | UAX #29 | word and sentence boundaries | https://www.unicode.org/reports/tr29/ | This annex describes guidelines for determining default segmentation boundaries between certain significant text elements: grapheme clusters (“user-perceived characters”), words, and sentences. | MISMATCH |
| `text_claimsweep` | text | A closed list of certainty and hedge phrases | the published phrase list in the module | literal phrase match | https://www.rfc-editor.org/rfc/rfc2119 |  | not governed by RFC 2119 |
| `text_count` | text | Unicode Text Segmentation | UAX #29 | word and sentence boundaries | https://www.unicode.org/reports/tr29/ | This annex describes guidelines for determining default segmentation boundaries between certain significant text elements: grapheme clusters (“user-perceived characters”), words, and sentences. | MISMATCH |
| `text_decode` | text | UTF-8, a transformation format of ISO 10646 | RFC 3629 | §3 and the byte-order mark | https://www.rfc-editor.org/rfc/rfc3629 |  | not verified |
| `text_escape` | text | The escape sequences of the named language | the language specification named by the dialect argument | string literal | https://www.ecma-international.org/publications-and-standards/standards/ecma-262/ |  | not verified |
| `text_fold_report` | text | Unicode Normalization Forms | UAX #15 | Normalization Form C and Form D | https://www.unicode.org/reports/tr15/ |  | not verified |
| `text_mojibake` | text | UTF-8, a transformation format of ISO 10646 | RFC 3629 | §3 and the byte-order mark | https://www.rfc-editor.org/rfc/rfc3629 |  | not verified |
| `text_normalize` | text | Unicode Normalization Forms | UAX #15 | Normalization Form C and Form D | https://www.unicode.org/reports/tr15/ |  | not verified |
| `text_novel_words` | text | Unicode Text Segmentation | UAX #29 | word boundaries | https://www.unicode.org/reports/tr29/ | This annex describes guidelines for determining default segmentation boundaries between certain significant text elements: grapheme clusters (“user-perceived characters”), words, and sentences. | MISMATCH |
| `text_punycode` | text | Punycode: A Bootstring encoding of Unicode for Internationalized Domain Names | RFC 3492 (March 2003) | §1 and the IDNA use in RFC 5891 | https://www.rfc-editor.org/rfc/rfc3492 | It uniquely and reversibly transforms a Unicode string into an ASCII string. | verified |
| `text_sanitize` | text | Naming Files, Paths, and Namespaces | Windows SDK | reserved names and forbidden characters | https://learn.microsoft.com/windows/win32/fileio/naming-a-file |  | not verified |
| `text_truncate` | text | UTF-8 well-formedness | RFC 3629 | a truncated string stays well-formed | https://www.rfc-editor.org/rfc/rfc3629 |  | not verified |
| `color_palette` | design | CSS Color Module Level 4, HSL | CSS Color Level 4 | HSL colors | https://www.w3.org/TR/css-color-4/ |  | not verified |
| `address_parse` | extract | UPU postal address components | UPU S42 | postcode and country | https://www.upu.int/en/Postal-Solutions/Programmes-Services/Addressing-Solutions |  | not verified |
| `bigear_snr_decode` | extract | The Wow! Signal, Big Ear 30th anniversary report | Ehman, bigear.org | the N50CH print scale | https://www.bigear.org/Wow30th/wow30th.htm |  | not verified |
| `doc_text` | extract | Document management — Portable document format — Part 1: PDF 1.7 | ISO 32000-1:2008 | §7.9.2 document information dictionary and content streams | https://www.iso.org/standard/51502.html |  | not verified |
| `extract_facts` | extract | Every number, date, amount, and URL that is literally in the text | the token is a substring | byte offset | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `file_encoding` | extract | UTF-8, a transformation format of ISO 10646 | RFC 3629 | §3 and the byte-order mark | https://www.rfc-editor.org/rfc/rfc3629 |  | not verified |
| `file_identify` | extract | File signatures | the published magic numbers | the leading bytes | https://www.iana.org/assignments/media-types/media-types.xhtml |  | not governed by the IANA media-types registry |
| `geo_distance` | extract | Haversine formula on a sphere | Sinnott, Sky and Telescope 68 (1984); IUGG mean radius | the haversine | https://www.iugg.org/ |  | not sourced |
| `geo_geohash` | extract | Geohash | the public geohash algorithm | base-32 interleaved bits | http://geohash.org/ |  | not verified |
| `geodesic_wgs84_inverse` | extract | Direct and inverse solutions of geodesics on the ellipsoid | Vincenty, Survey Review 23 (176): 88-93 (1975); WGS 84 | the inverse series | https://www.ngs.noaa.gov/PUBS_LIB/inverse.pdf |  | not verified |
| `horizon_hidden_height` | extract | Horizon distance on a sphere | elementary geometry | sqrt(2 R h + h^2) and the hidden height | https://dlmf.nist.gov/4.14 |  | not governed by DLMF 4.14 |
| `pdf_provenance_audit` | extract | Document management — Portable document format — Part 1: PDF 1.7 | ISO 32000-1:2008 | §7.9.2 document information dictionary and content streams | https://www.iso.org/standard/51502.html |  | not verified |
| `recipe_biblio_verify` | extract | The grammar of the identifier the reference carries | DOI, ISBN, ISSN, arXiv, as already specified for those checks | the identifier syntax | https://www.doi.org/the-identifier/resources/handbook/ |  | not verified |
| `recipe_facts` | extract | Every number, date, amount, and URL that is literally in the text | the token is a substring | byte offset | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `recipe_provenance_report` | extract | The grammar of the identifier the reference carries | DOI, ISBN, ISSN, arXiv, as already specified for those checks | the identifier syntax | https://www.doi.org/the-identifier/resources/handbook/ |  | not verified |
| `text_select` | extract | Every number, date, amount, and URL that is literally in the text | the token is a substring | byte offset | https://www.rfc-editor.org/rfc/rfc8259 |  | not governed by RFC 8259 |
| `json_query` | logic | JSONPath: Query Expressions for JSON | RFC 9535 (February 2024) | abstract and descendant segment | https://www.rfc-editor.org/rfc/rfc9535 | JSONPath defines a string syntax for selecting and extracting JSON (RFC 8259) values from within a given JSON value. The descendant segment consists of a double dot .. followed by a child segment (using bracket notation). | MISMATCH |
| `logic_rules` | logic | A rule is an implication evaluated on named facts | classical propositional logic | modus ponens on a closed grammar | https://plato.stanford.edu/entries/logic-classical/ |  | not governed by the Stanford Encyclopedia of Philosophy |
| `seat_allocation` | logic | Divisor methods of proportional representation | D'Hondt; Sainte-Laguë; Hare quota | the named method | https://www.idea.int/data-tools/data/electoral-system-design |  | not governed by the IDEA electoral-system page |
| `sort_multi` | logic | A stable lexicographic sort on named keys | Knuth, the definition of a stable sort | key order, ties keep input order | https://www.unicode.org/reports/tr10/ |  | not verified |
| `cron_validate` | time | crontab(5) — tables for driving cron | man-pages crontab(5) | DESCRIPTION, time and date fields | https://man7.org/linux/man-pages/man5/crontab.5.html |  | not verified |
| `schedule_overlap` | time | Two half-open intervals overlap | Allen, Communications of the ACM 26 (1983), the overlaps relation | start < other end and other start < end | https://dl.acm.org/doi/10.1145/182.358434 |  | not verified |
| `image_rightsize` | web | Portable Network Graphics | ISO/IEC 15948:2004 | the image header and the resampling | https://www.w3.org/TR/png/ |  | not verified |
| `net_sri` | web | Subresource Integrity | W3C Recommendation | the integrity attribute | https://www.w3.org/TR/SRI/ |  | not verified |
| `ssh_fingerprint` | web | OpenSSH fingerprint format | OpenSSH PROTOCOL / ssh-keygen | SHA256 and MD5 fingerprints | https://www.openssh.com/specs.html |  | not verified |
| `web_cert` | web | Internet X.509 Public Key Infrastructure Certificate and CRL Profile | RFC 5280 (May 2008) | §4.1 certificate fields | https://www.rfc-editor.org/rfc/rfc5280 |  | not verified |
| `zip_verify` | web | ZIP Application Note | PKWARE APPNOTE | the local file header and the CRC-32 | https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT |  | not verified |

## MISMATCH

| transform | file:line | expected | actual | proposed fix |
|---|---|---|---|---|
| `csv_fix` | `tables.py:44` | Output records are delimited by CRLF as the quoted RFC 4180 §2 rule 1 states. | tables.py:44-46 replaces \r\n with \n; output uses LF. | Emit CRLF between records, as RFC 4180 §2 rule 1 states. |
| `json_canonical` | `repair.py:409` | An integral JSON number is serialized without a trailing fraction (the value 1 is "1"), and 1e-06 is serialized as 0.000001. A canonical encoding has no insignificant whitespace. | json.dumps(1.0, sort_keys=True, separators=(",", ":")) returns the four characters 1.0. 1e-06 is emitted as 1e-06; ECMAScript NumberToString gives 0.000001. style=pretty also inserts indentation and newlines. | Serialize numbers with the ECMAScript NumberToString rules of RFC 8785 §3.2.2.3, and do not present the pretty style as canonical JSON. |
| `list_dedupe` | `repair.py:426` | URL mode may lowercase the host (RFC 3986 §6.2.2). Email mode must keep the local-part case (RFC 5321 §2.4). Only the domain is case-insensitive. | mode=email returns local.lower() + '@' + domain.lower(). Two local-parts that differ only by case collapse to one row. The published example is mode=url and does lowercase the host, which matches RFC 3986. | In the email mode, fold only the domain and compare the local-part without case conversion. Leave the URL mode on the RFC 3986 host rule. |
| `date_deemed` | `dates.py:1154` | CPR 6.26: email sent on a business day before 4.30p.m. counts that day, otherwise the next business day. First-class post is the second business day, not five calendar days. | The closed table is calendar days: email 0, courier 1, registered 2, standard_mail 5, with no 16:30 cutoff and no business-day roll. The input is a date, so 4.30p.m. cannot be expressed. | Replace _DEEMED_TABLE with the CPR 6.26 business-day rows, or drop the silent defaults and require deemed_days from the caller. |
| `money_interest` | `amortize.py:103` |  | amortize.py:103-111 returns A = P(1+r/m)^(mt) and EAR = (1 + r/m)^m - 1. It does not compute the level payment. | Delete the annuity-payment sentence. That sentence is not this function. |
| `money_prorate` | `money.py:35` | day-count proration, if a statute is quoted verbatim. | money.py:35 prorated = amount * covered_days / cycle_days | The Census apportionment page is a different operation. Do not cite Hamilton for a day-count proration. |
| `money_tip` | `tipkit.py:76` |  | tipkit.py:76 is base_used * t / Decimal(100), then that amount is added to the total (tipkit.py:81). | A tip is a percentage added. The quoted factor (1 - p/100) is a discount and does not govern this handler. |
| `number_spell` | `spell.py:150` |  | spell.py:150-172 spells an integer in French, English, or Portuguese. | ISO 80000-1's decimal sign does not decide how a cardinal is spelled. Do not keep that paragraph as this row's quote. |
| `color_check` | `checkers.py:372` | The contrast ratio compared with 4.5 and 7 is the unrounded value (L1 + 0.05) / (L2 + 0.05). | The ratio is rounded to three decimal places before the comparison, so a true ratio of 4.4996 becomes 4.500 and passes AA. | Compare the unrounded ratio with 4.5, 3 and 7, and print a rounded ratio only as a display field. |
| `validate_email` | `checkers.py:237` | An address literal such as [192.0.2.1] is a legal domain. A quoted local-part follows the quoted-string grammar. | The domain must match a dotted hostname ending in an alphabetic TLD of 2 to 63 letters. An address literal is rejected. A quoted local-part is accepted whenever it merely starts and ends with a quote. | Accept RFC 5321 address literals and parse quoted local-parts with the quoted-string rules. Keep the 64-octet local-part limit. |
| `md_render` | `mdrender.py:33` | Raw HTML blocks are passed through unescaped. | The renderer escapes the line before it looks for emphasis, links, or code, so a raw HTML block becomes text. | Either pass HTML blocks through as CommonMark §4.6 requires, or describe the output as a closed subset that escapes HTML and do not cite CommonMark as the behaviour. |
| `text_chunk` | `context.py:17` | SB8 ATerm Close* Sp* × ( ¬(OLetter \| Upper \| Lower \| ParaSep \| SATerm ) )* Lower. Example: "e.g. this" is not broken. | Use e.g. this one. Then stop. splits into "Use e.g." and "this one. Then stop." SB8 forbids that break because a lowercase letter follows. | Do not break after an ATerm when SB8 applies (a lowercase letter follows). |
| `text_count` | `context.py:51` | Words and sentences follow the UAX #29 word-break and sentence-break rules. | Words are the runs matched by \w+. Sentences split on [.!?…] followed by whitespace. "don't 3.14 e-mail" is 6 words here; UAX #29 gives 4. "Use e.g. this one. Then stop." is 3 sentences here; SB8 gives 2. | Count words and sentences with the UAX #29 break rules. |
| `text_novel_words` | `micro.py:877` | A word is a UAX #29 word-break segment. | Tokens are the runs of [0-9a-zà-ÿ'] after NFKD, casefold, and stripping combining marks. A new Greek word is not detected. | Tokenize with the UAX #29 word-break rules. |
| `json_query` | `rules.py:295` | The descendant segment $.. is part of JSONPath. | The path grammar refuses $.. by name. Filters and slices are not implemented. | Implement the descendant segment of RFC 9535, or describe the grammar as the child-only subset. |

## Rule 7 — neither replacement applied

Gate and Cursor did not give the same replacement text. The row is unchanged.

### list_dedupe

Gate: `When a URI uses components of the generic syntax, the component syntax equivalence rules always apply; namely, that the scheme and host are case-insensitive and therefore should be normalized to lowercase.` Plus a second citation, URL `https://www.rfc-editor.org/rfc/rfc5321`, quote `The local-part of a mailbox MUST BE treated as case sensitive.`

Cursor: `the scheme and host are case-insensitive and therefore should be normalized to lowercase.` Plus a second citation, URL `https://www.rfc-editor.org/rfc/rfc5321`, quote `The local-part of a mailbox MUST BE treated as case sensitive.`

### batch, intent_card, intent_check, intent_reflect

Gate: no replacement quote. Set `match` to `not verified`.

Cursor: `JSON Schema asserts what a JSON document must look like, ways to extract information from it, and how to interact with it.` Set `match` to `MISMATCH` for `batch` and `intent_card`.

### reshape_json, validate_json

Gate: no replacement quote. Set `match` to `not verified`.

Cursor: `JSON Schema asserts what a JSON document must look like, ways to extract information from it, and how to interact with it.`

## not sourced

404, or a homepage that does not hold the rule, and the exact page was not opened with the text on it.

- `csv_excel_damage` https://support.microsoft.com/office/automatic-data-conversions
- `csv_excel_display` https://support.microsoft.com/office/automatic-data-conversions
- `date_julian_gregorian` https://www.iau.org/publications/
- `easter_computus` https://www.nature.com/
- `maya_long_count` https://www.loc.gov/
- `shop_shipping_deadline` https://www.usps.com/
- `mecha_scientific_calc` https://dlmf.nist.gov/
- `ship_dimweight` https://www.iata.org/en/programs/cargo/
- `validate_taxid` https://www.insee.fr/fr/information/2028121
- `standings_tiebreak_named` https://rfef.es/
- `geo_distance` https://www.iugg.org/

