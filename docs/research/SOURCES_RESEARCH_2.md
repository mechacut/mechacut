# Official sources for the 58 rows the cited text does not govern

Base: `lot/sources` `3f60a6b` (Name the numeric-run limit on natural sort).
Scope: the 55 `SOURCES_TABLE.tsv` rows whose `match` starts with `not governed`, and the 3 rows `not sourced` (`maya_long_count`, `mecha_scientific_calc`, `geo_distance`).
No handler, no `static/landing.html`, no `static/calculator.html` was edited. This file and `docs/research/evidence/` are the only additions.

A quote below is a sentence or clause taken from a text opened in this session. The evidence file named on the row is the copy that was saved. Where a formula was a figure in the HTML or PDF and the extractor dropped it, that limit is stated and the surrounding prose is what is quoted.

`not governed` in the table meant only that the previously cited document does not cover the transform. This note looks for the instrument that does.

## Counts

| status | count | rows |
|---|---|---|
| MATCH | 4 | `maya_long_count`, `mecha_scientific_calc`, `money_basispoints`, `file_identify` |
| MISMATCH | 9 | `astro_precess_equatorial`, `money_amortize`, `money_interest`, `seat_allocation`, `money_bogo`, `money_discount`, `recipe_soldes2`, `geo_distance`, `horizon_hidden_height` |
| no norm found | 43 | listed in the last section |
| paywalled, not verified | 2 | `secret_scan`, `text_redact` |

58 rows. Handler comparison is `MATCH`, `MISMATCH`, or `not checked`, with `file:line` where the handler was read against the opened text.

## Owner decisions

### maya_long_count

Two opened texts govern the count and the correlation the handler names `gmt-584283`.

Smithsonian National Museum of the American Indian, Living Maya Time, "The Calendar System", retrieved by search fetch of `https://maya.nmai.si.edu/calendar/calendar-system` (a direct fetch of the same host returned HTTP 403 and a later fetch timed out; the search retrieval returned the page body). Place values and the epoch:

> The Maya Long Count calendar also counts days in chronological order, beginning with the mythical creation date of 13.0.0.0.0 4 Ajaw 8 Kumk’u. This date corresponds to August 11, 3114 BCE.

> 20 k’in = 1 uinal or 20 days. 18 uinal = 1 tun or 360 days. 20 tun = 1 katun or 7,200 days. 20 katun = 1 baktun or 144,000 days.

The same museum's 2012 page (`https://maya.nmai.si.edu/2012-resetting-count/meaning-of-2012`), same retrieval, ties that epoch to the end of the cycle:

> This creation date corresponds to August 11, 3114 BCE. [...] This end date, 13.0.0.0.0 4 Ajaw 3 Kank’in, corresponds to December 21, 2012.

J. Eric S. Thompson, *Maya Hieroglyphic Writing: An Introduction*, Carnegie Institution of Washington, 1950, Appendix II, "The Correlation Question". Opened as the Mesoweb scan of that Carnegie publication (`evidence/thompson-1950-appendix-ii.txt`). Thompson withdraws his earlier constant and states the one still used:

> my original Ahau equation of 584,285 must be reduced to 584,283, making it two days greater than the Martinez-Hernandez equation.

The engineer on the same question is in the 1935 Carnegie paper that Thompson is revising: J. Eric S. Thompson, "Maya Chronology: The Correlation Question", *Contributions to American Archaeology* No. 14, Carnegie Institution of Washington, October 1935 (`evidence/thompson-1935-correlation.txt`). The contents line names the engineering appendix:

> Maya Planetary Observation, by Lawrence Roys.

Lawrence Roys (civil engineer) is the author of that appendix; Ralph L. Roys, cited in the same paper for the Chilam Balam, is a different person. The 1935 paper is the historical argument. The constant the 1950 appendix adopts, and the epoch the Smithsonian states, are 584,283 and 11 August 3114 BCE / 21 December 2012 for 13.0.0.0.0.

Handler `mayakit.py:40-49` and `mayakit.py:153-155`: place values `144000, 7200, 360, 20, 1`, uinal capped at 17 (18 uinal = 1 tun), `jdn = correlation_days + days` with `gmt-584283` = 584283. That is the Thompson 1950 constant and the Smithsonian place values. **MATCH** for `correlation=gmt-584283`.

