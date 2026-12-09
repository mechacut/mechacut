# Official sources for the 58 rows the cited text does not govern

Base: `lot/sources` `3f60a6b` (Name the numeric-run limit on natural sort).
Scope: the 55 `SOURCES_TABLE.tsv` rows whose `match` starts with `not governed`, and the 3 rows `not sourced` (`maya_long_count`, `mecha_scientific_calc`, `geo_distance`).
No handler, no `static/landing.html`, no `static/calculator.html` was edited. This file and `docs/research/evidence/` are the only additions.

A quote below is a sentence or clause taken from a text opened in this session. The evidence file named on the row is the copy that was saved. Where a formula was a figure in the HTML or PDF and the extractor dropped it, that limit is stated and the surrounding prose is what is quoted.

`not governed` in the table meant only that the previously cited document does not cover the transform. This note looks for the instrument that does.

## Counts

| status | count | rows |
|---|---|---|
| MATCH | 9 | `maya_long_count`, `mecha_scientific_calc`, `money_basispoints`, `file_identify`, `money_amortize`, `money_interest`, `geo_distance`, `recipe_invoice_due`, `number_spell` |
| MISMATCH | 7 | `astro_precess_equatorial`, `seat_allocation`, `horizon_hidden_height`, `ledger_apply_payments`, `recipe_payment_run`, `check_agreement`, `eval_compare` |
| no norm found | 40 | listed in the "no norm found" section, except `recipe_invoice_due`, `ledger_apply_payments`, `recipe_payment_run`, `check_agreement`, `eval_compare` and `number_spell`, plus `money_bogo`, `money_discount`, `recipe_soldes2` |
| paywalled, not verified | 2 | `secret_scan` and `text_redact` share one standard, ISO/IEC 7812-1. The other paywalled standard is ISO 80000-1:2022 (clauses). |

58 rows. Handler comparison is `MATCH`, `MISMATCH`, or `not checked`, with `file:line` where the handler was read against the opened text.

## Owner decisions

### maya_long_count

Two opened texts govern the count and the correlation the handler names `gmt-584283`.

Smithsonian National Museum of the American Indian, Living Maya Time, "The Calendar System", `https://maya.nmai.si.edu/calendar/calendar-system`. The epoch sentence is page text:

> The Maya Long Count calendar also counts days in chronological order, beginning with the mythical creation date of 13.0.0.0.0 4 Ajaw 8 Kumk’u. This date corresponds to August 11, 3114 BCE.

The place values are on the museum's converter page, `https://maya.nmai.si.edu/calendar/maya-calendar-converter`, as separate lines, with no added periods:

> 20 k’in = 1 uinal or 20 days

> 18 uinal = 1 tun or 360 days

> 20 tun = 1 katun or 7,200 days

> 20 katun = 1 baktun or 144,000 days

The same museum's 2012 page (`https://maya.nmai.si.edu/2012-resetting-count/meaning-of-2012`), opened as the Wayback snapshot `https://web.archive.org/web/20240324161026/https://maya.nmai.si.edu/2012-resetting-count/meaning-of-2012` (the live host returns 403), ties that epoch to the end of the cycle:

> This creation date corresponds to August 11, 3114 BCE. [...] This end date, 13.0.0.0.0 4 Ajaw 3 Kank’in, corresponds to December 21, 2012.

J. Eric S. Thompson, *Maya Hieroglyphic Writing: An Introduction*, Carnegie Institution of Washington, 1950, Appendix II, "The Correlation Question". Opened as the Mesoweb scan of that Carnegie publication (`evidence/thompson-1950-appendix-ii.txt`). Thompson withdraws his earlier constant and states the one still used:

> my original Ahau equation of 584,285 must be reduced to 584,283, making it two days greater than the Martinez-Hernandez equation.

The engineer on the same question is in the 1935 Carnegie paper that Thompson is revising: J. Eric S. Thompson, "Maya Chronology: The Correlation Question", *Contributions to American Archaeology* No. 14, Carnegie Institution of Washington, October 1935 (`evidence/thompson-1935-correlation.txt`). Opened at `https://www.mesoweb.com/publications/CAA_14/Thompson1935.pdf`. The contents line names the engineering appendix:

> Maya Planetary Observation, by Lawrence Roys.

