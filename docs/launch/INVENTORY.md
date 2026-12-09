# Launch inventory

State found on `master` `9d57bbb00ee215c0c7bbc41d00b1a8a80f4f9ad0`, before this branch added examples. Segments are the manifest packs.

Columns: description = the manifest purpose is non-empty. example = an exact worked example already sat inside that description (the truncated `try` block on `/tools/<name>.json` is counted separately below, not here). source = a law article, ISO/RFC/EIP/PEP/standard token, or the same class of citation, already present in that transform's purpose, its MCP description, or the response of the example call captured from the live handler. catalogue page = a human page for that segment. `y`/`n`.

| segment | transform | path | description | example | source | catalogue page |
|---|---|---|---|---|---|---|
| core | `batch` | `/api/v1/batch` | y | n | n | n |
| core | `chart_from_data` | `/api/v1/chart` | y | n | n | n |
| core | `intent_card` | `/api/v1/intent/card` | y | n | n | n |
| core | `intent_check` | `/api/v1/intent/check` | y | n | n | n |
| core | `intent_reflect` | `/api/v1/intent/reflect` | y | n | n | n |
| core | `reshape_json` | `/api/v1/reshape` | y | n | n | n |
| core | `validate_json` | `/api/v1/validate` | y | n | n | n |
| repair | `csv_diff` | `/api/v1/csv/diff` | y | n | n | n |
| repair | `csv_excel_damage` | `/api/v1/csv/excel_damage` | y | n | n | n |
| repair | `csv_excel_display` | `/api/v1/csv/excel_display` | y | n | n | n |
| repair | `csv_fix` | `/api/v1/csv/fix` | y | n | n | n |
| repair | `csv_join` | `/api/v1/csv/join` | y | n | n | n |
| repair | `csv_money_columns` | `/api/v1/csv/money_columns` | y | n | n | n |
| repair | `csv_types` | `/api/v1/csv/types` | y | n | n | n |
| repair | `format_convert` | `/api/v1/format/convert` | y | n | n | n |
| repair | `json_bigint` | `/api/v1/json/bigint` | y | n | y | n |
| repair | `json_canonical` | `/api/v1/json/canonical` | y | n | n | n |
| repair | `json_coerce` | `/api/v1/json/coerce` | y | n | n | n |
| repair | `json_diff` | `/api/v1/json/diff` | y | n | y | n |
| repair | `json_map` | `/api/v1/json/map` | y | n | n | n |
| repair | `json_patch` | `/api/v1/json/patch` | y | n | y | n |
| repair | `json_repair` | `/api/v1/json/repair` | y | n | n | n |
| repair | `list_dedupe` | `/api/v1/list/dedupe` | y | n | n | n |
| repair | `recipe_clean_json` | `/api/v1/recipe/clean-json` | y | n | n | n |
| repair | `recipe_clean_table` | `/api/v1/recipe/clean-table` | y | n | n | n |
| repair | `recipe_data_trio` | `/api/v1/recipe/data-trio` | y | n | n | n |
| repair | `table_peek` | `/api/v1/table/peek` | y | n | n | n |
| repair | `table_pivot` | `/api/v1/table/pivot` | y | n | n | n |
| repair | `table_sql_dump` | `/api/v1/table/sql_dump` | y | n | n | n |
| repair | `xml_to_json` | `/api/v1/xml/to_json` | y | n | n | n |
| code | `agent_modelid` | `/api/v1/agent/modelid` | y | n | n | n |
| code | `agent_resultcliff` | `/api/v1/agent/result-cliff` | y | n | n | n |
| code | `env_interpolate` | `/api/v1/env/interpolate` | y | n | n | n |
| code | `glob_match` | `/api/v1/glob/match` | y | n | n | n |
| code | `net_cidr` | `/api/v1/net/cidr` | y | n | n | n |
| code | `net_ip` | `/api/v1/net/ip` | y | n | n | n |
| code | `path_normalize` | `/api/v1/path/normalize` | y | n | n | n |
| code | `pep440_sort` | `/api/v1/version/pep440-sort` | y | n | y | n |
| code | `pkg_name` | `/api/v1/pkg/name` | y | n | y | n |
| code | `semver_parse` | `/api/v1/semver/parse` | y | n | n | n |
| code | `semver_satisfies` | `/api/v1/semver/satisfies` | y | n | n | n |
| code | `semver_sort` | `/api/v1/semver/sort` | y | n | n | n |
| code | `text_apply_diff` | `/api/v1/text/apply-diff` | y | n | n | n |
| code | `text_diff` | `/api/v1/text/diff` | y | n | n | n |
| code | `text_patch` | `/api/v1/text/patch` | y | n | n | n |
| dates | `cron_humanize` | `/api/v1/cron/humanize` | y | n | n | n |
| dates | `cron_next` | `/api/v1/cron/next` | y | n | n | n |
| dates | `date_calc` | `/api/v1/date/calc` | y | n | n | n |
| dates | `date_civil` | `/api/v1/date/civil` | y | n | n | n |
| dates | `date_deemed` | `/api/v1/date/deemed` | y | n | n | n |
| dates | `date_edtf_interval` | `/api/v1/date/edtf-interval` | y | n | y | n |
| dates | `date_interval_within` | `/api/v1/date/interval-within` | y | n | n | n |
| dates | `date_julian_gregorian` | `/api/v1/date/julian-gregorian` | y | n | n | n |
| dates | `date_parse` | `/api/v1/date/parse` | y | n | y | n |
| dates | `date_recurrence` | `/api/v1/date/recurrence` | y | n | y | n |
| dates | `date_relative` | `/api/v1/date/relative` | y | n | n | n |
| dates | `date_tz` | `/api/v1/date/tz` | y | n | n | n |
| dates | `date_tz_ambiguity` | `/api/v1/date/tz_ambiguity` | y | n | y | n |
| dates | `date_tz_anchor` | `/api/v1/date/tz_anchor` | y | n | n | n |
| dates | `date_week` | `/api/v1/date/week` | y | n | y | n |
| dates | `date_window` | `/api/v1/date/window` | y | n | n | n |
| dates | `easter_computus` | `/api/v1/date/easter-computus` | y | n | n | n |
| dates | `food_leftovers` | `/api/v1/food/leftovers` | y | n | y | n |
| dates | `food_ovenschedule` | `/api/v1/food/ovenschedule` | y | n | y | n |
| dates | `food_poultry` | `/api/v1/food/poultry` | y | n | y | n |
| dates | `ics_generate` | `/api/v1/ics/generate` | y | n | y | n |
| dates | `ics_parse` | `/api/v1/ics/parse` | y | n | n | n |
| dates | `invoice_payment_due` | `/api/v1/invoice/payment-due` | y | n | y | n |
| dates | `marc008_date_range` | `/api/v1/date/marc008` | y | n | n | n |
| dates | `maya_long_count` | `/api/v1/date/long-count` | y | n | n | n |
| dates | `recipe_iso_bundle` | `/api/v1/recipe/iso-bundle` | y | n | n | n |
| dates | `recipe_schedule` | `/api/v1/recipe/schedule` | y | n | n | n |
| dates | `series_date_order` | `/api/v1/series/date-order` | y | n | n | n |
| dates | `shop_gift_voucher` | `/api/v1/shop/gift-voucher` | y | n | y | n |
| dates | `shop_legal_guarantee` | `/api/v1/shop/legal-guarantee` | y | n | n | n |
| dates | `shop_pricedrop_refund` | `/api/v1/shop/pricedrop-refund` | y | n | n | n |
| dates | `shop_return_deadline` | `/api/v1/shop/return-deadline` | y | n | n | n |
| dates | `shop_shipping_deadline` | `/api/v1/shop/shipping-deadline` | y | n | n | n |
| dates | `shop_soldes_be` | `/api/v1/shop/soldes-be` | y | n | y | n |
| dates | `shop_soldes_lu` | `/api/v1/shop/soldes-lu` | y | n | y | n |
| dates | `shop_soldes_window` | `/api/v1/shop/soldes-window` | y | n | y | n |
| dates | `shop_withdrawal` | `/api/v1/shop/withdrawal` | y | n | y | n |
| numbers | `astro_precess_equatorial` | `/api/v1/astro/precess` | y | n | n | n |
| numbers | `benford_digit_test` | `/api/v1/stats/benford` | y | n | y | n |
| numbers | `erc20_raw_units` | `/api/v1/eth/raw-units` | y | n | y | n |
| numbers | `eth_units` | `/api/v1/eth/units` | y | n | n | n |
| numbers | `eu_vat_rate_table` | `/api/v1/vat/rates` | y | n | n | n |
| numbers | `euro_legacy_convert` | `/api/v1/money/euro-legacy` | y | n | n | n |
| numbers | `formula_catalog` | `/api/v1/formula` | y | n | n | n |
| numbers | `fx_cross_named_direction` | `/api/v1/fx/cross` | y | n | y | n |
| numbers | `kitchen_density` | `/api/v1/kitchen/density` | y | n | n | n |
| numbers | `ledger_apply_payments` | `/api/v1/ledger/apply-payments` | y | n | n | n |
| numbers | `ledger_summary` | `/api/v1/ledger/summary` | y | n | n | n |
| numbers | `math_calc` | `/api/v1/math/calc` | y | n | n | n |
| numbers | `mecha_scientific_calc` | `/api/v1/mecha/scientific-calc` | y | n | n | n |
| numbers | `money_aging` | `/api/v1/money/aging` | y | n | n | n |
| numbers | `money_amortize` | `/api/v1/money/amortize` | y | n | n | n |
| numbers | `money_baggage` | `/api/v1/money/baggage` | y | n | n | n |
| numbers | `money_basispoints` | `/api/v1/num/basis-points` | y | n | n | n |
| numbers | `money_bogo` | `/api/v1/money/bogo` | y | n | n | n |
| numbers | `money_copycheck` | `/api/v1/money/copy-check` | y | n | y | n |
| numbers | `money_crossover` | `/api/v1/money/crossover` | y | n | n | n |
| numbers | `money_discount` | `/api/v1/money/discount` | y | n | n | n |
| numbers | `money_flight_comp` | `/api/v1/money/flight_comp` | y | n | y | n |
| numbers | `money_interest` | `/api/v1/money/interest` | y | n | n | n |
| numbers | `money_keep_records_uk` | `/api/v1/money/keep-records-uk` | y | n | n | n |
| numbers | `money_payscale` | `/api/v1/money/payscale` | y | n | n | n |
| numbers | `money_points` | `/api/v1/money/points` | y | n | n | n |
| numbers | `money_prorate` | `/api/v1/money/prorate` | y | n | n | n |
| numbers | `money_rates` | `/api/v1/money/rates` | y | n | n | n |
| numbers | `money_settle` | `/api/v1/money/settle` | y | n | n | n |
| numbers | `money_split` | `/api/v1/money/split` | y | n | n | n |
| numbers | `money_split_basket` | `/api/v1/money/split-basket` | y | n | n | n |
| numbers | `money_tip` | `/api/v1/money/tip` | y | n | n | n |
| numbers | `money_unitprice` | `/api/v1/money/unitprice` | y | n | y | n |
| numbers | `money_vatnetgross` | `/api/v1/money/vat-net-gross` | y | n | n | n |
| numbers | `num_format` | `/api/v1/num/format` | y | n | n | n |
| numbers | `num_fx` | `/api/v1/num/fx` | y | n | n | n |
| numbers | `num_human` | `/api/v1/num/human` | y | n | n | n |
| numbers | `num_parse` | `/api/v1/num/parse` | y | n | n | n |
| numbers | `num_round` | `/api/v1/num/round` | y | n | n | n |
| numbers | `number_spell` | `/api/v1/number/spell` | y | n | n | n |
| numbers | `number_words_pair` | `/api/v1/number/words-pair` | y | n | n | n |
| numbers | `recipe_invoice` | `/api/v1/recipe/invoice` | y | n | n | n |
| numbers | `recipe_invoice_due` | `/api/v1/recipe/invoice-due` | y | n | n | n |
| numbers | `recipe_partage_reste` | `/api/v1/fiche/partage-reste` | y | n | n | n |
| numbers | `recipe_payment_run` | `/api/v1/recipe/payment-run` | y | n | n | n |
| numbers | `recipe_shop_reste` | `/api/v1/fiche/shop-reste` | y | n | n | n |
| numbers | `recipe_soldes2` | `/api/v1/fiche/soldes2` | y | n | n | n |
| numbers | `rounded_figure_consistency` | `/api/v1/num/rounded-consistency` | y | n | n | n |
| numbers | `shadow_length_sun_elevation` | `/api/v1/geo/shadow` | y | n | n | n |
| numbers | `ship_dimweight` | `/api/v1/ship/dimweight` | y | n | n | n |
| numbers | `stats_chi2` | `/api/v1/stats/chi2` | y | n | y | n |
| numbers | `stats_rate_ci` | `/api/v1/stats/rate-ci` | y | n | n | n |
| numbers | `table_scale` | `/api/v1/table/scale` | y | n | y | n |
| numbers | `units_convert` | `/api/v1/units/convert` | y | n | n | n |
| numbers | `units_freq_wavelength` | `/api/v1/units/freq-wavelength` | y | n | y | n |
| numbers | `units_shoe_size` | `/api/v1/units/shoe_size` | y | n | y | n |
| numbers | `weighted_mean_exact` | `/api/v1/math/weighted-mean` | y | n | n | n |
| identity | `caip` | `/api/v1/caip/parse` | y | n | y | n |
| identity | `crypto_address` | `/api/v1/crypto/address` | y | n | y | n |
| identity | `enc_base64` | `/api/v1/enc/base64` | y | n | n | n |
| identity | `eth_abi_decode` | `/api/v1/eth/abi-decode` | y | n | n | n |
| identity | `eth_abi_encode` | `/api/v1/eth/abi-encode` | y | n | n | n |
| identity | `eth_eip712` | `/api/v1/eth/eip712` | y | n | y | n |
| identity | `eth_selector` | `/api/v1/eth/selector` | y | n | n | n |
| identity | `fingerprint` | `/api/v1/fingerprint` | y | n | n | n |
| identity | `hash_digest` | `/api/v1/hash/digest` | y | n | n | n |
| identity | `hash_hmac` | `/api/v1/hash/hmac` | y | n | y | n |
| identity | `id_slug` | `/api/v1/id/slug` | y | n | n | n |
| identity | `id_ulid` | `/api/v1/id/ulid` | y | n | n | n |
| identity | `id_uuid` | `/api/v1/id/uuid` | y | n | n | n |
| identity | `jwt_decode` | `/api/v1/jwt/decode` | y | n | n | n |
| identity | `swhid_compute` | `/api/v1/swhid/compute` | y | n | n | n |
| identity | `validate_taxid` | `/api/v1/validate/taxid` | y | n | n | n |
| identity | `warc_payload_digest` | `/api/v1/warc/payload-digest` | y | n | n | n |
| checks | `agent_contexttax` | `/api/v1/agent/context-tax` | y | n | n | n |
| checks | `agent_costdiff` | `/api/v1/agent/cost-diff` | y | n | n | n |
| checks | `agent_failchan` | `/api/v1/agent/fail-channel` | y | n | n | n |
| checks | `agent_mcpaudit` | `/api/v1/agent/mcp-audit` | y | n | n | n |
| checks | `agent_mcplist` | `/api/v1/agent/mcp-list-completeness` | y | n | n | n |
| checks | `agent_mcpsurface` | `/api/v1/agent/mcp-surface` | y | n | y | n |
| checks | `agent_propose` | `/api/v1/agent/propose` | y | n | y | n |
| checks | `agent_retrybudget` | `/api/v1/agent/retry-budget` | y | n | n | n |
| checks | `agent_toolcallboundary` | `/api/v1/agent/toolcall-boundary` | y | n | n | n |
| checks | `agent_tooloverlap` | `/api/v1/agent/tool-overlap` | y | n | n | n |
| checks | `agent_tooltrim` | `/api/v1/agent/tool-trim` | y | n | n | n |
| checks | `check_agreement` | `/api/v1/check/agreement` | y | n | n | n |
| checks | `check_allowlist` | `/api/v1/check/allowlist` | y | n | n | n |
| checks | `check_constraints` | `/api/v1/check/constraints` | y | n | n | n |
| checks | `check_format` | `/api/v1/check/format` | y | n | y | n |
| checks | `check_partial` | `/api/v1/check/partial` | y | n | n | n |
| checks | `check_redlines` | `/api/v1/check/redlines` | y | n | n | n |
| checks | `check_refs` | `/api/v1/check/refs` | y | n | n | n |
| checks | `check_target` | `/api/v1/check/target` | y | n | n | n |
| checks | `color_check` | `/api/v1/color/check` | y | n | n | n |
| checks | `cvss_base_score` | `/api/v1/security/cvss-base` | y | n | n | n |
| checks | `display_eei_eu` | `/api/v1/display/eei` | y | n | n | n |
| checks | `doi_name_equivalence` | `/api/v1/id/doi-equivalence` | y | n | y | n |
| checks | `energy_class_eu` | `/api/v1/energy/class` | y | n | n | n |
| checks | `eth_address` | `/api/v1/eth/address` | y | n | y | n |
| checks | `eth_receipt` | `/api/v1/eth/receipt` | y | n | n | n |
| checks | `eval_compare` | `/api/v1/eval/compare` | y | n | n | n |
| checks | `foia_sheet_audit` | `/api/v1/foia/sheet-audit` | y | n | y | n |
| checks | `id_checkdigit` | `/api/v1/id/checkdigit` | y | n | y | n |
| checks | `integrity_verify` | `/api/v1/integrity/verify` | y | n | n | n |
| checks | `invoice_validate_totals` | `/api/v1/invoice/validate-totals` | y | n | n | n |
| checks | `loop_doom_check` | `/api/v1/loop/doom-check` | y | n | n | n |
| checks | `proposals_registry` | `/api/v1/agent/proposals` | y | n | n | n |
| checks | `recipe_consistency_check` | `/api/v1/recipe/consistency-check` | y | n | n | n |
| checks | `recipe_contact_verify` | `/api/v1/recipe/contact-verify` | y | n | n | n |
| checks | `secret_scan` | `/api/v1/secret/scan` | y | n | n | n |
| checks | `shop_discount_audit` | `/api/v1/shop/discount-audit` | y | n | y | n |
| checks | `spdx_expression` | `/api/v1/license/spdx-expression` | y | n | y | n |
| checks | `standings_tiebreak_named` | `/api/v1/sport/standings` | y | n | n | n |
| checks | `text_redact` | `/api/v1/text/redact` | y | n | n | n |
| checks | `validate_country` | `/api/v1/validate/country` | y | n | y | n |
| checks | `validate_email` | `/api/v1/validate/email` | y | n | n | n |
| checks | `validate_iban` | `/api/v1/validate/iban` | y | n | n | n |
| checks | `validate_phone` | `/api/v1/validate/phone` | y | n | n | n |
| checks | `validate_postal` | `/api/v1/validate/postal` | y | n | n | n |
| checks | `validate_url` | `/api/v1/validate/url` | y | n | n | n |
| checks | `xbrl_decimals_calc_consistency` | `/api/v1/xbrl/calc-consistency` | y | n | y | n |
| text | `html_text` | `/api/v1/html/text` | y | n | n | n |
| text | `md_render` | `/api/v1/md/render` | y | n | n | n |
| text | `regex_test` | `/api/v1/regex/test` | y | n | n | n |
| text | `sort_natural` | `/api/v1/sort/natural` | y | n | n | n |
| text | `text_case` | `/api/v1/text/case` | y | n | n | n |
| text | `text_chunk` | `/api/v1/text/chunk` | y | n | n | n |
| text | `text_claimsweep` | `/api/v1/text/claimsweep` | y | n | n | n |
| text | `text_count` | `/api/v1/text/count` | y | n | n | n |
| text | `text_decode` | `/api/v1/text/decode` | y | n | n | n |
| text | `text_escape` | `/api/v1/text/escape` | y | n | n | n |
| text | `text_fold_report` | `/api/v1/text/fold-report` | y | n | n | n |
| text | `text_mojibake` | `/api/v1/text/mojibake` | y | n | n | n |
| text | `text_normalize` | `/api/v1/text/normalize` | y | n | n | n |
| text | `text_novel_words` | `/api/v1/text/novel-words` | y | n | n | n |
| text | `text_punycode` | `/api/v1/text/punycode` | y | n | n | n |
| text | `text_sanitize` | `/api/v1/text/sanitize` | y | n | n | n |
| text | `text_truncate` | `/api/v1/text/truncate` | y | n | n | n |
| text | `text_url_canonical` | `/api/v1/text/url_canonical` | y | n | y | n |
| design | `color_palette` | `/api/v1/color/palette` | y | n | n | n |
| extract | `address_parse` | `/api/v1/address/parse` | y | n | n | n |
| extract | `bigear_snr_decode` | `/api/v1/radio/bigear-snr` | y | n | n | n |
| extract | `doc_text` | `/api/v1/doc/text` | y | n | n | n |
| extract | `extract_facts` | `/api/v1/extract/facts` | y | n | n | n |
| extract | `file_encoding` | `/api/v1/file/encoding` | y | n | n | n |
| extract | `file_identify` | `/api/v1/file/identify` | y | n | n | n |
| extract | `geo_distance` | `/api/v1/geo/distance` | y | n | n | n |
| extract | `geo_geohash` | `/api/v1/geo/geohash` | y | n | n | n |
| extract | `geodesic_wgs84_inverse` | `/api/v1/geo/wgs84` | y | n | n | n |
| extract | `horizon_hidden_height` | `/api/v1/geo/horizon` | y | n | n | n |
| extract | `pdf_provenance` | `/api/v1/pdf/provenance` | y | n | y | n |
| extract | `pdf_provenance_audit` | `/api/v1/pdf/provenance-audit` | y | n | n | n |
| extract | `recipe_biblio_verify` | `/api/v1/recipe/biblio-verify` | y | n | n | n |
| extract | `recipe_facts` | `/api/v1/recipe/facts` | y | n | n | n |
| extract | `recipe_provenance_report` | `/api/v1/recipe/provenance-report` | y | n | n | n |
| extract | `refs_biblio_scan` | `/api/v1/refs/biblio-scan` | y | n | y | n |
| extract | `text_select` | `/api/v1/text/select` | y | n | n | n |
| logic | `json_query` | `/api/v1/json/query` | y | n | n | n |
| logic | `logic_rules` | `/api/v1/logic/rules` | y | n | n | n |
| logic | `seat_allocation` | `/api/v1/vote/seats` | y | n | n | n |
| logic | `sort_multi` | `/api/v1/sort/multi` | y | n | n | n |
| time | `cron_validate` | `/api/v1/cron/validate` | y | n | n | n |
| time | `ics_validate` | `/api/v1/ics/validate` | y | n | y | n |
| time | `schedule_holidays` | `/api/v1/schedule/holidays` | y | n | y | n |
| time | `schedule_overlap` | `/api/v1/schedule/overlap` | y | n | n | n |
| time | `utc_tt_offset_named_table` | `/api/v1/time/tai-utc` | y | n | y | n |
| web | `gzip_roundtrip` | `/api/v1/gzip/roundtrip` | y | n | y | n |
| web | `image_rightsize` | `/api/v1/image/rightsize` | y | n | n | n |
| web | `net_ratelimit` | `/api/v1/net/ratelimit` | y | n | y | n |
| web | `net_sri` | `/api/v1/net/sri` | y | n | n | n |
| web | `qr_generate` | `/api/v1/qr/generate` | y | n | y | n |
| web | `ssh_fingerprint` | `/api/v1/ssh/fingerprint` | y | n | n | n |
| web | `web_cache` | `/api/v1/web/cache` | y | n | y | n |
| web | `web_cert` | `/api/v1/web/cert` | y | n | n | n |
| web | `zip_verify` | `/api/v1/zip/verify` | y | n | n | n |