The same handler also offers `gmt-584285`. The sentence opened in Thompson 1950 is the sentence that reduces 584,285 to 584,283. Keeping 584,285 as a named alternative is the constant Thompson says must be abandoned, not a second correlation the Smithsonian page states. Callers who pass `gmt-584285` are not on the correlation those two opened texts adopt.

### astro_precess_equatorial

The resolution in force is IAU 2006 Resolution B1, adopted by the XXVIth General Assembly, "Adoption of the P03 Precession Theory and Definition of the Ecliptic". PDF opened from the IERS copy `https://www.iers.org/fileadmin/SharedDocs/Publikationen/EN/IERS/resolutions/IAU/IAU2006_Resolution_B1.pdf` (`evidence/iau-2006-resolution-b1.pdf`, text in `evidence/iau-2006-resolution-b1.txt`).

> that, beginning on 1 January 2009, the precession component of the IAU 2000A precession-nutation model be replaced by the P03 precession theory, of Capitaine et al. (2003, A&A, 412, 567-586) for the precession of the equator (Eqs. 37) and the precession of the ecliptic (Eqs. 38); the same paper provides the polynomial developments for the P03 primary angles and a number of derived quantities for use in both the equinox based and CIO based paradigms

The model text the resolution names is Capitaine, Wallace and Chapront, *Astronomy and Astrophysics* 412, 567–586 (2003), equations 37 and 38. That paper was not opened in this session; the resolution, which is the standard, was.

Handler `celestekit.py:264-266` uses

> m = 3.07234 + 0.00186*T, n = 20.0468 - 0.0085*T

with T in centuries from 1900, and annual rates `m + (n/15)*sin(RA)*tan(Dec)` (`celestekit.py:279-281`). Those coefficients are the old Newcomb secular form. IAU 2006 Resolution B1 replaces the precession component with P03 from 1 January 2009 and points at Capitaine et al. 2003 Eqs. 37 and 38, not at 3.07234 and 20.0468. **MISMATCH** (`celestekit.py:264-266`).

### money_interest and money_amortize

The owner asked for two transforms of each: one for the EU market, one for the non-EU market. The current code has one handler each. The texts that govern are these.

**EU market.** Directive (EU) 2023/2225 of 18 October 2023 on credit agreements for consumers, repealing Directive 2008/48/EC. Opened at `https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32023L2225` (`evidence/eur-lex-32023L2225.txt`). It is the directive in application on the date of this note:

> Directive 2008/48/EC is repealed with effect from 20 November 2026.

> They shall apply those measures from 20 November 2026.

Article 30(1):

> The annual percentage rate of charge shall be calculated in accordance with the mathematical formula set out in Part I of Annex III. It shall equate, on an annual basis, to the present value of all commitments (drawdowns, repayments and charges), future or existing, agreed by the creditor and the consumer.

Annex III, Part I. The summation equation is a figure in the HTML and did not survive extraction. The prose and the remarks did:

> The basic equation, which establishes the annual percentage rate of charge (APR), equates, on an annual basis, the total present value of drawdowns on the one hand and the total present value of repayments and payments of charges on the other hand

Remark (c):

> A year is presumed to have 365 days (or 366 days for leap years), 52 weeks or 12 equal months. A month is presumed to have 30,41666 days (i.e. 365/12) regardless of whether or not it is a leap year.

Remark (d):

> The result of the calculation shall be expressed with an accuracy of at least one decimal place. If the figure at the following decimal place is greater than or equal to 5, the figure at that particular decimal place shall be increased by one.

Directive 2008/48/EC continues, under Article 47, only for credit agreements that already existed on 20 November 2026, until those agreements end. New agreements are under 2023/2225 Annex III.

**Non-EU market: United States.** 12 CFR Part 1026 (Regulation Z) Appendix J, current CFPB text, `https://www.consumerfinance.gov/rules-policy/regulations/1026/j/` (`evidence/cfpb-12cfr-1026-appendix-j.txt`). Jurisdiction: United States, federal closed-end consumer credit. It does not govern the EU, the UK, Canada, or any other non-EU jurisdiction; those have their own instruments and were not the text opened here.

> Section 1026.22(a) of Regulation Z provides that the annual percentage rate for other than open-end credit transactions shall be determined in accordance with either the actuarial method or the United States Rule method.

