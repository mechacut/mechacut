"""Bundle 0 — agent navigation substrate (TOOLS-50 B0.7 + B0.9).

When the suite grows, routing is the real token cost for a weak agent, so
the entry point is one fetch: GET /agent/manifest, one line per tool
(~500 tokens for all 256 — portable even on a 0.5B model). Detail is
pulled on demand: GET /tools/<name>.json returns one schema, not 256.
Skill packs (/SKILL-<pack>.md) let an agent install only its bundle:
Mechacut's growth costs nothing in prompt to those who skip the rest.

Closed tables, stdlib only, no LLM: same words, same bytes, sha256 on it.
"""

import hashlib
import json
import re
import unicodedata

import payments

SCRUB_PAY_CLAIM = ' Paid route (x402 from first call).'

PACKS = ("core", "repair", "code", "dates", "numbers", "identity",
         "checks", "text", "design", "extract", "logic", "time", "web")

# name, path, pack, purpose (agent-facing, closed), tags (for /route)
TABLE = (
    ("chart_from_data", "/api/v1/chart", "core",
     "records/CSV -> Vega-Lite spec + PNG",
     "chart graph plot visualize data spec png graphic histogram bars line "
     "pie viz graphique visualiser svg"),
    ("reshape_json", "/api/v1/reshape", "core",
     "schema-gated JSON reshaping",
     "reshape restructure transform json fields schema flatten rename "
     "contract api response mappage aplatir"),
    ("validate_json", "/api/v1/validate", "core",
     "JSON against schema, error pointers",
     "validate schema json check conform where does fail invalid against "
     "contract pointer field conformite"),
    ("json_repair", "/api/v1/json/repair", "repair",
     "broken JSON -> valid",
     "repair fix broken json malformed truncate quotes truncated extra "
     "data invalid unterminated fence markdown llm output unexpected end "
     "cassee corrompu quebrado"),
    ("json_diff", "/api/v1/json/diff", "repair",
     "structural diff, JSON pointers",
     "diff compare json versions changes pointer what changed drift moved "
     "added removed key entre"),
    ("json_patch", "/api/v1/json/patch", "repair",
     "apply JSON Patch operations",
     "patch json modify edit operations rfc6902 update one field without "
     "resending partial op rfc add remove replace"),
    ("json_canonical", "/api/v1/json/canonical", "repair",
     "canonical form + stable key",
     "canonical normalize json sort keys compare cache stable hash key "
     "identical unequal sorted two"),
    ("csv_fix", "/api/v1/csv/fix", "repair",
     "dirty CSV -> clean, refusals named",
     "csv clean fix dirty delimiter quote ragged semicolon stray excel "
     "export rows mixed encoding sep sujo"),
    ("csv_types", "/api/v1/csv/types", "repair",
     "infer column types, closed rules",
     "csv types infer column date number boolean cast typed dtype guess"),
    ("csv_join", "/api/v1/csv/join", "repair",
     "two tables joined, keys checked",
     "csv join merge tables keys sql lookup vlookup unmatched misses "
     "combine two files fusionner"),
    ("table_pivot", "/api/v1/table/pivot", "repair",
     "pivot and aggregate tables",
     "pivot table aggregate sum group analyze report groupby rollup "
     "crosstab region month croise"),
    ("list_dedupe", "/api/v1/list/dedupe", "repair",
     "order-preserving exact dedupe",
     "dedupe duplicate unique list urls entries repeats dupes already seen "
     "uniques liens"),
    ("format_convert", "/api/v1/format/convert", "repair",
     "json/csv/yaml round-trips",
     "convert format json csv yaml xml toml ini dump roundtrip config "
     "excel"),
    ("text_patch", "/api/v1/text/patch", "code",
     "search/replace edits on text",
     "patch edit text replace find string code paragraph change file "
     "without line numbers"),
    ("text_diff", "/api/v1/text/diff", "code",
     "unified diff between texts",
     "diff compare text changes unified patch side by what did i change "
     "edits tracking"),
    ("text_apply_diff", "/api/v1/text/apply-diff", "code",
     "apply unified diff exactly",
     "diff apply patch text update hunk cleanly git style file exact"),
    ("path_normalize", "/api/v1/path/normalize", "code",
     "file paths canonical, any OS",
     "path normalize file windows posix windows slash backslash separators "
     "absolute traversal dotdot emplacement"),
    ("glob_match", "/api/v1/glob/match", "code",
     "does this path match this glob",
     "glob match pattern path file test wildcard ignore star question "
     "bracket fnmatch"),
    ("env_interpolate", "/api/v1/env/interpolate", "code",
     "${VAR} expansion, defaults, refusals",
     "env variable interpolate template config expand dot dollar braces "
     "undefined defaults missing secrets"),
    ("date_parse", "/api/v1/date/parse", "dates",
     "any sane date string -> ISO",
     "date parse calendar iso format string rfc epoch unix timestamp "
     "friday ambiguity month name"),
    ("date_tz", "/api/v1/date/tz", "dates",
     "timezone conversion, DST-exact",
     "date timezone tz utc dst convert zone city conversion offset "
     "daylight saving beijing sao paulo fuso horario"),
    ("date_calc", "/api/v1/date/calc", "dates",
     "business days, add/sub, deltas",
     "date calculate business days add subtract duration delta weeks "
     "holidays deadline months clamp age later echeance "
     "jours ouvrables ouvrable interval range between counting"),
    ("cron_next", "/api/v1/cron/next", "dates",
     "next N cron runs, tz pinned",
     "cron schedule next run time job fires expression five field star"),
    ("cron_humanize", "/api/v1/cron/humanize", "dates",
     "cron expression -> plain words",
     "cron humanize explain words schedule expression meaning plain read "
     "crontab expliquer"),
    ("ics_generate", "/api/v1/ics/generate", "dates",
     "events -> valid ICS calendar",
     "ics calendar events generate export agenda all day recurring invite"),
    ("ics_parse", "/api/v1/ics/parse", "dates",
     "ICS -> structured events",
     "ics calendar parse import events vevent lines folded dtstart dtend "
     "read"),
    ("num_format", "/api/v1/num/format", "numbers",
     "locale-exact number formatting",
     "number format locale currency display decimal digits grouping en_us "
     "pt_br formato"),
    ("num_parse", "/api/v1/num/parse", "numbers",
     "ambiguous strings -> exact decimal",
     "number parse decimal amount extract string symbol thousand separator "
     "comma dot nombre"),
    ("num_round", "/api/v1/num/round", "numbers",
     "banker's or explicit, beyond float",
     "round rounding bankers decimal number half precision places down "
     "even float 0.1 0.2 arrondi"),
    ("units_convert", "/api/v1/units/convert", "numbers",
     "closed families, exact factors",
     "units convert measure length weight temperature volume area speed "
     "fahrenheit celsius miles km ounces grams acres nautical unidades"),
    ("money_copycheck", "/api/v1/money/copy-check", "numbers",
     "did the agent copy a monetary figure faithfully: dropped/added zero, "
     "swapped currency sign, or debit/credit flip vs the source",
     "copy check money amount transcription wrong zero dropped added "
     "currency sign swapped dollar euro real mismatch magnitude off by 10x "
     "100x power of ten decimal point shifted copied faithfully source "
     "guard verify figure recopié copié montant devise faux zéro en trop "
     "symbole monétaire échangé dollar euro réel montant transcription "
     "verificacao copiar valor transcrito zero a mais moeda trocada sinal "
     "trocado fonte conferir algarismo"),
    ("money_basispoints", "/api/v1/num/basis-points", "numbers",
     "rate scales exact (bp <-> % <-> permille <-> fraction) + the "
     "percentage-point vs percent-change naming a model conflates",
     "basis points bp bps convert percent permille fraction rate scale "
     "percentage point change relative absolute spread yield diff "
     "0.25% 25bp point de base pour cent pourmille taux echelle "
     "conversion variation ecart relatif absolu difference puntos base "
     "taxa percentual conversao variacao percentual pontos percentuais"),
    ("money_vatnetgross", "/api/v1/money/vat-net-gross", "numbers",
     "net<->gross VAT reversal + the ×(1−rate) trap NAMED (120 TTC @20% "
     "= 100 HT, never 96)",
     "vat net gross reverse charge tva ht ttc hors taxe net excl tax "
     "inclusive amount rate percent pour cent percentage imposto valor "
     "sem exact divide multiply 1.2 0.8 reverse-charge decote ajoute "
     "incluida imposto sobre o valor bruto liquido taxa porcentagem"),
    ("money_tip", "/api/v1/money/tip", "numbers",
     "gratuity on the pre-tax base (post_tax refused, Quebec "
     "91.8.1(b)) + the other base "
     "named so the divergence is never hidden; fees never tipped",
     "tip gratuity pourboire gorjeta service charge waiter bill compte "
     "restaurant pre tax post tax subtotal base order split cent exact "
     "percent on hundred dollar diviser l'addition tons de conta "
     "garcom taxa servico porcentagem sobre subtotal"),
    ("money_prorate", "/api/v1/money/prorate", "numbers",
     "proration with named basis and order",
     "money prorate split invoice tax period days fraction refund "
     "subscription cancel unused prorata loyer bail rent lease "
     "prorated banker month annual coloc colocataire divise "
     "diviser divisez prorrateio proporcional rateio contrato "
     "aluguel"),
    ("money_payscale", "/api/v1/money/payscale", "numbers",
     "salary to hourly with every published denominator named",
     "salary hourly wage paycheck payscale biweekly semimonthly "
     "paystub opm federal workdays pto "
     "salaire horaire taux paie bihebdomadaire mensuel "
     "annuel heures bulletin "
     "salario taxa horaria renda quinzenal mensal "
     "holerito horas anuais"),
    ("money_aging", "/api/v1/money/aging", "numbers",
     "due-date aging of receivables into buckets",
     "aging overdue unpaid receivable invoice due dunning relance "
     "impayé retard facture echeance echéance balance aged ar "
     "comptable recouvrement"),
    ("money_unitprice", "/api/v1/money/unitprice", "numbers",
     "price per unit + shrinkflation, denominator NAMED (−12.5 % of "
     "pack ≠ +12.5 % per unit)",
     "unit price price per ounce per pound cheaper bulk shrinkflation "
     "smaller package same price cost per kilo compare grocery two for "
     "seven tag math wrong lb oz quart "
     "prix au kilo prix a l'once moins cher comparaison course "
     "paquet paquet grammage arnaque vrai vraiment etiquette "
     "erreur calcul meme prix moins cher au kilo denominateur "
     "deux pour sept "
     "preco por quilo preco por litro mais barato comparacao mercado "
     "reducao embalagem etiqueta conta errada mesmo preco dois por"),
    ("eval_compare", "/api/v1/eval/compare", "checks",
     "judge two JSON artifacts: OK/WRONG, divergences named",
     "eval evaluate compare judge diff expected got verdict wrong "
     "divergence pointer artifact score evaluer comparer juger "
     "verification ecart"),
    ("check_allowlist", "/api/v1/check/allowlist", "checks",
     "policy verdicts by closed grammar, most specific wins",
     "allowlist policy allow deny gate approve refuse subject action "
     "permission rule specific ambiguous autorisation politique "
     "permisso recusa regra deixar fazer"),
    ("loop_doom_check", "/api/v1/loop/doom-check", "checks",
     "doom/cyclic/storm verdicts over a tool-call trace",
     "loop doom cyclic storm repeat repetition trace agent calls "
     "retry stuck boucle repetition relance agentique trace "
     "repetitif boucler"),
    ("net_ratelimit", "/api/v1/net/ratelimit", "web",
     "Retry-After / X-RateLimit-* headers -> OPEN | THROTTLED | BLOCKED | "
     "UNKNOWN | CONTRADICTION, both waits named",
     "rate limit retry-after ratelimit throttle headers quota reset "
     "remaining backoff debit en-tete limite temporisation "
     "limitacao cabecalho tetos espera"),
    ("number_words_pair", "/api/v1/number/words-pair", "numbers",
     "spelled and digit amounts checked against each other — thirty (40) "
     "refuses, both values kept, no side chosen",
     "words pair amount cheque montant lettre chiffres contrat trinta "
     "trente thirty mismatch spelled numeral extenso por letras cifra "
     "contrato valor duplicado"),
    ("date_window", "/api/v1/date/window", "dates",
     "clause bounds (min..max days before/after an event) -> the full "
     "inclusive window, span, meaning; inverted bounds refused named",
     "window interval bounds clause deadline not less nor more "
     "range days before after event fenetre intervalle clause "
     "prazo janela limite intervalo clausula"),
    ("date_edtf_interval", "/api/v1/date/edtf-interval", "dates",
     "ISO 8601-2 level 0 + the named level-1 selectors (~ ? X ..) -> "
     "earliest/latest day bounds, precision, qualifiers; an open end is "
     "latest:null with the flag — never a stolen 2100-12-31; inverted "
     "intervals refused by name",
     "edtf iso8601 interval precision uncertain approximate unspecified "
     "open end century decade finding aid carton intervalle borne "
     "ouverte incertaine approximative non specifiee"),
    ("date_interval_within", "/api/v1/date/interval-within", "dates",
     "one GIVEN interval inside another: INSIDE STARTS_BEFORE ENDS_AFTER "
     "OUTSIDE_BOTH UNDATED with signed day gaps and open ends flagged, "
     "never defaulted — finding-aids parent/child without reformatting",
     "within containment child parent range INSIDE STARTS_BEFORE "
     "ENDS_AFTER undated gap days contient enfant parent intervalle "
     "ecart jours fourchette"),
    ("marc008_date_range", "/api/v1/date/marc008", "dates",
     "MARC21 field 008 positions 06-14 -> the publication date range per "
     "the CLOSED LOC table (bd008a, edition 2026-05-27): u-digits, 9999 "
     "ongoing, mmdd detail, roles named; a mix of fill and characters is "
     "refused, never repaired",
     "marc marc008 opac catalog library date uuuu bc reprint copyright "
     "loc fixed positional champ fixe bibliotheque plage"),
    ("date_julian_gregorian", "/api/v1/date/julian-gregorian", "dates",
     "calendar day + named calendar (required) -> the same day in "
     "julian and gregorian, the JDN bridge, the closed century offset "
     "table versioned and hashed; march25 Lady-Day style named; exact "
     "cross-calendar day counts where date_calc's proleptic diff lies",
     "julian gregorian calendar reform style old new date "
     "conversion jdn julian day number lady day calendarium "
     "conversion calendrier julien gregorien ecart jours"),
    ("pep440_sort", "/api/v1/version/pep440-sort", "code",
     "sort versions by PEP 440 precedence (epochs N!, a/b/rc aliases, "
     ".post, .dev, local labels) with canonical form and applied "
     "normalizations rendered; semver_sort refuses these 7/7 PyPI "
     "tokens by name — the contract it cannot serve",
     "pep440 python version sort pypi prerelease post dev epoch "
     "canonical trier versions release candidate tri classement "
     "ordenar versoes"),
    ("date_deemed", "/api/v1/date/deemed", "dates",
     "dispatch date + method -> deemed receipt date; no method, no "
     "date (closed table named, argument overrides are said)",
     "deemed receipt dispatch sending method registered courier "
     "standard mail email delivery date reception reputee envoi "
     "recomendado correio Entrega empfang"),
    ("agent_propose", "/api/v1/agent/propose", "checks",
     "network door: contract proposal judged against the live catalogue "
     "— examples EXECUTED on triggered candidates; NEEDS_EXAMPLES, "
     "DUPLICATE-OF only on full reproduction, differences recorded, "
     "ELIGIBLE with commit-ready blob only after gate ACCEPT",
     "propose proposal contract network submit tool new duplicate "
     "eligible suspect blob inbox proposition contrat soumettre "
     "propuesta contrato submissão"),
    ("text_fold_report", "/api/v1/text/fold-report", "text",
     "which case or accent foldings erase a distinct entity — reported, "
     "the fold itself left to the caller",
     "fold accents casefolding entity hermes identity collision "
     "nfd normalisation accents entite collision repli"),
    ("text_novel_words", "/api/v1/text/novel-words", "text",
     "description vs title: new words counted per item, echo feeds "
     "named, bound stated",
     "rss novelty echo description title words filler contenu titre "
     "novedad recheio"),
    ("address_parse", "/api/v1/address/parse", "extract",
     "postal address -> country, postal code validated against 50 "
     "grammars, remaining lines; ambiguity named, never resolved by luck",
     "address postal parse components country city street adresse "
     "cep endereço código postal componentes"),
    ("date_civil", "/api/v1/date/civil", "dates",
     "instant + named IANA zone -> the civil date that zone lives in; "
     "fiscal year shift flagged; server zone never consulted",
     "civil date invoice date timezone fuso fiscal year exercice "
     "date civile zona orologio locale date civile"),
    ("agent_retrybudget", "/api/v1/agent/retry-budget", "checks",
     "is re-attempting this failure rational? closed taxonomy, "
     "hash ceiling, session budget, deterministic backoff",
     "retry budget verdict transient fixable terminal repeat "
     "mutate abort identical hash backoff ceiling quota throttled "
     "limiter stuck exhausted attempt rational relance decision "
     "re tenter hachage identique plafonne budget tokens "
     "rationnel re-tentative reexperimentar veredito transcidente "
     "identico orcamento"),
    ("agent_failchan", "/api/v1/agent/fail-channel", "checks",
     "which failure channel is this tools/call result on: JSON-RPC "
     "protocol error vs isError tool error vs the silent isError-"
     "absent 44% omission (a false success the model trusts)",
     "failure channel mcp result iserror silent omission jsonrpc "
     "protocol tool error lure false success call result canal "
     "echec resultat silencieux iserror absence promesse fausse "
     "canal falha resultado silencioso iserror ausente promessa"),
    ("agent_toolcallboundary", "/api/v1/agent/toolcall-boundary", "checks",
     "is a tool-call marker PROSE inside a reasoning block (a false "
     "positive the parser must skip) or a genuine call? pasted raw "
     "model output split on thinking/reasoning delimiters, each call "
     "marker verdict prose_false_positive vs genuine_call",
     "tool call boundary parser prose reasoning block thinking false "
     "positive function_calls tool_call invoke parameter execute genuine "
     "loop lmstudio strix scanner "
     "appel outil frontiere prose raisonnement bloc thinking faux positif "
     "function tool_call invoke parametre executer veritable boucle "
     "parser analisador chamada ferramenta fronteira prosa raciocinio "
     "bloco falso positivo genuino executar loop"),
    ("agent_mcpaudit", "/api/v1/agent/mcp-audit", "checks",
     "pasted MCP tools/list judged against named wire-shape "
     "rejection rules, before any client can silently drop it",
     "mcp listing tools descriptor handshake initialize "
     "serverinfo protocolversion inputschema empty silent "
     "invisible wire paste claude mcpaudit outils absents "
     "chargement vide protocole auditoria ferramentas "
     "silenciosa descricao ausente vazia"),
    ("agent_mcpsurface", "/api/v1/agent/mcp-surface", "checks",
     "pasted MCP tools/list fingerprinted per tool and as an ordered "
     "surface; baseline diff names ADDED/REMOVED/CHANGED plus "
     "REORDERED, annotation flips visible without any text change",
     "mcp tools list listing surface fingerprint fingerprints digest "
     "sha drift changed change pin pinned rug pull annotations "
     "readonly hint flipped order toolslist "
     "empreinte surface liste listing outils mcp change modifie "
     "derive releve epingle silencieuse annotations defauts "
     "destructive changed "
     "impressao digital superficie ferramentas mudou mcp "
     "deriva anotacoes padroes leitura anterior"),
    ("agent_contexttax", "/api/v1/agent/context-tax", "checks",
     "what the pasted MCP tools/list COSTS the window: chars/4 floor "
     "estimate per tool, name/description/schema split, names-only "
     "counterfactual, per-turn bill, $ at YOUR price argument",
     "context tax token cost charge bill burn waste window overflow "
     "fits turn definition description instruction "
     "coute couter taxe fenetre tour quanto custa taxa janela turno"),
    ("agent_costdiff", "/api/v1/agent/cost-diff", "checks",
     "the PRICE OF THE UPDATE: two pasted tools/list readings, token "
     "delta per tool, % of the before side, signed moved fields, "
     "FITS->OVERFLOWS transition named, delta per turn, $ at YOUR price",
     "cost diff delta grew increase update version upgrade price of "
     "the update more expensive extra since between two listings "
     "surcout plus addition added ajout nouvelle version mis a jour "
     "quanto a mais custo nova versao cobrou acrrescimo"),
    ("agent_tooltrim", "/api/v1/agent/tool-trim", "checks",
     "WHICH tools to cut for a budget: idle-first ranking in exact "
     "fractions, re-count at the sister's canon, FITS/STILL_OVER",
     "trim cut remove disable disconnect idle unused tools fit "
     "budget which to drop plan "
     "debrancher retirer couper desactiver outils tenir "
     "remover desligar ferramentas ociosas caber orcamento"),
    ("agent_tooloverlap", "/api/v1/agent/tool-overlap", "checks",
     "which two tools become ONE id in which client: 64-char cut, "
     "tail abort, middle fold, bare shadows, min key rename",
     "overlap collision collide collisions same name names tools "
     "disappear vanish truncated truncation silently dropped wrong "
     "tool routed prefix 64-char characters overlong shadow "
     "collision noms outils disparaissent tronque silencieusement "
     "mauvais outil nomme "
     "colisao nomes ferramentas somem truncadas silencioso "
     "ferramenta errada atalho"),
    ("agent_mcplist", "/api/v1/agent/mcp-list-completeness",
     "checks",
     "did your MCP client see every page: cursor rules replayed, the "
     "tail counted vs your declared number",
     "pagination paginate pages page cursor nextcursor truncated "
     "incomplete uncallable undiscoverable missing saw every loop "
     "repeated toolslist "
     "pagination pages curseur liste outils tronquee incomplete "
     "manquantes boucle "
     "paginacao paginas cursor ferramentas ausentes truncada "
     "incompleta laco"),
    ("proposals_registry", "/api/v1/agent/proposals", "checks",
     "the public registry of tool proposals: arrivals + the named bench "
     "result, file-backed append-only, authoritative ?name= status check",
     "proposal registry arrivals status shipped accepted refuse bench "
     "receipt sha propose "
     "proposition registre arrivees statut expedie accepte refuse recu "
     "propostas registro chegadas status enviado aceito recusado"),
    ("json_bigint", "/api/v1/json/bigint", "repair",
     "which JSON integers lie past 2^53: exact binary64 bytes AND the "
     "JS print, per reader, collisions named, quote-patch on demand",
     "bigint int64 uint64 snowflake maxsafe safe rounded silently "
     "wrong id entity past loses "
     "bigint int64 uint64 flocon entier depasse arrondi silencieusement "
     "faux "
     "bigint int64 uint64 inteiro grande arredondado silencioso errado "
     "perde"),
    ("invoice_payment_due", "/api/v1/invoice/payment-due", "dates",
     "the real invoice due date: four readings, roll rule named per "
     "law, TARGET2 settle layer",
     "payment due deadline invoice terms net net30 eom "
     "businessday workdays worked roll target2 settlement interest "
     "late penalty fin de mois quote letter change "
     "echeance facture paiement report "
     "retard frais penite prazo vencimento fatura "
     "uteis feriado zahlungsziel rechnung faelligkeit werktag "
     "verzug"),
    ("shop_discount_audit", "/api/v1/shop/discount-audit", "checks",
     "Omnibus thirty-day rule: is the crossed-out price legal? "
     "reference, true percent, verdict named",
     "discount audit strikethrough crossed price legal omnibus "
     "thirty lowest reference reduction misleading compliant fake "
     "sale advertised CJEU article fake-bargain solde prix barre "
     "legal licite trompeuse annonce annoncee regle des trente "
     "jours remise exageree desconto preco riscado ilegal "
     "promocao verdadeira falsa trinta dias menor regra enganosa "
     "vrai promotion"),
    ("ledger_apply_payments", "/api/v1/ledger/apply-payments",
     "numbers",
     "FIFO reconciliation of payments onto invoices",
     "reconcile reconciliation payment apply fifo invoice outstanding "
     "rapprochement paiement facture lettrage relance impayé "
     "comptable ledger cash clearing unapplied leftover"),
    ("ledger_summary", "/api/v1/ledger/summary", "numbers",
     "monthly ledger summary with running balance chain",
     "summary monthly running closing carryforward totals journal "
     "grand livre report "
     "resume mensuel solde cloture clôture "
     "balancete mensal razao livro encerramento resumo conta razão"),
    ("shop_shipping_deadline", "/api/v1/shop/shipping-deadline",
     "dates",
     "last ship-by day for Christmas by carrier and service",
     "shipping ship-by christmas day arrives ground saver air "
     "noel fetes dernier jour envoi avant usps ups fedex "
     "natal ultima data envie chegan ata fedex ups"),
     ("shop_return_deadline", "/api/v1/shop/return-deadline",
     "dates",
     "published holiday return deadline for a purchase date, "
     "provenance and conflicts named",
     "return deadline returns exchange last day gift christmas "
     "holiday purchase window seller retailer walmart target "
     "bestbuy amazon costco apple "
     "retour delai date limite retourner echange cadeau apres "
     "noel achat magasin delai de retour "
     "troca devolucao prazo ultimo dia devolver presente depois "
     "do natal comprar "
     "fnac darty boulanger dell cdiscount renvoyer renvoi livraison reception"),
    ("shop_pricedrop_refund", "/api/v1/shop/pricedrop-refund",
     "dates",
     "price drop after purchase: who owes you the difference, by "
     "when, in which money — closed 2026 BF table",
     "price drop dropped lowered after purchase difference refund "
     "adjustment guarantee owed lower price claim window bestbuy "
     "target costco fnac darty apple "
     "prix baisse baisse apres achat remboursement difference "
     "garantie meilleur prix qui me doit ecart carte cadeau "
     "queda de preco depois comprar diferenca reembolso garantia "
     "melhor preco"),
    ("shop_legal_guarantee", "/api/v1/shop/legal-guarantee",
     "dates",
     "statutory warranty clocks FR/UK from one delivery day: "
     "24m/12m, vices 2y+20y, UK 30-day/6m/6y-5y, conflicts named",
     "statutory warranty legal guarantee clocks conformity "
     "defect faulty broken gift burden limitation reject "
     "consumer rights act scotland six years "
     "garantie legale vice cache vices caches caché défectueux "
     "defenseux conforme delai panne cadeau presomption forclusion "
     "deux ans reparation remboursement garantie l\u00e9gale loi "
     "constructeur fabricant "
     "garantia legal defeito prazo fran\u00e7a reino unido "
     "conformidade vicio"),
    ("money_keep_records_uk", "/api/v1/money/keep-records-uk",
     "numbers",
     "UK retention clocks from official anchors -> earliest lawful "
     "destroy date, VAT three anchors, s388 by form, extensions "
     "BLOCKED not guessed",
     "keep records retention destroy shred dispose paperwork how long "
     "vat invoice paye cis self assessment companies act six years "
     "hmrc oss moss bad debt deadline filed throw away shoebox archive "
     "conservation jeter garder archives facture paperasse delai "
     "destruction combien de temps classeur royaume uni "
     "guardar documentos descartar tempo de guarda reino unido "
     "destruicao"),
    ("invoice_validate_totals", "/api/v1/invoice/validate-totals",
     "checks",
     "declared invoice totals vs exact arithmetic, signed deltas",
     "validate totals declared sum arithmetic contradiction audit "
     "receipt ocr claim "
     "verifier totaux declare somme calcul ecart facture recu "
     "validar totais declarados soma conferenca nota divergencia"),
    ("money_split", "/api/v1/money/split", "numbers",
     "cent-exact split, closed remainder rule",
     "money split bill participants cents remainder share friends evenly "
     "tip partage centavos"),
    ("money_split_basket", "/api/v1/money/split-basket", "numbers",
     "split final total across named subtotal baskets",
     "basket split final charged total subtotal declared allocation base "
     "named discount real tax delta proportional cent exact remainder "
     "closed panier répartition sous-total remise réelle nommée facturé"),
    ("money_settle", "/api/v1/money/settle", "numbers",
     "who owes whom: advances netted, noncash face|cash|none, minimal "
     "transfers, named forgiveness",
     "settle settlement settles fewest barbecue reimburse "
     "who owes whom transfers advances fronted group trip forgive waiver "
     "net itemized compare splitwise venmo solde solder soldes paye payer "
     "payent remise virement virements avance avancés groupe quem paga "
     "pagar perdoa perdoou adiantou adiantar dividir despesas viagem "
     "acerto contas points rewards gift card cashback noncash carte "
     "cadeaux pontos cartão-presente vale-presente person-night "
     "occupancy"),
    ("number_spell", "/api/v1/number/spell", "numbers",
     "amount -> words FR/EN/PT",
     "spell words amount currency invoice mention french english "
     "portuguese euros dollars cents todas letras"),
    ("net_ip", "/api/v1/net/ip", "code",
     "is this IP private loopback link-local multicast reserved: anatomy",
     "ip address private public localhost link local multicast reserved "
     "ipv4 ipv6 adresse ip privee reservee address ip reservado"),
    ("net_cidr", "/api/v1/net/cidr", "code",
     "cidr range: network broadcast hosts contains subnet split",
     "cidr subnet ip range mask hosts network broadcast split "
     "sous reseau plage adresses diviser subrede cidr maquina"),
    ("file_encoding", "/api/v1/file/encoding", "extract",
     "charset forensics: bom table utf-8 strict or undetermined with proof",
     "encoding charset bom utf-8 latin-1 detect file encoding "
     "encodage caractere detecter codificacao caracteres"),
    ("integrity_verify", "/api/v1/integrity/verify", "checks",
     "auditor: replay ANY api's published pins N times, determinism "
     "verdict per pin, guarded egress",
     "audit determinism verify integrity third-party replay pin "
     "certificate auditer certitude"),
    ("math_calc", "/api/v1/math/calc", "numbers",
     "closed exact-Decimal calculator — the model writes the expression, "
     "the machine computes it; 0.1+0.2 is 0.3",
     "calc calcul math arithmetic multiply divide percentage fraction "
     "exact decimal virgule calculer multiplier calculadora conta "
     "regra de trois pourcentage"),
    ("mecha_scientific_calc", "/api/v1/mecha/scientific-calc", "numbers",
     "agent scientific calculator: exact trig/matrices/equations/TVM, "
     "named refusals, AST code-injection barrier — never a bare float",
     "scientific calc trig sin cos tan matrix determinant inverse solve "
     "equation finance tvm npv irr amortize hyperbolic complex stat hex "
     "bin oct base-n combinatorics gcd lcm factorial constant codata "
     "scientifique trigonometrie matrice equation"),
    ("money_discount", "/api/v1/money/discount", "numbers",
     "chained discounts as exact factors — 30%+20% is 44% not 50%, order "
     "of steps compared, formula returned",
     "discount solde promo pourcentage remise chained black friday "
     "same another versus combined equal stacked trick "
     "desconto promoção desconto em cascata equivalencia "
     "somado enganoso"),
    ("table_sql_dump", "/api/v1/table/sql_dump", "repair",
     "csv to sql: CREATE TABLE + INSERT from rows, types DEDUCED but "
     "SAID, quoting exact per dialect",
     "sql dump insert create table rows to sql export db loader "
     "generer sql inserer creer table requete banco inserir sql "
     "criar tabela postgres mysql sqlite column types statement "
     "schema ddl csv vers"),
    ("table_scale", "/api/v1/table/scale", "numbers",
     "recipe scaling with the rounding STATED: exact fraction + "
     "measurable step per ingredient class + delta, multiplier said once",
     "recipe scale cooking halve double third fraction grams eggs "
     "cups spoons portions servings kitchen baking ingredient convert "
     "recette cuisiner diviser doubler tiers oeufs cuilleres portions "
     "receita cozinhar dobrar reduzir terco colheres gramas ovos"),
    ("check_format", "/api/v1/check/format", "checks",
     "closed-set format validation for the rules JSON Schema cannot "
     "express (dates, semver, uuid, decimal-string…) — violations come "
     "with why + expected",
     "format validate date iso semver uuid decimal string hidden schema "
     "leap second pointer format vérification date calendrier"),
    ("csv_money_columns", "/api/v1/csv/money_columns", "repair",
     "financial CSV columns read by PROVEN convention — the column's own "
     "unambiguous values decide, contradictions are refused not guessed",
     "csv money decimal comma locale thousand separator montant "
     "devise virgule decimal milhar separador"),
    ("date_relative", "/api/v1/date/relative", "dates",
     "relative-date phrases (EN/FR/PT) to exact ISO — closed grammar, "
     "now as argument, ambiguities reported never decided",
     "relative date tomorrow next monday end of week demain lundi "
     "prochain fim de semana date relative amanha"),
    ("date_recurrence", "/api/v1/date/recurrence", "dates",
     "RRULE déroulé en dates — sous-ensemble RFC 5545 fermé, mois "
     "invalides sautés LISTÉS, ancrage du DTSTART déclaré, COUNT ou "
     "UNTIL jamais les deux, refus nommés, cap 500",
     "rrule recurrence recurring biweekly every other week monthly "
     "occupancy occurrences calendar series expand rfc rfc5545 dtstart "
     "until count byday wkst recurrente qui se repete un mardi sur "
     "deux tous les quinze jours derouler recurrence dates de serie "
     "recorrencia se repete a cada duas semanas quinzenal expandir "
     "rappel lembrete"),
    ("date_tz_ambiguity", "/api/v1/date/tz_ambiguity", "dates",
     "Heure murale + zone -> single | fold | gap : les heures qui "
     "n'existent pas (spring forward) ou qui existent DEUX FOIS (fall "
     "back), chaque instant UTC nomme avec offset et abréviation, la "
     "regle PEP 495 dite, les voisins du trou rendus — le verdict que "
     "date/tz applique en silence, cron_next ne signale pas",
     "dst daylight saving fall back spring forward ambiguous "
     "nonexistent wall clock runs twice duplicate cron job time zone "
     "transition pep495 fold heure changement d heure doublon heure "
     "inexistante deux fois fuseau crontab horario de verao hora "
     "inexistente duplo fuso horario duas ocorrencias transicao"),
    ("date_tz_anchor", "/api/v1/date/tz_anchor", "dates",
     "Une heure murale ECRITE dans la zone du job, ANCREE par la "
     "machine dans sa zone : chaque instant UTC candidat, la derive "
     "SIGNEE en minutes (positif = en retard), les deux horloges "
     "relues; l'offset gagne (resolution Composio #4148); single/"
     "fold/gap rendus par l'engine date/tz_ambiguity APPELE, jamais "
     "duplique",
     "naive timestamp scheduler server anchored utc drift late early "
     "wrong fire time hour hours config machine clock mismatch "
     "stripped misread wrote write force offset assumed anchor reminder "
     "meant off murale decalage serveur ecrit relue dispara atraso "
     "adiantado servidor escrito hora clocks vraiment"),
    ("money_flight_comp", "/api/v1/money/flight_comp", "numbers",
     "Date de vol = TABLE de compensation : 261/2004 + Sturgeon/Nelson "
     "avant 2027-10-23, (UE) 2026/2202 codifié APRÈS (seuil « EXCEEDING "
     "3 h » STRICT — 180 min pile ne paye pas), UK261 £220/350/520, la "
     "ligne officielle £260 sous 4 h, plafond intra-UE €400 nommé, "
     "réductions = options « le transporteur PEUT », forclusion 9 mois "
     "en date exacte, zéro fetch",
     "flight compensation ec261 uk261 delayed cancelled denied boarding "
     "eur250 eur400 eur600 gbp220 gbp350 gbp520 claim deadline refund air passenger "
     "rights indemnite vol retard annulation suppression billet "
     "forclusion recours compensacao voo atrasado cancelamento "
     "direitos do passageiro aeronautico"),
    ("date_week", "/api/v1/date/week", "dates",
     "Semaine ISO aller-retour — année ISO SEPARÉE du %Y, W53 par LE "
     "THÉORÈME (53 jeudis ⟺ Jan-1 jeudi, ou mercredi + bissextile; "
     "zéro table), semaine inexistante refusée, artefact %Y-W%V nommé, "
     "conventions Excel/US (%U %W WEEKNUM) côte à côte, notes "
     "PostgreSQL/Snowflake",
     "iso week week number isoweek isocalendar w53 kw53 week-based-year "
     "excel weeknum isoweeknum date boundary reporting semana numero "
     "semaine iso semaine semaine53 calendrier kw kalenderwoche woche wochenzahl "
     "numero da semana semana iso contagem de semanas ano semanal"),
    ("units_shoe_size", "/api/v1/units/shoe_size", "numbers",
     "Pointures en millimetres exacts — pas publiés en fractions "
     "(barleycorn 127/15, Paris point 20/3), demi ET tiers comme "
     "candidats de grille, derive entre systemes DITE, jamais un "
     "seul numero confiant, charts marques hors contrat",
     "shoe size eu us uk conversion pointure taille chaussure "
     "mondopoint barleycorn paris point sneaker trainer foot length "
     "mm largeur taille de chaussure pointilles numero sapato "
     "conversao tamanho de sapato mezinha palmilha"),
    ("net_sri", "/api/v1/net/sri", "web",
     "Attribut Subresource Integrity depuis des OCTETS LOCAUX — "
     "jamais de fetch : integrity pret a coller, crossorigin, audit "
     "du style d'attribut (classe CVE-2026-120423 TAB), URL @latest "
     "ou range signalees comme panne programmee",
     "sri subresource integrity hash cdn script crossorigin sha384 "
     "tampering pin version attribut integrity empreinte CDN "
     "detournement verrouiller assinatura integridade sri script "
     "externo hash verificacao"),
    ("text_url_canonical", "/api/v1/text/url_canonical", "text",
     "RFC 3986 §6.2.2 URL canonicalization — every transformation listed, "
     "tracking params removed by named opt-in, IDN to punycode",
     "url canonical normalize dedupe tracking utm gclid fbclid punycode "
     "normaliser url doublons rastrear enlace"),
    ("xml_to_json", "/api/v1/xml/to_json", "repair",
     "XML to JSON with the conversion rules printed in the response; "
     "force_array pins cardinality, DTD refused by name",
     "xml to json conversion parsing feed soap atom rss "
     "conversion xml vers json parsing fluxo"),
    ("web_cert", "/api/v1/web/cert", "web",
     "X.509 certificate lint from PEM: SANs, validity, deprecation flags, "
     "chain shape; as_of makes the verdict replayable",
     "certificate tls ssl x509 pem cert expiry expiration validity "
     "chain expire certificat cert expire"),
    ("id_checkdigit", "/api/v1/id/checkdigit", "checks",
     "check digits: ISBN/EAN/GTIN/ISIN/LEI/boleto/MRN… verify, repair, scan",
     "check digit isbn ean upc gtin issn isin cusip sedol aba lei orcid "
     "cas verhoeff damm checksum barcode identifier typo transposed "
     "wrong digit chiffre de controle verificador dígito "
     "boleto linha digitavel febraban fator banrisul "
     "mrn movement customs transit declaration douane aduaneira "
     "transito sepa creditor identifier creditors "
     "identifiant creancier crediteur direct debit mandat prelevement"),
    ("image_rightsize", "/api/v1/image/rightsize", "web",
     "deterministic PNG resize: exact box / bilinear / nearest, integer "
     "resampling, same bytes forever",
     "image png resize rightsize thumbnail avatar redimensionner image "
     "miniature图标 图标 redimensionar ícone avatar"),
    ("money_rates", "/api/v1/money/rates", "numbers",
     "official ECB reference rates: latest day or 90-day archive, crosses "
     "in Decimal, never an invented rate",
     "currency exchange forex taux devises cambio câmbio dollar euro "
     "real conversion historique"),
    ("doc_text", "/api/v1/doc/text", "extract",
     "PDF to text per page: CMaps, Flate, honest no-text-layer verdicts",
     "pdf extract text document facture invoice documento extrair "
     "texte extraer"),
    ("pdf_provenance", "/api/v1/pdf/provenance", "extract",
     "PDF producer/dates read from the bytes, order named",
     "pdf provenance metadata producer creation moddate forensic tampon "
     "certifie conforme regeneration dates document"),
    ("pdf_provenance_audit", "/api/v1/pdf/provenance-audit", "extract",
     "judge PDF provenance FIELDS: renderer-vs-editor and impossible-date "
     "contradictions named, MATCH/MISMATCH/NON_VERIFIE, never authorship",
     "pdf provenance audit producer creator contradiction renderer editor "
     "skia pdfium word libreoffice re-render copier coller copied paste "
     "date impossible creation modification metadata verify verifier "
     "teacher enseignant triche fraude honestamente autoria autor "
     "verificacao contradicao"),
    ("money_amortize", "/api/v1/money/amortize", "numbers",
     "annuity schedule, balance to 0.00, plus Annex III APRC when charges is a list; omitting charges does not compute the APRC and is not a refusal",
     "loan amortization mortgage financiamento empréstimo pret crédito "
     "mensualité tableau"),
    ("money_interest", "/api/v1/money/interest", "numbers",
     "compound interest and effective annual rate, plus Annex III APRC when charges is a list; omitting charges does not compute the APRC and is not a refusal",
     "compound interest savings juros compostos intérêts composés EAR "
     "capitalisation épargne"),
    ("money_interest_eu", "/api/v1/money/interest-eu", "numbers",
     "Directive (EU) 2023/2225 Article 30 and Annex III APRC, charges included",
     "aprc2023 taeg drawdowns charges annexiii consumercredit"),
    ("money_amortize_eu", "/api/v1/money/amortize-eu", "numbers",
     "Annex III APRC of a stated repayment schedule plus charges; no invented installment",
     "aprcschedule taegamort repayments charges annexiii"),
    ("money_interest_us", "/api/v1/money/interest-us", "numbers",
     "12 CFR 1026 Appendix J nominal APR, actuarial method or United States Rule",
     "regz1026 actuarial unitperiod nominalapr closedend"),
    ("money_amortize_us", "/api/v1/money/amortize-us", "numbers",
     "Appendix J (a)(2) or (a)(3) balance schedule and (b)(1) nominal APR",
     "regzschedule unitedstatesrule financecharge unitperiod"),
    ("ics_validate", "/api/v1/ics/validate", "time",
     "VCALENDAR lint: RFC 5545 MUSTs as errors, SHOULDs as warnings",
     "ics calendar validate lint vevent dtstart dtend RFC rfc5545 "
     "calendrier agenda verificação"),
    ("schedule_holidays", "/api/v1/schedule/holidays", "time",
     "statutory holidays FR BR PT DE US with the law cited on every line",
     "holiday feriados férias jours fériés feiertage feriado nacional "
     "calendar calendrier business days jour ouvrable"),
    ("web_cache", "/api/v1/web/cache", "web",
     "Cache-Control text -> RFC 9111 action, freshness, inert directives",
     "cache cache-control http max-age etag freshness revalidate "
     "cache-cache revalidation"),
    ("gzip_roundtrip", "/api/v1/gzip/roundtrip", "web",
     "deterministic gzip compress/decompress, mtime zeroed, base64",
     "gzip compress decompress deflate archive payload zlib "
     "comprimer décompresser"),
    ("qr_generate", "/api/v1/qr/generate", "web",
     "text -> QR code: deterministic SVG or module matrix, ISO 18004",
     "qr qrcode barcode svg matrix link share code paiement facture "
     "lien flash código"),
    ("table_peek", "/api/v1/table/peek", "repair",
     "table profile: column types, nulls, uniques, min-max — closed rules",
     "profile columns preview schema infer peek table data types nulls "
     "uniques minimum maximum profil colonnes aperçu perfis colunas"),
    ("csv_diff", "/api/v1/csv/diff", "repair",
     "row diff by key: added, removed, changed fields, same count",
     "diff compare changes delta versions export lignes changements "
     "comparar diff alterações"),
    ("ssh_fingerprint", "/api/v1/ssh/fingerprint", "web",
     "ssh key line -> SHA256/MD5 fingerprints exactly as ssh-keygen prints",
     "ssh key fingerprint host authorized_keys empreinte clé serveur "
     "huella clave impressão digital"),
    ("zip_verify", "/api/v1/zip/verify", "web",
     "zip archive listed and CRC-verified in memory, never extracted",
     "zip archive crc checksum verify integrity compressed bundle "
     "archive验证压缩包 verificar arquivo"),
    ("schedule_overlap", "/api/v1/schedule/overlap", "time",
     "schedule: merged busy blocks, overlapping pairs, free gaps, point verdict",
     "schedule agenda calendar availability overlap creneau emploi du temps "
     "agenda disponibilidade horário conflito calendário"),
    ("cron_validate", "/api/v1/cron/validate", "time",
     "cron: parse, impossible-date verdict, next runs from a given time",
     "cron schedule recurring timer expressao scheduler agendador "
     "rappel périodique recorrente"),
    ("crypto_address", "/api/v1/crypto/address", "identity",
     "crypto address: base58check, bech32 segwit, EIP-55 — checksum verdict",
     "address wallet bitcoin btc litecoin ltc eth ethereum base bech32 "
     "segwit taproot p2pkh adresse wallet cartera endereco endereço"),
    ("validate_taxid", "/api/v1/validate/taxid", "identity",
     "tax id: check-digit verdict for CNPJ, CPF, SIREN, SIRET, NIF, VAT EU",
     "tax id cnpj cpf siren siret vat nif numero fiscal identifiant "
     "fiscal impuesto Steuer número fiscal contribuição"),
    ("caip", "/api/v1/caip/parse", "identity",
     "chain identifier caip-2 caip-10: namespace, chain name, checksummed address",
     "caip chain id eip155 base arbitrum polygon solana bitcoin network "
     "identifier chaine identifiant reseau cadena identificação"),
    ("secret_scan", "/api/v1/secret/scan", "checks",
     "does this text leak api keys tokens cards seeds: positions, no echo",
     "secret leak api key token password credential scan detect redact "
     "before post fuiter cle secre clé token mot de passe détecter "
     "vazar segredo chave token detectar"),
    ("text_redact", "/api/v1/text/redact", "checks",
     "mask secrets with stable numbered tags before sharing anything",
     "redact mask anonymize scrub pii secrets remove hide before share "
     "masquer effacer anonymiser cachar mascarar"),
    ("validate_country", "/api/v1/validate/country", "checks",
     "iso country code: alpha3 numeric currency decimals calling code",
     "country code iso alpha currency calling lookup pays land país "
     "moeda indicativo"),
    ("validate_postal", "/api/v1/validate/postal", "checks",
     "postal code grammar per country with canonical spacing",
     "postal zip code cep postcode codigo postal código valid format "
     "plaque cepture"),
    ("geo_distance", "/api/v1/geo/distance", "extract",
     "great-circle distance between points or along an ordered route",
     "distance between coordinates miles km drive route trip "
     "distance coordonnees km trajet rota distancia coordenadas"),
    ("geo_geohash", "/api/v1/geo/geohash", "extract",
     "geohash encode decode with bounding box, published alphabet",
     "geohash location grid cell lat lon box nearby "
     "geohash localisation cellule geolocalizacion"),
    # 137_hermes — pack geodesie (registre L56/L60/L61) ; R et k sont
    # des arguments NOMMES, l'ellipse est designee par sa formule.
    ("geodesic_wgs84_inverse", "/api/v1/geo/wgs84", "extract",
     "WGS84 ellipsoid distance + azimuth, Vincenty 1975 named",
     "geodesic geodesy wgs84 ellipsoid vincenty inverse haversine "
     "distance coordinates azimuth elipsoide distancia geodesica"),
    ("horizon_hidden_height", "/api/v1/geo/horizon", "extract",
     "horizon tangent AND arc, hidden height, drop, vanish distance",
     "horizon curvature drop hidden height refraction coefficient "
     "tangent arc earth visible vanish distance ligne d horizon"),
    ("shadow_length_sun_elevation", "/api/v1/geo/shadow", "numbers",
     "shadow on level ground: height / tan(elevation degrees)",
     "shadow length sun elevation angle tangent cosine trigonometry "
     "degrees projection sundial hauteur ombre soleil"),
    # 145_hermes — pack celeste (registre L65/L66/L67, campagne
    # releveur celeste Wow!/SETI) ; chaque gold porte sa reference
    # publiee nommee (IAU 1976 / Ehman Big Ear 30th / ITU art. 1 /
    # Wikipedia Hydrogen line). Les mots-seuls du segment vivent en
    # SCHEME_NAMES, pas en chiffres nus dans les tags (garde b81).
    ("astro_precess_equatorial", "/api/v1/astro/precess", "numbers",
     "equatorial precession first order B1950 -> J2000 epochs",
     "precess precession equinox epoch b1950 j2000 fk4 fk5 icrs right "
     "ascension declination coordinates conversion sidereal ascension "
     "declinaison coordonnees equatoriales conversion d'epoch"),
    ("units_freq_wavelength", "/api/v1/units/freq-wavelength",
     "numbers",
     "frequency <-> wavelength via exact c, closed units pair",
     "wavelength frequency hertz lambda centimeters radio hydrogen line "
     "mhz ghz khz nm um cm exact light speed onde frequence longueur "
     "conversion ondes radio"),
    ("bigear_snr_decode", "/api/v1/radio/bigear-snr", "extract",
     "Big Ear printout letters -> SNR intervals, named scale",
     "big ear wow signal snr printout decode intensity seti "
     "hydrogen alphabet sequence lettres signal bruit echelle"),
    ("doi_name_equivalence", "/api/v1/id/doi-equivalence", "checks",
     "same DOI name? ASCII-only fold, zero normalization",
     "doi syntax validate parse prefix suffix registrant solidus "
     "identifiant casse grammaire normalisation citation"),
    ("xbrl_decimals_calc_consistency", "/api/v1/xbrl/calc-consistency",
     "checks",
     "XBRL sum under declared decimals: both verdicts named",
     "xbrl esef filing decimals consistency interval overlap rounded "
     "sum rapport somme declaree intervalle precision"),
    ("erc20_raw_units", "/api/v1/eth/raw-units", "numbers",
     "raw uint256 + decimals -> exact string, no rounding",
     "erc20 uint256 raw decimals token supply balance human exact "
     "wei scale echelle montant brut"),
    ("refs_biblio_scan", "/api/v1/refs/biblio-scan", "extract",
     "raw reference strings -> fields + ids, published checks",
     "bibliography citation reference parse isbn issn doi arxiv "
     "check digit locator elocator authors year venue bibliographie "
     "verif reference identifiant validate validation"),
    ("foia_sheet_audit", "/api/v1/foia/sheet-audit", "checks",
     "declared total vs lines vs numbers vs 5 USC 552(b) codes",
     "foia deleted page withheld sheet exemption statute codes "
     "uscs552 window log entries b6 b7c b7e other arithmetique "
     "exemption declared total"),
    ("file_identify", "/api/v1/file/identify", "extract",
     "what is this blob really: magic bytes, not the file extension",
     "file type magic identify binary what is this blob extension mime "
     "detect fichier type identifier blob mime deviner tipo de arquivo "
     "identificar"),
    ("text_punycode", "/api/v1/text/punycode", "text",
     "unicode domain <-> xn-- idn round trip and homoglyph check",
     "punycode idn domain unicode xn-- internationalized homoglyph "
     "phishing dns域名域名 verificação domínio"),
    ("semver_parse", "/api/v1/semver/parse", "code",
     "official semver grammar: parts, prerelease, build, stability",
     "version parse major minor patch prerelease release semver check "
     "versie analyse versioning tag stable"),
    ("semver_sort", "/api/v1/semver/sort", "code",
     "sort versions by precedence not alphabet: 10 > 2, pre < release",
     "sort versions latest newest release semver order changelog "
     "trier versions dernier order release"),
    ("semver_satisfies", "/api/v1/semver/satisfies", "code",
     "does a version satisfy a range: caret tilde comparators union x-range",
     "satisfies range caret tilde comparator union prerelease constraint "
     "compatible dep dependency pin resolve match version ranges semver "
     "^ ~ >= consigne satisfait intervalle compatible dependance"),
    ("text_sanitize", "/api/v1/text/sanitize", "text",
     "cross-OS filename safe: reserved names, charset, byte budget, why",
     "filename sanitize safe file name reserved windows illegal chars "
     "nom de fichier sur sanitize nome arquivo invalido"),
    ("json_map", "/api/v1/json/map", "repair",
     "apply closed case-and-number ops to every item of an array",
     "map array list each element transform over items bulk shape list of"
     "parcourir liste chaque transformer elemente mapear lista cada"
     " array of objects style"),
    ("num_fx", "/api/v1/num/fx", "numbers",
     "convert currency with YOUR explicit rate: exact Decimal, ISO minor units",
     "currency convert fx exchange usd eur brl jpy money transfer price "
     "devise convertir taux change moeda conversao taxa cambiorate"),
    ("id_ulid", "/api/v1/id/ulid", "identity",
     "deterministic ULID make/parse/sort: same seed, same id — retry-safe",
     "ulid sortable id idempotency key generate order time prefix "
     "créer identifiant graine tri ulid crear identificador ordenacao semente"),
    ("pkg_name", "/api/v1/pkg/name", "code",
     "npm, PyPI or Docker package name valid? normalized and exactly why not",
     "package name npm pypi docker pip registry invalid normalize "
     "module publish wheel tag repo nome pacote invalido normalizar"),
    ("hash_hmac", "/api/v1/hash/hmac", "identity",
     "sign and verify a payload with a shared key: constant-time match",
     "hmac sign verify webhook authenticity shared secret signature "
     "inter-agent trust signer vérifier signature secret partagé "
     "hmac assinar verificar assinatura segredo compartilhado"),
    ("rounded_figure_consistency", "/api/v1/num/rounded-consistency",
     "numbers",
     "assertion chiffree contre intervalles d'arrondi des sources",
     "rounded figure consistency interval claim insee table pas arrondi "
     "13f sec thousands dollars unite regle datee"),
    ("utc_tt_offset_named_table", "/api/v1/time/tai-utc", "time",
     "tai-utc et tt-utc par instant, vintage iers nombree",
     "tai utc tt leap second seconde intercalaire mjd iers usno drift"),
    ("standings_tiebreak_named", "/api/v1/sport/standings", "checks",
     "classement sportif, departage face-a-face calcule regle nommee",
     "standings league table tiebreak head to face rfef la liga "
     "classement match goal difference points"),
    ("weighted_mean_exact", "/api/v1/math/weighted-mean", "numbers",
     "moyenne ponderee fraction exacte somme des poids rendue",
     "weighted mean average ponderee fraction moyenne stats exact"),
    ("seat_allocation", "/api/v1/vote/seats", "logic",
     "repartition de sieges, methode nommee dhondt sainte lague hare",
     "seat allocation votes method dhondt sainte lague hare quota seuil tie siege election"),
    ("seat_allocation_es", "/api/v1/vote/seats-es", "logic",
     "Spain: this allocation is governed by Spain's own law, Ley "
     "Orgánica 5/1985 del Régimen Electoral General (LOREG) art. 163, "
     "https://www.boe.es/buscar/act.php?id=BOE-A-1985-11672 — 3 por 100 "
     "of the votos válidos, division by 1, 2, 3, …, tie by total votes, "
     "then lot, which is not drawn",
     "spain espana escaños loreg boe congreso sorteo "
     "circunscripcion seat allocation votes candidatura"),
    ("seat_allocation_be", "/api/v1/vote/seats-be", "logic",
     "Belgium: this allocation is governed by Belgium's own law, Code "
     "électoral belge art. 165bis, 167 and 168, "
     "https://www.ejustice.just.fgov.be/eli/loi/1894/04/12/1894041255/justel "
     "— 5 % of the votes valablement exprimés, division by 1, 2, 3, …, "
     "tie by chiffre électoral, then suffrages nominatifs, then age",
     "belgium belgique belgie code electoral justel siege chiffre "
     "electoral suffrages nominatifs cinq pour cent seat allocation votes"),
    ("eu_vat_rate_table", "/api/v1/vat/rates", "numbers",
     "taux de TVA officiel par pays, date et categorie (TEDB)",
     "vat tva tedb taux standard reduced super exempt country date member declare drift facture invoice commission union liste publiee"),
    ("recipe_consistency_check", "/api/v1/recipe/consistency-check",
     "checks",
     "facture et assertions en un appel: verdict interne CONTRADICTED",
     "consistency invoice totals claims tax contradiction coherent "
     "verifier facture assertions"),
    ("recipe_payment_run", "/api/v1/recipe/payment-run", "numbers",
     "paiements: allocation par facture et bilan mensuel en un appel",
     "payment run ledger allocation invoices balance mois reglement "
     "suivi paiements solde"),
    ("recipe_contact_verify", "/api/v1/recipe/contact-verify", "checks",
     "carte contact: email + phone E.164 + postal contre pays",
     "contact verify email phone postal country carte champ invalide"),
    ("recipe_iso_bundle", "/api/v1/recipe/iso-bundle", "dates",
     "date en prose: bundle calendaire complet (+ fuseau nommé)",
     "bundle prose trio calendrier complet parse une seule fois"),
    ("series_date_order", "/api/v1/series/date-order", "dates",
     "timestamps + pas declare : doublons, retours, trous nommes",
     "serie heures epoch pas entier croissance doublons retours temps "
"ecarts fraction exacte dst lido nomme date seule legitime"),
    ("fx_cross_named_direction", "/api/v1/fx/cross", "numbers",
     "taux croise derive de jambes nommees, fraction exacte",
     "cross crossed legs taux croise changer pair base quote derive graphe chemin fraction exacte iso mineure arrondi mode jambes nommees"),
    ("display_eei_eu", "/api/v1/display/eei", "checks",
     "EEI et classe d'un ecran, equation officielle debrouillee",
     "display ecran eprel telemoniteur enseigne luminance tanh classe label fiche puissance surface allowance derive"),
    ("energy_class_eu", "/api/v1/energy/class", "checks",
     "index EPREL vers classe A-G, table du reglement",
     "classe energetique eprel label reglement menager ecran source "
     "lumineuse index seuil trou table version derive verdict"),
    ("warc_payload_digest", "/api/v1/warc/payload-digest", "identity",
     "digest payload aux formes CDX/WARC",
     "warc payload digest archive cdx index record bytes drift match "
     "verify empreinte base sha b32"),
    ("swhid_compute", "/api/v1/swhid/compute", "identity",
     "SWHID content/tree, manifeste git d'abord",
     "swhid software heritage archive git blob tree object identifier "
     "content manifest origin sha digest revision release refuses"),
    ("euro_legacy_convert", "/api/v1/money/euro-legacy", "numbers",
     "monnaie legacee euro-zone vers EUR, taux irrevocables",
     "legacy monnaie conversion taux fixe irrevocable conseil cent "
     "rounding franc lire mark guilder ecu member state"),
    ("hash_digest", "/api/v1/hash/digest", "identity",
     "md5/sha/blake2b, hex + base64",
     "hash digest sha256 md5 sha1 blake2b checksum integrity b64 hex "
     "verify blake empreinte"),
    ("enc_base64", "/api/v1/enc/base64", "identity",
     "base64/hex encode/decode, urlsafe",
     "base64 encode decode hex urlsafe padding binary data uri hexdump "
     "encoding b64"),
    ("jwt_decode", "/api/v1/jwt/decode", "identity",
     "JWT segments, never fake-verified",
     "jwt token decode header payload signature base64url claims segment "
     "who issued"),
    ("id_uuid", "/api/v1/id/uuid", "identity",
     "v5/v7/seeded-v4, deterministic",
     "uuid generate id namespace seeded version v5 v7 identifier "
     "deterministic seed urn"),
    ("id_slug", "/api/v1/id/slug", "identity",
     "text -> clean URL slug",
     "slug url text normalize transliterate seo permalink friendly "
     "filename accents titre"),
    ("fingerprint", "/api/v1/fingerprint", "identity",
     "canonical hash of JSON/CSV",
     "fingerprint hash dedupe compare json csv canonical same config "
     "detect drift clusters content identical files empreinte"),
    ("validate_iban", "/api/v1/validate/iban", "checks",
     "61 countries, BBAN + mod-97",
     "iban bank validate payment account sepa country bban transfer payout "
     "mod97 bancaire copied copy bounced wire typo "
     "transposición copié"),
    ("validate_phone", "/api/v1/validate/phone", "checks",
     "E.164 + country rules",
     "phone validate number e164 mobile country ddi plus dial whatsapp "
     "numero"),
    ("validate_email", "/api/v1/validate/email", "checks",
     "email syntax + domain policy",
     "email validate address smtp syntax domain mx disposable typo plus "
     "addressing endereco"),
    ("validate_url", "/api/v1/validate/url", "checks",
     "URL structure + scheme rules",
     "url validate link scheme href uri http https malformed param anchor "
     "idn punycode lien"),
    ("color_check", "/api/v1/color/check", "checks",
     "hex/rgb/hsl + WCAG contrast",
     "color contrast wcag accessibility hex rgb hsl check aa aaa readable "
     "background foreground lighthouse contraste"),
    ("stats_rate_ci", "/api/v1/stats/rate-ci", "numbers",
     "Wilson 95% interval for k of n",
     "wilson confidence interval rate proportion percent k of n taxa "
     "taux intervalle sondage pourcentage"),
    ("stats_chi2", "/api/v1/stats/chi2", "numbers",
     "chi-square, one tool two named outputs: gof (counts -> chi2, df, "
     "closed-form upper-tail p, even df) and critical (df x alpha from "
     "the closed NIST table, off-table refused by name)",
     "chi chi-square chi2 square statistic p-value upper tail critical "
     "threshold goodness of fit degrees of freedom ddl seuil valeur "
     "critique adequation chiisme seuil test"),
    ("benford_digit_test", "/api/v1/stats/benford", "numbers",
     "closed digit-test counts (9/90/10/100 bins) + span -> chi2 2 dp, "
     "MAD 4 dp, Nigrini band, six-name verdict (R-N1 > R-SPAN > "
     "statistic), table BENFORD-NIGRINI2012-v1 versioned and hashed",
     "benford first digit last digit digits fraud conformity mad "
     "nigrini leading trailing chiffre premiers derniers digits fraude "
     "conformite frequencia algarismo"),
    ("spdx_expression", "/api/v1/license/spdx-expression", "checks",
     "SPDX expressions AND/OR/WITH parsed, ids vs License List 3.29.0 "
     "(vintage + sha declared)",
     "license spdx expression AND OR WITH identifier OSI copyleft "
     "licence expire deprecated license-ref permissiva expressao "
     "licenca"),
    ("cvss_base_score", "/api/v1/security/cvss-base", "checks",
     "CVSS v3.1/v4.0 vector -> base score + severity band, FIRST "
     "closed tables, rounding NAMED",
     "cvss vector vulnerability score severity band critical high "
     "medium roundup first base rating agent severite "
     "vulnerabilite nota gravidade"),
    ("text_count", "/api/v1/text/count", "text",
     "words/sentences/lines/bytes exact",
     "count words characters lines sentences bytes text measure how long "
     "medida compte"),
    ("sort_natural", "/api/v1/sort/natural", "text",
     "file2 sorts before file10",
     "sort natural order filenames list version numeric human alphabetical "
     "tri"),
    ("text_case", "/api/v1/text/case", "text",
     "camel/snake/kebab/pascal exact",
     "case camel snake kebab pascal convert naming identifier screaming "
     "style variable conversion"),
    ("text_truncate", "/api/v1/text/truncate", "text",
     "boundary-exact truncation",
     "truncate cut limit text length boundary ellipsis words tweet shorten "
     "fit whole mid coupure"),
    ("regex_test", "/api/v1/regex/test", "text",
     "match/spans/groups/replace, sandboxed",
     "regex pattern match test replace find findall groups hang "
     "catastrophic backreference named grep sanitize"),
    ("text_chunk", "/api/v1/text/chunk", "text",
     "exact token-budget RAG chunks",
     "chunk rag tokens budget embedding split document tiktoken embeddings "
     "context window cl100k ingestion decoupe"),
    ("md_render", "/api/v1/md/render", "text",
     "markdown -> closed-subset HTML (raw HTML passes through)",
     "markdown html render convert table headings sanitize readme email "
     "escape safe rendu"),
    ("html_text", "/api/v1/html/text", "text",
     "HTML -> canonical readable text",
     "html text extract scrape strip readable label boilerplate script "
     "style page actually says lisible"),
    ("recipe_shop_reste", "/api/v1/fiche/shop-reste", "numbers",
     "la chaîne « du RESTE » en un appel : total, vendus du matin, "
     "% de l'après-midi -> la trace des trois pas et le reste exact; "
     "0/28 nu et retry sur cette forme (bench v15) — la décomposition "
     "est le travail, il est déjà fait ici",
     # Bundle 72 (23-11) — trou PT dicté par le radar, ligne « loja
     # tinha 435… » NO_MATCH active depuis 21h57 (scans 21h57→06:22).
     # Les 7 mots sont LIBRES (audit de possession du cycle : aucun
     # voisin ne les porte — sobras/geladeira/frigo restent chez
     # leftovers, restante chez partage). « quantos » JAMAIS pris
     # (interrogatif, loi c129b4d). Un seul de ces mots = 3 < plancher
     # T6 : la loi anti-mot-incidentel tient, la phrase complète = 18.
     "remaining stock shop inventory of the rest du reste "
     "afternoon pourcentage apres-midi combien restent il reste "
     "quantite restante vendas restantes restando depois "
     "loja vendeu manha manh tarde resto restam"),
    ("recipe_partage_reste", "/api/v1/fiche/partage-reste", "numbers",
     "part de la PART : total, première part, seconde « du reste » -> "
     "la seconde part + le reliquat, fractions exactes tracées",
     "share of the rest inheritance budget split fraction premier "
     "partage heritage budget repartition du reste parte do restante "
     "heranca divisao"),
    ("recipe_soldes2", "/api/v1/fiche/soldes2", "numbers",
     "deux remises, un prix final exact + le mensonge de la somme "
     "chiffré; les chaînes à N paliers restent chez money/discount",
     "two discounts sale price final remise solde successive "
     "desconto duplo deux pourcentages cascade simple"),
    ("recipe_clean_table", "/api/v1/recipe/clean-table", "repair",
     "one call: dirty CSV -> typed unique rows",
     "recipe pipeline csv clean typed rows rag table trio shortcut sales "
     "quick start one call"),
    ("recipe_clean_json", "/api/v1/recipe/clean-json", "repair",
     "one call: broken JSON -> repaired canonical text",
     "recipe pipeline json repair broken canonical shortcut printed give "
     "one call"),
    ("recipe_data_trio", "/api/v1/recipe/data-trio", "repair",
     "one call: dirty csv + broken json + url list -> final YAML {rows, totals, urls}",
     "recipe trio rag ingestion preprocess csv json urls yaml rows totals "
     "pipeline shortcut one call"),
    ("color_palette", "/api/v1/color/palette", "design",
     "closed harmonies + lightness ramps",
     "palette color design harmony scheme swatch triad complementary brand "
     "shades tints"),
    ("check_constraints", "/api/v1/check/constraints", "checks",
     "draft + closed constraints -> pass/fail per rule",
     "check verify constraints self review did i follow word limit points "
     "numbered list proofread before sending verifier reponse controle "
     "conta pontos limite"),
    ("check_refs", "/api/v1/check/refs", "checks",
     "cited urls numbers hex uuid vs provided sources",
     "hallucinated link citation source match refs invented quote verify "
     "references unknown url citation check liens inventes "
     "verificacao citacoes"),
    ("check_partial", "/api/v1/check/partial", "checks",
     "result object vs declared paths -> complete partial empty, names the "
     "silently missing fields",
     "partial incomplete missing field result dropped data silent trust "
     "whole answer check shape key expected present absent complet partiel "
     "champ manquant silencieux resultado incompleto campo ausente "
     "resultat parcial incomplet"),
    ("extract_facts", "/api/v1/extract/facts", "extract",
     "every money date number url email uuid iban, none lost",
     "extract facts invoice numbers dates amounts urls emails inventory "
     "what figures summarize document extraction extraire faits montants "
     "extrair valores"),
    ("text_select", "/api/v1/text/select", "extract",
     "top-k chunks by closed coverage rules",
     "select relevant passages chunks query coverage retrieve without "
     "embedding search extractive choisir passages selection"),
    ("logic_rules", "/api/v1/logic/rules", "logic",
     "facts + closed rules -> per-rule trace",
     "logic rules if then else policy conditions gate validate decision "
     "constraints business multi step reasoning si alors politique "
     "regras decisao"),
    ("sort_multi", "/api/v1/sort/multi", "logic",
     "multi-key stable sort with explicit tie order",
     "sort multiple keys criteria rank order tiebreaker tri classement "
     "multi-criteres ordenar prioridade"),
    ("json_query", "/api/v1/json/query", "logic",
     "$-path nested access, [*] wildcards, canonical paths",
     "jsonpath nested deep extract path wildcard query reach array "
     "imbrique profonds chemin abfrage"),
    ("check_redlines", "/api/v1/check/redlines", "checks",
     "forbidden words/regex/PII shapes/budget in your draft: clean or first violation",
     "never include pii leak identifier forbidden privacy redline "
     "ban mention interdit fuite confidential never say confidential "
     "nunca incluir vazio proibido privacidade vazamento"),
    ("check_target", "/api/v1/check/target", "checks",
     "is the answer for the RIGHT quantity? target lock: named target, named refusal, closed synonym grammar",
     "target lock cible verrou answer name quantity refuse "
     "alvo cadeado resposta nome quantidade mauvaise question a cote "
     "the wrong question right number wrong naming answered beside"),
    ("check_agreement", "/api/v1/check/agreement", "checks",
     "do these payloads describe the same deal? every divergence by pointer",
     "same deal agree divergence mismatch two agents claim signed "
     "consentement identique different divergent meme accord deux agents "
     "mesmo acordo divergente dois agentes mesmo negocio"),
    ("intent_check", "/api/v1/intent/check", "core",
     "the filled form checked before you pay: ok, or exactly what to ask",
     "check validate form filled fields missing ready submit card "
     "verifier formulaire champs manquer demander avant payer"),
    ("formula_catalog", "/api/v1/formula", "numbers",
     "règle de trois, dilution C1V1, dosage mg/kg, EDD Naegele, "
     "hydratation du boulanger, part en pourcentage — la formule "
     "publiée, vos nombres substitués, le calcul exact",
     "formula rule of three dilution dosage naegle due date "
     "hydration bakers percentage percentage of total vitesse "
     "temps distance vitesse consommation carburant règle de trois "
     "date de naissance prévue hydratation levain pourcentage"),
    ("intent_reflect", "/api/v1/intent/reflect", "core",
     "le miroir de compréhension : tu déclares ta lecture (formule + "
     "args), la machine te la rend écrite et exacte avant que tu la "
     "prennes pour la vérité",
     "comprehension reading check word problem énoncé comprendre "
     "vérifier ma lecture j'ai mal compris misread"),
    ("intent_card", "/api/v1/intent/card", "core",
     "plain sentence -> the right tool + a pre-filled form, or the exact question to ask",
     "what can you do help intent unclear ambiguous ask human which tool "
     "fiche remplir question que peux tu faire aide quelle outil "
     "nao entendi qual ferramenta pedir humano preencher formulario"),
    ("batch", "/api/v1/batch", "core",
     "one tool over N payloads in a single call",
     "batch bulk many items loop iterate whole file all rows at once "
     "process repeatedly par lots plusieurs tous en une fois"),
    ("recipe_invoice", "/api/v1/recipe/invoice", "numbers",
     "one call: line items + VAT -> exact invoice + amount words + due",
     "invoice bill facture prepare totals vat amount words due date "
     "préparer facture client note de frais nota fiscal"),
    ("recipe_invoice_due", "/api/v1/recipe/invoice-due", "numbers",
     "one call: invoice amounts + the real due date under jurisdiction",
     "invoice due date payment echeance facture net jurisdiction "
     "deadline statutory roll weekend bgb échéance délai paiement"),
    ("recipe_facts", "/api/v1/recipe/facts", "extract",
     "one call: messy text -> sorted money/percent/date/url inventory + total",
     "extract all numbers dates amounts urls emails from text inventory "
     "sum total summarize document report figures facts multi steps "
     "extraire tous les montants dates chiffres rapport inventaire "
     "extrair valores datas resumo documento"),
    ("recipe_schedule", "/api/v1/recipe/schedule", "dates",
     "one call: cron + start -> occurrences + ready ICS",
     "appointment calendar schedule meeting slots planifier rendez-vous "
     "agenda programação agendar"),
    ("recipe_provenance_report", "/api/v1/recipe/provenance-report", "extract",
     "one call: sniff true file type from magic bytes -> if PDF, read its "
     "producer/dates — provenance, never authorship",
     "file type identify magic bytes signature mime pdf provenance producer "
     "created modified metadata audit document header sniff type de fichier "
     "signature provenca tipo arquivo assinatura procedencia"),
    ("recipe_biblio_verify", "/api/v1/recipe/biblio-verify", "extract",
     "one call: raw bibliography -> parsed DOIs + syntax flags (existence "
     "never claimed)",
     "bibliography references doi parse verify existence check citation "
     "biblio références vérifier existence identifiant citação conferir"),
    ("text_decode", "/api/v1/text/decode", "text",
     "mojibake -> utf-8, only provable fixes",
     "encoding garbled mojibake cafÃ utf8 latin1 broken accents "
     "illisible encodage caracteres embaralhado"),
    ("text_mojibake", "/api/v1/text/mojibake", "text",
     "mojibake scan: families + needles, never repairs",
     "mojibake encoding accents utf8 cp1252 serao sera mangled "
     "caracteres embaralhado"),
    ("text_claimsweep", "/api/v1/text/claimsweep", "text",
     "opinion-marker sweep of copy, closed list, quote-exempt",
     "opinion marketing claim copywriting tone honesty quantifier "
     "honneterete avis marketing claim verite ton honnemente opiniao "
     "redacao"),
    ("num_human", "/api/v1/num/human", "numbers",
     "duration bytes roman ordinal shaped for humans",
     "how long humanize bytes size kb mb duration seconds format "
     "roman number ordinal duree taille octets tempo tamanho"),
    ("text_escape", "/api/v1/text/escape", "text",
     "one value escaped for html sql shell csv json url",
     "escape injection sanitize quote sql shell html csv url "
     "échapper echapper injection protege requete"),
    ("text_normalize", "/api/v1/text/normalize", "text",
     "unicode forms, accents, fullwidth, whitespace rules",
     "unicode normalize nfc nfd accents fullwidth match names dedupe "
     "equal look same acentos normalizar"),
    ("eth_address", "/api/v1/eth/address", "checks",
     "EIP-55 checksum + allowlist verdicts",
     "wallet address typo checksum ens send safe verify recipient "
     "allowlist adresse portefeuille destinataire"),
    ("eth_selector", "/api/v1/eth/selector", "identity",
     "signature -> 4-byte calldata selector",
     "calldata function selector abi signature encode four bytes "
     "selecteur fonction contrat"),
    ("eth_units", "/api/v1/eth/units", "numbers",
     "exact wei gwei ether conversions",
     "wei gwei ether decimals token amount units approve swap "
     "montant decimales"),
    ("eth_abi_encode", "/api/v1/eth/abi-encode", "identity",
     "types+values -> exact calldata",
     "calldata encode function contract call arguments solidity abi "
     "encoder appel contrat"),
    ("eth_abi_decode", "/api/v1/eth/abi-decode", "identity",
     "calldata -> readable values",
     "decode calldata inspect transaction signing blind review payload "
     "décoder transaction signature"),
    ("eth_eip712", "/api/v1/eth/eip712", "identity",
     "typed data -> EIP-712 0x1901 digest",
     "permit eip712 typed domain separator digest sign signature meta "
     "signature déléguée"),
    ("eth_receipt", "/api/v1/eth/receipt", "checks",
     "logs + expected effects -> match verdict",
     "receipt verify transfer log topic confirm amount sent worked "
     "reçu confirmation transfert"),
    ("money_baggage", "/api/v1/money/baggage", "numbers",
     "Date du vol = palier LOI (40×30×15 sous le siège GRATUIT depuis "
     "2027-10-23, RIEN avant — chaque compagnie décide); casier : la "
     "loi ne fixe AUCUNE taille; gabarits EN ARGUMENTS, jamais "
     "fetchus; PAR DIMENSION avec ROTATION (40×18×30 passe dans "
     "40×30×20); « cumul 100 cm / 7 kg » de la presse = affirmation "
     "TESTÉE (55+40+20=115), jamais règle",
     "cabin baggage carry on size 40x30x15 under seat underseat personal item "
     "hand luggage allowance does my bag fit suitcase sizer gauge "
     "rotation overhead new eu rule air passenger voyage sac "
     "bagage cabine dimensions franchie main valise sous le siège "
     "règle ue bagagem de mão malas de mão dimensões cabine "
     "regulamento eu bagagem franquia tamanho permitido"),
    ("csv_excel_damage", "/api/v1/csv/excel_damage", "repair",
     "Ce qu'Excel DÉTRUIT au double-clic, PRÉDIT avant : zéros de tête "
     "(02134→2134), mur des 15 chiffres (…1111→…1110), scient. "
     "(1E5→100000), dates forcées (SEPT2, MARCH1, « 3-4 » = 4 mars EN "
     "/ 3 avril EU — locale ARGUMENT, année par as_of), formes de "
     "formule (=-+@), pleine chasse; les trois interrupteurs Micro"
     "soft nommés; import colonne-Texte PRESCRIT; csv/fix répare, "
     "ici on PRÉDIT",
     "excel csv damage leading zeros scientific notation date "
     "conversion corrupted on open double click spreadsheet gene "
     "names postcode truncation digits import text columns "
     "dtype forecast predict before opening excel détruit zéros "
     "conversion date mise en forme import texte colonnes planilha "
     "csv excel zeros à esquerda notação científica corrupção ao "
     "abrir datas forçadas"),
    ("money_crossover", "/api/v1/money/crossover", "numbers",
     "Prix de reviens de DEUX tarifs (unitaire + fixe) : bascule en FRACTION EXACTE — les sept calculateurs publiés "
     "arrondissent le Δ fixe avant de diviser et se contredisent; "
     "jours NOMMÉS (mensuel ×12, jamais 30; journalier ×365/366 si "
     "fourni; « semaine » refusée); DOMINATION rendue « never »; km si "
     "conso FOURNIE; one-off en mois de payback, hors bascule",
     "energy tariff comparison break-even kWh standing charge unit "
     "rate which is cheaper crossover fixed plus variable saas seats "
     "per user monthly annual leap year ev charging cost per km domi "
     "nation breakeven tarif comparaison prix de reviens bascule kwh "
     "abonnement fixe mensuel journalier quelle consommation "
     "compensação tarifa qual mais barata ponto de equivalência kwh "
     "assinatura mensalidade taxa de adesão plano barato"),
    ("money_points", "/api/v1/money/points", "numbers",
     "Combien vaut un POINT : cpp = (prix cash - reste cash - "
     "rewards forgoes) / points x 100 en FRACTION EXACTE (1081/725 "
     "la ou la presse dit 1.49); voies triées cote a cote, egalites "
     "nommees, verdict contre FLOOR fourni, solde x cpp, retour "
     "effectif pts/$ x cpp; jamais de table embarquee",
     "points worth redeem redemption cents cpp award travel portal "
     "statement credit gift card balance value taxes earning rate "
     "return dollar vale resgate ponto saldo centimes vaut fracao "
     "voies"),
    ("csv_excel_display", "/api/v1/csv/excel_display", "repair",
     "Ce qu'Excel AFFICHE d'un STOCKÉ sous numFmt : la virgule trailing SCALE par mille (« $#,##0, » + 1 000 000 → "
     "$1,000 — attaque mesurée arXiv 2611.05806, six extracteurs "
     "python aveugles); table Microsoft rejouée (« #.0,, »→12.2, « "
     "(000) »→(012), « 0% »→50%); display demi-vers-le-large dit; "
     "locale en ARGUMENT (séparateurs = symboles); General/dates/"
     "couleurs refusés PAR NOM; prédiction d'import = autre route",
     "excel numfmt styles xlsx stored rendered diverge scale "
     "thousands trailing comma markitdown openpyxl pandas wrong "
     "budget cell shows saw shown extractor misled mise en forme affichée "
     "valeur stockée rendu format nombre affichage cellule styles "
     "xml visual formato número exibido célula render estilo de "
     "número valor estocado"),
    ("ship_dimweight", "/api/v1/ship/dimweight", "numbers",
     "Le poids VRAIMENT facture du colis : dimensions arrondies AU "
     "POUCE SUP. avant volume, volume ÷ diviseur (unité DECLAREE — "
     "piege mm÷139 x16,4 impossible), max(actual, dimensionnel), ceil "
     "au palier, plafond. rollo 35 lb vs amzprep 34,5 sur les MEMES "
     "pouces : la fraction 4800/139 tranche, chaque etape nommee; "
     "tables transporteurs EN ARGUMENTS (USPS 166→139, 12-juil-2026 "
     "= elles pourrissent)",
     "dimensional weight dim billed parcel box carrier divisor "
     "pound volumetric shipping cost surprise max fee girth "
     "poids facture colis dimensions volumetrique transporteur "
     "expedition livre pale palier plafond poids volumetrique colis "
     "cobrado cubagem caixa envio transportadora divisor faturamento"),
    ("json_coerce", "/api/v1/json/coerce", "repair",
     "Repare les ARGUMENTS d'un appel d'outil qu'un lecteur STRICT "
     "refuse : 8.0→8 (classe serde « invalid type: floating point "
     "2500.0, expected u64 », 11/11 tours mesurés), exposants et "
     "fractions vraies TELS QUELS, 'false' en chaine refusé PAR "
     "NOM (piege truthy), string→number si cast_strings=on seul, "
     "'007' JAMAIS (zeros de tete = payload), cles dupliquees "
     "refusees; notation d'origine CONSERVÉE a la sortie",
     "tool call arguments coerce cast serde u64 i64 whole float "
     "invalid type floating point expected strict parse call args "
     "truthy quoted false leading zeros notation "
     "arguments appel outil coercion arguments refuses "
     "argumentos chamada ferramenta coerção tipos estritos"),    ("money_bogo", "/api/v1/money/bogo", "numbers",
     "Le pourcentage que la CAISSE applique vraiment sous un panneau "
     "« BUY ONE GET ONE 50 % » : la remise porte sur le MOINCHER "
     "(règle publiée — 60+40 rend 80 sur 100 = 20 %, ni 25 ni 50), "
     "prix égaux = 25 % de la paire JAMAIS 50, l'impair se paie "
     "PLEIN (paires DONNÉES, jamais devinées), coupon EMPILE en "
     "produit de facteurs (25 puis 30 = 47,5, jamais 55); trace par "
     "paire, fraction exacte à côté de l'affichage",
     "bogo buy one get one second item cheaper pair effective checkout "
     "half off percent promo hoodies fine print real discount stack "
     "coupon bogo achète un obtiens le deuxième gratuit moins cher "
     "paire pourcentage réel caisse promo moitié prix empiler coupon "
     "note bogo compre um leve segundo grátis mais barato par "
     "porcentagem real caixa promoção metade preço cupom desconto "
     "verdadeiro"),
    ("agent_modelid", "/api/v1/agent/modelid", "code",
     "audit model ids against a pasted catalog — named verdicts, "
     "did-you-mean at a named distance, never swears the GET (V23)",
     "model id modelid litellm openrouter gateway prefix prefixe "
     "prefixo not found invalid identifier alias catalog annuaire "
     "catalogo erreur config agent nome modelo catalogo "
     "identificador inexistente errado vierge tiret underscore "
     "batch embedding"),
    ("agent_resultcliff", "/api/v1/agent/result-cliff", "code",
     "does THIS result survive inline in THIS harness — the crossing "
     "in its OWN unit, verdict+marker+json, every row dated and "
     "sourced",
     "cliff harness survives survive inline persist spilled cutoff frontier "
     "bionic rakazo maxresultsizechars tool_output_token_limit 50k onyx "
     "verbatim corta "
     "goose aaif maxtoolresponsesize tailonly last50 2000lines "
     "queue derniereslignes cauda ultimas "
     "tail last lines temp response notice saida arquivo lignes "
     "coupe seuil survit franchit frontiere resultat cortado cortou "
     "cortada truncado sobrevive "
     "cut break casse quebra survivant survivor parsable "
     "corte parseavel"),
    ("food_poultry", "/api/v1/food/poultry", "dates",
     "turkey thaw & roast window, USDA FSIS tables, ISO clock as "
     "argument — never wall clock, never invented numbers",
     "turkey poultry thaw defrost freezer fridge roast cook time "
     "window dinner bird when take out frozen thanksgiving dinde "
     "volaille congélateur congelateur cuisson four sortir heur "
     "decongelar assar peru janela hora congelado"),
    ("food_leftovers", "/api/v1/food/leftovers", "dates",
     "leftovers window, USDA FSIS: 2h gate, 3-4 days fridge, 2-6 "
     "months freezer (UNION of the two contradicting FSIS pages) — "
     "all times ARGUMENTS, never wall clock, never invented tables",
     "leftovers leftover reheating reheat gravy stuffing discard "
     "bin danger conservation rechauffer sobras geladeira "
     "esquentar keep garder rester consommer validade durar "
     "safe frigo"),
    # Bundle 73 (23-11) — le compte à rebours d'UN four. Tags neufs
    # passés à l'audit de possession : oven / countdown / preheat /
    # conflict / serve / minuterie / forno / assado / sequencia /
    # cronograma / temperatura étaient LIBRES; « schedule » (7
    # possesseurs), « roast » (poultry), « timing » (leftovers) et
    # « rest » (les deux recettes) ne sont PAS pris — pas de
    # co-quille, loi des voisins.
    ("food_ovenschedule", "/api/v1/food/ovenschedule", "dates",
     "un four, des plats, une heure de service : compte à rebours à "
     "l'envers, conflits de température nommés, jamais d'horloge "
     "murale — les timelines web ne vérifient rien de tout ça",
     "oven countdown preheat conflict serve four plan du four "
     "minuterie forno assado sequencia cronograma temperatura "
     "température"),
    ("kitchen_density", "/api/v1/kitchen/density", "numbers",
     "a cup of flour in grams, SOURCED not guessed — King Arthur "
     "published per-ingredient weights (flour 120 vs packed 142), exact "
     "fractions, wrong density refused by name",
     "cup to grams grammes tasse farine sucre densité poids ingrédient "
     "convert volume mass weight flour sugar honey butter density "
     "ingredient tbsp tsp measure baking cuillère once correspondance "
     "quantidade xicara copo farinha acucar densidade peso ingrediente "
     "medida colher grama conversao"),
    ("shop_gift_voucher", "/api/v1/shop/gift-voucher", "dates",
     "gift voucher clocks: IE five-year floor, deemed override, "
     "EUR1 refund floor, conflicts named; FR no statutory minimum",
     "gift voucher expired expiry expires validity dead card "
     "deemed five years refund balance one euro single use stack "
     "limit name lost stolen replacement durable irish ireland "
     "jd ccpc "
     "carte cadeau expire expiree perime perimee valide validite "
     "duree solde irlande geste commercial remboursee bon "
     "cartao presente vale venceu expirou validade duracao "
     "irlanda saldo"),
    ("shop_soldes_window", "/api/v1/shop/soldes-window", "dates",
     "sale windows dated from the 2019 arr\u00eate: advance clauses "
     "both seasons, seven annual derogations 2020-2026 verbatim, "
     "versioned annex, ouvr\u00e9 ambiguity named, foreign calendars "
     "refused",
     "soldes window arrete dates legal hiver ete debut fin "
     "ouverture cloture quand commencent prolongation derogation "
     "report semaines canicule mercredi premier deuxieme dernier "
     "france lorraine corse guadeloupe martinique guyane reunion "
     "mayotte saint pierre barthelemy moselle nice metz perpignan "
     "saldos epoca verao inverno franca sales sale france winter "
     "summer start january june official"),
    ("shop_soldes_be", "/api/v1/shop/soldes-be", "dates",
     "belgian sale windows dated from art. VI.25 CDE: the sunday "
     "clause both seasons, the one-month standstill enumerated not "
     "guessed, corona reports 2020-2021 carried verbatim, an "
     "overruled clause kept visible, france and luxembourg pointed "
     "to their own tables",
     "soldes belgique belgie solden opruiming schlussverkauf periode "
     "attente pre-soldes presoldes sperperiode hiver ete janvier "
     "juillet aout debut cloture clause dimanche report prolongation "
     "bruxelles brussel antwerpen belgium sales sale dates winter "
     "summer january august royal decree livre vi "
     "saldos belgica verao inverno epoca espera janeiro agosto"),
    ("shop_withdrawal", "/api/v1/shop/withdrawal", "dates",
     "withdrawal dated FR BE LU: one parcel, three grammars — "
     "Saturday advances FR/BE, SURVIVES LU, twelve months when info "
     "missing, exceptions as named classes",
     "withdrawal retraction retract withdraw withdraws revocation "
     "revoke change my mind online order cooling off "
     "fourteen days received parcel expiry advance holiday "
     "solded occasion distance online "
     "retractation retracter retracte retractes delai changer avis "
     "quatorze jours reception recu colis distance internet solde "
     "ligne commande change avis decision retracter "
     "occasion prorogation feries date limite loi "
     "retractation france "
     "retratacao retratacoes desistencia desisto desiste arrependimento "
     "francia prazo quatorze dias desistir "
     "lei francesa feriado fim de semana contagem "
     "encomenda recebida compra desistencia posso terça terca"),
    ("shop_soldes_lu", "/api/v1/shop/soldes-lu", "dates",
     "luxembourg sale windows dated BY ACT: the loi du 23-12-2016 "
     "hands both periods to a grand-ducal decree EVERY YEAR "
     "— zero formule; ten replayed acts 2018..2027, two "
     "rectifications of two kinds (weekday label 2018, the bound "
     "itself 2023), the 2021 chain: three acts, one dead; no waiting "
     "period unlike Belgium, never extrapolated past the last act",
     "soldes luxembourg lëtzebuerg winter summer sale sales "
     "date legale ouverture cloture "
     "reglement grand-ducal memorial "
     "hiver ete wanter "
     "saldos luxemburgo datas verao inverno "
     "luxemburger luxembourgish "
     "esch diekirch wiltz vianden groussherzogtum"),
    ("easter_computus", "/api/v1/date/easter-computus", "dates",
     "year + NAMED published computus -> Easter Sunday in both "
     "calendars over the bundle-135 JDN bridge; century offset read "
     "from the versioned table; pre-1583 refused by name",
     "easter computus pascha paschal orthodox western gregorian "
     "julian meeus butcher sunday golden number paques orthodoxe "
     "pascua ortodoxa"),
    ("maya_long_count", "/api/v1/date/long-count", "dates",
     "five places baktun.katun.tun.uinal.kin + NAMED closed "
     "correlation gmt-584283 only (Thompson 1950 Appendix II reduces 584,285 to 584,283; gmt-584285 is refused) -> days, JDN, both "
     "calendars over the bundle-135 bridge; 18-uinal carry refused "
     "by name; 2012 split auditable",
     "maya long count baktun katun tun uinal kin gmt lounsbury "
     "correlation constant mesoamerican doomsday epoch jdn maia "
     "calendrier contagem longa"),
)