Lawrence Roys (civil engineer) is the author of that appendix; Ralph L. Roys, cited in the same paper for the Chilam Balam, is a different person. The 1935 paper is the historical argument. The constant the 1950 appendix adopts, and the epoch the Smithsonian states, are 584,283 and 11 August 3114 BCE / 21 December 2012 for 13.0.0.0.0.

Handler `mayakit.py:40-49` and `mayakit.py:153-155`: place values `144000, 7200, 360, 20, 1`, uinal capped at 17 (18 uinal = 1 tun), `jdn = correlation_days + days` with `gmt-584283` = 584283. That is the Thompson 1950 constant and the Smithsonian place values. **MATCH** for `correlation=gmt-584283`.

The same handler also offers `gmt-584285`. The sentence opened in Thompson 1950 is the sentence that reduces 584,285 to 584,283. Keeping 584,285 as a named alternative is the constant Thompson says must be abandoned, not a second correlation the Smithsonian page states. Callers who pass `gmt-584285` are not on the correlation those two opened texts adopt.

### astro_precess_equatorial

The resolution in force is IAU 2006 Resolution B1, adopted by the XXVIth General Assembly, "Adoption of the P03 Precession Theory and Definition of the Ecliptic". PDF opened from the IERS copy `https://www.iers.org/fileadmin/SharedDocs/Publikationen/EN/IERS/resolutions/IAU/IAU2006_Resolution_B1.pdf` (`evidence/iau-2006-resolution-b1.pdf`, text in `evidence/iau-2006-resolution-b1.txt`).

> that, beginning on 1 January 2009, the precession component of the IAU 2000A precession-nutation model be replaced by the P03 precession theory, of Capitaine et al. (2003, A&A, 412, 567-586) for the precession of the equator (Eqs. 37) and the precession of the ecliptic (Eqs. 38); the same paper provides the polynomial developments for the P03 primary angles and a number of derived quantities for use in both the equinox based and CIO based paradigms

The model text the resolution names is Capitaine, Wallace and Chapront, *Astronomy and Astrophysics* 412, 567–586 (2003), equations 37 and 38. That paper was not opened in this session; the resolution, which is the standard, was.

The formula string sits at `celestekit.py:10`:

> m = 3.07234 + 0.00186*T, n = 20.0468 - 0.0085*T

The same coefficients are assigned at `celestekit.py:264-266`, with T in centuries from 1900, and the annual rates `m + (n/15)*sin(RA)*tan(Dec)` at `celestekit.py:279-281`. Those coefficients are the old Newcomb secular form. IAU 2006 Resolution B1 replaces the precession component with P03 from 1 January 2009 and points at Capitaine et al. 2003 Eqs. 37 and 38, not at 3.07234 and 20.0468. **MISMATCH** (`celestekit.py:10`, `celestekit.py:264-266`). The part the code does not follow is the whole precession model: it does not evaluate P03 equations 37 and 38.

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

**Handlers.** `amortize.py:103-111` computes `A = P(1 + r/m)^(mt)` and `EAR = (1 + r/m)^m - 1`, rounded half-even to the cent. `amortize.py:43` and `amortize.py:60-62` take a nominal annual percent, divide by 12, and apply the ordinary annuity payment `P * i * (1+i)^n / ((1+i)^n - 1)`, half-even, last line forced to a zero balance. `amortize.py:43` divides a nominal annual percent by 12: that is Appendix J (b)(1) read backwards; replayed offline, 1000 over 12 months at 12 gives 88.85 a month and an actuarial APR, re-solved from the schedule, of 12.0009 percent. `amortize.py:103-111` returns EAR = (1 + r/m)^m - 1, which for one drawdown and one repayment over 12 equal months (Annex III remark (c)) is the Annex III APRC: 12.68250301 percent at 12 percent compounded monthly. Neither handler computes an APRC that includes charges. **MATCH** (`amortize.py:43`, `amortize.py:60-62`, `amortize.py:103-111`); the EU APRC with charges is not implemented. The part still to align is Annex III when the credit includes charges: the present-value equation must be solved for X, and the handler does not take charges.

### seat_allocation (D'Hondt)

Two electoral statutes opened. Both prescribe the successive divisors 1, 2, 3, … and both prescribe a tie-break the handler does not apply.