> The annual percentage rate shall be the nominal annual percentage rate determined by multiplying the unit-period rate by the number of unit-periods in a year.

> If the unit-period is a month, there are 12 unit-periods per year.

The general equation in paragraph (b)(8) is a figure and was not extracted.

**Handlers.** `amortize.py:103-111` computes `A = P(1 + r/m)^(mt)` and `EAR = (1 + r/m)^m - 1`, rounded half-even to the cent. `amortize.py:43` and `amortize.py:60-62` take a nominal annual percent, divide by 12, and apply the ordinary annuity payment `P * i * (1+i)^n / ((1+i)^n - 1)`, half-even, last line forced to a zero balance. Neither solves the Annex III present-value equation, neither uses a month of 365/12 days, and neither multiplies a unit-period rate by the number of unit-periods to report an APR. **MISMATCH** against both the EU annex and the US appendix (`amortize.py:43`, `amortize.py:60-62`, `amortize.py:103-111`).

### seat_allocation (D'Hondt)

Two electoral statutes opened. Both prescribe the successive divisors 1, 2, 3, … and both prescribe a tie-break the handler does not apply.

Spain. Ley Orgánica 5/1985, de 19 de junio, del Régimen Electoral General, artículo 163. Consolidated text opened from `https://boe.es/buscar/pdf/1985/BOE-A-1985-11672-consolidado.pdf` (`evidence/boe-loreg-consolidado.txt`).

> Se divide el número de votos obtenidos por cada candidatura por 1, 2, 3, etcétera, hasta un número igual al de escaños correspondientes a la circunscripción, formándose un cuadro similar al que aparece en el ejemplo práctico. Los escaños se atribuyen a las candidaturas que obtengan los cocientes mayores en el cuadro, atendiendo a un orden decreciente.

> Cuando en la relación de cocientes coincidan dos correspondientes a distintas candidaturas, el escaño se atribuirá a la que mayor número total de votos hubiese obtenido. Si hubiera dos candidaturas con igual número total de votos, el primer empate se resolverá por sorteo y los sucesivos de forma alternativa.

The same article, paragraph 1(a), excludes lists under 3 percent of valid votes in the constituency. Jurisdiction: Spain, Congress of Deputies (and the elections the LOREG subjects to this article). Ceuta and Melilla are first-past-the-post under paragraph 2, not D'Hondt.

Belgium. Code électoral of 12 April 1894, article 167, Justel consolidation opened at `https://www.ejustice.just.fgov.be/eli/loi/1894/04/12/1894041255/justel` (`evidence/be-code-electoral-justel.txt`). Jurisdiction: Belgium, Senate and Chamber.

> Le bureau principal de la circonscription électorale divise successivement par 1, 2, 3, 4, 5, etc. le chiffre électoral de chacune des listes et range les quotients dans l'ordre de leur importance jusqu'à concurrence d'un nombre total de quotients égal à celui des membres à élire.

Article 168 of the same code:

> Lorsqu'un siège revient à titre égal à plusieurs listes, il est attribué à celle qui a obtenu le chiffre électoral le plus élevé et, en cas de parité des chiffres électoraux, à la liste où figure le candidat qui, parmi les candidats dont l'élection est en cause, a obtenu le plus de suffrages nominatifs, ou subsidiairement, qui est le plus âgé.

Handler `seatskit.py:81-86` builds quotients `votes / 1, votes / 2, votes / 3, …` and awards seats to the largest. That is the divisor rule in LOREG art. 163.1(c) and in the Belgian art. 167. `seatskit.py:88-99` stops on an equal quotient and returns a tie string. It does not apply the Spanish rule (more votes, then lot) or the Belgian rule (more votes, then most personal votes, then oldest). The 3 percent Spanish threshold and the 5 percent Belgian threshold (art. 165bis of the same consolidation) are not built in; a threshold is only applied if the caller passes one. **MISMATCH** (`seatskit.py:88-99`).

### The nine percentage rows

Instruments opened, and what each one actually says.

Directive 98/6/EC of 16 February 1998, Article 2(a), `https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:31998L0006` (`evidence/eur-lex-31998L0006.txt`):

> selling price shall mean the final price for a unit of the product, or a given quantity of the product, including VAT and all other taxes;