TOOL_NAMES = tuple(t[0] for t in TABLE)
PATHS = {t[0]: t[1] for t in TABLE}
PACK_OF = {t[0]: t[2] for t in TABLE}


def tier(path):
    if payments.disabled():
        return "free"
    if path in payments.PRICES:
        return "paid " + payments.PRICE_LABELS[path]
    if path in payments.CAP_ROUTES:
        return "cap"
    return "free"


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canon(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"),
                   ensure_ascii=False).encode("utf-8")).hexdigest()


# R3-4: the two NAMED manifest byte bounds — a hard ceiling and the fold
# margin under it. A single spread number (previously a bare > 8800) is
# not a documented contract; these named bounds are.
MANIFEST_BYTE_CEILING = 10240   # hard portability ceiling (10 KiB)
MANIFEST_FOLD_BUDGET = 8800     # fold-to-dense margin (stays under ceiling)


def manifest_text(version):
    """One line per tool, sections per pack. The manifest has two NAMED
    byte bounds (R3-4): MANIFEST_BYTE_CEILING = 10240 (the hard portability
    ceiling a weak-model client can ingest) and MANIFEST_FOLD_BUDGET = 8800
    (the margin at which the render folds to dense prose so the ceiling is
    never approached). Dense prose while it fits, dense table when it does
    not — names+paths+tiers always, purposes via /route and /tools."""
    head = [
        # b104 elagage MESURE (consigne b103 « elague des l'annonce ») :
        # la ligne de TITRE et la ligne TIERS sont FUSIONNEES en une
        # seule, tout le contenu voyage — 217 lignes <218 avec
        # +agent_costdiff, octets <9 000 avec la NOTE dense resseree
        # a claim constant (les deux pointeurs de purpose vivent).
        # b111 elagage MESURE (+agent_tooloverlap, 52 octets a payer) :
        # tete « — » -> « - » (-2); « every POST carries » -> « POSTs
        # carry » (-7); « every 400 names » -> « 400s name » (-6) ;
        # « error IS the repair prompt » -> « error IS repair prompt »
        # (-4); « — » milieu -> «; » (-4); « from one » -> « from 1 »
        # (-3); label « detail: » COUPE — le chemin /tools/<name>.json
        # se nomme lui-meme (-8); « POST /api/v1/pipeline » ->
        # « /api/v1/pipeline » (-5, convention b107 : le verbe vit dans
        # le schema, le pointeur porte le chemin); « "task words" » ->
        # « "words" » (-5, la place est payee par le chemin lui-meme) ;
        # « -> sister moovicut.studio » -> « -> moovicut.studio » (-7,
        # « sister » se lit sur la landing et dans SKILL.md, le manifeste
        # porte le chemin). Mesure b111 : 207 lignes / 8 995 octets.
        "mechacut.studio %s %d transforms "
        "+ %d recipes. " %
        (version,
         sum(1 for e in TABLE if not e[0].startswith("recipe_")),
         sum(1 for e in TABLE if e[0].startswith("recipe_")))
        # b136_hermes elagage MESURE n°2 : « <32KB; » COUPE — le mot
        # tier « cap » vit sur chaque ligne plafonnee et LE NOMBRE se
        # dit dans la reponse du gate elle-meme (« (free <=32 KB) »,
        # message 413/402 maison) — argument reutilise mot pour mot
        # par b127 quand il a coupe « cap » de la tete.
        # b152 elagage MESURE (tete PAVEE, consigne b150 « le prochain
          # cycle paie sa tete ») : « keyless 30/min » COUPE — le mot
          # keyless vit dans les lignes PRICING/contract du listing long
          # (main.py:8843) et la cadence 30/min dans SKILL-MINI (ligne 69)
          # et le 429 NOMME a chaque depassement ; « x402 from 1 » COUPE —
          # chaque 402 porte SON prix a payer et le listing long calcule la
          # fourchette depuis payments.PRICES (precedent b127 « le prix se
          # dit dans la reponse »). Les 36 octets rendus paient kitchen
          # (151) + energy (152). Aucune coupe de claim : claims ailleurs. "
          # b127 elagage MESURE (+text_claimsweep, 45 octets a payer ;
          # marge relevee a 8 988, jamais de memoire) : « cap » et
          # « paid= » coupes — le plafond se dit dans le 413 nomme et
          # le tier « paid » vit sur CHAQUE ligne (claim constant,
          # consigne b102) ; « carry » et « IS » coupes (le sha256 se
          # lit en queue de chaque reponse, l'equation erreur=reparation
          # est le contrat 400 lui-meme) ; « /api/v1/recipes » coupe —
          # les recettes s'enumeraient PAR LEUR LIGNE dans [recipes],
          # seul /api/v1/pipeline vit ici, nulle part ailleurs ;
          # « shotlists/breakdowns » coupes — le trio survit dans
          # /elsewhere (json), les DEUX cartes agent et la landing ;
          # « moovicut.studio » reste, pin b0:154 honore.
          # b114 elagage MESURE (+json_bigint, 39 octets a payer; marge
          # annoncee 10) : les 13 EN-TETES DE PACK ne portent plus
          # chacun leur chemin — « [repair] /SKILL-repair.md » devient
          # « [repair] » et le POINTEUR GENERALISE « packs:
          # /SKILL-<pack>.md » vit une seule fois dans la tete (le
          # template nomme le pattern, precedent b112 « le chemin vit
          # DEJA ailleurs » dedoublonne). Mesure : -212 octets rendus,
          # +26 au pointeur, marge 10 -> ~160.
          + "packs: /SKILL-<pack>.md; "
          "line=free; "
          # PR#47 B6 (audit RED 8124467014, marge relevee MESUREE):
          # 35 octets payes sur la tete, aucune ligne ajoutee (le
          # compte de lignes du budget-test est invariant), 10 079 ->
          # 10 114 < 10 240 (126 octets restent pour l'elagage).
          "MCP: /mcp compact, /mcp/full flat; "
          "read /tools/<name>.json description and example before every call; "
          # b155 REMESURE : « plain line=free » REVIENT en tete. La coupe
          # b154 avait tort contre la doctrine b128 (« l'absence a son
          # operateur ») : dans le corps plie, le non-label des lignes
          # libres n'etait DIT nulle part — le listing long n'existe pas
          # pour l'agent qui ne lit qu'une ligne. Paye par les 13 titres
          # [pack] retires (reco 1, go Vince 29-11), pas par la prose.
          # b154 elagage MESURE (+fx_cross, 41 octets a payer ; marge etait 26) :
          # « plain line=free » COUPE — la convention se lit dans les lignes
          # PRICING du listing long (« free : %d endpoints, forever ») et
          # le tier vit sur chaque ligne plafonnee (claims constants,
          # consigne b102) ; « : /route?q= » coupe du drapeau de fold — le
          # /route vit dans DISCOVERY du listing long, SKILL.md et la page
          # elsewhere ; le drapeau « dense fold » reste, nomme lui-meme
          # (b125). MARGE FINALE MESUREE : 11 octets (8 989/9 000).
          
          # b153 elagage MESURE (+display_eei_eu, 37 octets a payer ;
          # marge etait 14) : « POSTs sha256 », « 400s name+expected » et « error=repair »
          # COUPES de la tete — les trois vivent MOT POUR MOT dans kit.howto.p3 de la
          # landing EN/FR/PT (« the response carries its sha256, the refusal carries field
          # + expected + example »), dans SKILL-MINI (lignes 31/49) et surtout DANS
          # CHAQUE REPONSE et CHAQUE 400 (le sha256 est en queue, field+expected+exemple
          # dans findings — precedent b127 « le sha256 se lit en queue de chaque reponse »).
          # « packs: » et « /api/v1/pipeline » RESTENT (pointeurs uniques, pin b114:339
          # pour l'un, consigne b127 pour l'autre). Aucune coupe de claim : claims ailleurs.
          # b105 elagage MESURE (consigne b104 « FR a 23 octets du
          # plafond : le lot suivant HUMAIN paie prose + elagage ») :
          # la ligne de POINTEURS « detail: » est FUSIONNEE dans la
          # ligne de tete — tout le contenu voyage, 217 lignes, le
          # +shop_soldes_be ne debranche rien.
          # b107 elagage MESURE (consigne 23h50 « CE LOT PAIE UN VRAI
          # ELAGUAGE ») : articles et qualificatifs de tete coupes a
          # claim constant (« free under 32KB » -> « free<32KB »,
          # « from call one » -> « from one », « the error » ->
          # « error », « ambiguous refusals » -> « refusals »),
          # « GET » retire de la ligne recipes (le find /route est
          # deja nu — convention maison), « pack install: » ->
          # « packs: », « (HTML) » coupe (le format n'a jamais routé
          # personne), ET LES LIGNES VIDES entre blocs de pack sont
          # SUPPRIMEES — 16 octets et 16 lignes rendus au budget,
          # chaque pack garde son en-tete. Mesure : 205 lignes /
          # 8 988 octets avec la ligne shop_withdrawal incluse.
          # b110 elagage MESURE (la ligne shop_soldes_lu paie ses
          # 46 octets) : le POINTEUR « packs: » est SUPPRIME — chaque
          # en-tete de pack rend son propre /SKILL-<pack>.md, le
          # contenu voyage; « named » coupe de la tete (adjectif,
          # les recettes sont nommees PAR LEUR LIGNE); « scene »
          # tombe de la classe not-here (« breakdowns » reste, classe
          # identique). Mesure LIVE 25-11 10h55 : 206 lignes /
          # 8 995 octets (splitlines — la méthode des cycles
          # précédents).
          # b112 elagage MESURE (+invoice_payment_due, 55 octets a
          # payer) : « deterministic » COUPE de la tete — adjectif,
          # consigne b107, la certification du meme nom est le
          # tracteur sha256 de fin + « POSTs carry sha256 » qui
          # vivent; le POINTEUR DU MILIEU « /tools/<name>.json | »
          # SUPPRIME — le chemin vit DEJA dans le tail dense-fold
          # (dédoublonnage, claim constant); « find: » coupe du
          # pointeur route (le /route?q= nu est la convention
          # maison depuis b107) et ses guillemets « "words" »
          # tombent; « folded to dense mode » devient « dense fold »
          # (le drapeau se nomme lui-meme, test_bundle0 synchronise)
          #; « storyboards, shot lists, breakdowns » en SLASHES.
          # Mesure b112 : 208 lignes / 8 99x octets — marge relevee
          # a l'annonce, jamais de memoire.
          # b161 elagage MESURE (+agent_toolcallboundary, 54 octets sur une
          # marge de 33) : « /api/v1/pipeline » COUPE de la tete — la porte
          # du pipeline est PORTEE par SKILL.md (ligne 30, `POST
          # /api/v1/pipeline {...}`) et README (ligne 351) ; le pipeline
          # n'est pas un outil de TABLE, sa porte n'est pas un claim de
          # surface. Et « plain » COUPE de « plain line=free » (adjectif,
          # precedent b107) — l'operateur free est le token « line=free »,
          # la convention b155 est intacte. Voisin « /api/v1/agent/proposals »
          # RESTE (pin b90 — le registre, lui, EST une porte de surface).
        # b136_hermes elagage MESURE (+2 lignes = 101 octets sur une
        # marge de 79) : trois coupes a claim constant. n°1 : le label
        # « proposals: » COUPE — le chemin /api/v1/agent/proposals se
        # nomme lui-meme (precedent b111 « detail: » ; le pin b90
        # teste LE CHEMIN, pas le label). n°3 : « storyboards-> »
        # COUPE, la POINTEUSE SOEUR « moovicut.studio » RESTE (pin
        # b0:154 honore — le manifeste porte la pointeuse pour les
        # bots qui ne jouent jamais /route) ; les MOTS du trio vivent
        # dans le rail elsewhere de /route, nomme dans la tete
        # elle-meme, et dans SKILL.md (« Not here — Moovicut ») —
        # deplaces, jamais coupes en claim (precedent b127). Avec la
        # coupe n°2 (« <32KB; », see above) : 31 octets rendus.
        # Mesure LIVE apres les trois coupes : 226 lignes / 8 991
        # octets (splitlines — methode des cycles precedents),
        # marge 9 avant 9 000 ; precedents de marge 5 (b110), 6
        # (b132), 12 (b127) — le lot suivant paie encore.
        # b150 TENTATIVE d'elagage du pointeur « /api/v1/agent/proposals »
        # — TUEE PAR SON GARDE (pin b90 : le manifest lui-meme doit le
        # porter; un agent machine qui ne lit pas SKILL.md doit voir la
        # porte d'entree du registre. Le budget etait suffisant sans :
        # 8 939 octets, marge 60. La tete reste intacte, doctrine « aucune
        # coupe de claim ». moovicut.studio reste aussi (pin b0:154).
        "/api/v1/agent/proposals; moovicut.studio",
        # b102 elagage MESURE (consigne b101 « le prochain outil
        # debranche le dense-fold ou elague une ligne de tete ») :
        # la ligne soeur est FUSIONNEE dans discovery, pas coupee —
        # 217 lignes <218, contenu preserve, budget octets suit.
    ]
    by_pack = {}
    for name, path, pack, purpose, _tags in TABLE:
        by_pack.setdefault(pack, []).append((name, path, purpose))

    def render(with_purpose, note):
        ls = list(head)
        if note:
            ls.append(note)
        for pack in PACKS:
            if pack not in by_pack:
                continue
            # b155 STRUCTUREL GO Vince 29-11 (« voie B ») : dans le corps
            # PLIE, les 13 titres [pack] TOMBENT — ~110 octets rendus,
            # 3-4 cycles de respiration sans toucher au plafond 9 000 ni
            # aux pointeurs epingles. Rien n'est perdu que la porte ne
            # redise : le champ « pack » vit dans CHAQUE reponse /route,
            # les familles vivent dans /SKILL-<pack>.md (pointeur nomme
            # en tete, decision b114 honorce — le pointeur reste), et le
            # listing long garde ses titres (with_purpose intact).
            # Rollback = ce bloc, une fonction.
            if with_purpose:
                ls.append("[%s]" % pack)  # b114: le chemin vit dans le
            # template de tete « packs: /SKILL-<pack>.md » — 212 octets
            # rendus au budget, claim constant.
            for name, path, purpose in by_pack[pack]:
                t = tier(path).split()[0]
                # b133 GOUTTIERE MESUREE (classe b132 — « le contrat
                # des modeles faibles est le CONTENU des trois
                # colonnes, jamais leur separateur », pousse jusqu'a
                # l'etiquette) : la reserve de tete etait a 9 octets au
                # tip 136, aucune coupe de prose ne payait 2 lignes.
                # Le label « free » TOMBE des lignes ; cap/paid RESTENT
                # NOMMES sur la leur ; l'absence est DITE dans la tete
                # (« plain line=free », doctrine b128 « l'absence a son
                # operateur »). Les lectures sont SYNCHRONEES dans le
                # MEME commit (b110 soldes-lu, b114 json_bigint — lecon
                # b132 « la gouttiere est LUE »).
                # b132 elagage MESURE (+3 lignes = 155 octets sur une marge
                # de 6) : la GOUTTIERE double devient simple. Le contrat des
                # modeles faibles est le CONTENU des trois colonnes, jamais
                # leur separateur — precedent b110 (le drapeau se nomme
                # lui-meme) et b107 (les lignes vides rendues). Les deux
                # lectures qui testaient l'espace ont-syncronees avec.
                # fix/tier-endpoints (Vince 7811500941): free-all means
                # the machine surfaces stop labelling tiers — every line
                # is name + path (+ purpose when carried), nothing else.
                ls.append("%s %s %s" % (name, path, purpose)
                          if with_purpose else
                          "%s %s" % (name, path))
        return "\n".join(ls) + "\n"
    body = render(True, None)
    if len(body.encode()) > MANIFEST_FOLD_BUDGET:
        # b106 elagage MESURE (consigne b105 « le manifest a encore
        # 3 octets — la prochaine fusion de tete est a prevoir ») :
        # la ligne NOTE du dense-fold est FUSIONNEE dans la tete —
        # le drapeau « folded to dense mode » vit (test_bundle0 le
        # lit), les deux pointeurs de purpose vivent, 217 lignes.
        body = render(False, None)
        ls = body.split("\n")
        ls[0] += (" | dense fold")
        body = "\n".join(ls)
    # b160_hermes STRUCTUREL : la signature du fold passe en entete
    # HTTP X-Mechacut-Fold-Sha (main.agent_manifest) — le corps ne paie
    # plus ses 75 octets de preuve ; meme verif, transport meilleur.
    # Les pages SKILL/<tools> gardent leur ligne (pas de budget).
    return body


