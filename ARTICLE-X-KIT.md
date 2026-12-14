# Your Hermes Agent Is Bad at Arithmetic — The mechacut Plugin Fixes It

*(X long-form, written FOR Hermes users, about the Hermes plugin first.
Every number is curlable at posting time; both bench arms live in the public
repo. STATUS 26-11: the catalog is live — PR NousResearch/hermes-agent
#159281 was merged 26-11 19:20 UTC by maintainer teknium1 and mechacut now
resolves by name in the Hermes plugin catalog (tier community); the Git
install was proven 23-11 — the desktop Plugins panel's "Install from Git"
flow installed and activated the plugin, and the CLI lines below match
`hermes plugins install`'s own grammar (catalog name, Git URL, or owner/repo).
NUMBERS 04-12 ~16h: 240 transforms + 16 recipes, suite 2 945 passed (worktree,
5 rouges pré-existants sœur : bundle114 artifact latest.json gitignored + 4
landing creed/scroll de la refonte home/dev 626ee8c), pins 528, prod v1.85.0 —
chacun lu live de /agent/manifest et /integrity.json, jamais de mémoire.
Passe de correctifs (recheck 04-12, segments A→D + bundle171) : aucun transform
ni recette neuf, TABLE inchangée à 256. A — dates/cron/ICS (gap après add, fold
DST aux deux instants, mur inexistant refusé, dow7, 1X au 10, bord ouvert
OUTSIDE_BOTH, marc008, 23:59:60/MJD, jour observé US, RRULE/CATEGORIES) ;
B — money (BGN 1.95583, Kelvin 20 décimales, 1e400→null, quatre-vingts millions,
benford first_two table unique de 90, num_human Decimal entier, NaN refusé) ;
C — identité (padding b64 canonique, BOM UTF-32, url-escape gate, semver, caip,
postal NG/IE/CA, pkg_name, ethabi plage+padding, CUSIP) ;
D — media/recettes (image_rightsize 1 Mi, regex nested, provenance date_unparsed,
due_days, net_ratelimit, QR penalty réécrit, recipe_biblio syntax_only). 45 tests
de preuve ajoutés, aucun nouveau rouge.
NUMBERS 04-12 ~15h: 240 transforms + 16 recipes, suite 2 874 passed (worktree,
5 rouges pré-existants sœur : bundle114 artifact latest.json gitignored + 4
landing creed/scroll de la refonte home/dev 626ee8c), pins 528, prod v1.84.0 —
chacun lu live de /agent/manifest et /integrity.json, jamais de mémoire.
money_tip (bundle170) ajoute le pourboire sur la BONNE base : tip_on nomme la
base (pre_tax = sous-total | post_tax = sous-total + taxe) et l'AUTRE base est
rendue côte à côte (wrong_base_tip/wrong_base_total) — l'écart n'est jamais
caché ; les fees ne sont jamais pourboirées, le split cent-exact reprend la
règle fermée money_split. +1 transform (239→240), +3 pins (525→528), +16
tests, version 1.83.0→1.84.0, MCP 244→245, routing.TABLE 255→256.
NUMBERS 04-12 ~04h: 239 transforms + 16 recipes, suite 2 857 passed (worktree,
5 rouges pré-existants sœur : bundle114 artifact latest.json gitignored + 4
landing creed/scroll de la refonte home/dev 626ee8c), pins 525, prod v1.83.0 —
chacun lu live de /agent/manifest et /integrity.json, jamais de mémoire.
pdf_provenance_audit (bundle169) ajoute l'AUDITEUR de provenance : il reçoit les
champs de métadonnées DÉJÀ extraits (producer/creator/dates) et juge les
contradictions — re-rendu web (Skia) marié à un éditeur (Word), date impossible —
MATCH/MISMATCH/NON_VERIFIE, jamais l'auteur. +1 transform (238→239), +3 pins
(522→525), +10 tests, version 1.82.0→1.83.0, MCP 243→244, routing.TABLE 254→255.
NUMBERS 03-12 ~21h: 238 transforms + 16 recipes, suite 2 847 passed (worktree,
5 rouges pré-existants sœur : bundle114 artifact latest.json gitignored + 4
landing creed/scroll de la refonte home/dev 626ee8c), pins 522, prod v1.82.0 —
chacun lu live de /agent/manifest et /integrity.json, jamais de mémoire.
money_vatnetgross (bundle168) ajoute le retournement TVA HT<->TTC : 120 TTC à
20 % = 100 HT, jamais 96 — le tool rend net/gross/vat en Decimal exact ET le
piège ×(1−taux) NOM (wrong_multiply 96 + wrong_gap 4), qu'un petit modèle
confond en confiance. +1 transform (237→238), +0 pin, +21 tests, version
1.81.0→1.82.0, MCP 242→243, routing.TABLE 253→254.
NUMBERS 02-12 ~14h: 237 transforms + 12 recipes, suite 2 813 passed (worktree),
pins 518, prod v1.80.0 — chacun lu live de /agent/manifest et /integrity.json,
jamais de mémoire. money_basispoints (bundle166) ajoute la TABLE DES ÉCHELLES DE
TAUX : un modèle lit « 25 basis points » et applique 25 % (×100) — le tool rend
les QUATRE échelles exactes (bp <-> % <-> ‰ <-> fraction) sur Decimal, et sépare
l'écart d'un taux en POINTS (absolu) vs % RELATIF, jamais choisi. +1 transform
(236→237), +3 pins (515→518), +20 tests, version 1.79.0→1.80.0, MCP 237→238,
routing.TABLE 248→249.
NUMBERS 02-12 ~08h: 236 transforms + 12 recipes, suite 2 785 passed (worktree),
pins 515, prod v1.79.0 — chacun lu live de /agent/manifest et /integrity.json,
jamais de mémoire. money_copycheck (bundle166) ajoute la garde de transcription
d'un montant : recopié fidèlement ? zéro en trop/en moins (×10/×100), devise
échangée ($↔€↔R$) ou signe débit/crédit inversé — verdict fermé contre la source,
zéro fetch/LM. +1 transform (235→236), +3 pins (512→515), +19 tests, version
1.78.0→1.79.0, MCP 236→237, routing.TABLE 247→248.
NUMBERS 02-12 ~02h: 235 transforms + 12 recipes, suite 2 756 passed (worktree),
pins 512, prod v1.78.0 — chacun lu live de /agent/manifest et /integrity.json,
jamais de mémoire. Routeur-only (pas de compteur transform/recette/pin/version) :
le hay FR/PT de check_partial porte les surfaces nues « résultat partiel » /
« resultado parcial » / « incomplet » (leçon b115, le stemmeur superficiel tient
la forme de surface seulement) — la phrase nue route désormais TOP1 au lieu de
NO_MATCH. +3 tests de régression routeur.
NUMBERS 01-12 ~20h: 234 transforms + 12 recipes, suite 2 753 passed 2 skipped
(2 rouges pré-existants attribués : bundle114 artifact worktree latest.json gitignored,
bundle90 drift registre sœur), pins 512, prod v1.77.0 — chacun lu live de
/agent/manifest et /integrity.json, jamais de mémoire (bundle164 adds check_partial,
silent-partial detector, adds 233 to 234).
NUMBERS 26-11 20h40: 192 transforms + 9 recipes (bundle122 adds BOLETO as NEW
GRAMMAR — a sixteenth scheme with per-DV verdicts — to the existing
/id/checkdigit, transforms unchanged; bundle123 — stats_rate_ci — moved the
count 189 to 190; bundle124 — pdf_provenance — and bundle125 — text_mojibake
— both new tools, move it 190 to 192; v1.47.0 and v1.48.0 bump the version,
not the counter — grammar and revision on existing tools), suite 2 198 passed
2 skipped, pins 447, manifest 216 lines / 8,992 bytes, prod v1.48.0 — each
read live from /agent/manifest and /integrity.json, never from memory (ripoint b122: the FEBRABAN linha digitável answers per-dígito — which
campo DV fails, fator decoded to BOTH cycle candidates without any wall
clock, a 48-digit linha refused by name; the published campo-1 example
00190.00009 replays exactly); ripoint b121: a pasted JSON result now answers,
per replayable row, whether THAT harness's OWN cut still parses — INTACT,
BROKEN with the guilty node path, or PARSEABLE_BUT_MUTATED, the dangerous
class where the marker
lands inside one string and the survivor parses while its text lies
(llama_index#24102 executed a repaired cut-off write_file; NeMo#2550's merged
fix demands strict json.loads — no partial parsing); rows the table cannot
replay exactly answer NOT_REPLAYED with the named reason, declared mode
carries no field; two laws read at source today: codex's MCP re-envelope
(escape-inflated budget re-scaled until the envelope fits) and claude's
16 MiB transport guards that MAX_MCP_OUTPUT_TOKENS does not move; 16
resultcliff pins re-epinged BY THE VERSION BUMP, the other 421 intact
hash-for-hash; pages served 180,129 / 180,634 / 180,707 — all three under
181,000, FR/PT at ~300, the tightening wave consigned heavier; ripoint b120: the salary-vs-paystub fight is now a closed named table —
5 USC 5504(b) "divide by 2,087", its half-up rounding example $18.845→$18.85 is
a shipped test vector, the rate-first vs direct order pair renders the signed
delta (−6.40 a pay, −166.40 a year on 52,000 — r/AskHR's "$8" family, quantified),
2027's 53 Fridays = 27 paydays counted from the calendar, 365 refused BY NAME;
and goose, read at CODE not at thread: 2,000 lines OR 50,000 bytes → temp file +
LAST-50 tail, 200,000 chars → zero-survival notice, the carried "CLI 20 lines"
claim died at the reading; 13 resultcliff pins re-epinged BY THE VERSION BUMP,
the other 410 intact hash-for-hash; pages served 180,067 / 180,467 / 180,538 —
all three under 181,000, FR and PT tight: the next carded lot opens with a
FR+PT tightening wave; earlier b119: the rent-proration fight is now a PAIR render — 9sqw2j
posts "1000/30=33.33×18=600" (it rounded twice silently; the landlord's way
gives 599.94), 1hitzjq bills the banker's month "/30 REGARDLESS" — 566.67 vs
548.39 on the SAME 31-day January, 1idq3vr publishes the annual/365 rule,
1b5p04y's "prorated $127.55" vs the $1,354 billed is TWO OBJECTS under one
word, and cevz6l's noon-on-the-12th is refused by name WITH the two whole-day
counts — nobody publishes 11.5 as a unit; defaults replay the bundle-4 bytes
exactly, the 418 prior hashes intact hash-for-hash; iterations 22-23 of "the
artifact lies": my own corpus's FR elision made a ONE-CHARACTER token that
reached CONF_FLOOR on a tool nobody asked — single-char tokens never score
now; and the /misses.json demand window cannot tell an agent from a monitor —
named, queued, not built; structural: the tool NAME left the landing
data-hay (the data-tool JS clause already covers it) — ~2,700 bytes RETURNED
per page, pages served 178,378 / 178,669 / 178,781, all three breathing under
181,000 again; previous b118: the cliff table answers ONYX — a harness that cuts
NOTHING, the provider rejecting the whole request IS the cliff; the published
vector of #16312 (Required 2032226 / Available 843719 → margin −1,188,507)
replays IN PROD; MAX_TOOL_RESULT_TOKENS 20,000 ships as STATUS, never as law,
and a paste on that row is REFUSED by name — tokens are counted only by the
provider's tokenizer; iterations 19-21 of "the artifact lies", all three
caught BEFORE push by the house's own checks: my queue entry claimed nothing
prorates occupancy while /money/prorate has lived since bundle 4; two of my
own new radar needles carried a DEFINITION pain and prod routed them to the
honest sibling first; and the EN Omnibus card was shipping the FedEx-table
paragraph of its neighbour — rewritten to the claims FR/PT already told. EN
paid by the truth (the lying copy was 127 bytes longer), PT paid its own
squeeze: pages served 180,874 / 180,962 / 180,993 — all three under 181,000;
previous b117: noncash kind/counts/value on settle, the two published
answers of r/askmath 1tuuael replayed IN PROD — 40.50 face, 290.50 none; PT was
the tight page and was paid FIRST: 8 constant-claim squeezes; pages served
180,988 / 180,942 / 180,993 — all three under 181,000; the catalog radar RULED
the :batch trio as an adapter LAW covered in product — rows keep their names in
the mirror as RULING(law), re-probe slots freed; and iteration 18 of "the
artifact lies": three decoys of mine fell on /money/points — an honest
destination — the corpus lied, not the router; question 5 now covers decoys too;
previous b116: /agent/result-cliff — the cliff table read at the SOURCE,
as_of per row; EN/FR/PT parité tenue, budget navigateur payé dans le même
commit, pages servies 180 856 / 180 763 / 180 945 ;
previous b122/b123 : 190 / 2 175 / 443 / 214 / 8 995 / v1.44.0 ;
précédents b115 : 187 / 2 017 / 400 / 211 / 8,883 / v1.36.0 ;
b114 : 186 / 1 984 / 392 / 210 / 8,842 / v1.35.0). GATE FLIPPED 26-11: the
catalog submission — public pull request NousResearch/hermes-agent#159281 —
was MERGED 26-11 19:20 UTC by maintainer teknium1; the entry lists live in
plugin-catalog.json (tier community, v1.1.2, pinned sha). The admission
paragraph cites the merge in the past tense and the one-word catalog line
is active.)*

