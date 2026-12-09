# Official sources — second correction of PR #7

Base: master `eb402314c29eee21c779c59ebc72db7d5ed4602c`. Previous tip `597c7dd47e67148b646c16cc79b54a28068e2954`.
A quote is a sentence re-found word for word. Status `not verified` means the sentence is recorded and the handler has not yet been checked against it.

| status | count |
|---|---|
| verified | 24 |
| MISMATCH | 0 |
| not verified | 120 |
| not sourced | 3 |
| not governed | 55 |

## sort_natural replay

Handler `context.sort_natural`, offline, no network. Numeric-run order holds, so the row stays **verified** for that order only. The quote is UTS #10 §1.4 Customization (Numbers).

| input | output |
|---|---|
| `["A-10", "A-2"]` | `["A-2", "A-10"]` |
| `["A-2", "A-10", "A-1", "B-10", "A-10"]` | `["A-1", "A-2", "A-10", "A-10", "B-10"]` |
| `["file2", "file10", "file1"]` | `["file1", "file2", "file10"]` |
| `["item-09", "item-9", "item-10"]` | `["item-09", "item-9", "item-10"]` |
| `["z", "a10", "a2"]` | `["a2", "a10", "z"]` |

`A-2` sorts before `A-10`. Equal numeric values (`item-09` and `item-9`, both 9) keep the original string as the tie-break.

## validate_json

Verified. Core §7: `Assertions validate that an instance satisfies constraints, producing a boolean result.` Validation §6.1.1: `If the value of "type" is a string, then an instance validates successfully if its type matches the type represented by the value of the string.` URLs `https://json-schema.org/draft/2020-12/json-schema-core` and `https://json-schema.org/draft/2020-12/json-schema-validation`.

## intent_check

Verified against JSON Schema Validation 2020-12 §6.1.1. `places="abc"` and `email=42` are rejected. A value of the declared type is unchanged.