Directive (EU) 2019/2161, the article it inserts into Directive 98/6/EC, opened at `https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L2161` (`evidence/eur-lex-32019L2161.txt`):

> Article 6a 1. Any announcement of a price reduction shall indicate the prior price applied by the trader for a determined period of time prior to the application of the price reduction. 2. The prior price means the lowest price applied by the trader during a period of time not shorter than 30 days prior to the application of the price reduction. [...] 5. Member States may provide that, when the price reduction is progressively increased, the prior price is the price without the price reduction before the first application of the price reduction.

France, Code de la consommation art. L112-1-1, in force since 28 May 2022, opened at `https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000044549592` (`evidence/legifrance-L112-1-1.txt`):

> Toute annonce d'une réduction de prix indique le prix antérieur pratiqué par le professionnel avant l'application de la réduction de prix. Ce prix antérieur correspond au prix le plus bas pratiqué par le professionnel à l'égard de tous les consommateurs au cours des trente derniers jours précédant l'application de la réduction de prix. [...] en cas de réductions de prix successives pendant une période déterminée, le prix antérieur est celui pratiqué avant l'application de la première réduction de prix.

Council Regulation (EC) No 1103/97, Article 5, opened at `https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:31997R1103` (`evidence/eur-lex-31997R1103.txt`):

> Monetary amounts to be paid or accounted for when a rounding takes place after a conversion into the euro unit pursuant to Article 4 shall be rounded up or down to the nearest cent. [...] If the application of the conversion rate gives a result which is exactly half-way, the sum shall be rounded up.

ISO 80000-1:2022, catalogue only, `https://www.iso.org/standard/76921.html` (`evidence/iso-80000-1-2022-catalogue.txt`). The normative clauses are **paywalled, not verified**. The catalogue abstract does not define the percent.

None of the opened articles states the factor `(1 - p/100)` or a cents-per-point formula. Article 6a and L112-1-1 govern the prior price that an announcement of a reduction must show. Article 5 of Regulation 1103/97 governs rounding after a currency conversion into the euro, not a discount. Directive 98/6/EC governs indication of the VAT-inclusive selling price and the unit price.

- `money_bogo` (`bogokit.py`, offers `bogo_free` / `bogo_percent`, half-up). It prices a pair from the offer. It does not take or check the lowest price of the previous 30 days. **MISMATCH** against L112-1-1 and Article 6a.
- `money_discount` (`discountkit.py:44-45`, factor `(100 - v) / 100`, `ROUND_HALF_UP`). Same gap: no prior price. **MISMATCH**.
- `recipe_soldes2` (`ficheskit.py:186-187`, `price * (1 - p1)` then `* (1 - p2)`). Successive factors, and the displayed naive sum, do not record the price before the first reduction as the legally required prior price. **MISMATCH** against L112-1-1's successive-reduction sentence.
- `money_tip`, `money_points`, `recipe_invoice`, `recipe_invoice_due`, `recipe_payment_run`, `recipe_shop_reste`: the opened articles do not state these operations. They are under "no norm found" below, with this search list.

Half-up on an exact halfway case coincides with Article 5's last sentence, but Article 5 applies when a conversion into the euro has just been done under Article 4. These handlers do not convert a legacy currency into the euro. The coincidence of the rounding direction is not compliance with Article 5.

## Other rows with an opened governing text

### mecha_scientific_calc

NIST DLMF §4.14, opened at `https://dlmf.nist.gov/4.14` (`evidence/dlmf-4.14.txt`):

> sin z = (e^{i z} − e^{−i z}) / (2 i)

> cos z = (e^{i z} + e^{−i z}) / 2

> tan z = sin z / cos z

> sin(z + 2 k π) = sin z

The period is 2π, so the argument is in radians. Handler `mecha_scientific.py:486-487` rewrites a `deg` argument as `*pi/180` before `sympify`, which is the radian argument DLMF defines. **MATCH** for sine, cosine and tangent. The rest of the sympy surface (log, matrices, inverse functions) was not checked function by function against other DLMF sections.

### money_basispoints

SEC Investor.gov glossary, opened at `https://www.investor.gov/introduction-investing/investing-basics/glossary/basis-point` (`evidence/investor-gov-basis-point.txt`). Jurisdiction: United States, the Commission's investor glossary, not a statute and not the ECB.