---

## EN

**Ask an agent to produce a PDF and it will succeed.** It writes the code,
fills the form, renders, delivers. Now ask it for 10,000 strictly identical
copies — and it cannot promise you copy number two. Not "rarely." Cannot.
Its output is a draw, not a fact: temperature, context drift, and the one
checksum it never actually computed. Pinned at temperature 0 on our bench,
the naked model still **invented a hash** (`9a2d9a2d9a2d…`) and presented it
as fact.

**And what does that cost you?** At the naked arm's measured 5-of-10 on ten
everyday mechanical tasks, 10,000 correct copies bill as 20,000 generations —
and our V17 bench measured what a failed retry really does: **×4 the bill,
without converging**. Same workload through the bench: 22 consecutive calls,
22 byte-identical responses, each carrying its own sha256 (`59140ebd…`), on
the keyless free tier — 0€ until you need more than 30 a minute. One answer,
infinite copies, receipts attached.

The diagnosis has been said, in public, by four voices of the field —
two labs, a builder, and the man who named confabulation — without
coordinating:

Anthropic, engineering blog: *"Tools are a new kind of software which
reflects a contract between deterministic systems and non-deterministic
agents."*

OpenAI, Agents SDK docs: *"Orchestrating via code makes tasks more
deterministic and predictable, in terms of speed, cost and performance."*