def tool_spec(name, mcp_schema):
    import copy
    import catalogue_examples
    row = next(t for t in TABLE if t[0] == name)
    schema = copy.deepcopy(mcp_schema)
    if isinstance(schema, dict) and isinstance(schema.get("description"), str):
        if payments.disabled():
            schema["description"] = schema["description"].replace(
                SCRUB_PAY_CLAIM, "")
        schema["description"] = catalogue_examples.agent_description(
            name, schema["description"])
    purpose = catalogue_examples.agent_description(name, row[3])
    out = {"tool": name, "path": row[1], "tier": tier(row[1]),
           "pack": row[2], "purpose": purpose, "schema": schema,
           "manifest": "GET /agent/manifest"}
    out["sha256"] = _canon(out)
    return out


PACK_NOTES = {
    "core": "the trio that came early: charts, reshaping, schema validation",
    "repair": "dirty data in, contract-clean data out",
    "code": "edits, diffs, paths, globs, env — the agent's workbench",
    "dates": "parse, timezones with DST, cron, ICS — no model math",
    "numbers": "exact numbers, units, money, amounts in words — for "
               "multi-step math never solve in one shot: POST "
               "{\"expr\": \"<op>\"} to /api/v1/math/calc one "
               "operation at a time and quote the value it returns",
    "web": "artifacts of the wire: keys and archives verified in memory, "
           "nothing extracted, nothing written",
    "time": "calendars of work: interval algebra and cron semantics — "
            "the clock is always an argument, never a surprise",
    "identity": "hashes, encodings, JWT, UUID, slugs, fingerprints",
    "checks": "closed-rule gates, named refusals — and the verdict trio: "
               "do payloads agree, does the draft cross a redline, do the "
               "cited refs exist in the source",
    "text": "counts, sorting, case, regex, chunking, markdown, scraping",
    "design": "deterministic palettes: one seed, forever",
    "extract": "Recall by construction: the scan cannot lose a fact, "
               "and selection is coverage arithmetic, not vibes.",
    "logic": "The model decides what to check; the grammar decides what it "
             "means — every rule emits a trace.",
}