> One one-hundredth (.01) of a percentage point. For example, eight percent is equal to 800 basis points.

Handler `basispointskit.py:40-42`: `_BP = Decimal("0.01")` with the comment that 1 bp is 0.01 percent, and `basis_points_convert` divides a percent by that factor. **MATCH** (`basispointskit.py:40-42`, `basispointskit.py:116`).

### file_identify

W3C PNG specification, opened at `https://www.w3.org/TR/png-3/#5PNG-file-signature` (`evidence/w3c-png.txt`):

> 89 50 4E 47 0D 0A 1A 0A

> This signature indicates that the remainder of the datastream contains a single PNG image, consisting of a series of chunks beginning with an IHDR chunk and ending with an IEND chunk.

Handler `micro.py:610` tests `b"\x89PNG\r\n\x1a\n"`, which is those eight bytes. **MATCH** for PNG.

The same table (`micro.py:611-633`) also matches JPEG, GIF, PDF, ZIP, gzip, RAR, 7z, BMP, MP3, Ogg, FLAC, RIFF, ICO, SVG, ELF, MZ, SQLite and ISO 9660. Those specifications were not opened in this session. Those signatures are **not checked**.

### geo_distance

NGA Pub. No. 9, *The American Practical Navigator* (Bowditch), Volume I, 2019 edition, opened from `https://msi.nga.mil/api/publications/download?key=16693975%2FSFH00000%2FBowditch_Vol_1_LoRes_2019.pdf` (`evidence/nga-bowditch-vol1-2019.txt`). Section 1208:

> There are many formulae appropriate for great circle solutions.

The worked example in that section is the spherical cosine, not the haversine:

> cos D = (sin 22°)(sin 20°) + (cos 22°)(cos 20°)(cos 85°) cos D = 0.204 D = 78.23° = 4,693.8 nm

The degree is converted at 60 nautical miles per degree. Handler `geo.py:51-56` uses the haversine `sin²(Δφ/2) + cos φ1 cos φ2 sin²(Δλ/2)`, then `2 R asin(sqrt(h))`, with `EARTH_RADIUS_M = 6_371_008.8` (`geo.py:7`). `geo.py:44` then divides metres by 1609.344 and labels the result miles. 6371008.8 m and the statute mile are not the radius or the mile in the opened chapter. An IUGG/GRS80 text that might state 6371008.8 m was searched for and not opened. **MISMATCH** (`geo.py:7`, `geo.py:44`, `geo.py:51-56`).

### horizon_hidden_height

The same Bowditch volume, on the geographic range of a light:

> A light’s geographic range depends upon the height of both the light and the observer. The sum of the observer’s distance to the visible horizon (based on their height of eye) plus the light’s distance to the horizon (based on its height) is its geographic range. [...] Entering Table 13 -Distance of the Horizon (in Volume 2), yields a value of 14.3 nautical miles for a height of 150 feet.

Handler `geokit.py:246-251` uses `sqrt(2*R*h + h*h)` and `R * acos(R / (R + h))`, default `R_DEFAULT = Decimal("6371000")` (`geokit.py:55`), default refraction `k = 0`. That is not Table 13, and 14.3 nautical miles at 150 feet was not recomputed. **MISMATCH** on the method (`geokit.py:55`, `geokit.py:246-251`). The numeric table was **not checked**.

### secret_scan and text_redact

The pattern catalogue includes a Luhn check on digit runs (`leakkit.py:38-47`): from the right, double every second digit, subtract 9 when the double exceeds 9, accept when the sum is divisible by 10. The standard that specifies the primary-account-number structure and that check digit is ISO/IEC 7812-1. The normative text was not opened. **paywalled, not verified.** Handler **not checked**. URL of the catalogue entry used by the previous table, not re-fetched as a clause this session: `https://www.iso.org/standard/70484.html`.

## no norm found

For each of these, the instrument previously cited does not govern the transform, and the official texts opened in this session do not state the operation either. The list under each cluster is what was actually opened or searched. It is not a claim that every article of every code was read.

### batch, intent_card, intent_reflect, reshape_json