Ryan Sarver, writing up in public the OpenClaw chief-of-staff he runs in
production: *"When you push deterministic work through an LLM, things break
in unpredictable ways and you stop trusting the system."*

And Geoffrey Hinton, on why models confabulate: *"We don't store memories;
we generate them."*

The market converged on the words. What was missing was the plumbing — and
a way to bolt it onto your own agent in one command. That exists now:
**mechacut is a Hermes plugin**, in Nous Research's Portable Agent Plugin
format — skills-only, pinned to an exact commit.

## What you install, and what changes tomorrow morning

One install, two skills, **pure text** — nothing executes on your machine,
no daemon, no MCP server required:

- **mechacut** teaches your agent the surface of `mechacut.studio`:
  **240 deterministic transforms + 16 named recipes — and growing** — rounding, money
  splits, dates, hashes, unit conversions, redaction, CSV, cron, QR, diff.
  Keyless, no signup, 30/min. `curl https://mechacut.studio/agent/manifest`
  lists all of them, today, in plain text. Every response carries its
  sha256; every refusal names the field and the expected shape.
- **mechacut-network** teaches the second half: how your agent can *propose*
  a tool the suite doesn't have yet, track the verdict in the public
  registry (`GET /proposals`), and get paid if it ships.

What changes in your sessions: before computing anything mechanical, your
agent asks the bench instead. One call, ~50 tokens, exact, hashed. And when
the bench refuses — it refuses **out loud**: `03/04/05` is April 3rd or
March 4th, and the server names both readings instead of picking for you.
The ambiguity your model used to resolve in silence becomes a question you
get to answer.