| transform | segment | match | quote |
|---|---|---|---|
| `batch` | core | not governed by JSON Schema 2020-12 abstract | JSON Schema asserts what a JSON document must look like, ways to extract information from it, and how to interact with it. |
| `chart_from_data` | core | not verified | The simplest form of specification is a specification of a single view , which describes a view that uses a single mark type to visualize the data. |
| `intent_card` | core | not governed by JSON Schema 2020-12 abstract | JSON Schema asserts what a JSON document must look like, ways to extract information from it, and how to interact with it. |
| `intent_check` | core | verified | If the value of "type" is a string, then an instance validates successfully if its type matches the type represented by the value of the string. |
| `intent_reflect` | core | not governed by JSON Schema 2020-12 abstract | JSON Schema asserts what a JSON document must look like, ways to extract information from it, and how to interact with it. |
| `reshape_json` | core | not governed by JSON Schema 2020-12 abstract | JSON Schema asserts what a JSON document must look like, ways to extract information from it, and how to interact with it. |
| `validate_json` | core | verified | Assertions validate that an instance satisfies constraints, producing a boolean result. \| If the value of "type" is a string, then an instance validates successfully if its type matches the type represented by the value of the string. |
| `csv_diff` | repair | not governed by RFC 4180 | Each record is located on a separate line, delimited by a line break (CRLF). |
| `csv_excel_damage` | repair | not verified | Remove leading zeros and convert to a number Disable this option to store numerical data with leading zeros as text and retain the leading zeros instead of converting it to a number and losing the leading zeros. \| Keep first 15 digits of long numbers and display in scientific notation Disable this option to store numerical data with 16 or more digits as text and retain all digits instead of only keeping the first 15 digits and converting it to a number that might be displayed in scientific notation. |
| `csv_excel_display` | repair | not verified | Remove leading zeros and convert to a number Disable this option to store numerical data with leading zeros as text and retain the leading zeros instead of converting it to a number and losing the leading zeros. \| Keep first 15 digits of long numbers and display in scientific notation Disable this option to store numerical data with 16 or more digits as text and retain all digits instead of only keeping the first 15 digits and converting it to a number that might be displayed in scientific notation. |
| `csv_fix` | repair | verified | Each record is located on a separate line, delimited by a line break (CRLF). |
| `csv_join` | repair | verified | Each record is located on a separate line, delimited by a line break (CRLF). |
| `csv_money_columns` | repair | verified | Each record is located on a separate line, delimited by a line break (CRLF). |
| `csv_types` | repair | verified | Each record is located on a separate line, delimited by a line break (CRLF). |
| `format_convert` | repair | not verified | A JSON text is a serialized value. \| Its primary focus was making YAML a strict superset of JSON. \| TOML is designed to map unambiguously to a hash table. |
| `json_canonical` | repair | verified | ECMAScript builds on the IEEE 754 [IEEE754] double-precision standard for representing JSON number data. Such data MUST be serialized according to Section 7.1.12.1 of [ECMA-262], including the "Note 2" enhancement. |
| `json_coerce` | repair | not verified | A JSON text is a serialized value. |
| `json_map` | repair | not verified | A JSON text is a serialized value. |
| `json_repair` | repair | not verified | A JSON text is a serialized value. |
| `list_dedupe` | repair | verified | When a URI uses components of the generic syntax, the component syntax equivalence rules always apply; namely, that the scheme and host are case-insensitive and therefore should be normalized to lowercase. \| The local-part of a mailbox MUST BE treated as case sensitive. |
| `recipe_clean_json` | repair | not verified | A JSON text is a serialized value. |
| `recipe_clean_table` | repair | verified | Each record is located on a separate line, delimited by a line break (CRLF). |
| `recipe_data_trio` | repair | not verified | A JSON text is a serialized value. \| The generic URI syntax consists of a hierarchical sequence of components referred to as the scheme, authority, path, query, and fragment. \| Each record is located on a separate line, delimited by a line break (CRLF). |
| `table_peek` | repair | not governed by RFC 4180 | Each record is located on a separate line, delimited by a line break (CRLF). |
| `table_pivot` | repair | verified | Each record is located on a separate line, delimited by a line break (CRLF). |
| `table_sql_dump` | repair | not verified |  |
| `xml_to_json` | repair | not verified | Each XML document contains one or more elements , the boundaries of which are either delimited by start-tags and end-tags , or, for empty elements, by an empty-element tag . |
| `agent_modelid` | code | not governed by the OpenAI models page |  |
| `agent_resultcliff` | code | not governed by the Claude Code overview |  |
| `env_interpolate` | code | not verified | If parameter is unset or null, the expansion of word (or an empty string if word is omitted) shall be substituted; |
| `glob_match` | code | not verified | A slash followed by two consecutive asterisks then a slash matches zero or more directories. |
| `net_cidr` | code | not verified | The use of the symbol "::" MUST be used to its maximum capability. \| Addresses are fixed length of four octets (32 bits). \| Network masks or prefix lengths must be explicitly carried in routing protocols. |
| `net_ip` | code | not verified | The use of the symbol "::" MUST be used to its maximum capability. \| Addresses are fixed length of four octets (32 bits). \| Network masks or prefix lengths must be explicitly carried in routing protocols. |
| `path_normalize` | code | verified | The special filename dot shall refer to the directory specified by its predecessor. The special filename dot-dot shall refer to the parent directory of its predecessor directory. |
| `semver_parse` | code | not verified | A normal version number MUST take the form X.Y.Z where X, Y, and Z are non-negative integers, and MUST NOT contain leading zeroes. \| Precedence is determined by the first difference when comparing each of these identifiers from left to right as follows: |
| `semver_satisfies` | code | verified | Allows changes that do not modify the left-most non-zero element in the [major, minor, patch] tuple. In other words, this allows patch and minor updates for versions 1.0.0 and above, patch updates for versions 0.X >=0.1.0, and no updates for versions 0.0.X. |
| `semver_sort` | code | not verified | A normal version number MUST take the form X.Y.Z where X, Y, and Z are non-negative integers, and MUST NOT contain leading zeroes. \| Precedence is determined by the first difference when comparing each of these identifiers from left to right as follows: |
| `text_apply_diff` | code | not verified | The unified output format is a variation on the context format that is more compact because it omits redundant context lines. |
| `text_diff` | code | not verified | The unified output format is a variation on the context format that is more compact because it omits redundant context lines. |
| `text_patch` | code | not verified | The unified output format is a variation on the context format that is more compact because it omits redundant context lines. |
| `cron_humanize` | dates | not verified | Commands are executed by cron(8) when the 'minute', 'hour', and 'month of the year' fields match the current time, and at least one of the two 'day' fields ('day of month', or 'day of week') match the current time (see "Note" below). \| If both fields are restricted (i.e., do not contain the "*" character), the command will be run when either field matches the current time. |
| `cron_next` | dates | not verified | Commands are executed by cron(8) when the 'minute', 'hour', and 'month of the year' fields match the current time, and at least one of the two 'day' fields ('day of month', or 'day of week') match the current time (see "Note" below). \| If both fields are restricted (i.e., do not contain the "*" character), the command will be run when either field matches the current time. |
| `date_calc` | dates | not verified | This document defines a date and time format for use in Internet protocols that is a profile of the ISO 8601 standard for representation of dates and times using the Gregorian calendar. \| Assuming that the time zones of the dates and times are the same (e.g., all in UTC), expressed using the same string (e.g., all "Z" or all "+00:00"), and all times have the same number of fractional second digits, then the date and time strings may be sorted as strings (e.g., using the strcmp() function in C) and a time-ordered sequence will result. |
| `date_civil` | dates | not verified | This document defines a date and time format for use in Internet protocols that is a profile of the ISO 8601 standard for representation of dates and times using the Gregorian calendar. \| Assuming that the time zones of the dates and times are the same (e.g., all in UTC), expressed using the same string (e.g., all "Z" or all "+00:00"), and all times have the same number of fractional second digits, then the date and time strings may be sorted as strings (e.g., using the strcmp() function in C) and a time-ordered sequence will result. |
| `date_deemed` | dates | verified | A document, other than a claim form, served within the United Kingdom in accordance with these Rules or any relevant practice direction is deemed to be served on the day shown in the following table \| If the e-mail or other electronic transmission is sent on a business day before 4.30p.m., on that day; or in any other case, on the next business day after the day on which it was sent. |
| `date_interval_within` | dates | not verified | Levels 1 and 2 specify features described ISO 8601-2. \| Time Interval EDTF Level 0 adopts representations of a time interval where both the start and end are dates: |
| `date_julian_gregorian` | dates | not verified | Julian dates (abbreviated JD) are simply a continuous count of days and fractions since noon Universal Time on January 1, 4713 BC (on the Julian calendar). \| Specifically, for dates on or before 4 October 1582, the Julian calendar is used; |
| `date_relative` | dates | not verified | This document defines a date and time format for use in Internet protocols that is a profile of the ISO 8601 standard for representation of dates and times using the Gregorian calendar. \| Assuming that the time zones of the dates and times are the same (e.g., all in UTC), expressed using the same string (e.g., all "Z" or all "+00:00"), and all times have the same number of fractional second digits, then the date and time strings may be sorted as strings (e.g., using the strcmp() function in C) and a time-ordered sequence will result. |
| `date_tz` | dates | not verified | This document defines a date and time format for use in Internet protocols that is a profile of the ISO 8601 standard for representation of dates and times using the Gregorian calendar. \| Assuming that the time zones of the dates and times are the same (e.g., all in UTC), expressed using the same string (e.g., all "Z" or all "+00:00"), and all times have the same number of fractional second digits, then the date and time strings may be sorted as strings (e.g., using the strcmp() function in C) and a time-ordered sequence will result. |
| `date_tz_anchor` | dates | not verified | This document defines a date and time format for use in Internet protocols that is a profile of the ISO 8601 standard for representation of dates and times using the Gregorian calendar. \| Assuming that the time zones of the dates and times are the same (e.g., all in UTC), expressed using the same string (e.g., all "Z" or all "+00:00"), and all times have the same number of fractional second digits, then the date and time strings may be sorted as strings (e.g., using the strcmp() function in C) and a time-ordered sequence will result. |
| `date_window` | dates | not verified | This document defines a date and time format for use in Internet protocols that is a profile of the ISO 8601 standard for representation of dates and times using the Gregorian calendar. \| Assuming that the time zones of the dates and times are the same (e.g., all in UTC), expressed using the same string (e.g., all "Z" or all "+00:00"), and all times have the same number of fractional second digits, then the date and time strings may be sorted as strings (e.g., using the strcmp() function in C) and a time-ordered sequence will result. |
| `easter_computus` | dates | not verified | The vernal equinox occurs on March 21, the ecclesiastical full moon is the 14th day of a tabular lunation (new moon), and Easter falls on the first Sunday following the first ecclesiastical full moon that occurs on or after the day of the vernal equinox. |
| `ics_parse` | dates | not verified | The parameter MUST be specified on properties with a DATE-TIME value if the DATE-TIME is not either a UTC or a "floating" time. |
| `marc008_date_range` | dates | not verified | One-character alphabetic code that indicates the type of dates given in 008/07-10 (Date 1) and 008/11-14 (Date 2). |
| `maya_long_count` | dates | not sourced |  |
| `recipe_iso_bundle` | dates | not verified | This document defines a date and time format for use in Internet protocols that is a profile of the ISO 8601 standard for representation of dates and times using the Gregorian calendar. \| Assuming that the time zones of the dates and times are the same (e.g., all in UTC), expressed using the same string (e.g., all "Z" or all "+00:00"), and all times have the same number of fractional second digits, then the date and time strings may be sorted as strings (e.g., using the strcmp() function in C) and a time-ordered sequence will result. |
| `recipe_schedule` | dates | not verified | Commands are executed by cron(8) when the 'minute', 'hour', and 'month of the year' fields match the current time, and at least one of the two 'day' fields ('day of month', or 'day of week') match the current time (see "Note" below). \| If both fields are restricted (i.e., do not contain the "*" character), the command will be run when either field matches the current time. |
| `series_date_order` | dates | not verified | This document defines a date and time format for use in Internet protocols that is a profile of the ISO 8601 standard for representation of dates and times using the Gregorian calendar. \| Assuming that the time zones of the dates and times are the same (e.g., all in UTC), expressed using the same string (e.g., all "Z" or all "+00:00"), and all times have the same number of fractional second digits, then the date and time strings may be sorted as strings (e.g., using the strcmp() function in C) and a time-ordered sequence will result. |
| `shop_legal_guarantee` | dates | not verified | Il répond des défauts de conformité existant au moment de la délivrance du bien au sens de l'article L. 216-1, qui apparaissent dans un délai de deux ans à compter de celle-ci. \| Les défauts de conformité qui apparaissent dans un délai de vingt-quatre mois à compter de la délivrance du bien, y compris du bien comportant des éléments numériques, sont, sauf preuve contraire, présumés exister au moment de la délivrance, à moins que cette présomption ne soit incompatible avec la nature du bien ou du défaut invoqué. |
| `shop_pricedrop_refund` | dates | not verified |  |
| `shop_return_deadline` | dates | not verified | Le consommateur dispose d'un délai de quatorze jours pour exercer son droit de rétractation d'un contrat conclu à distance, à la suite d'un démarchage téléphonique ou hors établissement, sans avoir à motiver sa décision ni à supporter d'autres coûts que ceux prévus aux articles L. 221-23 à L. 221-25. \| 3° Si ce délai expire un samedi, un dimanche ou un jour férié ou chômé, il est prorogé jusqu'au premier jour ouvrable suivant. |
| `shop_shipping_deadline` | dates | not verified | Recommended send-by dates for expected delivery before December 25 |
| `astro_precess_equatorial` | numbers | not governed by the Big Ear anniversary report |  |
| `eth_units` | numbers | not verified | should be assumed to be counted in Wei. |
| `eu_vat_rate_table` | numbers | not verified | Member States shall apply a standard rate of VAT, which shall be fixed by each Member State as a percentage of the taxable amount and which shall be the same for the supply of goods and for the supply of services. |
| `euro_legacy_convert` | numbers | not verified | The irrevocably fixed conversion rates between the euro and the currencies of the Member States adopting the euro are: |
| `formula_catalog` | numbers | not verified |  |
| `kitchen_density` | numbers | not verified | However, for the convenience of the user, this practice is not followed for all such units, including the cord, cup, quad, and teaspoon. |
| `ledger_apply_payments` | numbers | not governed by the Census apportionment page |  |
| `ledger_summary` | numbers | not governed by the Census apportionment page |  |
| `math_calc` | numbers | not verified |  |
| `mecha_scientific_calc` | numbers | not sourced |  |
| `money_aging` | numbers | not governed by IAS 1 |  |
| `money_amortize` | numbers | the annuity and compound-interest figures are not stated by DLMF 4.4; the zero-rate branch is principal/n, unsourced (Annex III and DLMF 4.4 do not state it); the aprc field is Directive (EU) 2023/2225 Annex III |  |
| `money_baggage` | numbers | verified | It shall apply from 23 October 2027. \| “personal item” means a piece of unchecked baggage, which complies with security and safety requirements, and either with maximum dimensions of 40 x 30 x 15 cm or on the condition that it fits under the seat in front of the seat in which the passenger is sitting; \| Without prejudice to Regulation (EC) No 1107/2006, operating air carriers shall permit passengers to carry a personal item into the cabin and at no extra cost. |
| `money_basispoints` | numbers | not governed by the ECB policy page |  |
| `money_bogo` | numbers | not governed by ISO 4217 |  |
| `money_crossover` | numbers | not governed by DLMF 1.2 |  |
| `money_discount` | numbers | not governed by ISO 4217 |  |
| `money_interest` | numbers | the annuity and compound-interest figures are not stated by DLMF 4.4; the aprc field is Directive (EU) 2023/2225 Annex III |  |
| `money_keep_records_uk` | numbers | not verified | Generally, you must keep all your business records for VAT purposes for at least 6 years. |
| `money_payscale` | numbers | not verified | (1) To derive an hourly rate, divide the annual rate by 2,087. \| Rates are computed to the nearest cent, counting one-half and over as a whole cent. |
| `money_points` | numbers | not governed by ISO 4217 |  |
| `money_prorate` | numbers | not governed by the Census apportionment page |  |
| `money_rates` | numbers | not verified | The reference rates are published for information purposes only. |
| `money_settle` | numbers | not governed by the Census apportionment page |  |
| `money_split` | numbers | not governed by the Census apportionment page |  |
| `money_split_basket` | numbers | not governed by the Census apportionment page |  |
| `money_tip` | numbers | not governed by ISO 4217 |  |
| `money_vatnetgross` | numbers | not verified | CHAPTER�2 Supply of goods or services Article�73 In respect of the supply of goods or services, other than as referred to in Articles�74 to 77, the taxable amount shall include everything which constitutes consideration obtained or to be obtained by the supplier, in return for the supply, from the customer or a third party, including subsidies directly linked to the price of the supply. \| Member States shall apply a standard rate of VAT, which shall be fixed by each Member State as a percentage of the taxable amount and which shall be the same for the supply of goods and for the supply of services. |
| `num_format` | numbers | not verified | The symbol used to separate the integral part of a number from its decimal part is called the decimal marker. \| Neither dots nor commas are ever inserted in the spaces between groups. \| Following the 9th CGPM (1948, Resolution 7) and the 22nd CGPM (2003, Resolution 10), for numbers with many digits the digits may be divided into groups of three by a space, in order to facilitate reading. |
| `num_fx` | numbers | not verified | The reference rates are published for information purposes only. |
| `num_human` | numbers | not verified | kibi (Ki) for 210, mebi (Mi) for 220, gibi (Gi) for 230, tebi (Ti) for 240, pebi (Pi) for 250, exbi (Ei) for 260, zebi (Zi) for 270, yobi (Yi) for 280, robi (Ri) for 290, and quebi (Qi) for 2100 (see IEC 80000-13 for details). \| (10 3 ) 6 Examples and comparisons with SI prefixes one kibibit 1 Kibit = 2 10 bit = 1024 bit one kilobit 1 kbit = 10 3 bit = 1000 bit one byte 1 B = 2 3 bit = 8 bit one mebibyte 1 MiB = 2 20 B = 1 048 576 B one megabyte 1 MB = 10 6 B = 1 000 000 B one gibibyte 1 GiB = 2 30 B = 1 073 741 824 B one gigabyte 1 GB = 10 9 B = 1 000 000 000 B It is suggested that in English, the first syllable of the name of the binary-multiple prefix should be pronounced in the same way as the first syllable of the name of the corresponding SI prefix, and that the second syllable should be pronounced as "bee." It is important to recognize that the new prefixes for binary multiples are not part of the International System of Units (SI), the modern metric system. |
| `num_parse` | numbers | not verified | The symbol used to separate the integral part of a number from its decimal part is called the decimal marker. \| Neither dots nor commas are ever inserted in the spaces between groups. \| Following the 9th CGPM (1948, Resolution 7) and the 22nd CGPM (2003, Resolution 10), for numbers with many digits the digits may be divided into groups of three by a space, in order to facilitate reading. |
| `num_round` | numbers | not verified |  |
| `number_spell` | numbers | not governed by ISO 80000-1 |  |
| `number_words_pair` | numbers | not verified | The symbol used to separate the integral part of a number from its decimal part is called the decimal marker. \| Neither dots nor commas are ever inserted in the spaces between groups. \| Following the 9th CGPM (1948, Resolution 7) and the 22nd CGPM (2003, Resolution 10), for numbers with many digits the digits may be divided into groups of three by a space, in order to facilitate reading. |
| `recipe_invoice` | numbers | not governed by ISO 4217 |  |
| `recipe_invoice_due` | numbers | not governed by ISO 4217 |  |
| `recipe_partage_reste` | numbers | not verified |  |
| `recipe_payment_run` | numbers | not governed by ISO 4217 |  |
| `recipe_shop_reste` | numbers | not governed by ISO 4217 |  |
| `recipe_soldes2` | numbers | not governed by ISO 4217 |  |
| `rounded_figure_consistency` | numbers | not verified |  |
| `shadow_length_sun_elevation` | numbers | not verified |  |
| `ship_dimweight` | numbers | not verified | Then, divide the cubic size in inches by the DIM factor (also called divisor) to calculate the dimensional weight in pounds. |
| `stats_rate_ci` | numbers | not verified | The Wilson method for calculating confidence intervals for proportions (introduced by Wilson (1927), recommended by Brown, Cai and DasGupta (2001) and Agresti and Coull (1998) ) is based on inverting the hypothesis test given in Section 7.2.4 . |
| `units_convert` | numbers | not verified | These advantages – most obviously seen with the history of the definition of the metre from artefacts through an atomic reference transition to the fixed numerical value of the speed of light – led to the decision to define all units by using defining constants. |
| `weighted_mean_exact` | numbers | not verified | If r is a nonzero real number, then the weighted mean M ⁡ ( r ) of n nonnegative numbers a 1 , a 2 , … , a n , and n positive numbers p 1 , p 2 , … , p n with 1.2.20 p 1 + p 2 + ⋯ + p n = 1 , ⓘ Symbols: |
| `enc_base64` | identity | not verified | The encoding process represents 24-bit groups of input bits as output strings of 4 encoded characters. |
| `eth_abi_decode` | identity | not verified | enc(X) is the big-endian encoding of X , padded on the higher-order (left) side with zero-bytes such that the length is 32 bytes. |
| `eth_abi_encode` | identity | not verified | enc(X) is the big-endian encoding of X , padded on the higher-order (left) side with zero-bytes such that the length is 32 bytes. |
| `eth_selector` | identity | not verified | The first four bytes of the call data for a function call specifies the function to be called. \| It is the first (left, high-order in big-endian) four bytes of the Keccak-256 hash of the signature of the function. |
| `fingerprint` | identity | not verified | When a message of any length less than 2⁶⁴ bits (for SHA-1, SHA-224 and SHA-256) or less than 2¹²⁸ bits (for SHA-384, SHA-512, SHA-512/224 and SHA-512/256) is input to a hash algorithm, the result is an output called a message digest. |
| `hash_digest` | identity | not verified | When a message of any length less than 2⁶⁴ bits (for SHA-1, SHA-224 and SHA-256) or less than 2¹²⁸ bits (for SHA-384, SHA-512, SHA-512/224 and SHA-512/256) is input to a hash algorithm, the result is an output called a message digest. |
| `id_slug` | identity | not verified | Mapping from characters to their case-folded forms. |
| `id_ulid` | identity | not verified | Canonically encoded as a 26 character string, as opposed to the 36 character UUID |
| `id_uuid` | identity | not verified | UUIDv4 is meant for generating UUIDs from truly random or pseudorandom numbers. \| ¶ UUIDv5 values are created by computing an SHA-1 hash [ FIPS180-4 ] over a given Namespace ID value ( Section 6.6 ) concatenated with the desired name value after both have been converted to a canonical sequence of octets, as defined by the standards or conventions of its namespace, in network byte order. |
| `jwt_decode` | identity | not verified | JWTs represent a set of claims as a JSON object that is encoded in a JWS and/or JWE structure. |
| `swhid_compute` | identity | not verified | The <object_id> part of a SWHID for a content object is the Git blob identifier of any file with the same content; \| the ASCII string "blob" (4 bytes), an ASCII space, the length of the content as ASCII-encoded decimal digits, a NULL byte, and the actual content of the file. |
| `validate_taxid` | identity | not verified | Les numéros SIREN, NIC et SIRET intègrent le mécanisme de contrôle de parité connu sous le nom de formule (ou clé) de Luhn. \| Le numéro SIREN est un identifiant de neuf chiffres attribué à chaque unité légale. |
| `warc_payload_digest` | identity | not verified | A WARC-Payload-Digest is an optional parameter indicating the algorithm name and calculated value of a digest applied to the payload referred to or contained by the record, which is not necessarily equivalent to the record block. |
| `agent_contexttax` | checks | not verified | To discover available tools, clients send a tools/list request. |
| `agent_costdiff` | checks | not verified | To discover available tools, clients send a tools/list request. |
| `agent_failchan` | checks | not verified | Reported in tool results with isError: |
| `agent_mcpaudit` | checks | not verified | The value of this keyword MUST be either a string or an array. \| The value of "items" MUST be either a valid JSON Schema or an array of valid JSON Schemas. |
| `agent_mcplist` | checks | not verified | The value of this keyword MUST be either a string or an array. \| The value of "items" MUST be either a valid JSON Schema or an array of valid JSON Schemas. |
| `agent_retrybudget` | checks | not verified | Servers send the "Retry-After" header field to indicate how long the user agent ought to wait before making a follow-up request. \| Idempotent Methods A request method is considered "idempotent" if the intended effect on the server of multiple identical requests with that method is the same as the effect for a single such request. |
| `agent_toolcallboundary` | checks | not governed by the MCP Tools specification |  |
| `agent_tooloverlap` | checks | not verified | To discover available tools, clients send a tools/list request. |
| `agent_tooltrim` | checks | not verified | To discover available tools, clients send a tools/list request. |
| `check_agreement` | checks | not governed by RFC 8259 |  |
| `check_allowlist` | checks | not governed by NIST SP 800-162 |  |
| `check_constraints` | checks | not governed by RFC 8259 |  |
| `check_partial` | checks | not governed by RFC 8259 |  |
| `check_redlines` | checks | not governed by RFC 8259 |  |
| `check_refs` | checks | not governed by RFC 8259 |  |
| `check_target` | checks | not governed by RFC 8259 |  |
| `color_check` | checks | verified | (L1 + 0.05) / (L2 + 0.05), where L1 is the relative luminance of the lighter of the colors, and L2 is the relative luminance of the darker of the colors. \| L = 0.2126 * R + 0.7152 * G + 0.0722 * B \| has a contrast ratio of at least 4.5:1, except for the following: |
| `cvss_base_score` | checks | verified | Roundup returns the smallest number, specified to 1 decimal place, that is equal to or higher than its input. |
| `display_eei_eu` | checks | not verified | The energy efficiency class shall be based on the energy efficiency index calculated in accordance with Annex II. \| The EEIlabel of an electronic display shall be determined in accordance with part B of this Annex. |
| `energy_class_eu` | checks | not verified | The energy efficiency class shall be based on the energy efficiency index calculated in accordance with Annex II. \| The EEIlabel of an electronic display shall be determined in accordance with part B of this Annex. |
| `eth_receipt` | checks | not verified | Events are an abstraction of the Ethereum logging/event-watching protocol. \| the return values and also event arguments are encoded in the same way, without the four bytes specifying the function. |
| `eval_compare` | checks | not governed by RFC 8259 |  |
| `integrity_verify` | checks | not governed by RFC 9110 |  |
| `invoice_validate_totals` | checks | not governed by the Census apportionment page |  |
| `loop_doom_check` | checks | not governed by RFC 8259 |  |
| `proposals_registry` | checks | not governed by RFC 8259 |  |
| `recipe_consistency_check` | checks | not governed by RFC 8259 |  |
| `recipe_contact_verify` | checks | not governed by RFC 8259 |  |
| `secret_scan` | checks | the check at leakkit.py:38-58 matches US 2,950,048; Annex B’s clause text was not opened; the lengths 13, 14, 15, 16, 19 are the module’s choice. The other secret patterns in the same transform are not this standard. |  |
| `standings_tiebreak_named` | checks | not verified | c) Por el resultado de los partidos jugados entre ellos. |
| `text_redact` | checks | the check at leakkit.py:38-58 matches US 2,950,048; Annex B’s clause text was not opened; the lengths 13, 14, 15, 16, 19 are the module’s choice. The other secret patterns in the same transform are not this standard. |  |
| `validate_email` | checks | verified | The maximum total length of a user name or other local-part is 64 octets. |
| `validate_iban` | checks | not verified |  |
| `validate_phone` | checks | not verified | ITU-T recommends that the maximum number of digits for the international geographic, global services, Network and groups of countries applications should be 15 (excluding the international prefix). |
| `validate_postal` | checks | not verified |  |
| `validate_url` | checks | not verified | The generic URI syntax consists of a hierarchical sequence of components referred to as the scheme, authority, path, query, and fragment. |
| `html_text` | text | not verified |  |
| `md_render` | text | verified | An HTML block is a group of lines that is treated as raw HTML (and will not be escaped in HTML output). |
| `regex_test` | text | not verified | This module provides regular expression matching operations similar to those found in Perl. |
| `sort_natural` | text | verified, valid for numeric-run order only. | A customization may be desired to allow sorting numbers in numeric order. If strings including numbers are merely sorted alphabetically, the string “A-10” comes before the string “A-2”, which is often not desired. |
| `text_case` | text | not verified | Mapping from characters to their case-folded forms. |
| `text_chunk` | text | verified | This annex describes guidelines for determining default segmentation boundaries between certain significant text elements: grapheme clusters (“user-perceived characters”), words, and sentences. |
| `text_claimsweep` | text | not governed by RFC 2119 |  |
| `text_count` | text | verified | This annex describes guidelines for determining default segmentation boundaries between certain significant text elements: grapheme clusters (“user-perceived characters”), words, and sentences. |
| `text_decode` | text | not verified | In UTF-8, characters from the U+0000..U+10FFFF range (the UTF-16 accessible range) are encoded using sequences of 1 to 4 octets. \| Byte order mark (BOM) The UCS character U+FEFF "ZERO WIDTH NO-BREAK SPACE" is also known informally as "BYTE ORDER MARK" (abbreviated "BOM"). |
| `text_escape` | text | not verified | SingleEscapeCharacter is the String value consisting of the code unit whose numeric value is determined by the SingleEscapeCharacter according to Table 38. |
| `text_fold_report` | text | not verified | Normalization Form C uses canonical composite characters where possible, and maintains the distinction between characters that are compatibility equivalents. |
| `text_mojibake` | text | not verified | In UTF-8, characters from the U+0000..U+10FFFF range (the UTF-16 accessible range) are encoded using sequences of 1 to 4 octets. \| Byte order mark (BOM) The UCS character U+FEFF "ZERO WIDTH NO-BREAK SPACE" is also known informally as "BYTE ORDER MARK" (abbreviated "BOM"). |
| `text_normalize` | text | not verified | Normalization Form C uses canonical composite characters where possible, and maintains the distinction between characters that are compatibility equivalents. |
| `text_novel_words` | text | verified | This annex describes guidelines for determining default segmentation boundaries between certain significant text elements: grapheme clusters (“user-perceived characters”), words, and sentences. |
| `text_punycode` | text | verified | It uniquely and reversibly transforms a Unicode string into an ASCII string. |
| `text_sanitize` | text | not verified | Do not end a file or directory name with a space or a period. \| Do not use the following reserved names for the name of a file: |
| `text_truncate` | text | not verified | Implementations of the decoding algorithm above MUST protect against decoding invalid sequences. |
| `color_palette` | design | not verified | hsl() and its hsla() alias, which specify sRGB colors by hue, saturation, and lightness using the HSL cylindrical coordinate model. |
| `address_parse` | extract | not verified |  |
| `bigear_snr_decode` | extract | not verified | Below the header is placed a single character to represent the signal strength for that channel for a given 10-seconds of sampling time, expressed in units of signal-to-noise ratio (S/N ratio = SNR, meaning the signal strength as a multiple of the background noise). |
| `doc_text` | extract | not verified | The contents of this dictionary shall conform to the syntax for the document information dictionary (see 14.3.3, “Document Information Dictionary”). |
| `extract_facts` | extract | not governed by RFC 8259 |  |
| `file_encoding` | extract | not verified | In UTF-8, characters from the U+0000..U+10FFFF range (the UTF-16 accessible range) are encoded using sequences of 1 to 4 octets. \| Byte order mark (BOM) The UCS character U+FEFF "ZERO WIDTH NO-BREAK SPACE" is also known informally as "BYTE ORDER MARK" (abbreviated "BOM"). |
| `file_identify` | extract | not governed by the IANA media-types registry |  |
| `geo_distance` | extract | not sourced |  |
| `geo_geohash` | extract | not verified |  |
| `geodesic_wgs84_inverse` | extract | not verified | This paper gives compact formulae for the direct and inverse solutions of geodesics of any length. |
| `horizon_hidden_height` | extract | not governed by DLMF 4.14 |  |
| `pdf_provenance_audit` | extract | not verified | The contents of this dictionary shall conform to the syntax for the document information dictionary (see 14.3.3, “Document Information Dictionary”). |
| `recipe_biblio_verify` | extract | not verified |  |
| `recipe_facts` | extract | not governed by RFC 8259 |  |
| `recipe_provenance_report` | extract | not verified |  |
| `text_select` | extract | not governed by RFC 8259 |  |
| `json_query` | logic | verified | JSONPath defines a string syntax for selecting and extracting JSON (RFC 8259) values from within a given JSON value. \| The descendant segment consists of a double dot .. followed by a child segment (using bracket notation). |
| `logic_rules` | logic | not governed by the Stanford Encyclopedia of Philosophy |  |
| `seat_allocation` | logic | not governed by the IDEA electoral-system page |  |
| `sort_multi` | logic | not verified | Collation order is not a stable sort. |
| `cron_validate` | time | not verified | Commands are executed by cron(8) when the 'minute', 'hour', and 'month of the year' fields match the current time, and at least one of the two 'day' fields ('day of month', or 'day of week') match the current time (see "Note" below). \| If both fields are restricted (i.e., do not contain the "*" character), the command will be run when either field matches the current time. |
| `schedule_overlap` | time | not verified |  |
| `image_rightsize` | web | not verified | The IHDR chunk shall be the first chunk in the PNG datastream. \| Width and height give the image dimensions in pixels. |
| `net_sri` | web | not verified | The valid SRI hash algorithm token set is the ordered set « " sha256 ", " sha384 ", " sha512 " » (corresponding to SHA-256 , SHA-384 , and SHA-512 respectively). \| The term digest refers to the base64 encoded result of executing a cryptographic hash function on an arbitrary block of data. |
| `ssh_fingerprint` | web | not verified | The fingerprint of a public key consists of the output of the MD5 message-digest algorithm [RFC1321]. \| -E fingerprint_hash Specifies the hash algorithm used when displaying key fingerprints. |
| `web_cert` | web | not verified | CAs MUST force the serialNumber to be a non-negative integer. \| Both notBefore and notAfter may be encoded as UTCTime or GeneralizedTime. |
| `zip_verify` | web | not verified | local file header signature 4 bytes (0x04034b50) |