JSON Schema 2020-12 core, the sentence already on the row ("JSON Schema asserts what a JSON document must look like, ways to extract information from it, and how to interact with it"), describes validation and annotation of an instance. It does not define a bulk dispatch, an intent card, a reflection of an intent, or a reshaping of one JSON value into another. No other standard was opened that does. **no norm found.** Handler **not checked**.

### csv_diff, table_peek

RFC 4180 §2, the sentence on the row ("Each record is located on a separate line, delimited by a line break (CRLF)"), defines a CSV record. It does not define a diff of two tables or a peek of a table. ISO/IEC 9075 (SQL) was not opened; the previous lot recorded the ISO landing as paywalled. **no norm found.** Handler **not checked**.

### agent_modelid

`modelidkit.py:74` declares the grammar `org/name[:variant|#variant]`. That grammar is the module's. The OpenAI models page was the rejected cite and does not publish this grammar. No standards-body grammar for provider model identifiers was opened. **no norm found.** Handler **not checked** against a norm, because none was found. The grammar line is `modelidkit.py:74`.

### agent_resultcliff

`cliffkit.py:8-12` records harness ceilings measured from vendor issue trackers and vendor source (Claude Code 50,000 characters, Codex bytes, Goose, Hermes). Those are vendor constants, not a law, a regulation, or a standards-body specification. The Claude Code overview was the rejected cite. The MCP tools specification does not set these ceilings. **no norm found.** Handler **not checked** against a norm. The constants sit in `cliffkit.py`.

### ledger_apply_payments, ledger_summary, money_prorate, money_settle, money_split, money_split_basket, invoice_validate_totals

`money.py:277-288` floors each share to an integer number of cents and hands the leftover cents to the largest fractional parts, ties by list order. That is largest-remainder apportionment of cents. The Census congressional-apportionment page was the rejected cite and does not state this money rule. Regulation 1103/97 Article 5, opened, rounds a converted amount to the nearest cent; it does not apportion one sum across several payees so that the parts add back to the total. Directive 98/6/EC, opened, does not either. **no norm found.** The largest-remainder step itself was read at `money.py:277-288` and is **not checked** against a governing text, because none was opened.

`money_prorate` (`money.py:28-40`) is `amount * covered_days / cycle_days`, with the basis and order named in the docstring. No statute stating that ratio was opened. **no norm found.** **not checked.**

### money_aging

IAS 1 was the rejected cite; it is a presentation standard, not an aging-bucket schedule. IFRS 7's credit-risk aging disclosure was not opened (the IFRS standards reader is not an open text). No statute stating the bucket edges was opened. **no norm found.** Handler **not checked**.

### money_crossover

Break-even of two linear tariffs (`cost = usage * unit + fixed`). DLMF 1.2 was the rejected cite. No tariff statute stating that equality was opened. Directive 98/6/EC requires indication of a selling price and a unit price; it does not state the break-even of two two-part tariffs. **no norm found.** Handler **not checked**.

### money_points

`pointskit.py` documents `cpp = (cash price − cash still paid) / points × 100` and attributes it to commercial calculators, not to a statute. Directive 98/6/EC and Article 6a, both opened, do not define a loyalty point. ISO 4217 was the rejected cite. **no norm found.** Handler **not checked** against a norm.

### money_tip

`tipkit.py` applies a caller-supplied percent to either the pre-tax subtotal or the post-tax subtotal, and never to fees, half-up to the cent. No statute opened requires that base. Directive 98/6/EC defines the selling price; it does not define a tip. Article 6a is about an announced price reduction, not a tip. **no norm found.** Handler **not checked**.

### number_spell

`spell.py` spells an amount in French, English or Portuguese, including the French forms `quatre-vingts` and `soixante et onze` (`spell.py:45-52`). ISO 80000-1:2022 was opened only as a catalogue page; the catalogue abstract does not spell numbers, and the clauses are paywalled, not verified. No orthographic decree and no cheque statute ("somme en toutes lettres") was opened. **no norm found.** Handler **not checked**.

### recipe_invoice, recipe_invoice_due, recipe_payment_run, recipe_shop_reste

Searched and opened: Directive 98/6/EC Articles 1 to 3 (selling price and unit price must be indicated, VAT included), Directive (EU) 2019/2161 Article 6a (prior price of a reduction), Code de la consommation art. L112-1-1 (same prior-price rule), Regulation 1103/97 Article 5 (rounding after a euro conversion). None of those articles states an invoice total, a due-date amount, a payment run, or `shop_reste`'s chain `remaining = (total − sold_morning) × pct` then subtract (`ficheskit.py:133-137`). ISO 4217 was the rejected cite. The VAT invoicing directive (2006/112/EC) was not opened in this session. **no norm found** in the texts that were opened. Handler **not checked**.