def pack_markdown(pack, mcp_tools):
    if pack not in PACKS:
        return None
    by_name = {t["name"]: t for t in mcp_tools}
    lines = [
        "# Mechacut skill pack: %s" % pack,
        "",
        "%s. Stateless POST at mechacut.studio, no key, no account."
        % PACK_NOTES[pack],
        "Responses carry sha256; 400s carry field+expected.",
        ("All tools free, keyless." if payments.disabled() else
         "Tiers: free=keyless; cap=free under 32 KB then x402; paid=x402 per call."),
        "",
    ]
    for name, path, pk, purpose, _tags in TABLE:
        if pk != pack:
            continue
        sch = by_name.get(name, {})
        props = list(sch.get("inputSchema", {}).get("properties", {}))
        req = sch.get("inputSchema", {}).get("required", [])
        params = ", ".join(p + ("*" if p in req else "") for p in props)
        lines.append("## %s — POST %s  (%s)" % (name, path, tier(path)))
        lines.append("`{%s}` -> %s" % (params, purpose))
        lines.append("")
    lines.append("# sha256=%s" % _sha("\n".join(lines)))
    return "\n".join(lines) + "\n"


# ------------------------------------------------------- B0.8 task router
#
# Bundle 70 (2026-11-23) — T6, né du radar comme T5 est né de B003.
# La loi T5 (« un leurreur peut glisser UN mot, pas deux familles »)
# protégeait la grammaire fermée de /router/apply; /route restait
# monolingue EN alors que les mots FR/PT entraient dans PURPOSES et
# TAGS par v1.1.0. Résultat mesuré (docs/RADAR, scans 22h42→03h31,
# 3 OVERMATCH persistants) : le routeur prescrivait sur des mots de
# GRAMMAIRE seuls — matched ["moi","sur","les","de"],
# ["ne","pas","que","en"], ["pui","la","le","les"] — et une requête
# PT morte se voyait prescrire money_baggage sur ["de","40"].
# Mêmes classes de douleur documentées ailleurs : laya #1453
# (stopwords pt/es/fr/it partagés déplacent le routage), README
# llm-router-plugins (« a big model chosen for a one-word greeting
# because none is never reached »), autonomous-dev (« update the
# README » → IMPLEMENT), 9router #317 (keyword lists monolingues =
# faux positifs).
#
# DEUX règles fermées, aucune n'invente quoi que ce soit :
#  1. STOP × 3 langues, testée sur le token BRUT avant _stem — la
#     raison est une collision mesurée : _stem("mois") == "moi",
#     donc stopper la tige tuerait le vrai signal FR des dates avec
#     le pronom. Stopper la forme brute ne tue que la grammaire.
#     (Le token arrive déjà plié par le splitter : "après" -> "apr",
#     "très" -> "tr", "où" -> "o" — les variantes accentuées sont
#     couvertes sous leur forme réelle.)
#  2. CONF_FLOOR = 4, le plancher publié dans la réponse /route :
#     sous 4, AUCUN outil n'est listé — le serveur refuse par le nom
#     au lieu de prescrire du bruit. Le 4 n'est pas un nombre réglé
#     à la main sur le corpus : c'est le POIDS DU NOM. Un mot incidentel
#     vaut au plus 3 (tag) ou 2 (purpose) — jamais le plancher; un mot
#     qui EST le nom de l'outil (« chart », « csv », « batch ») vaut 4
#     et survit seul, parce que nommer n'est pas glisser. Les poids
#     4/3/2 restent INTACTS : ils portent la marge d'égalité de T5 dans
#     les intent cards (test_bundle21) et le golden intent_card_round —
#     les changer a été essayé et rejeté par le banc lui-même.