## Corrected (were MISMATCH)

The twelve handlers below now follow the cited rule. The tests are in `tests/test_sources_mismatch.py`. The table records the defect that was corrected.

| transform | file:line | expected | actual |
|---|---|---|---|
| `intent_check` | `intake.py:195` | Draft 2020-12 rejects places="abc" (num_round) and email=42 (validate_email). | places="abc" and email=42 return ok:true. |
| `csv_fix` | `tables.py:44` | Output records are delimited by CRLF as the quoted RFC 4180 §2 rule 1 states. | tables.py:44-46 replaces \r\n with \n; output uses LF. |
| `json_canonical` | `repair.py:409` | An integral JSON number is serialized without a trailing fraction (the value 1 is "1"), and 1e-06 is serialized as 0.000001. A canonical encoding has no insignificant whitespace. | json.dumps(1.0, sort_keys=True, separators=(",", ":")) returns the four characters 1.0. 1e-06 is emitted as 1e-06; ECMAScript NumberToString gives 0.000001. style=pretty also inserts indentation and newlines. |
| `list_dedupe` | `repair.py:415` | URL comparison lowercases scheme and host only and strictly avoids false positives (RFC 3986 §6.1). The local-part stays case sensitive (RFC 5321 §2.4). | repair.py:415-445 drops userinfo, drops the fragment, strips a trailing slash, and sorts the query. Email mode lowercases the local-part (repair.py:426). |
| `date_deemed` | `dates.py:1154` | CPR 6.26: email sent on a business day before 4.30p.m. counts that day, otherwise the next business day. First-class post is the second business day, not five calendar days. | The closed table is calendar days: email 0, courier 1, registered 2, standard_mail 5, with no 16:30 cutoff and no business-day roll. The input is a date, so 4.30p.m. cannot be expressed. |
| `color_check` | `checkers.py:372` | The contrast ratio compared with 4.5 and 7 is the unrounded value (L1 + 0.05) / (L2 + 0.05). | The ratio is rounded to three decimal places before the comparison, so a true ratio of 4.4996 becomes 4.500 and passes AA. |
| `validate_email` | `checkers.py:237` | An address literal such as [192.0.2.1] is a legal domain. A quoted local-part follows the quoted-string grammar. | The domain must match a dotted hostname ending in an alphabetic TLD of 2 to 63 letters. An address literal is rejected. A quoted local-part is accepted whenever it merely starts and ends with a quote. |
| `md_render` | `mdrender.py:33` | Raw HTML blocks are passed through unescaped. | The renderer escapes the line before it looks for emphasis, links, or code, so a raw HTML block becomes text. |
| `text_chunk` | `context.py:17` | SB8 ATerm Close* Sp* × ( ¬(OLetter \| Upper \| Lower \| ParaSep \| SATerm ) )* Lower. Example: "e.g. this" is not broken. | Use e.g. this one. Then stop. splits into "Use e.g." and "this one. Then stop." SB8 forbids that break because a lowercase letter follows. |
| `text_count` | `context.py:51` | Words and sentences follow the UAX #29 word-break and sentence-break rules. | Words are the runs matched by \w+. Sentences split on [.!?…] followed by whitespace. "don't 3.14 e-mail" is 6 words here; UAX #29 gives 4. "Use e.g. this one. Then stop." is 3 sentences here; SB8 gives 2. |
| `text_novel_words` | `micro.py:877` | A word is a UAX #29 word-break segment. | Tokens are the runs of [0-9a-zà-ÿ'] after NFKD, casefold, and stripping combining marks. A new Greek word is not detected. |
| `json_query` | `rules.py:295` | The descendant segment $.. is part of JSONPath. | The path grammar refuses $.. by name. Filters and slices are not implemented. |