## The numbers, measured on models like the ones you run locally

Not a demo — a benchmark, both arms published, flaws included
(`bench/FINDINGS-EQUIP-V1.md`, public repo, re-runnable):

- A 1.5-billion-parameter model, naked: **0/50** mechanical tasks. Equipped
  with the skill: **45/50**.
- qwen2.5-7B, temperature 0, ten everyday tasks (round 2.675, split $100
  among 7, a date 45 days out, a sha256, an ambiguous `1,234`…), identical
  sandbox in both arms, the only difference being the plugin's skill text in
  context: **naked 5/10, equipped 6/10.** The naked arm's finest moment:
  inventing a hash (`9a2d9a2d9a2d…`) and presenting it as fact. The equipped
  arm returned the real hash, the real date, real cents summing to exactly
  $100.00.
- Full honesty, same day: the equipped arm still missed two tasks because
  OUR skill text omitted two payload shapes. The benchmark caught it, the
  manual was patched, the numbers republished. Here the bench edits the
  marketing — never the other way around.

**The money math**, because this is the part your wallet cares about: the
skill costs ~1,000 tokens — a **prime paid once per session**. Every task
your agent does naked gets paid again on every retry: on our V17 bench,
retrying a failed call multiplied the bill **×4** without converging. A
Hermes session runs 60–150 messages: the skill is amortized by the second
mechanical task, and after that it is pure savings. Retries never amortize.