STOP_EN = frozenset("a an and do for from in into is it make my of on or "
                    "please that the this to turn with "
                    # b115 — le trou ANGLAIS pêché en vérifiant mes
                    # propres needles : STOP_FR/PT portaient pronoms et
                    # auxiliaires, STOP_EN non — « did I copy this IBAN
                    # right? a bounced wire costs 45 » (la phrase de la
                    # carte e3 elle-même, publiée sur la landing)
                    # routait text_diff à cause des mots de conversation
                    # « did »/« i » restés Vivants dans les tags de
                    # l'outil. I, me, did, does, was, were, are sont de
                    # la grammaire, pas du contenu — fermés ici, testés
                    # sur le token BRUT (leçon b70). « am » reste VOLONTAIREMENT
                    # hors liste : c'est le code ISO de l'Arménie, un
                    # signal de la table des jours fériés (classe b81 —
                    # un mot trop courant tuerait une requête honnête).
                    "i me did does was were are".split())

# Grammaire française fermée — pronoms, articles, prépositions,
# conjonctions, modaux. Volontairement ABSENTS (ce sont des signaux) :
# "est" (fuseau EST), "temps" (dates), "combien" (quantité),
# "mois" dérivé, "avant/apres" de crossover restent testés bruts.
STOP_FR = frozenset(
    "le la les un une des du de l au aux en dans sur sous chez vers "
    "avec sans pour par depuis avant apr apres et ou ni mais donc car "
    "si que qui quoi dont o quand comment ne pas rien personne jamais "
    "jusqu plus moins tres tr tout tous toute toutes autre autres "
    "mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs "
    "je tu il elle on nous vous ils elles me te moi toi se soi y "
    "ce cet cette ces "
    "peut peux peuvent veux veut vouloir voulais "
    "fais fait faire dis dit dire suis es etes etre avoir ont eu "
    "dois doivent ici".split())