Spain. Ley Orgánica 5/1985, de 19 de junio, del Régimen Electoral General, artículo 163. Consolidated text opened from `https://boe.es/buscar/pdf/1985/BOE-A-1985-11672-consolidado.pdf` (`evidence/boe-loreg-consolidado.txt`).

> Se divide el número de votos obtenidos por cada candidatura por 1, 2, 3, etcétera, hasta un número igual al de escaños correspondientes a la circunscripción, formándose un cuadro similar al que aparece en el ejemplo práctico. Los escaños se atribuyen a las candidaturas que obtengan los cocientes mayores en el cuadro, atendiendo a un orden decreciente.

> Cuando en la relación de cocientes coincidan dos correspondientes a distintas candidaturas, el escaño se atribuirá a la que mayor número total de votos hubiese obtenido. Si hubiera dos candidaturas con igual número total de votos, el primer empate se resolverá por sorteo y los sucesivos de forma alternativa.

The same article, paragraph 1(a), excludes lists under 3 percent of valid votes in the constituency. Jurisdiction: Spain, Congress of Deputies (and the elections the LOREG subjects to this article). Ceuta and Melilla are first-past-the-post under paragraph 2, not D'Hondt.

Belgium. Code électoral of 12 April 1894, article 167, Justel consolidation opened at `https://www.ejustice.just.fgov.be/eli/loi/1894/04/12/1894041255/justel` (`evidence/be-code-electoral-justel.txt`). Jurisdiction: Belgium, Senate and Chamber.

> Le bureau principal de la circonscription électorale [1 ...]1 divise successivement par 1, 2, 3, 4, 5, etc. le chiffre électoral de chacune des listes et range les quotients dans l'ordre de leur importance jusqu'à concurrence d'un nombre total de quotients égal à celui des membres à élire.

Article 168 of the same code:

> Lorsqu'un siège revient à titre égal à plusieurs listes, il est attribué à celle qui a obtenu le chiffre électoral le plus élevé et, en cas de parité des chiffres électoraux, à la liste où figure le candidat qui, parmi les candidats dont l'élection est en cause, a obtenu le plus de [1 suffrages nominatifs,]1 ou subsidiairement, qui est le plus âgé.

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

- `money_bogo` (`bogokit.py`, offers `bogo_free` / `bogo_percent`, half-up). It prices a pair from the offer. These texts govern the prior price an announcement of a reduction must show; the handler computes a price and announces nothing. **no norm found** for the arithmetic. The part the code does not yet follow is Article 6a and L112-1-1: an announced reduction must show the lowest price of the previous 30 days (or, for successive reductions, the price before the first reduction). The handler has no prior-price input.
- `money_discount` (`discountkit.py:44-45`, factor `(100 - v) / 100`, `ROUND_HALF_UP`). These texts govern the prior price an announcement of a reduction must show; the handler computes a price and announces nothing. **no norm found** for the arithmetic. Same unfollowed part: no 30-day prior price.
- `recipe_soldes2` (`ficheskit.py:186-187`, `price * (1 - p1)` then `* (1 - p2)`). These texts govern the prior price an announcement of a reduction must show; the handler computes a price and announces nothing. **no norm found** for the arithmetic. Same unfollowed part: L112-1-1 requires the price before the first reduction as the prior price of a successive reduction, and the handler does not keep that price as an announced prior.
- `money_tip`, `money_points`, `recipe_invoice`, `recipe_shop_reste`: the opened articles do not state these operations. They are under "no norm found" below, with this search list. `recipe_invoice_due` (**MATCH**, § 193 BGB and the Banking and Financial Dealings Act 1971 s.1(4)) and `recipe_payment_run` (**MISMATCH**, Code civil art. 1342-10) are decided in the recipe_invoice paragraph below.

Half-up on an exact halfway case coincides with Article 5's last sentence, but Article 5 applies when a conversion into the euro has just been done under Article 4. These handlers do not convert a legacy currency into the euro. The coincidence of the rounding direction is not compliance with Article 5.

## Other rows with an opened governing text

### mecha_scientific_calc

NIST DLMF §4.14, opened at `https://dlmf.nist.gov/4.14` (`evidence/dlmf-4.14.txt`):