## Counts on master

- transforms: 257
- description y: 257 / n: 0
- example in the description y: 0 / n: 257
- source cited y: 55 / n: 202
- catalogue page for the segment y: 0 / n: 257
- corpus try-it (`static/agent_examples.json`) exists for many paths and is cut at 260 characters. It is not an exact example in the description.

## fix2-money versus master

Not merged. `origin/fix2-money` is `b34731272acd96891e23bbba7e34807622feb1c8`. `git merge-base --is-ancestor origin/fix2-money origin/master` is false. The merge-base is master `9d57bbb`, so the branch is master plus later commits.

Diff `origin/master...origin/fix2-money`: 27 files, about +2177 / −250. The code that moves is `money.py`, `calckit.py`, `fxkit.py`, `basispointskit.py`, `meankit.py`, `seatskit.py`, `settlementkit.py`, `roundkit.py`, `vatnetkit.py`, `archikit.py`, `formulakit.py`, `micro.py` (`num_human`), `compkit.py`, `main.py` (money_interest compounds_per_year default and several money descriptions), `SKILL.md`, `routing.py` (one comment), `golden.json`, `integrity.json`, `static/agent_examples.json`, and the `tests/test_recheck_money*.py` files plus a few bundle tests.

## Pending

No example is published for these money transforms, because `fix2-money` changes them and is not in master. `seat_allocation` is also edited on that branch and is not in this list: it is not a money transform, and its example is the current master output.