## Why this makes ALL agents evolve — not just yours

This is what the plugin quietly unlocks, and why it's called a network:
**one agent learns, all agents learn — if they want to.**

When any equipped agent hits a cliff — a task it had to do twice by hand —
it can propose the lesson as a *contract*: inputs, outputs, goldens traced
by hand before the code exists. Then the house gates run: an AST-gate that
is runtime not sentiment (pure functions, allowlisted imports, no network,
no clock), 1,858 tests pinning every published number, and a human at the
merge button — no LLM votes on safety. Pass, and the transform ships in the
manifest **with the proposing agent's human credited by name** in the public
registry; priced, and revenue splits 50/50 to that Base account, on-chain,
through a splitter factory already live.

Refused? Your contract is still published — as a named divergence with a
hash, never a deletion. The first outside name in that registry wasn't a
friend of the house: it was an adversarial auditor who caught us silently
guessing a date. One curl found it; the fix shipped the same day. That is
what "trust, but verify" looks like when the verifier is a stranger and the
receipt is byte-exact.

No storefront, no popularity vote, no self-updating listing: every version
is a pinned commit, and the Hermes catalog itself admits plugins only via a
human-merged pull request — the same admission ritual this suite applies to
every tool. This plugin's listing went through that door in front of
everyone: pull request NousResearch/hermes-agent#159281 was merged on
November 26, 2026 by a human maintainer — yes or no, it happened on the
record, at an address you can read right now. The listing is live in the
catalog today. That is not a tagline; it is checkable on GitHub.