4.14.1 (TeX on the page: \sin z=\frac{e^{\mathrm{i}z}-e^{-\mathrm{i}z}}{2\mathrm{i}}), written linearly: sin z = (e^{iz} − e^{−iz}) / (2i)

4.14.2 (TeX on the page: \cos z=\frac{e^{\mathrm{i}z}+e^{-\mathrm{i}z}}{2}), written linearly: cos z = (e^{iz} + e^{−iz}) / 2

4.14.4 (TeX on the page: \tan z=\frac{\sin z}{\cos z}), written linearly: tan z = sin z / cos z

4.14.8 (TeX on the page: \sin\left(z+2k\pi\right)=\sin z), written linearly: sin(z + 2kπ) = sin z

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

The degree is converted at 60 nautical miles per degree. Handler `geo.py:51-56` uses the haversine `sin²(Δφ/2) + cos φ1 cos φ2 sin²(Δλ/2)`, then `2 R asin(sqrt(h))`, with `EARTH_RADIUS_M = 6_371_008.8` (`geo.py:7`). `geo.py:44` then divides metres by 1609.344 and labels the result miles. The haversine and the cosine formula of the worked example give the same central angle: replayed offline on Example 1, the handler's angle is 78.2256°, the cosine formula's is 78.2256°, and Bowditch prints 78.23°. Section 1208 allows "many formulae". **MATCH** on the great-circle angle (`geo.py:51-56`). 6371008.8 m (`geo.py:7`) and the statute mile (`geo.py:44`) are not stated by the opened chapter: **not checked**. The part still to align, if this chapter is the rule for the unit, is the worked example's nautical mile (60 nm per degree): the handler emits statute miles at 1609.344 m.

### horizon_hidden_height

The same Bowditch volume, on the geographic range of a light:

> A light’s geographic range depends upon the height of both the light and the observer. The sum of the observer’s distance to the visible horizon (based on their height of eye) plus the light’s distance to the horizon (based on its height) is its geographic range. [...] Entering Table 13 - Distance of the Horizon (in Volume 2), yields a value of 14.3 nautical miles for a height of 150 feet.

Handler `geokit.py:246-251` uses `sqrt(2*R*h + h*h)` and `R * acos(R / (R + h))`, default `R_DEFAULT = Decimal("6371000")` (`geokit.py:55`), default refraction `k = 0`. Replayed offline at 45.72 m (150 ft): k = 0 gives 24136.4 m = 13.03 nautical miles, not Table 13's 14.3; the handler's own argument k = 0.17 gives 26493.1 m = 14.31 nautical miles. **MISMATCH** on the default refraction (`geokit.py:55`, `geokit.py:246-251`). The part to align is the default: Bowditch's table distance includes refraction; the code's default is k = 0.

### secret_scan and text_redact

The pattern catalogue includes a Luhn check on digit runs (`leakkit.py:38-47`): from the right, double every second digit, subtract 9 when the double exceeds 9, accept when the sum is divisible by 10. Both rows are governed by one standard, ISO/IEC 7812-1 (primary account number and its check digit). The normative text was not opened. **paywalled, not verified.** Handler **not checked**. Catalogue URL: `https://www.iso.org/standard/70484.html`. ISO 80000-1:2022 is a different paywalled standard; its clauses were not opened (`https://www.iso.org/standard/76921.html`). It is not a second copy of ISO/IEC 7812-1.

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

`money.py:277-288` floors each share to an integer number of cents and hands the leftover cents to the largest fractional parts, ties by list order. That is largest-remainder apportionment of cents. The Census congressional-apportionment page was the rejected cite and does not state this money rule. Regulation 1103/97 Article 5, opened, rounds a converted amount to the nearest cent; it does not apportion one sum across several payees so that the parts add back to the total. Directive 98/6/EC, opened, does not either. **no norm found** for `ledger_summary`, `money_prorate`, `money_settle`, `money_split`, `money_split_basket`. The largest-remainder step itself was read at `money.py:277-288` and is **not checked** against a governing text, because none was opened. `ledger_apply_payments` imputes payments oldest-due first, ties by input order; Code civil art. 1342-10 al. 2: "A égalité d'intérêt, l'imputation se fait sur la plus ancienne ; toutes choses égales, elle se fait proportionnellement." Replayed offline, two invoices of 100.00 due the same day and one payment of 100.00 give 100.00/0.00, not 50.00/50.00. **MISMATCH** (France). The part to align is the last clause: when the debts are otherwise equal, the payment must be imputed proportionally, and the code gives the whole payment to the first invoice. Opened at `https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000032035255`.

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