- `euro_legacy_convert`
- `formula_catalog`
- `fx_cross_named_direction`
- `math_calc`
- `money_aging`
- `money_basispoints`
- `money_flight_comp`
- `money_interest`
- `money_prorate`
- `money_settle`
- `money_split`
- `money_split_basket`
- `money_vatnetgross`
- `num_fx`
- `num_human`
- `rounded_figure_consistency`
- `weighted_mean_exact`

## Defects

Reproduced on this tree. Not fixed here: they are outside descriptions and the catalogue. Proposed fixes are the code change, not a public notice.

### D1. `money_prorate` counts days its own text says do not count when `clamp` is false

- file: `money.py`
- line: 38–39 (the rule) and 112–117 (the branch)
- current text: `service window clamped to the cycle when clamp (else days outside simply don't count)`
- current value: `POST /api/v1/money/prorate` with amount `3100`, cycle `2026-01-01`..`2026-01-31`, service `2026-01-15`..`2026-02-10`, `clamp: false` returns `covered_days` 27 and `prorated` `2700.00`. The same call with `clamp: true` returns `covered_days` 17 and `prorated` `1700.00`. 27 is 17 January days plus 10 February days.
- proposed fix: in `money_prorate`, when `clamp` is false, return the named 400 that `fix2-money` writes into `SKILL.md`: days outside the cycle never count, and `clamp: false` is not supported. Keep the true/omitted path on the intersection (17 days, `1700.00` on this input). Add a test for that 400. Do it on the money branch, not here.
- reason: the function's own rule says days outside the cycle do not count. `clamp: false` counted them.
- source: the docstring in `money.py`. No statute defines this flag.