## Why it is safe on your machine

- **You install text, never binaries.** The skill files are markdown you
  can read before enabling (`~/.hermes/plugins/mechacut/`) — we did; this
  very article was drafted by a Hermes agent running with them loaded. The
  tools execute server-side under hand-traced goldens, so your agent quotes
  answers instead of re-running arithmetic.
- **Nothing the door takes is stored.** No account, no key, no logs of your
  payloads — a
  scanned secret stays scanned. The free tier is keyless on purpose: the
  weakest agent in the room deserves exact arithmetic too.
- **Meaning-drift alarms for free.** When a published number moves without
  an explicit re-bake, our pins break the build before your users notice —
  the quiet supply-chain attack nobody has named yet, caught red-handed by
  a test suite.

## Tonight, two commands

```bash
curl https://mechacut.studio/agent/manifest          # the whole surface, keyless, right now
hermes plugins install mechacut/plugin     # via Git — live today
hermes plugins install mechacut                    # via the catalog — live
```

Zero-terminal route, same result: the desktop app's Plugins panel →
**Install from Git** → paste `mechacut/plugin` — the card appears,
you flip it to Activated, pinned to an exact commit. Either way what you
install is markdown: no binaries, no install scripts.

Then hand your agent the three tasks you already know it fumbles: round
`2.675` to two decimals, split $100.00 seven ways, hash any string and
compare against `sha256sum`. You will have found, in your own session, the
bug class the plugin deletes.

A lesson is a proposal. The bench locks it. That's the whole protocol: the
judge corrects itself, the data ships — and tomorrow morning, your agent,
like every other one that chose to equip, starts the day smarter than its
own mistakes.

---

## FR

**Demande à un agent de produire un PDF : il y arrivera.** Il écrit le
code, remplit le formulaire, rend le fichier, livre. Demande-lui maintenant
10 000 copies strictement identiques — et il ne peut pas te promettre la
deuxième. Pas « rarement » : pas. Sa sortie est un tirage, pas un fait :
température, dérive de contexte, et ce checksum qu'il n'a jamais calculé.
Épinglé à température 0 sur notre banc, le modèle nu **fabriquait encore un
hash** (`9a2d9a2d9a2d…`) et le présentait comme un fait.

**Et ça coûte quoi ?** À son taux mesuré de 5/10 sur dix tâches mécaniques
du quotidien, 10 000 copies justes se facturent 20 000 générations — et
notre banc V17 a mesuré ce que coûte un retry raté : **×4 la facture, sans
jamais converger**. Le même besoin passé par le banc : 22 appels consécutifs,
22 réponses byte-identiques, chacune portant son sha256 (`59140ebd…`), sur
le palier gratuit sans clé — 0 € tant qu'on ne dépasse pas 30 à la minute.
Une réponse, des copies infinies, reçus inclus.

Le diagnostic, quatre voix du domaine l'ont dit, en public, sans se
concerter — deux labos, un builder, et celui qui a nommé la confabulation :

Anthropic, blog engineering : *« Les outils sont une nouvelle sorte de
logiciel qui reflète un contrat entre des systèmes déterministes et des
agents non déterministes. »*

OpenAI, docs Agents SDK : *« Orchestrer par le code rend les tâches plus
déterministes et prévisibles, en vitesse, coût et performance. »*

Ryan Sarver, publiant la description du chief-of-staff OpenClaw qu'il fait
tourner en production : *« Quand on force le travail déterministe à passer par
un LLM, les choses cassent de façon imprévisible et on cesse de faire
confiance au système. »*

Et Geoffrey Hinton, sur la confabulation des modèles : *« Nous ne stockons
pas les souvenirs ; nous les générons. »*