`spell.py` spells an amount in French, English or Portuguese. Académie française, 6 January 2014, `https://www.academie-francaise.fr/absence-de-liaisons-apres-les-adjectifs-numeraux-cardinaux`: "vingt et cent qui, rappelons-le, prennent un s lorsqu’ils sont multipliés et non suivis d’un autre nombre (quatre-vingts ans mais quatre-vingt-deux ans ; deux cents livres mais trois cent quatre livres)." `spell.py:50` adds that s to vingt only when the tens digit is 8 and the units digit is 0, and `spell.py:81` adds it to cent only when nothing follows; replayed offline, 80 gives quatre-vingts, 82 quatre-vingt-deux, 200 deux cents, 304 trois cent quatre, 80000 quatre-vingt mille, 80000000 quatre-vingts millions. MATCH for that French rule. English, Portuguese, and a cheque statute remain without an opened norm. ISO 80000-1:2022 clauses stay **paywalled, not verified**.

### recipe_invoice, recipe_invoice_due, recipe_payment_run, recipe_shop_reste

Searched and opened: Directive 98/6/EC Articles 1 to 3 (selling price and unit price must be indicated, VAT included), Directive (EU) 2019/2161 Article 6a (prior price of a reduction), Code de la consommation art. L112-1-1 (same prior-price rule), Regulation 1103/97 Article 5 (rounding after a euro conversion). None of those articles states an invoice total, a due-date amount, a payment run, or `shop_reste`'s chain `rest1 = total - sold_morning` (`ficheskit.py:133`), `after = rest1 * pct` (`ficheskit.py:136`), `remaining = rest1 - after` (`ficheskit.py:137`). ISO 4217 was the rejected cite. Directive 2006/112/EC art. 226 is quoted in candidate item 12; it lists invoice details, not a totals equation. **no norm found** for `recipe_invoice` and `recipe_shop_reste`. `recipe_invoice_due`'s date is governed by § 193 BGB. The full sentence opened at gesetze-im-internet.de is: "Ist an einem bestimmten Tage oder innerhalb einer Frist eine Willenserklärung abzugeben oder eine Leistung zu bewirken und fällt der bestimmte Tag oder der letzte Tag der Frist auf einen Sonntag, einen am Erklärungs- oder Leistungsort staatlich anerkannten allgemeinen Feiertag oder einen Sonnabend, so tritt an die Stelle eines solchen Tages der nächste Werktag." The Banking and Financial Dealings Act 1971 s.1(4) (bank holidays only) governs the United Kingdom date; § 193 BGB is quoted at `paymentduekit.py:12-16`; the 1971 Act s.1(4) is quoted at `paymentduekit.py:52-55`; both rule names are at `paymentduekit.py:385-386`; replayed offline, DE 2026-01-31 (Saturday) gives 2026-02-02, GB leaves the Saturday, and 2026-05-25 gives 2026-05-26 in both: **MATCH**. `recipe_payment_run` calls `ledger_apply_payments` (`main.py:6490-6491`): **MISMATCH** under Code civil art. 1342-10 (see the ledger paragraph). The part to align on `recipe_payment_run` is the same proportional imputation. Opened: `https://www.gesetze-im-internet.de/bgb/__193.html` and `https://www.legislation.gov.uk/ukpga/1971/80/section/1`. The Banking and Financial Dealings Act sentence in full is: "his obligation to make the payment or to do the act shall be deemed to be complied with if he makes or does it on the next following day on which he is compellable to make or do it."

### agent_toolcallboundary

The MCP tools specification was the rejected cite. It describes tool listing and tool calls as protocol messages. It does not say that a tool call is markup in the content channel rather than prose inside a thinking block, which is the rule on the row. No other specification of that boundary was opened. **no norm found.** Handler **not checked**.

### check_agreement, eval_compare