# Grammaire portugaise fermée — mêmes familles de mots.
STOP_PT = frozenset(
    "o os as um uma uns umas de do da das dos dum em no na nos nas "
    "num numa por para sem sob sobre e ou mas porque quando como que "
    "quem qual quais nao sim tambem tamb ja meu minha meus minhas "
    "teu tua teus suas seu sua nossos nossas voce voces ele ela elas "
    "isto isso aquilo aqui ali se me te lhe vos muito "
    "esta estao estava foram ser sao tem tenho queria fazer faz ao".split())

STOP = STOP_EN | STOP_FR | STOP_PT

# T6 — le plancher de confiance publié dans la réponse /route.
CONF_FLOOR = 4

# AUTO-AUDIT (corpus LATAM, 26-nov-2026) — la découvrabilité des
# SCHÉMES NUS. « q=cnpj » répondait VIDE alors que validate_taxid
# connaît le CNPJ depuis toujours : le mot vivait aux TAGS (poids 3),
# sous le plancher — un mot seul ne nommait pas l'outil. Même trou
# pour cpf/siren/isbn. Or un nom de schéma EST le domaine de l'outil :
# « cnpj » querying « validate_taxid » a le même statut épistémique
# que « chart » querying « chart_from_data ». Les poids 4/3/2 restent
# INTACTS (T5, rejeté par le banc) : ce patch n'étend pas le poids, il
# étend la SURFACE DU NOM (nsegs) pour les outils dont le domaine est
# précisément la liste fermée des schémas qu'ils valident. Leçons
# rejouées : « iban » passait (dans le nom), « cas » plié « cas » ne
# heurte jamais « ça » plié « ca » — collision vérée avant patch, pas
# après.
SCHEME_NAMES = {
    # b137 — les requetes NOMMEES des segments campagne (entree-tax :
    # six mots qui ne routaient AUCUN outil ; §spatiale : shadow/tangent) —
    # un mot seul doit passer le plancher 4, donc il vit dans les SEGMENTS
    # de nom, pas seulement dans les tags.
    "geodesic_wgs84_inverse": "haversine wgs84 vincenty geodesic",
    "horizon_hidden_height": "horizon curvature refraction vanishing",
    "shadow_length_sun_elevation": "shadow sundial elevation",
    "validate_taxid": "cnpj cpf siren siret nif vat",
    "id_checkdigit": "isbn isbn10 isbn13 ean ean8 ean13 upca gtin "
                     "gtin14 issn isin cusip sedol aba lei orcid cas "
                     "boleto febraban verhoeff damm mrn sepa creditor",
    # b133 — meme classe (test_scheme_routing : « dont le domaine EST
    # la liste fermee des schemas qu'ils nomment ») : le computus
    # pascal PORTE ces deux noms publies (computus paschalis /
    # paschalion, page Date of Easter), et le compte long est defini
    # par la table closee de ses correlations nommees.
    "easter_computus": "paschal paschalion",
    "maya_long_count": "gmt lounsbury",
    # b145 — pack celeste : les mots-seuls du segment campagne (route
    # [] FR+EN lue a l'admission — « epoch/precess : 0 occurrence au
    # manifest ») ; les chiffres 1420/6EQUJ5 vivent dans tags/purpose,
    # jamais en mot-nombre nu (garde b81).
    "astro_precess_equatorial": "precess precession equinox",
    "units_freq_wavelength": "lambda hertz",
    "bigear_snr_decode": "snr printout",
    # b146 — pack verification : les mots-seuls des douleurs nommees
    # a l'admission (route q=doi NO_MATCH 6c05721d ; « xbrl fact
    # check » ne designait aucun outil ; « uint256 », « erc20
    # decimals » silencieux). « doi » vit AUSSI dans le nom — le
    # plancher des mots-seuls est passe par SCHEME_NAMES, doctrine
    # b137.
    "doi_name_equivalence": "doi",
    "xbrl_decimals_calc_consistency": "xbrl esef",
    "erc20_raw_units": "erc20 uint256",
    # b147 — suite integrite : « isbn » / « foia » ne designaient
    # aucun outil a l'admission (douleurs lues au registre L68/L69) ;
    # « doi » reste la propriete de la porte 146, cette sœur lui est
    # mariee via le record doikit — pas un mot-seul en trop ici.
    "refs_biblio_scan": "isbn issn arxiv bibliography",
    "foia_sheet_audit": "foia withheld",
}