### agent_toolcallboundary

The MCP tools specification was the rejected cite. It describes tool listing and tool calls as protocol messages. It does not say that a tool call is markup in the content channel rather than prose inside a thinking block, which is the rule on the row. No other specification of that boundary was opened. **no norm found.** Handler **not checked**.

### check_agreement, eval_compare

Both compare JSON values by the rational value of a number rather than by IEEE 754 bit patterns. RFC 8259 was the rejected cite; it defines the JSON grammar, not equality of two numbers that print differently. IEEE 754-2019 was not opened. **no norm found** in an opened text. Handler **not checked**.

### check_allowlist

NIST SP 800-162 was the rejected cite (attribute-based access control). The handler's specificity grades 0, 1 and 2 are the module's. No opened standard states those three grades. **no norm found.** Handler **not checked**.

### check_constraints, check_partial, check_redlines, check_refs, check_target

RFC 8259 was the rejected cite. These are closed string predicates in the modules (`check.py`, `partialkit.py`, `redlines.py`). No statute or standards-body vocabulary of those predicates was opened. **no norm found.** Handler **not checked**.

### integrity_verify

RFC 9110 was the rejected cite. HTTP does not require two identical requests to return identical response bytes. No opened standard states the pin-list byte equality this handler checks. **no norm found.** Handler **not checked**.

### loop_doom_check

RFC 8259 was the rejected cite. Repeating a tool call is not a JSON rule. RFC 8785 (canonical JSON) was not opened; the row itself says RFC 8785 key order is used only as a comparison key. No standard requiring a doom threshold was opened. **no norm found.** Handler **not checked**.

### proposals_registry

RFC 8259 was the rejected cite. An append-only JSONL registry with a closed status vocabulary is the repository file the row names (`docs/proposals/registry.jsonl`). No opened standard requires that registry. **no norm found.** Handler **not checked**.

### recipe_consistency_check, recipe_contact_verify

RFC 8259 was the rejected cite. These compose other checks by conjunction. No separate standard of that conjunction was opened. **no norm found.** Handler **not checked**.

### text_claimsweep

RFC 2119 was the rejected cite. RFC 2119 defines MUST, SHALL, SHOULD and MAY as requirement words. It does not define a hedge lexicon. No opened standard lists the certainty and hedge phrases this handler matches. **no norm found.** Handler **not checked**.

### extract_facts, recipe_facts, text_select

RFC 8259 was the rejected cite. Literal extraction of numbers, dates, amounts and URLs that occur as substrings is not a JSON rule. No opened standard requires that extraction. **no norm found.** Handler **not checked**.

### logic_rules

The Stanford Encyclopedia of Philosophy was the rejected cite; it is not a governing instrument. `rules.py:160-189` implements a closed grammar `name`, `when`, `require`, `forbid`, `set`. ISO/IEC 24707 (Common Logic) was not opened. No statute stating these four operators was opened. **no norm found.** Handler **not checked**.

## What was not opened

- Capitaine, Wallace and Chapront, *Astronomy and Astrophysics* 412, 567–586 (2003), Eqs. 37 and 38. IAU 2006 Resolution B1 names this paper as the P03 model. The resolution was opened; the paper was not.
- The figure that is the APR summation in Directive (EU) 2023/2225 Annex III, and the figure that is equation (b)(8) of 12 CFR 1026 Appendix J. The prose around both figures was opened.
- A GRS80 or IUGG resolution that might state the mean radius 6371008.8 m. Searched, not opened.
- ISO 80000-1:2022 clauses, and ISO/IEC 7812-1. Catalogue or prior reference only. **paywalled, not verified.**
- Portuguese Lei Eleitoral, the Dutch Kieswet, and the Luxembourg electoral law. Spain and Belgium were opened for D'Hondt. The other national texts were not.
- Directive 2006/112/EC (VAT invoicing) and IFRS 7. Not opened. They are named so a later pass can start there for `recipe_invoice*` and `money_aging`.