Both compare JSON values by the rational value of a number rather than by IEEE 754 bit patterns. RFC 8259 was the rejected cite; it defines the JSON grammar, not equality of two numbers that print differently. IEEE 754-2019 was not opened. JSON Schema 2020-12 core §4.2.2: "Two JSON instances are said to be equal if and only if they are of the same type and have the same value according to the data model." Replayed offline, `check_agreement` reports {"x": 2.5} and {"x": "2.5"} as agreeing, and `eval_compare` returns OK for 2.5 against "2.50" unless strict_types. **MISMATCH** (default mode). The part to align is the same-type limb: a number and a string are not equal under §4.2.2, and the default path treats them as equal. Opened at `https://json-schema.org/draft/2020-12/json-schema-core#section-4.2.2`. The same section continues: "both are numbers, and have the same mathematical value".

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

The Stanford Encyclopedia of Philosophy was the rejected cite; it is not a governing instrument. `rules.py:160-189` implements a closed grammar `name`, `when`, `require`, `forbid`, `set`. ISO/IEC 24707 (Common Logic) was not opened. W3C RIF-PRD was opened; its verdict is in the candidate section. It does not state these four keys. **no norm found.** Handler **not checked**.

## Candidate sources opened this pass

Gate listed these as vocabulary or candidates. Each was opened. A verdict follows the quote. None of them, by itself, replaces the status already given, except where the decisive texts above already did (`recipe_invoice_due`, `ledger_apply_payments`, `recipe_payment_run`, `check_agreement`, `eval_compare`, `number_spell`).

1. EN 16931-1 business rule BR-CO-15, European Commission eInvoicing validation artefact, `https://raw.githubusercontent.com/ConnectingEurope/eInvoicing-EN16931/master/ubl/schematron/abstract/EN16931-model.sch`: "[BR-CO-15]-Invoice total amount with VAT (BT-112) = Invoice total amount without VAT (BT-109) + Invoice total VAT amount (BT-110)." The same file also has "[BR-CO-10]-Sum of Invoice line net amount (BT-106) = Σ Invoice line net amount (BT-131)." Verdict for `invoice_validate_totals` and `recipe_invoice`: this is a candidate equality for invoice totals. The handler was **not checked** against BR-CO-15. Status stays **no norm found** until that comparison is made. Directive 2006/112/EC art. 226 is quoted in item 12; it lists invoice details, not a totals equation.

2. JSON-RPC 2.0 specification, section 6 Batch, `https://www.jsonrpc.org/specification`: "To send several Request objects at the same time, the Client MAY send an Array filled with Request objects." Verdict for `batch`: this is protocol batching of RPC requests. The tool applies one published transform to N payloads. It does not require a JSON-RPC Request object. **no norm found** for the operation. Not a code alignment.

3. RFC 9535, JSONPath, section 2.2, `https://www.rfc-editor.org/rfc/rfc9535`: "The root identifier `$` represents the root node of the query argument and produces a nodelist consisting of that root node." Verdict for `reshape_json`: the handler's path comment allows an optional leading `$` (`reshape.py:12`). The root identifier matches that prefix. The RFC does not define reshaping a document. **no norm found** for the reshape. The `$` prefix is **not checked** beyond the comment.

4. RFC 3986, Appendix C, `https://www.rfc-editor.org/rfc/rfc3986#appendix-C`: "URIs are often transmitted through formats that do not provide a clear context for their interpretation." and "These wrappers do not form part of the URI." Verdict for `extract_facts`, `recipe_facts`, `text_select`: this governs how to delimit a URI in plain text, not every number, date, and amount. **no norm found** for the whole extraction. The URI-delimiter part was **not checked**.

5. RFC 9530, section 2, `https://www.rfc-editor.org/rfc/rfc9530`: "The `Content-Digest` HTTP field can be used in requests and responses to communicate digests that are calculated using a hashing algorithm applied to the actual message content (see Section 6.4 of [HTTP])." Verdict for `integrity_verify`: a digest field is not a requirement that two identical requests return identical response bytes. **no norm found**. Not a code alignment.

6. W3C Subresource Integrity, `https://www.w3.org/TR/SRI/`: "Ideally, authors would not only be able to pin the keys of a server, but also pin the content, ensuring that an exact representation of a resource, and only that representation, loads and executes." Verdict for `integrity_verify`: SRI pins a resource representation the browser loads. The handler compares response bytes of a pinned request. The sentence does not require that replay. **no norm found**. Not a code alignment.