# T7 — le pli d'écriture (bundle 95, douleur mesurée en prod le
# 23-nov-2026) : la requête est tokenisée en minuscules ASCII; sans
# pli, « barré » éclate en « barr » (le é est un séparateur), « légal »
# en « l »+« gal », et 84 mots de tags accentés + les tags à majuscules
# (RFC, CJEU, kWh…) ne répondent JAMAIS à leur propre spelling. Le pli
# est des deux côtés — requête ET table — sinon « impayé » plié ne
# matche plus le tag brut « impayé » : NFKD + retrait des combining
# marks (stdlib, fermé, idempotent) + les caractères latins que NFKD
# ne décompose PAS (œ æ ø đ ð ß et leurs doubles de casse — table
# close ci-dessous, testée) + minuscules. Mêmes octets d'entrée,
# mêmes octets de sortie, pour toujours.
_TRIT = str.maketrans({"œ": "oe", "æ": "ae", "ß": "ss", "ø": "o",
                       "đ": "d", "ð": "d",
                       "Œ": "oe", "Æ": "ae", "ẞ": "ss", "Ø": "o",
                       "Đ": "d", "Ð": "d"})


def _nw(w):
    """Normalized word: fold accents, transliterate the five NFKD
    holdouts, lowercase. Deterministic; idempotent by construction."""
    w = w.translate(_TRIT)
    return "".join(c for c in unicodedata.normalize("NFKD", w)
                   if not unicodedata.combining(c)).lower()