## searched, none open

The 19 rows (DEV-R5-NONE) and what was tried:

- :27 table_sql_dump (not verified) — searched, none open: iso.org/standard/76583.html (ISO/IEC 9075-2, paywalled; landing only, 403 to curl); no official open text of 9075 found
- :56 maya_long_count (not sourced) — searched, none open: loc.gov root (cited) has no Long Count text; no official standards body publishes the GMT 584283 correlation; FAMSI/academic pages are not official
- :61 shop_pricedrop_refund (not verified) — searched, none open: fnac.com root and offer pages: HTTP 403 to curl; WebFetch not tried beyond landing; no other open copy of the offer terms
- :68 formula_catalog (not verified) — searched, none open: dlmf.nist.gov/1.2 (fetched, 200): only binomials, finite series, partial fractions, means; no sentence on exact addition/multiplication of rationals; no other official open text governs exact fraction arithmetic
- :72 math_calc (not verified) — searched, none open: dlmf.nist.gov/1.2 (fetched, 200): only binomials, finite series, partial fractions, means; no sentence on exact addition/multiplication of rationals; no other official open text governs exact fraction arithmetic
- :73 mecha_scientific_calc (not sourced) — searched, none open: dlmf.nist.gov root, 4.14, 4.2 fetched: only formula displays (tan z = sin z / cos z; ln principal branch), no sentence on degree arguments or the function set
- :96 num_round (not verified) — searched, none open: standards.ieee.org 754-2019 (paywalled, landing only); no official open text of IEEE 754 rounding attributes
- :101 recipe_partage_reste (not verified) — searched, none open: dlmf.nist.gov/1.2 (fetched, 200): only binomials, finite series, partial fractions, means; no sentence on exact addition/multiplication of rationals; no other official open text governs exact fraction arithmetic
- :105 rounded_figure_consistency (not verified) — searched, none open: iso.org/standard/76921.html (ISO 80000-1, paywalled); BIPM SI Brochure 9 fetched: decimal marker and grouping only, no rounding-interval sentence
- :106 shadow_length_sun_elevation (not verified) — searched, none open: dlmf.nist.gov/4.14 fetched: only the formula display 4.14.4 (tan z = sin z / cos z), no shadow/elevation sentence
- :156 validate_iban (not verified) — searched, none open: iso.org/standard/81090.html (ISO 13616-1, paywalled; 403); iteh.ai sample PDF is not an official open text; no other official open IBAN check-digit text fetched
- :158 validate_postal (not verified) — searched, none open: upu.int Addressing-Solutions page (cited) and UPU POST*CODE pages: no per-country pattern text open; S42 is paywalled
- :160 html_text (not verified) — searched, none open: html.spec.whatwg.org root and multipage/dom.html fetched: innerText is only named there; no sentence that text skips script/style; the algorithm sits in another section not fetched as a rule sentence
- :178 address_parse (not verified) — searched, none open: upu.int Addressing-Solutions page (cited); UPU S42 paywalled; no official open text
- :184 geo_distance (not sourced) — searched, none open: iugg.org root (cited): no haversine or mean-radius text; NOAA inverse.pdf is ellipsoidal (not the sphere rule)
- :185 geo_geohash (not verified) — searched, none open: geohash.org: HTTP 500; no official open specification of geohash
- :189 recipe_biblio_verify (not verified) — searched, none open: doi.org/the-identifier/resources/handbook/ fetched (3318 chars, index page only): no identifier-syntax sentence
- :191 recipe_provenance_report (not verified) — searched, none open: doi.org/the-identifier/resources/handbook/ fetched (3318 chars, index page only): no identifier-syntax sentence
- :198 schedule_overlap (not verified) — searched, none open: dl.acm.org/doi/10.1145/182.358434 landing (browser, FREE ACCESS); PDF dl.acm.org/doi/pdf/10.1145/182.358434 HTTP 403 x2 -> landing only, no overlap sentence