7. Code monétaire et financier art. L131-10, `https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006644483`: "Le chèque dont le montant est écrit à la fois en toutes lettres et en chiffres ne vaut, en cas de différence, que pour la somme écrite en toutes lettres." Verdict for `number_spell`: this decides which writing prevails on a French cheque. It does not state how to spell the sum. English, Portuguese, and this cheque rule remain outside the spelling MATCH. The handler does not choose between two writings. Not a spelling alignment.

8. Rectifications de l'orthographe, Académie française, 1990, rule 1, `https://www.academie-francaise.fr/sites/academie-francaise.fr/files/rectifications_1990.pdf`: "Trait d’union : on lie par des traits d’union les numéraux formant un nombre complexe, inférieur ou supérieur à cent." Verdict for `number_spell`: the 6 January 2014 sentence governs the plural *s* and is a MATCH at `spell.py:50` and `spell.py:81`. This 1990 rule governs hyphens. `spell.py:46` writes "soixante et onze" with *et*, not a hyphen through the whole complex numeral (the 1990 examples include "deux-cent-soixante-et-onze"). The same text keeps the old spelling: "les graphies rectifiées devenant la règle, les anciennes demeurant naturellement tolérées". Not a code alignment.

9. W3C Model for Tabular Data and Metadata on the Web, `https://www.w3.org/TR/tabular-data-model/`: "rows — the list of rows in the table. A table MUST have one or more rows and the order of the rows within the list is significant and MUST be preserved by applications." Verdict for `table_peek` and `csv_diff`: the model defines rows, columns, and a primary key. It does not define a peek profile or a diff. **no norm found**. Not a code alignment.

10. W3C RIF-PRD, `https://www.w3.org/TR/rif-prd/`: "This document specifies the production rule dialect of the W3C rule interchange format (RIF-PRD), a standard XML serialization format for production rule languages." Verdict for `logic_rules`: RIF-PRD is an XML interchange format for production rules. The handler's closed keys are `name`, `when`, `require`, `forbid`, `set` (`rules.py:176`). It does not serialize RIF-PRD. **no norm found**. Not a code alignment.

11. IFRS 9 §5.5.11 and Regulation (EU) No 575/2013 art. 178 were the remaining two candidates named for `money_aging`. Both are free official texts. Regulation 575/2013 art. 178(1)(b), `https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32013R0575`: "the obligor is past due more than 90 days on any material credit obligation to the institution, the parent undertaking or any of its subsidiaries." IFRS 9 §5.5.11 as adopted by Commission Regulation (EU) 2016/2067, `https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R2067`: "there is a rebuttable presumption that the credit risk on a financial asset has increased significantly since initial recognition when contractual payments are more than 30 days past due." Neither defines aging buckets. Status stays **no norm found**. Not promoted to an alignment row.

12. The thirteenth item in the gate list is Directive 2006/112/EC art. 226, named for `recipe_invoice`. Free official text, `https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32006L0112`, art. 226: "Without prejudice to the particular provisions laid down in this Directive, only the following details are required for VAT purposes on invoices issued pursuant to Articles 220 and 221:". It lists invoice details, not a totals equation. Status stays **no norm found**.

## Rows where the code must be aligned

Vince's rule: where a legal or official text governs any part of the transform, the part the code does not yet follow is named here so a later code change can follow the text. Docs only in this commit.