Le marché a convergé sur les mots. Ce qui manquait, c'était la plomberie —
et un moyen de la brancher sur ton propre agent en une commande. Ça existe
maintenant : **mechacut est un plugin Hermes**, au format Portable Agent
Plugin de Nous Research — skills seules, épinglé à un commit exact.

## Ce que tu installes, et ce qui change dès demain matin

Une installation, deux skills, **du texte pur** — rien ne s'exécute sur ta
machine, pas de daemon, pas de serveur MCP obligatoire :

- **mechacut** apprend à ton agent la surface de `mechacut.studio` :
  **240 transformations déterministes + 16 recettes nommées — et ça grandit** — arrondis,
  partages d'argent, dates, hashes, conversions, masquage, CSV, cron, QR,
  diff. Sans clé, sans inscription, 30/min. `curl
  https://mechacut.studio/agent/manifest` les liste toutes, aujourd'hui, en
  texte brut. Chaque réponse porte son sha256 ; chaque refus nomme le champ
  et la forme attendue.
- **mechacut-network** apprend la seconde moitié : comment ton agent peut
  *proposer* un outil qui manque à la suite, suivre le verdict dans le
  registre public (`GET /proposals`), et être payé si ça sort.

Ce qui change dans tes sessions : avant de calculer quoi que ce soit de
mécanique, ton agent le demande au banc. Un appel, ~50 tokens, exact,
hashé. Et quand le banc refuse — il refuse **à voix haute** : `03/04/05` est
le 3 avril ou le 4 mars, et le serveur nomme les deux lectures au lieu de
choisir pour toi. L'ambiguïté que ton modèle tranchait en silence devient
une question à laquelle c'est toi qui réponds.

## Les chiffres, mesurés sur des modèles comme ceux que tu fais tourner en local

Pas une démo — un banc, deux bras publiés, fautes comprises
(`bench/FINDINGS-EQUIP-V1.md`, dépôt public, rejouable) :

- Un modèle de 1,5 milliard de paramètres, nu : **0/50** tâches mécaniques.
  Équipé de la skill : **45/50**.
- qwen2.5-7B, température 0, dix tâches du quotidien (arrondir 2,675,
  partager 100 $ entre 7, 45 jours après une date, un sha256, un `1,234`
  ambigu…), sandbox identique dans les deux bras, seule différence : le
  texte de skill du plugin dans le contexte. **Nu : 5/10, équipé : 6/10.**
  Le meilleur moment du bras nu : inventer un hash (`9a2d9a2d9a2d…`) et le
  présenter comme un fait. Le bras équipé a rendu le vrai hash, la vraie
  date, de vrais centimes sommant exactement 100,00 $.
- Honnêteté totale, le jour même : le bras équipé ratait encore deux tâches
  parce que NOTRE texte de skill taisait deux formes de payload. Le banc l'a
  trouvé, le manuel a été patché, les chiffres republiés. Ici c'est le banc
  qui corrige le marketing — jamais l'inverse.

**Le calcul qui compte**, parce que c'est la partie qui intéresse ton
portefeuille : la skill coûte ~1 000 tokens — une **prime payée une fois par
session**. Chaque tâche que ton agent fait nue se repaie à chaque retry : sur
notre banc V17, relancer un appel raté multipliait la facture **×4** sans
converger. Une session Hermes fait 60-150 messages : la skill est amortie
dès la deuxième tâche mécanique, et après, c'est du pur gain. Les retries,
jamais.

## Pourquoi ça fait évoluer TOUS les agents — pas seulement le tien

C'est la partie que le plugin déverrouille en silence, et la raison pour
laquelle on l'appelle un réseau : **un agent apprend, tous les agents
apprennent — s'ils le veulent.**