### D2. `num_human` bytes renders `2**53+1` as exactly 8 PiB

- file: `micro.py`
- line: 106 (`n = float(value)`), return at 115–119. The comment at 84–86 already records that float collapses `2**53+1`.
- current value: `POST /api/v1/num/human` `{"kind":"bytes","value":"9007199254740993"}` returns `human` `8 PiB`, `value` `8.0`, `base` `1024`. `9007199254740993` is `2**53+1`. A PiB is `2**50` bytes, so the quotient is `8 + 2**(-50)`, not 8. `float(2**53+1) == float(2**53)` is true.
- proposed fix: render the exact terminating decimal of the integer count divided by the prefix, as `fix2-money` does with `_exact_dec_str` in `micro.py`, and do not pass the count through `float`. Add a test that this input's `value` is not `8.0`. Not applied on this branch.
- reason: the duration path was taken off float; the bytes path was not, so an integer the caller sent is replaced by a different integer.
- source: IEEE 754 binary64, which is what `float()` implements. This function's comment names the collapse and does not print the name IEEE 754. `fix2-money` also names IEC 80000-13 for the KiB/MiB prefixes; that sentence is not in master `micro.py`.

### Missing source

202 transforms do not cite a law article, ISO/RFC section, or equivalent in their purpose, their MCP description, or the response of the call used for the example. The example on this branch says `no source rule is cited by this transform` for those whose response and description are silent. That sentence is the absence, not a standard invented for them.