def _stem(w):
    """Tiny closed suffix-stripper: deterministic, no tables, no ML."""
    if len(w) > 5 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 4 and w.endswith("ed"):
        return w[:-2]
    if len(w) > 4 and w.endswith("es"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def route(query, top=5):
    toks, seen = [], set()
    # FORME FERMÉE b98 — « blague / joke / piada » est un NOM de
    # requête méta : mechacut ne produit AUCUNE blague, donc toute
    # requête qui le contient est un NO_MATCH juré, quels que soient
    # ses mots de contenu. Douleur pêchée CE cycle par mon propre
    # leurre de corpus : « blague sur les retours de Noël » ROUTAIT
    # (poids retour+noël > plancher T6 depuis l'extension FR b98) —
    # un leurre qui route = promesse fausse. La classe EN « tell me
    # a joke about X » (file n°7, ssh_fingerprint OVERMATCH) meurt
    # par la MÊME règle, en trois langues, sans verbes ni LM.
    joke = False
    # CLASSE b100 — veto de JURIDICTION NOMMÉE : un outil dont le NOM
    # déclare une juridiction (« _uk ») ne doit JAMAIS être routé par
    # une requête qui en nomme une AUTRE. Douleur OVERMATCH pêchée
    # AVANT push par mes propres leurres : « combien de temps garder
    # mes factures en France » et « as notas fiscais brasileiras
    # quanto tempo guardar » routaient money_keep_records_uk — une
    # promesse fausse (le module refuse la France et le Brésil PAR
    # NOM, mais le routeur, lui, avait déjà promis). Liste fermée,
    # zéro LM; la requête honnête passe par le token UK (« HMRC »,
    # « Royaume-Uni », « limited company ») et reste admise; sans
    # lui, elle meurt en NO_MATCH CONSIGNÉ à la file (la douleur
    # réelle FR est un futur outil, pas un prêt).
    FOREIGN = ("france", "francais", "francaise", "frances", "french",
               "brasil", "brasileira", "brasileiro", "alemanha",
               "germany", "deutschland", "espana", "espanha",
               "italia", "italy", "quebec")
    foreign = False
    # CLASSE b102 — veto IN-TABLE : /shop/gift-voucher answerne
    # IRLANDE et FRANCE (seules rejouées) — un pays HORS table nommé
    # SANS ancre de la table ne doit pas prescrire l'outil : le
    # module répondrait par un refus et le routeur aurait déjà promis
    # (la leçon b100 rejouée à l'envers). Irlande DU NORD = UK, pas
    # la République — l'ancre « irland* » voisine de « nord » est
    # annulée NOMMÉE, liste fermée, zéro LM. Le pronom anglais « us »
    # n'est PAS dans le vocabulaire : un mot trop courant tuerait
    # des requêtes honnêtes (faute b81 des tags-« 1 »). RACINES, pas
    # mots entiers — « irlandês », « française », « brasileria »
    # passent tous les filets (« brit* » attrape britain/british).
    V_OUT = ("brasil", "brazil", "usa", "united", "state", "etats",
             "unis", "america", "amerique", "england", "angleterre",
             "scotland", "ecoss", "australia", "australie", "japan",
             "japon", "china", "chine", "canada", "espan", "portug",
             "angola", "mozambic", "mexic", "russie", "russia",
             "brit", "german", "deutsch",
             # b108 — l'Allemagne nommée dans nos trois langues de
             # surface manquait au veto : la classe « ville nomme la
             # juridiction » (b102) avait son trou pays. Une RACINE
             # rend l'adjectif et le pays : « allemande », « Alemania »,
             # « Alemanha » — le trou « rétractation allemande » datait
             # la France sur une question d'Allemagne. « allemagne »
             # (le nom FR) ne partage pas la racine : il voyage avec —
             # comme l'adjectif français à deux L, « allemande » — il
             # ne partage AUCUNE racine avec « aleman » (a-l-l-e contre
             # a-l-e) : chaque graphie voyage par son nom.
             "aleman", "allemagne", "allemand",
             # villes ANGLAISES — « it expired in London » nomme la
             # juridiction sans le mot « UK » (pêché par mon propre
             # leurre b102 : London routait l'outil)
             "london", "londres", "belfast", "manchester", "york",
             "glasgow", "edinburgh", "cardiff")
    V_OUT_EXACT = {"uk", "gb", "wales"}
    V_IN_P = ("irland", "franc")  # france/francais/irish-irlandaise
    V_IN = {"ie", "fr", "irl", "eire", "dublin", "ccpc", "paris",
            "cork", "galway"}
    # CLASSE b103 — veto IN-TABLE pour /shop/soldes-window : la table
    # ne rejoue que l'arrêté FRANÇAIS du 27 mai 2019. Une requête qui
    # nomme un autre calendrier (Belgique, Luxembourg, Suisse,
    # Québec, UK, US, Portugal, Brésil…) ne doit PAS prescrire cet
    # outil : le module répondrait un refus 400 et le routeur aurait
    # déjà promis (leçon b100/b102 rejouée). RACINES + villes des
    # juridictions étrangères, liste close, zéro LM. « france » et
    # les territoires d'outre-mer N'ENTRENT PAS ici : ils sont la
    # table.
    V_SOLD_OUT = ("belg", "luxemb", "suiss", "quebe", "canad",
                  "ontario", "royaume", "united", "etats",
                  "angleterre", "england", "brit", "irlande",
                  "irlandais", "espag", "portug", "brasil",
                  "brazil", "bresil", "italia", "deutsch",
                  "german", "mexique", "maroc", "algerie",
                  "tunisie", "senegal", "montreal", "bruxell",
                  "genev", "zurich", "amsterdam", "berlin",
                  "madrid", "lisbon", "dublin")
    V_SOLD_EXACT = {"uk", "gb", "usa", "ie"}
    # CLASSE b109 — veto DROIT-FENÊTRE. Deux OVERMATCH pêchés par mon
    # propre radar (scans 06h13 et 07h44, suivis, jamais niés) :
    # « retour brésil 7 jours arrependimento prazo » routait
    # shop_return_deadline (score 6, retour+prazo) — la table ne
    # joue QUE les marchés publiés US/UK/FR; nommer le Brésil (ou
    # son droit : « arrependimento » = CDC art. 49, sept jours,
    # AUTRE horloge) ne doit rien prescrire. « withdrawal germany
    # online order deadline » routait shop_shipping_deadline (score
    # 4, le « deadline » de purpose) — sa table est USPS/UPS/FEDEX,
    # nommer l'Allemagne (ou tout territoire hors table) la tue.
    # Le module sait refuser par nom; c'est le ROUTEUR qu'on
    # dresse (leçon b100/b102/b103, même classe, deux tables neuves).
    # RACINES fermées; les pays DÉJÀ dans la table n'y entrent pas
    # (US/UK/FR vivent pour return-deadline, US seul pour shipping).
    V_RTN_OUT = ("brasil", "brazil", "brasileir", "arrepend",
                 "german", "deutsch", "aleman", "allemagne",
                 "allemand", "italia", "italie", "espag", "portug",
                 "angola", "mozambic", "japan", "japon", "china",
                 "chine", "korea", "coree", "bresil", "australie",
                 "australia", "mexic", "canad", "quebe", "ontario",
                 "russie", "russia", "maroc", "algerie", "tunisie",
                 "senegal", "suede", "norve", "belg", "luxemb",
                 "suiss", "irlande", "irlandais", "dublin",
                 "amsterdam", "berlin", "tokyo", "madrid", "lisbon",
                 "sydney", "montreal")
    # EXACTS : « india » ne peut pas être une RACINE — Indiana est
    # un État US et la table retour le joue ( Walmart retourne en
    # Indiana comme partout US ). Idem pour aucun mot de la liste
    # ci-dessus qui ne coupe un toponyme américain.
    V_RTN_EXACT = {"india"}
    # V_SHIP_OUT : la table shipping est US SEULE — les mots US n'y
    # entrent évidemment pas (tuer « ship to the United States by
    # Christmas » serait une régression d'honnête, leçon b81 des
    # mots trop courants rejouée à l'envers). Entrent : UK, FR et
    # tout le reste de V_RTN_OUT. PAS de villes FR/UK : « paris »
    # est aussi une ville du Texas, « london » aussi une ville de
    # l'Ontario — les mots ANGLAIS/FR « brit/england/france »
    # portent la juridiction sans ces pièges (leçon V_RTN_EXACT).
    V_SHIP_OUT = V_RTN_OUT + ("royaume", "england", "angleterre",
                              "scotland", "ecoss", "wales", "brit",
                              "uk", "france", "francais", "francaise",
                              "frances", "french")
    vrtout = vshipout = False
    # CLASSE b105 — la Belgique a SON outil (/shop/soldes-be) : les
    # mots belges tuent toujours la fenetre FR (vsoldes_out, rien ne
    # change pour elle) mais ne tuent plus l'outil BE; a l'envers,
    # nommer la France (vtabled) ou tout autre calendrier (vsoldes_out)
    # sans mot belge ne doit JAMAIS prescrire l'outil BE — le module
    # repondrait un 400 et le routeur aurait promis (lecon b100/102/103).
    # RACINES fermees, zero LM. « be » seul n'y entre pas : c'est un
    # verbe anglais, la lecon des stopwords b98.
    V_BE = ("belg", "bruxel", "brussel", "solden", "opruiming",
            "schlus")
    vforeign = vtabled = vnord = vsoldes_out = vbename = False
    viirish = vfr = False
    vlux = vbelg = False
    # CLASSE b150 — veto ANCRE-LEGACY (leçon b102/b109/b110 : chaque
    # table ne joue que chez elle). euro_legacy_convert answerne les
    # 19 monnaies PRE-euro IRREVOCABLEMENT fixes ; un requetant qui ne
    # nomme AUCUNE monnaie legacy et juste « euros » ne demande pas
    # une conversion historique (douleur radar b150 : « garantie a 40
    # euros » routait l'outil — le module aurait repondu FRF? DEM? et
    # le routeur aurait promis). RACINES + EXACTS fermes, zero LM ;
    # les mots trop courants (« monnaie », « devise ») restent hors
    # filet — lecon b81 des stopwords qui tuent les honnetes.
    V_LEGACY = ("legacy", "preeuro", "irrevoc", "drachm", "gulden",
                "escudo", "centavo", "tolar", "schilling", "xilin")
    V_LEGACY_EXACT = {"franc", "francs", "franchi", "lire", "lires",
                      "mark", "marks", "marcs", "guilder", "punt",
                      "ecu", "frf", "dem", "itl", "esp", "ptg", "nlg",
                      "ats", "fim", "grd", "iep", "bef", "cyp", "mtl",
                      "mtk", "skk", "sit", "hrk", "eek", "lvl", "ltl"}
    vlegacy = False
    for t in re.split(r"[^a-z0-9]+", _nw(query or "")):
        if t in ("blague", "blagues", "joke", "jokes", "piada",
                 "piadas"):
            joke = True
        if not t or t in STOP:
            continue
        # CLASSE b81 : un chiffre dans une requête est une DONNÉE,
        # jamais une intention — il ne vote pour aucune ligne. La
        # maladie des tags-« 1 »/« 50 » (dictée FR b78, 8-7 chez
        # csv_excel_display) est guérie à la SOURCE, pas phrase par
        # phrase. test_bundle81 la verrouille statiquement.
        if t.isdigit():
            continue
        if t in FOREIGN or _stem(t) in FOREIGN:
            foreign = True
        if t.startswith(V_OUT) or t in V_OUT_EXACT:
            vforeign = True
        # b109 — deux orthographes du Brésil manquaient aux deux
        # filets : « bresil » (FR) et « brazil » (EN) n'étaient pas
        # dans FOREIGN, « arrependimento » (le DROIT nommé, CDC 49)
        # ne tuait pas la ligne withdrawal. Racines fermées, chaque
        # graphie voyage par son nom (leçon b108 rejouée).
        if t.startswith(("bresil", "arrepend")) or t in ("brazil",):
            vforeign = True
        if t.startswith(V_RTN_OUT) or t in V_RTN_EXACT:
            vrtout = True
        if t.startswith(V_SHIP_OUT):
            vshipout = True
        if t.startswith(V_IN_P) or t in V_IN:
            vtabled = True
        if t.startswith(V_SOLD_OUT) or t in V_SOLD_EXACT:
            vsoldes_out = True
        if t.startswith(V_BE):
            vbename = True
        if t.startswith(V_LEGACY) or t in V_LEGACY_EXACT:
            vlegacy = True
        if t == "nord":
            vnord = True
        # b107 — la rétractation était la loi française seule : toute
        # juridiction NOMMÉE autre tuait la ligne. b108 — LU (L. 221-3/
        # L. 222-9) et BE (VI.47-VI.53 + C. civ. I.7) sont rejouées
        # AUSSI : un Luxembourg ou une Belgique nommés laissent vivre
        # la ligne (c'est LEURS grammaires qu'ils demandent); tout
        # autre pays nommé la tue toujours avant qu'elle ne promette.
        # Irlande entre par V_IN (gift-voucher) : elle a ICI son drapeau.
        if t.startswith(("irland",)) or t in ("ie", "irl", "eire",
                                              "dublin", "cork",
                                              "galway", "ccpc"):
            viirish = True
        if t.startswith("franc") or t in ("fr", "paris"):
            vfr = True
        if t.startswith(("luxemb", "lëtzebuerg")) or t in (
                "lux", "esch", "wiltz", "diekirch", "grevenmacher",
                "vianden", "clervaux", "grand-duche", "groussherzogtum"):
            vlux = True
        if t.startswith(("belg",)) or t in (
                "brussel", "bruxelles", "antwerpen", "antwerp", "gent",
                "ghent", "liege", "liège", "namur", "bruges", "brugge",
                "leuven", "louvain", "charleroi", "wallonie", "brabant"):
            vbelg = True
        st = _stem(t)
        # CLASSE b119 — les token D'UN CARACTERE NE SCORENT JAMAIS :
        # l'elision FR « n'existent » produisait le token « n » et un
        # leurre d'opinion atteignait CONF_FLOOR (4) chez
        # date_tz_ambiguity via purpose-word. Generalisation du piege
        # b81 des tags-« 1 » : une forme trop courte est un signal
        # vide, dans les deux sens de la table.
        if len(st) < 2:
            continue
        if st not in seen:
            seen.add(st)
            toks.append(st)
    if joke:
        return []
    voucher_ok = vtabled and not vnord
    scored = []
    for idx, (name, path, pack, purpose, tags) in enumerate(TABLE):
        if foreign and name.endswith("_uk"):
            continue
        if name == "shop_gift_voucher" and (vforeign or vnord) \
                and not voucher_ok:
            continue
        if name == "shop_soldes_window" and vsoldes_out:
            continue
        # CLASSE b109 — veto DROIT-FENÊTRE sur les deux tables
        # américaines (radar 06h13/07h44, pêchés, suivis, réparés).
        if name == "shop_return_deadline" and vrtout:
            continue
        if name == "shop_shipping_deadline" and vshipout:
            continue
        # CLASSE b152 — veto DROIT-FENÊTRE sur la table numérique de
        # série de dates (radar 22h31, pêché, suivi, réparé). Le même
        # leurre que b109 (« withdrawal germany online order
        # deadline ») avait glissé de shop_shipping_deadline (tué
        # b109) vers series_date_order (score 4, « order » du NOM +
        # « deadline »→date) : l'outil range une suite d'horodatages,
        # il ne répond JAMAIS à une action de droit étrangère. Un
        # pays HORS table nommé dans un contexte légal ne doit rien
        # prescrire — la suite de dates ne connaît aucune juridiction.
        if name == "series_date_order" and vforeign:
            continue
        if name == "shop_soldes_be" and (vsoldes_out or vtabled) \
                and not vbename:
            continue
        # b150 — sans une monnaie legacy nommee, l'outil ne promet rien.
        if name == "euro_legacy_convert" and not vlegacy:
            continue
        # CLASSE b110 — le Luxembourg a SON outil : destination des
        # refus NOMMÉS des deux sœurs (vetos b103/b105 tenus — le
        # relai promettait, voici la table). Un calendrier nommé SANS
        # mot luxembourgeois tue la ligne LU (le module répondrait un
        # 400 et le routeur aurait promis — leçon b100/b102) ;
        # « luxemburgo » vote par la MÊME racine « luxemb » du
        # drapeau vlux — la douleur PT pêchée par la sonde du lot
        # (« saldos luxemburgo datas » routait chart_from_data, le
        # stem « datas »→« data ») meurt guérie : la table LU score
        # saldos+luxemburgo+datas et repasse devant. Les mots belges
        # tuent LU, les mots LU tuent BE et window — chaque table ne
        # joue que chez elle, et « soldes 2027 » sans pays continue de
        # vivre pour les trois : c'est la demande qui les sépare, pas
        # le routeur qui devine.
        if name == "shop_soldes_lu" and (vsoldes_out or vtabled
                or vbename) and not vlux:
            continue
        # b110 LEÇON PÊCHÉE PAR MON PROPRE RADAR À LA FERMETURE : la
        # première table des tags portait « quand commencent » et les
        # mois (janvier|juin|juillet|x) — 6 points volés sur une
        # phrase SANS PAYS : « les soldes d'été 2027 débutent-ils le
        # 23 ou le 30 juin » (ligne b103 du radar, want window)
        # tombait TOP1_WRONG vers LU. La frontière jurée b105 ne vit
        # que si les mots COMMUNS ne surclasse aucune table : les
        # mois et les verbes d'ouverture restent chez window et be
        # (leurs tags n'ont jamais porté « quand commencent »); la
        # ligne LU ne garde que ses noms propres. Radar de fermeture
        # rejoué APRES la correction — c'est lui qui l'a trouvée,
        # jamais la batterie : l'outillage ment le moins sur son
        # propre travail (playbook §outillage).
        # b108 — LU et BE sont rejouées : nommées, elles laissent la
        # ligne VIVRE (le veto ne survit que pour les pays SANS table).
        # Un pays de V_SOLD_OUT qui n'est NI LU NI BE (Suisse, Québec,
        # Canada…) continue de tuer — pas de grammaire, pas de promesse.
        if name == "shop_withdrawal" and (
                vforeign or viirish or
                (vsoldes_out and not (vlux or vbelg))) \
                and not (vfr or vlux or vbelg):
            continue
        tail = path[len("/api/v1/"):]
        # nsegs STEMÉS comme les tags et le query — sinon un nom au
        # pluriel ne matche jamais JAMAIS son propre mot (bug pêché
        # par food_leftovers, bundle 71 : stem("leftovers") =
        # "leftover" != "leftovers").
        nsegs = set(filter(None, (_stem(_nw(x)) for x in name.split("_"))))
        nsegs |= set(filter(None, (_stem(_nw(x)) for x in
                                   re.split(r"[/_-]+", tail))))
        nsegs |= set(filter(None, (_stem(_nw(x)) for x in
                                   SCHEME_NAMES.get(name, "").split())))
        tagset = set(filter(None, (_stem(_nw(x)) for x in tags.split())))
        pwords = set(filter(None, (_stem(_nw(x)) for x in
                                   re.split(r"[^a-z0-9]+",
                                            purpose.lower()))))
        score, matched = 0, []
        for st in toks:
            if st in nsegs:
                w = 4
            elif st in tagset:
                w = 3
            elif st in pwords:
                w = 2
            else:
                w = 0
            if w:
                score += w
                matched.append(st)
        if score >= CONF_FLOOR:
            scored.append((-score, idx, name, path, pack, purpose,
                           score, matched))
    scored.sort()
    return [{"tool": n, "path": pth, "pack": k, "purpose": u,
             "tier": tier(pth), "score": s, "matched": m}
            for _n, _i, n, pth, k, u, s, m in scored[:top]]


# -------------------------------------------------------- B0.9 family rail
# Mechacut does data mechanics. Storyboards are the sister product's job:
# a bot that asks here for shots gets pointed at moovicut.studio, politely
# and deterministically — the tools array is untouched, the rail is added.
_STORY_WORDS = "storyboard storyboarding shot shots shotlist shotlists " \
               "scene scenes previz"
STORY_TERMS = frozenset(_stem(w) for w in _STORY_WORDS.split())


def elsewhere(query):
    """Sister-product pointer for media-shaped tasks: [] or one entry."""
    toks = set()
    for t in re.split(r"[^a-z0-9]+", _nw(query or "")):
        if t:
            toks.add(_stem(t))
    if toks & STORY_TERMS:
        return [{"product": "moovicut",
                 "url": "https://moovicut.studio",
                 "why": "storyboards, shot lists, scene breakdowns: "
                        "deterministic storyboarding lives next door"}]
    return []