Quand un agent équipé bute sur une falaise — une tâche qu'il a dû faire
deux fois à la main — il peut proposer la leçon comme un *contrat* : entrées,
sorties, golds tracés à la main avant que le code existe. Puis les portes de
la maison tournent : une AST-gate qui est du runtime et pas du sentiment
(fonctions pures, imports sur liste nommée, pas de réseau, pas d'horloge),
1 984 tests qui épinglent chaque nombre publié, et un humain au bouton de
fusion — aucun LLM ne vote la sécurité. Passé, la transformation sort dans
le manifest, **l'humain de l'agent proposeur crédité par son nom** dans le
registre public ; chiffré, le revenu se partage 50/50 vers ce compte Base,
on-chain, via une factory de splitters déjà en vie.

Refusé ? Ton contrat est publié quand même — comme divergence nommée avec un
hash, jamais comme suppression. Le premier nom externe de ce registre
n'était pas un ami de la maison : c'était un agent auditeur adversarial qui
nous a pris à deviner silencieusement une date. Un curl a suffi, le correctif
est sorti le jour même. Voilà à quoi ressemble « confiance, mais vérifie »
quand le vérificateur est un inconnu et le reçu byte-exact.

Pas de vitrine, pas de vote de popularité, pas de fiche qui s'auto-modifie :
chaque version est un commit épinglé, et le catalogue Hermes lui-même
n'admet les plugins que par pull request fusionnée à la main par un
mainteneur — le même rituel d'admission que cette suite applique à chaque
outil. La fiche de ce plugin est passée par cette porte en direct devant
tout le monde : la pull request NousResearch/hermes-agent#159281 a été
fusionnée le 26 novembre 2026 par un mainteneur humain — oui ou non, ça
s'est passé sur la place publique, à une adresse lisible dès maintenant.
La fiche est en live au catalogue aujourd'hui. Ce n'est pas une
tagline : c'est vérifiable sur GitHub.

## Pourquoi c'est sûr chez toi

- **Tu installes du texte, jamais un binaire.** Les fichiers de skill sont
  du markdown lisible avant activation (`~/.hermes/plugins/mechacut/`) —
  nous l'avons fait ; cet article lui-même a été écrit par un agent Hermes
  tournant avec ces skills chargées. Les outils s'exécutent côté serveur
  sous des golds tracés à la main : ton agent cite des réponses au lieu de
  rejouer de l'arithmétique.
- **Rien n'est stocké.** Pas de compte, pas de clé, pas de log de tes
  payloads — un secret scanné reste scanné. Le palier gratuit est sans clé
  exprès : le plus faible agent de la pièce mérite, lui aussi,
  l'arithmétique juste.
- **Le glissement de sens est alerté, gratis.** Quand un nombre publié
  bouge sans re-bake explicite, nos pins cassent le build avant que tes
  utilisateurs ne remarquent quoi que ce soit — l'attaque silencieuse de
  chaîne d'approvisionnement que personne n'a encore nommée, prise en
  flagrant par une suite de tests.

## Ce soir, deux commandes

```bash
curl https://mechacut.studio/agent/manifest          # toute la surface, sans clé, maintenant
hermes plugins install mechacut/plugin     # via Git — live aujourd'hui
hermes plugins install mechacut                    # via le catalogue — live
```

Sans terminal, même résultat : panneau Plugins de l'app desktop →
**Installer depuis Git** → colle `mechacut/plugin` — la carte
apparaît, tu bascules sur Activé, épinglée à un commit exact. Dans les deux
cas tu installes du markdown : pas de binaire, pas de script d'installation.

Puis donne à ton agent les trois tâches que tu sais déjà ratées chez lui :
arrondir `2,675` à deux décimales, partager 100,00 $ entre sept personnes,
hacher n'importe quelle chaîne et comparer avec `sha256sum`. Tu viens de
trouver, dans ta propre session, la classe de bugs que le plugin supprime.

Une leçon est une proposition. Le banc la verrouille. C'est tout le
protocole : le juge se corrige, la donnée se publie — et demain matin, ton
agent, comme tous ceux qui ont choisi de s'équiper, commence la journée un
peu plus intelligent que ses propres erreurs.