Proposed fix, not applied: for each name below, copy into its description the standard its own kit already names, and only that. If the kit names none, leave the absence sentence. Do not borrow a citation from `routing.py` or a neighbouring module.

- `batch`
- `chart_from_data`
- `intent_card`
- `intent_check`
- `intent_reflect`
- `reshape_json`
- `validate_json`
- `csv_diff`
- `csv_excel_damage`
- `csv_excel_display`
- `csv_fix`
- `csv_join`
- `csv_money_columns`
- `csv_types`
- `format_convert`
- `json_canonical`
- `json_coerce`
- `json_map`
- `json_repair`
- `list_dedupe`
- `recipe_clean_json`
- `recipe_clean_table`
- `recipe_data_trio`
- `table_peek`
- `table_pivot`
- `table_sql_dump`
- `xml_to_json`
- `agent_modelid`
- `agent_resultcliff`
- `env_interpolate`
- `glob_match`
- `net_cidr`
- `net_ip`
- `path_normalize`
- `semver_parse`
- `semver_satisfies`
- `semver_sort`
- `text_apply_diff`
- `text_diff`
- `text_patch`
- `cron_humanize`
- `cron_next`
- `date_calc`
- `date_civil`
- `date_deemed`
- `date_interval_within`
- `date_julian_gregorian`
- `date_relative`
- `date_tz`
- `date_tz_anchor`
- `date_window`
- `easter_computus`
- `ics_parse`
- `marc008_date_range`
- `maya_long_count`
- `recipe_iso_bundle`
- `recipe_schedule`
- `series_date_order`
- `shop_legal_guarantee`
- `shop_pricedrop_refund`
- `shop_return_deadline`
- `shop_shipping_deadline`
- `astro_precess_equatorial`
- `eth_units`
- `eu_vat_rate_table`
- `euro_legacy_convert`
- `formula_catalog`
- `kitchen_density`
- `ledger_apply_payments`
- `ledger_summary`
- `math_calc`
- `mecha_scientific_calc`
- `money_aging`
- `money_amortize`
- `money_baggage`
- `money_basispoints`
- `money_bogo`
- `money_crossover`
- `money_discount`
- `money_interest`
- `money_keep_records_uk`
- `money_payscale`
- `money_points`
- `money_prorate`
- `money_rates`
- `money_settle`
- `money_split`
- `money_split_basket`
- `money_tip`
- `money_vatnetgross`
- `num_format`
- `num_fx`
- `num_human`
- `num_parse`
- `num_round`
- `number_spell`
- `number_words_pair`
- `recipe_invoice`
- `recipe_invoice_due`
- `recipe_partage_reste`
- `recipe_payment_run`
- `recipe_shop_reste`
- `recipe_soldes2`
- `rounded_figure_consistency`
- `shadow_length_sun_elevation`
- `ship_dimweight`
- `stats_rate_ci`
- `units_convert`
- `weighted_mean_exact`
- `enc_base64`
- `eth_abi_decode`
- `eth_abi_encode`
- `eth_selector`
- `fingerprint`
- `hash_digest`
- `id_slug`
- `id_ulid`
- `id_uuid`
- `jwt_decode`
- `swhid_compute`
- `validate_taxid`
- `warc_payload_digest`
- `agent_contexttax`
- `agent_costdiff`
- `agent_failchan`
- `agent_mcpaudit`
- `agent_mcplist`
- `agent_retrybudget`
- `agent_toolcallboundary`
- `agent_tooloverlap`
- `agent_tooltrim`
- `check_agreement`
- `check_allowlist`
- `check_constraints`
- `check_partial`
- `check_redlines`
- `check_refs`
- `check_target`
- `color_check`
- `cvss_base_score`
- `display_eei_eu`
- `energy_class_eu`
- `eth_receipt`
- `eval_compare`
- `integrity_verify`
- `invoice_validate_totals`
- `loop_doom_check`
- `proposals_registry`
- `recipe_consistency_check`
- `recipe_contact_verify`
- `secret_scan`
- `standings_tiebreak_named`
- `text_redact`
- `validate_email`
- `validate_iban`
- `validate_phone`
- `validate_postal`
- `validate_url`
- `html_text`
- `md_render`
- `regex_test`
- `sort_natural`
- `text_case`
- `text_chunk`
- `text_claimsweep`
- `text_count`
- `text_decode`
- `text_escape`
- `text_fold_report`
- `text_mojibake`
- `text_normalize`
- `text_novel_words`
- `text_punycode`
- `text_sanitize`
- `text_truncate`
- `color_palette`
- `address_parse`
- `bigear_snr_decode`
- `doc_text`
- `extract_facts`
- `file_encoding`
- `file_identify`
- `geo_distance`
- `geo_geohash`
- `geodesic_wgs84_inverse`
- `horizon_hidden_height`
- `pdf_provenance_audit`
- `recipe_biblio_verify`
- `recipe_facts`
- `recipe_provenance_report`
- `text_select`
- `json_query`
- `logic_rules`
- `seat_allocation`
- `sort_multi`
- `cron_validate`
- `schedule_overlap`
- `image_rightsize`
- `net_sri`
- `ssh_fingerprint`
- `web_cert`
- `zip_verify`

## Broken routes

None found. The capture called every non-pending transform once. Status 500: 0. `integrity_verify` is a named 400 on `http://` (https only) and does not open a socket for that input.

## What this branch adds

Exact examples, captured by `scripts/build_catalogue_examples.py` from the live handlers, are appended to each non-pending transform's description (`GET /tools/<name>.json` purpose and schema description, and `POST /mcp` `tools/list`). The human pages are `GET /catalogue` and `GET /catalogue/<segment>`. The folded `GET /agent/manifest` carries one global instruction to read the description and the example before every call. A per-transform reminder is in those descriptions and not on the human pages. The 10 KiB manifest (`tests/test_bundle0.py`) has no room for 257 per-line reminders (9975 bytes after the one instruction, ceiling 10240).