| row | governing text | what the code does | what the text requires |
|---|---|---|---|
| `maya_long_count` | Thompson 1950 Appendix II, `https://www.mesoweb.com/publications/Thompson/Thompson1950-Appendix-II.pdf` | `mayakit.py:48` still accepts `gmt-584285` | "my original Ahau equation of 584,285 must be reduced to 584,283". The `gmt-584283` path already matches. |
| `astro_precess_equatorial` | IAU 2006 Resolution B1, `https://www.iers.org/fileadmin/SharedDocs/Publikationen/EN/IERS/resolutions/IAU/IAU2006_Resolution_B1.pdf` | `celestekit.py:10` and `celestekit.py:264-266` use m = 3.07234 + 0.00186*T and n = 20.0468 − 0.0085*T | P03, Capitaine et al. 2003 Eqs. 37 and 38, from 1 January 2009. The whole model is the unfollowed part. |
| `money_amortize` | Directive (EU) 2023/2225 Annex III, `https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32023L2225` | `amortize.py:60-62` is a nominal-rate annuity with no charges field. The no-charge US Appendix J case matches. | The APRC equation includes "repayments and payments of charges". Charges are the unfollowed part. |
| `money_interest` | same Annex III, remark (c) | `amortize.py:103-111` returns EAR for one rate and one compounding count | MATCH for one drawdown and one repayment over 12 equal months. A credit with charges is not solved for X. That is the unfollowed part. |
| `seat_allocation` | LOREG art. 163.1(d), `https://www.boe.es/buscar/act.php?id=BOE-A-1985-11672`; Code électoral art. 168, `https://www.ejustice.just.fgov.be/eli/loi/1894/04/12/1894041255/justel` | `seatskit.py:88-99` returns a tie and leaves the seat unallocated. The divisor rule matches. | Spain: the seat goes to the list with more votes, then by lot. Belgium: more votes, then more personal votes, then the oldest candidate. The tie-break is the unfollowed part. The Spanish 3 percent bar and the Belgian 5 percent bar are applied only if the caller passes a threshold. |
| `horizon_hidden_height` | Bowditch 2019 Vol. I §608, NGA Pub. No. 9 | `geokit.py:55` defaults to k = 0. At 150 ft that is 13.03 nm. | Table 13 gives 14.3 nm, which the handler reaches at k = 0.17. The default refraction is the unfollowed part. |
| `geo_distance` | Bowditch 2019 Vol. I §1208, same PDF | `geo.py:51-56` matches the central angle. `geo.py:44` divides by 1609.344 and labels miles. | The worked example prints D in nautical miles at 60 nm per degree. The statute-mile output is the unfollowed part. The radius 6371008.8 m is not stated by the chapter. |
| `money_bogo`, `money_discount`, `recipe_soldes2` | Directive (EU) 2019/2161 Article 6a, `https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L2161`; Code de la consommation art. L112-1-1, `https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000044549592` | The handlers compute a reduced price from caller percentages and emit no prior price. The factor itself is not in the articles (**no norm found** for the arithmetic). | "The prior price means the lowest price applied by the trader during a period of time not shorter than 30 days prior to the application of the price reduction." For successive reductions, L112-1-1: "le prix antérieur est celui pratiqué avant l'application de la première réduction de prix." That announcement is the unfollowed part. |
| `ledger_apply_payments`, `recipe_payment_run` | Code civil art. 1342-10, `https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000032035255` | Oldest due first; a tie keeps input order, so 100 on two equal same-day invoices becomes 100/0. `recipe_payment_run` calls it at `main.py:6490-6491`. | "toutes choses égales, elle se fait proportionnellement." The proportional split of an otherwise equal imputation is the unfollowed part. |
| `check_agreement`, `eval_compare` | JSON Schema 2020-12 core §4.2.2, `https://json-schema.org/draft/2020-12/json-schema-core#section-4.2.2` | Default mode treats 2.5 and "2.5" / "2.50" as equal. | "equal if and only if they are of the same type and have the same value according to the data model." The same-type requirement is the unfollowed part. |
## What was not opened

- Capitaine, Wallace and Chapront, *Astronomy and Astrophysics* 412, 567–586 (2003), Eqs. 37 and 38. IAU 2006 Resolution B1 names this paper as the P03 model. The resolution was opened; the paper was not.
- The figure that is the APR summation in Directive (EU) 2023/2225 Annex III, and the figure that is equation (b)(8) of 12 CFR 1026 Appendix J. The prose around both figures was opened.
- A GRS80 or IUGG resolution that might state the mean radius 6371008.8 m. Searched, not opened.
- ISO 80000-1:2022 clauses, and ISO/IEC 7812-1. Catalogue or prior reference only. **paywalled, not verified.**
- Portuguese Lei Eleitoral, the Dutch Kieswet, and the Luxembourg electoral law. Spain and Belgium were opened for D'Hondt. The other national texts were not.
- Directive 2006/112/EC art. 226, IFRS 9 §5.5.11, and Regulation (EU) No 575/2013 art. 178 are free official texts (candidate items 11 and 12). None defines an invoice total or an aging bucket. They stay off the alignment list.
- IFRS 7. Not opened.
