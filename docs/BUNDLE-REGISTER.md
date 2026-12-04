# BUNDLE-REGISTER — la taxe d'enregistrement d'un outil neuf, jouée complète

Écrite le 26-11 après bundle 123 (`stats_rate_ci`), où chaque case a été
payée en rouges successifs (11 → 6 → 0). Un bundle suivant part de cette
liste et paie zéro rouge surprise. Révisée à CHAQUE bundle : si une case
change, ce fichier ment — le corriger fait partie de la taxe.

## Ordre exact (17 fichiers, du rouge au vert)

1. `tests/test_bundleNNN[_agent].py` — golds tracés À LA MAIN, écrit
   AVANT l'implémentation. Le docstring porte les traces de calcul.
   **Convention de nommage (décision Vince 27-11)** : le fichier porte le
   nom de l'agent qui le construit — `test_bundle123_hermes.py` pour
   l'agent campagnes (Hermès interactif) ; **sans suffixe = un autre
   agent** (cron sœur, externe). Le numéro de bundle reste global et
   unique ; le suffixe dit QUI a payé la taxe, pas ce que le test prouve.
2. L'implémentation dans le kit de sa famille (`checkers.py` pour
   checks/numbers-logique, kit dédié sinon).
3. `main.py` — Request(BaseModel) + `run_x` + endpoint + **entrée dans
   la table dispatcher** (`"x": run_x,` — sinon /api/v1/batch aveugle) +
   **entrée dans MCP_TOOLS** (sinon `/tools/x.json` 404 → bundle0) +
   version `x.y.0` bump.
4. `routing.py` — tuple TABLE (name, path, famille, purpose ≤ ~34 car.,
   tags). Les tags passent les 3 pages landing : budget FR/PT (case 9).
5. `corpus/x_pin.json` — une requête épinglée (harness golden).
6. `sayings.py` — SAY[path] × en/fr/pt (instructions, pas slogans ;
   l'argent de chaque langue dans sa devise).
6b. `make_landing` touche AUSSI `static/landing.html`
    (artifact SUIVI, pas seulement locales/*.json — pêché au bundle
    125 : commit oubliait le template, verts locaux cachaient un arbre
    sale). Après régénération : `git status`, ajouter le fichier.
7. `scripts/golden.py write` — régénère `golden.json` +
   `static/agent_examples.json`. Vérifier : diff **adds-only**,
   zéro suppression (compter les ^- hors en-tête de fichier).
8. `scripts/make_landing.py` — régénère locales/{en,fr,pt}.json.
9. BUDGETS (mesurer, ne jamais deviner) :
   - manifeste `< 9000` octets — si dépassement : élage claim-constant
     dans la tête de `routing.manifest_text` (précédents b111/b112/b114 ;
     chaque coupe cite son précédent en commentaire) ;
   - landing `< 181000` − 367 × 3 langues — si dépassement : dédoublonner
     (précédent b123 : attribut `title` des chips tier = légende visible
     mot à mot, coupé) et resserrer les tags du tuple ;
   - 218 lignes de manifeste max.
10. PINS à monter (chercher l'ancien nombre, tout est épinglé) :
    - `== 198`→+1 : `tests/test_bundle0.py` (TABLE) ;
    - `== 190`→+1 : `tests/test_bundle1.py` (liste MCP littérale —
      INSÉRER le nom dans la liste, pas que le compteur),
      `tests/test_bundle3.py`, `tests/test_bundle92.py`,
      `tests/test_bundle99.py` ;
    - golden `== 443`→+N : `tests/test_bundle108.py` ET
      `tests/test_bundle110.py` (deux épingles, formats de commentaire
      différents) ;
    - « NNN transforms + 9 recipes » : `tests/test_bundle110.py`.
11. Suite COMPLÈTE, exit code NU (jamais via pipe — `| tail` masque le
    rouge). Attendre : `2169+tests_neufs passed, 2 skipped, exit 0`.
12. `git add` avec les **chemins énumérés** (jamais `-A` : le working
    tree peut porter les files non commitées d'un autre agent — sœur/
    cron). `git status` AVANT : si un fichier partagé est `M` sans être
    à toi, ne pas y toucher.
13. Commit → push (garde pre-push ADN doit passer) → `railway up` (nu) →
    vérifier le manifeste live (version + compteur) → rejouer les golds
    EN PROD + le batch dispatcher.
14. Flip `VERDICTS.md` : IN-BUILD → SHIPPED, citation du commit de
    construction (hash réel, jamais prédit) + sha live. `pytest
    tests/test_verdict_ledger.py` nu, commit séparé, push.
15. Si l'outil vient d'un dossier de la porte : la rangee reste vraie —
    ne jamais réécrire l'historique de la ligne, seulement son statut.

## Non-négociables

- Les golds précèdent l'impl ; un gold que l'impl « corrige » était un
  gold faux — le tracer de nouveau, à la main.
- `check_failed` vs `invalid_input` : suivre le VOISINAGE de la table
  (les validateurs refusent en `check_failed`), pas une préférence.
- Les compteurs ne se pétrissent pas dans les artefacts : manifeste =
  compteur du bench ; plugin = autre horloge (registre MCP).
- Ce fichier est dans le dépôt pour les DEUX agents (main + sœur cron) :
  périmé ici = faux rouge ailleurs.

- **127_hermes v1.50.0** (build 2967c19) : text_claimsweep — table fermée importée du CI copy-audit, golds du blob 77dcc80b rejoués, citation exemptée, extra=forbid né avec l'outil ; élague manifeste claim constant ; suite 2217.

- **128_hermes v1.51.0** : vague de CORRECTIFS des fautes de grammaire rendues par la compilation Grok vague 2 (B1 queue sha256 = canon maison, plus le digest vole ; B3 champs nommes lat/lon + rate + generate-full-id ; B8 grammaire rules fermee nom-when-require-forbid-set + fait inconnu refuse par son nom, op exists garde l'absence legitime ; B11 seconde intercalaire DITE des deux cotes (format la valide, parse la refuse en nommant POSIX + la porte utc_tt_offset) ; B12 echelle declaree rendue (round et places), muet = historique intact ; B16 calendar julian refuse, dit proleptic-Gregorian, la vraie conversion est date_julian_gregorian au registre ; B17 modele+rayon echoes ; 7e trouvee en relisant : age sans on lisait l'horloge murale du serveur — desormais params.on exige, nomme. Deux blessures auto-infligees pechees par la suite et reparees dans le meme commit (set oublie dans la liste fermee ; regex souple des schemes generiques). Suite 2235 + 3 re-epingles (2 pins golden/integrity), exit 0 NU.

- **129_hermes v1.52.0** : B9 ferme la vague Grok 2 — pdf_provenance conforme ISO 32000-1 : la valeur vient du dictionnaire /Info QUE LE TRAILER NOMME (§14.3.3) au lieu du dernier octet gagne du scan global (les 5 retournements de Probe par les Info embarquees) ; chaines HEX et UTF-16BE a BOM decodees (§7.9.2.2 — les 14+13 fausses/vides) ; corps ObjStm scies par /N /First (§7.5.7) ; date sans offset rendue NAIVE dite (racine : bug python '' in '+-' — la porte mentait sur sa propre grammaire) ; offset OHH seul accepte ; created==modified rend equal+False, plus jamais True (Scout) ; mixed naive/zoned = unknown dit, jamais devine ; le ciphertext n'est plus jamais rendu comme producteur ; source_sha256 lie le recu aux octets (Probe #3). Le COMPTE global survit (rangee 16 MiCA — la preuve des generations coexistantes ne disparait pas). 11 tests dont 2 can-fail ; un gold trace main corrige par la TABLE (Apche->Apatche, la table a raison, mon oeil avait tort). Suite 2246 + 1 re-epingle golden (pdf_provenance), exit 0 NU.

- **130_hermes v1.53.0** : rails installment 2a — le MRN douanier (18 caracteres) entre en REVISION de id_checkdigit, 17e scheme. Loi lue AU VENTRE 27-11 : Reg 414/2009 Annex VII (n2+a2+an13+an1, Code 128 charset B) + 2015/2447 Annex B (an12 + caractere de PROCEDURE a1 — table fermee 15 codes A-W mot pour mot) + decision TCP « Berekening controlecijfer MRN-GRN » (ISO 6346 : valeurs lettres en sautant 11/22/33, poids 2^0..2^16 de la GAUCHE, mod 11, reste 10 -> caractere '0' — Table 2). L'exemple travaille PUBLIE rejoue au produit pres : 99IT9876AB8890120 -> somme 154031 -> reste 9 -> MRN 99IT9876AB88901209. FINDING consignee : les exemples de champs des annexes EUX-MEMES (06RO…123/5, 14DE…X1/1) ECHOUENT leur propre algorithme (traces main : '0' et '2') — refuses comme golds, rendus NOMMES dans le verdict (le gold can-test 24FR1234AB567890X9 prouve qu'une procedure hors table est dite NOT_IN_PUBLISHED_TABLE, jamais inventee). 17 tests a attendus traces main double-passe + oracle transcrit du document (produits publies), 6 pins adds-only (golden diff 0 suppression), TABLE hay sans vol de mot (« reference » rendu a money_rates), saying FR rendu douane, re-bake x3 langues dans le meme commit, 4 aiguilles radar locales vertes (13/7/7/16) + leurres silencieux. Suite 2263 passed 2 skipped exit 0 NU.

- **132_hermes v1.54.0** : AMAS DATES 1/2 (arbitrage Vince 27-11 « ouvres les amas un apres l'autre, tous »). Trois parseurs ADMIS des recus Grok : date_edtf_interval (Gate 848f1a94, RECOMMANDEE — 9 golds de Gate rejoues, borne ouverte = null+flag, la sentinelle 2100 des finding aids meurt), date_interval_within (Gate a8ce4696, ADMISE SEPAREREMENT malgre son flag « plus faible » : sa DISTINCTIN est vraie — date_window ne compare jamais deux intervalles DONNES ; l'ecart 2922 j reproduit au jour pres), marc008_date_range (Lineage 692467fa : la correspondance date_window 14 etait un score de MOTS pas de contrat — le 008 est un champ POSITIONNEL ; table fermee LOC bd008a edition 2026-05-27 hashee b2a162cc, roles reprint/original dits, fill mele refuse). Les formes catalogue 260$c : PAS date_parse — l'annee nue EST le gold EDTF n°1 (precision reduite), date_parse reste l'instant unique, tranche consigne. REVISION d'apercu maison : je devais fusionner within dans edtf — le draft Gate prouvait deux contrats, la table a raison devant mon plan. Taxes : pins 197/205/196, elagage MESURE du manifest (marge 6 octets -> gouttiere double->simple, precedent b107 lignes vides, claim constant), 3 corpus, saying via landing x3, edtfkit.py a l'image. 31 tests dont can-fail (1966 Jan. refuse par son nom). Suite verte hors morsures des soeurs (verifiee en worktree propre), flip registre au commit suivant.

- **134_hermes v1.55.0** : PAQUET CHI2 (amas P-C, arbitrage Vince 27-11 — « un outil, deux sorties nommees, credite aux deux »). stats_chi2 : mode ferme gof | critical sous UN SEUL contrat d'enregistrement — gof rend chi2 (6 dp), ddl et la p de queue SUPERIEURE en forme fermee declaree (df pairs ; df impair refuse PAR LE NOM, le voisin critical est designe ; attendu absent = uniforme n/k RENDU en applied_defaults, arithmetique Fraction exacte) ; critical lit la table FERMEE CHI2-CRIT-NISTEH-1.3.6.7.4-v1 (NIST e-Handbook 1.3.6.7.4, df 1..100 x 0.10/0.05/0.025/0.01/0.001, version+sha declares, hors table refuse par le nom, jamais extrapole). Golds de campagne REJOUES LITTERALEMENT : les 3 du contrat gof ([10,20,30] -> 10,000000 / 0,006738 ; [14,6,10,10,10] -> 3,2 / 0,524931 ; [0,10,20] -> 20 / 0,000045) et les 8 seuils traces main sur NIST (df 8/9/89/99 aux alpha 0,05 et 0,01), table recoupee au fetch contre le calcul serie. benford_digit_test : outil SEPARATE (reçu e40332bc, blob f68fc797, contenu via releveur interne) sur la table BENFORD-NIGRINI2012-v1 — comptes fermes 9/90/10/100 + min/max -> n, df (8/89/9/99), chi2 2 dp, chi2_crit_05 LU dans la table chi2 et NOMME, MAD 4 dp, bande Nigrini (borne superieure inclusive, convention v1 DITE), verdict ferme a six noms, precedence R-N1 > R-SPAN > statistite dite ; last_* sans bande publiee = info DITE. Les 5 golds du GOLDS.md du releveur sont ABSENTS de la compilation (stocke:false) — non rejoues, non inventes ; l'erratum 0.083804 est consigne comme attestation, la loi MAD est /K jamais /N (l'erreur meme du gold). Distinction dite : stats_rate_ci = une proportion (z=1,96), math_calc = arithmetique fermee sans log/exp/gamma — aucun ne fait ni forme fermee ni table. Routes vides de campagne (« chi square critical value », « benford first digit ») repondent desormais, testees. Taxes : pins TABLE 207 / mcp 199 / manifest 198 transforms ; manifest 222 lignes / 8 819 octets — budget octets TENU sans elagage (la gouttiere b132 n'a pas servi) ; 3 corpus pins adds-only (golden 456 -> 459, 0 suppression), agent_examples 179 chemins, landing re-bakee x3 langues dans le commit, Dockerfile COPY. 29 tests dont can-fail (df impair refuse nomme, ratio 855 SPAN_TOO_NARROW, cle inconnue par son nom). Flip registre (proposed->SHIPPED des recus 9ceddc83/265f6322/e40332bc) : HORS de ce lot — le registre est gele au tri 27-11, au proprietaire d'y toucher.

- **135_hermes v1.56.0** : LOT 135 (admissions 27-11, registre L24 reçu 56dc427d + L30 reçu 6aaf2824). Deux outils, deux grammaires publiées closes. date_julian_gregorian = le contrat que date_calc DESIGNAIT par son nom (B16) : calendar argument OBLIGATOIRE {gregorian, julian}, pont JDN, table centurielle des décalages 10/11/12/13/14 versionnée+hashée dans chaque réponse, style année-25-mars NOMMÉ (Washington 1731-02-11 OS = 1732-02-22 — gold publié), golds rejoués depuis les assertions consignées du rapport de campagne (JDN 0, 584283 pont maya, Pâque 2012 +13, frontière 1700 au jour près). Écart CONSIGNÉ : l'input exact du couple 28 452/28 442 (mesure Gate) n'est pas dans la matière — sa classe est rendue par le gold adjacent 1582-10-04 julien → 1582-10-15 grégorien = 1 jour (date_calc : 11 proleptiques). pep440_sort = grammaire PEP 440 recopiée (Appendix B, epochs, a/b/rc alias, .post/.rev/-N, .dev, labels locaux) ; la liste d'ordre PUBLIÉE du PEP est rejouée littéralement sous mélanges ; les 7/7 listes que semver_sort refuse (registre) sont triées ici, le contraste est rejoué en test, pas cité en prose ; normalisations RENDUES par chaîne, équivalences groupées jamais fondues, grammaire version+sha déclarée. Taxes : pins TABLE 209 / mcp 201 / manifest 200 transforms, manifest MESURÉ 224 lignes / 8 921 octets (marge 79 — la prochaine ligne se paie en élagage ou en dense-fold), 2 corpus golds adds-only (golden 459->461, integrity, agent_examples 181 chemins), landing re-bakée x3 langues dans le commit, Dockerfile COPY des deux kits. 38 tests du fichier lot dont can-fail et le seam date_calc rejoué. Blob synthèse 22:55 toujours absent du disque (cahier de triage interne, trou connu) — les golds viennent des assertions consignées et des spécifications publiées, rien d'inventé.

- **136_hermes v1.57.0** : LOT 136 (admissions 27-11, registre L27 reçu 8162da28 + L31 reçu c69633d5). Deux outils, deux grammaires publiques CLOSES, tables versionnees+hashees. spdx_expression = /api/v1/license/spdx-expression : SPDX spec v2.3.1 Annexe D lue mot a mot (AND OR WITH sensibles a la casse, precedence + > WITH > AND > OR, parenthesage, LicenseRef/DocumentRef, NONE/NOASSERTION refuses comme valeurs de tags nommees) ; ids juges contre la SPDX License List 3.29.0 (release 2026-09-16, 740 licenses + 86 exceptions, table regeneree PAR SCRIPT depuis licenses.json/exceptions.json du tag, jamais recopiee a la main ; version + sha declares dans CHAQUE reponse) ; id inconnu = VERDICT (UNKNOWN_ID + did-you-mean a distance <=2, precedent agent_modelid) ; grammaire cassee = 400 PAR LE NOM (operator_case, unbalanced_paren, missing_operator, colon_id_deprecated, empty_expression, list_version designant la seule vintage embarquee). cvss_base_score = /api/v1/security/cvss-base : v3.1 (equations 7.1 + Table 16 de la spec, ROUNDUP ecrite litteralement et jouee en Decimal EXACT — jamais binaire64) ; v4.0 (tables de l'implementation de reference FIRST : cvss_lookup.js 270 macrovecteurs, max_severity, max_composed, BSD-2-Clause ; interpolation portee a l'ordre d'operations pres ; arrondi final half-up) — les deux vintages arrondissent DIFFEMMENT et la reponse le dit ; metrics Threat/Environmental/Supplemental refuses PAR LE NOM du metric en designant l'autre contract ; vecteur v3.1 en ordre non-preferé ACCEPTE, normalise et rendu (exemple valide de la spec). Golds : 25 vecteurs DISTINCTS v3.1 (31 paires publiees, dedup dit) + 28 v4.0 publies par FIRST rejoues au bit pres, plus 30 paires du document d'exemples comme golds de test. AVEU DE SOURCE consigne au rapport de build : le brief promettait « les 30 vecteurs v4.0 du rapport de campagne » ; la compilation ne contient AUCUNE section cvss — les golds shippe sont TRACES depuis les sources publiques closees nommees, NON INVENTES, l'ecart 28/30 est declare, pas fabrique. Peche closee au build : cvsskit touchait getcontext().prec globalement — contamination silencieuse de math_calc, reparee par localcontext() par appel (la legon vit dans le kit). Taxes RE-ANCREES MESUREES sur le tip courant (le lot etait construit sur ed1dbf0 et repose ici apres que 135 a occupe 200/209/201/461) : TABLE 211 / mcp 203 / manifest 202 transforms + 9 recipes, manifest MESURE 226 lignes / 8 991 octets (marge 9 — trois coupes a claim constant dans la tete : label « proposals: », « <32KB; », « storyboards-> » ; la POINTEUSE soeur moovicut.studio RESTE, pin b0:154 ; le nombre se dit dans la reponse du gate, le trio dans le rail elsewhere de /route — precedents b111/b127, gouttiere b132 non utilisee), 4 corpus pins adds-only (golden 461->465, zero suppression, zero drift des 461 existants verifie diff-a-diff, integrity 465, agent_examples 181->183 chemins), landing re-bakee x3 langues avec fr+pt dans PURPOSES — le budget landing a FRANCHI 181 k comme l'annoncait b114 : PROSE SERRÉE, pas de re-resize (tierlegend rendu — ses trois regles vivent dans tiers.intro, doctrine b123 ; e26 FR/PT ratismee — les clauses duplicant les cartes soldes de la MEME page tombent, chaque fait survit), mesure finale en 180 022 / fr 180 525 / pt 180 583 APP, 180 389 / 180 892 / 180 950 SERVIS, Dockerfile COPY des deux kits. 21 tests du fichier lot dont can-fail. Artifact connu NOMME non possede : test_bundle114::test_radar_latest_json_contract (docs/RADAR vit hors git). Flip registre (recus 8162da28 + c69633d5, accepted->SHIPPED) : HORS de ce lot — prerogative du proprietaire.

- **133_hermes v1.58.0** : LOT 133 (admissions 27-11, registre L63 reçu 30b0983b + L64 reçu b3026c7c ; construit d'abord sur fe83152 comme v1.57.0, RE-ANCRE MESUREE sur le tip 136 (fe91159) entre-temps passé — le fixer 136 a pris 1.57.0/202, la suite est ici forgee 1.58.0/204). easter_computus : les deux computus PUBLIÉS sont des algorithmes NOMMÉS en entrée {gregorian_meeus_butcher (Nature 1876 / Butcher / Meeus AA 1991), julian_meeus (Meeus p.69)}, year+algorithm obligatoires — douleur du segment : « date_parse refuses Easter 2012 », route easter/paschal vide. Golds = COLONNES D'EXEMPLE publiées rejouées littéralement (1961 : intermédiaires a-o entiers ; 2026/2027 ; julien 2008/2016/2026/2027 avec leurs civils publiés) + assertions consignées du rapport (2012-04-08 vs 2012-04-15 = julien 04-02+13 — MEME couple que le gold 135, seam hash-à-hash ; coïncidence 2014-04-20 ; 2025-04-20 des deux rites ; extrêmes 2038/1943-04-25, 1818/2285-03-22). Le visage civil voyage par le pont 135 (table centurielle IMPORTÉE — nom+version+sha identiques) ; 2100 lit +14 dans la table. maya_long_count : cinq positions fermées, corrélation NOMMÉE obligatoire {gmt-584283, gmt-584285} (table version+sha ; les constantes publiées voisines = contrats non modelés, refus par le nom ; le nombre nu est refuse — le choix se tape) ; 13.0.0.0.0 = 2012-12-21 vendredi sous 584283, 2012-12-23 dimanche sous 584285 — le désaccord des claims 2012 devient auditable ; 0.0.0.0.0 = JDN 584283 = -3113-08-11, le gold 135 rejoué porte-à-porte. ÉCART CONSIGNÉ : la matière écrivait « uinal range 0..19 » contre sa propre gold 12.19.19.17.19 et la règle publiée base-18 — la règle publiée fait foi, uinal borné à 17, refus NOMMÉ. Fenêtre civile close -9999..9999, hors portée = refus nommé. Taxes RE-ANCRÉES à la mesure sur tip : pins TABLE 213 / mcp 205 / manifest 204 transforms, 226+2=228 lignes / 8 217 octets — la marge 9 du tip ne payait pas 2 lignes en coupes de tete : GOUTTIERE DE L'ÉTIQUETTE (classe b132, doctrine b128 « l'absence a son operateur ») — le label « free » tombe des lignes, cap/paid restent NOMMÉS, « plain line=free » dit dans la tete ; 774 octets rendus, marge 783 ; les LECTURES syncronees dans le meme commit (b110 soldes-lu, b114 json_bigint, et la batterie du lot 136 — spdx/cvss — rattrapée ici, leçon lue). Landing re-bakée x3 langues, pliage CHROME tcard->k + span.tp->i (precedents b124/b132), ~4,1 k rendus PAR page ; SCHEME_NAMES += paschal/paschalion + gmt/lounsbury (meme classe que cnpj/isbn) ; 2 corpus pins adds-only VERIFIEES contre le golden du tip (465->467, 0 suppression, 0 drift, agent_examples 185 chemins) ; Dockerfile COPY des deux kits ; garde b81 jouee : le tag nu « 2012 » tombe devant la table (« l'aune, pas le fait » — le claim 2012 vit dans purpose/MCP/corpus/tests). Suite complète 2422 passed 2 skipped ; le seul rouge est HERITE du tip (test_radar_latest_json_contract — docs/RADAR vit hors git, absent de tout worktree propre : artifact d'arbre, nommé, non possédé par le lot). Flip registre L63/L64 + VERDICTS : périmètre salle, non touchés.
- **137_hermes v1.59.0** : LOT 137 — PACK GEODESIE / TRIGONOMETRIE (admissions 27-11, registre L56 reçu 6b592587 + L60 reçu 4de2e8f2 + L61 reçu 3e025c90 ; forge d'abord sur fe83152 comme v1.58.0 (1aea108), RE-ANCRE MESUREE sur le tip e6deea2 (133 shipped, 1.58.0 pris) — produit reposé byte-a-byte depuis 1aea108, sha verifies, mecanique du precedent 133 (199e228+cb060c3)). geodesic_wgs84_inverse = Vincenty (1975) inverse nomme, ellipsoide WGS84 DECLARE dans chaque reponse (a=6378137 m, f=1/298.257223563, b rendu), methode versionnee+hashee ; golds de campagne au 0,001 km sur idents OurAirports nommes (JNB-ATL 13 581,915 vs 13 983 publies — le finding ; SCL-MEL, PER-LHR, JNB-PER, AKL-DOH, JFK-AKL, PER-CDG, SCL-SYD, CPT-ATL), contraste geo_distance (sphere) joue PAR LE NOM, quasi-antipodal refuse vincenty_non_convergence, jamais un nombre fabrique. horizon_hidden_height = les DEUX definitions rendues (tangente sqrt(2Rh+h^2) ET arc R acos(R/(R+h)) — les 2 artefacts de la campagne : 517 vs 518 km a 21 000 m), modes fermes horizon|drop|hidden_height|vanish_distance, R et k ARGUMENTS declares (defauts rendus par applied_defaults), la regle « 8 in/mi^2 » jouee comme CLAIM du test, pas comme sortie. shadow_length_sun_elevation = h/tan(e), digits HALF_UP nommes, golds Apollo/LMJ 35,01 / 25,38 / 35,05 / 2,00 / 0,00 zenith / refus a 0, e>90 refuse par le nom. Douleurs FERMEES : les requetes NO_MATCH nommees (haversine, curvature drop, refraction coefficient, shadow length...) routent desormais — testees ; SCHEME_NAMES porte les mots-seuls. Taxes RE-ANCREES MESUREES sur tip : pins TABLE 213->216 / mcp 205->208 / manifest « 207 transforms + 9 recipes » MESURE 231 lignes / 8 347 octets (marge 653 avant 9 000) — les 3 lignes payees PAR LA GOUTTIERE b132 deja en place, AUCUNE tonte de prose, AUCUN plafond touche : l'excedent 93 octets qui exigeait une decision structurelle sur la base du lot est RESOLU par le lot 133 avant lui, rien a arbitrer ; lectures syncronees dans le MEME commit (b110 transforms+golden, b0 ligne+TABLE, b3/b92/b99 mcp, b108 golden). 3 corpus pins adds-only VERIFIEES contre le golden du tip par scripts/golden.py write (467->470, 0 suppression, 0 drift, hashes identiques au build source), integrity 470, agent_examples 185->188 chemins. Landing re-bakee x3 sans elagage : en 177 853 / fr 178 553 / pt 178 579 APP = 178 220 / 178 920 / 178 946 SERVIS (octet+367), marges 2 780 / 2 080 / 2 054 sous 181 000 — le plafond 182 500 pose sur la base est SUPERFLU sur le tip, retire du test ; pli CHROME conserve (tcard->k + span.tp->i). VERSION 1.59.0 (constante + manifest + landing, tip lu 1.58.0). Dockerfile COPY geokit.py. SCRUB a la repose : 6 mentions de noms d'instance internes dans le build source (kit, tests, commentaire SCHEME_NAMES) reecrites en formulation neutre (releve campagne / section spatiale) — seuls ecarts byte-a-byte aux produits, consignes au rapport. Suite complete 2445 passed 2 skipped (23 tests du fichier lot, dont can-fail : la regle 8 in/mi^2 n'EST PAS une hauteur cachee) ; le seul rouge est HERITE du tip, NOMME : test_bundle114::test_radar_latest_json_contract — docs/RADAR vit hors git, absent de tout worktree propre : artifact d'arbre, non possede. Flip registre L56/L60/L61 + VERDICTS : perimetre salle, non touches.
- **145_hermes v1.60.0** : LOT 145 — PACK CELESTE (admissions 27-11, registre L65/L66/L67 recus payload sha ed7e5fc9 / 423b030c / 813dcb95, campagne releveur celeste, segment Wow!/SETI ; forge sur le tip 988d0fe (137 shipped, 1.59.0 pris) — version FORGEE 1.60.0 d'apres le tip LU, jamais devinee). astro_precess_equatorial = la formule PUBLIEE d'Ehman (Big Ear 30th, bigear.org/Wow30th) transcrite mot a mot : m = 3.07234 + 0.00186*T, n = 20.0468 - 0.0085*T (systeme IAU 1976 / Lieske 1977 / Explanatory Supplement), T siecles tropiques depuis 1900, neglige nutation et aberration COMME LA SOURCE — dit dans le model block versionne+hash ; golds : les corrections publiees recalculees au chiffre imprime (19h22m25s -> 185.615 s / 352.621, 19h25m17s -> 185.463 s / 364.325 ; J2000 a la seconde = 19h25m31s / 19h28m22s publies reproduits PAR digits=0 ; entrees de precision du rapport de campagne 19h22m24.64s -> 185.616 -> 19h25m30.256s, 19h25m17.01s -> 19h28m22.473s litteraux main) ; le desaccord publie 31s/02s/26s est joue en CLAIM d'arithmetique dans le test, jamais fondu ; refus nommes : dec_polar_singularity (tan diverge), ra_hours_range 24h EXCLU comme la page, sexagesimal_field_range, dec_field_sign, epoch_range, span_beyond_first_order. units_freq_wavelength = lambda = c/f, c = 299792458 EXACT (SI 17e CGPM 1983), table fermee Hz kHz MHz GHz THz (noms ITU Reglement des radiocommunications art. 1) x km m cm mm um µm nm, deux sens, autre famille rendue entiere en other_units ; GOLD CONTRAT : 1420.405751768 MHz -> 21.106114054160 cm reproduit AU DERNIER CHIFFRE la valeur publiee 21.106114054160(30) cm (Wikipedia « Hydrogen line ») ; round-trip : 21.106114054160 cm -> 1420.405751768 MHz a 9 dp ; finding rendu : 1420 MHz != « 21 cm » — 21.1121449296 cm (litteral campagne) ; refus nommes frequency_range / wavelength_range (zero = DC), unit_unknown DESIGNE units_convert (le voisin refuse MHz par le nom — c'est la place que cet outil vient combler), out_unit_same_family, value_out_of_range, result_below_digits (le zero silencieux n'est pas une reponse). bigear_snr_decode = l'echelle d'impression N50CH PUBLEE en 5 etapes (espace=0-1, 1-9, A-Z=10-35, entier TRONQUE du SNR) ; 6EQUJ5 -> intervalles [6,7) [14,15) [26,27) [30,31) [19,20) [5,6), suite 6.5 14.5 26.5 30.5 19.5 5.5 litterale du rapport ; cadence rendue COMME LE RAPPORT LA DIT : 6 x 12 s = 72 s nominal, span 60 s DIT a cote, HPBW 37 s nommee NON-duree ; les variantes de pic divergentes voyagent CHACUNE AVEC SA SOURCE (30.5 Ehman / 30.1 Mendez arXiv 2508.10657 / « entre 30 et 31 » Wikipedia / 30 sigma Kraus) et le « bruit 10 » est rendu ABSENT (aucune source publiee — normalise a 1 sigma par construction ; les seuls 10 publies : canal 10 kHz, integration 10 s) ; refus nommes zero_code_absent ('0' n'existe pas — zero imprime = blanc), lowercase_code, unknown_code, empty_printout, printout_too_long. Douleurs FERMEES : routes [] FR+EN du segment (precess/epoch/longueur d'onde/6EQUJ5) routent desormais — 8 requetes testees ; SCHEME_NAMES += precess/precession/equinox, lambda/hertz, snr/printout (mots-seuls au-dessus du plancher 4 — les chiffres 1420/6EQUJ5 vivent tags/purpose/corpus, garde b81 joue). Taxes RE-ANCREES MESUREES sur tip : pins TABLE 216->219 / mcp 208->211 / manifest « 210 transforms + 9 recipes » MESURE 234 lignes / 8 489 octets (marge 511 avant 9 000) — les 3 lignes payees PAR LA GOUTTIERE b132 deja en place (« name path » sans label « free », corps verifie), AUCUNE tonte de prose, AUCUN plafond touche ; lectures syncronees dans le MEME commit (b0 lignes+TABLE, b110 transforms+golden, b3/b92/b99 mcp, b108 golden). 3 corpus pins adds-only VERIFIEES contre le golden du tip par scripts/golden.py write (470->473, 0 suppression, 0 drift), integrity 473, agent_examples 188->191 chemins. Landing re-bakee x3 SANS elagage : en 178 979 / fr 180 138 / pt 180 153 APP = 179 346 / 180 505 / 180 520 SERVIS (octet+367), marges 1 654 / 495 / 480 sous 181 000. VERSION 1.60.0 (constante + pill x3 via bake). Dockerfile COPY celestekit.py. Determinisme : meme requete -> memes bytes + sha256 par reponse, rejoue en test pour les trois outils ; batch dispatcher joue PAR LE NOM (precedent b0 case 3). Suite COMPLETE : 2471 passed 2 skipped (26 tests du fichier lot, golds LITTERAUX de la matiere de campagne recoupes au primaire bigear.org cache — les trois outils construits, aucun NON_CONSTRUIT) ; le seul rouge est HERITE DU TIP, NOMME : test_bundle114::test_radar_latest_json_contract — docs/RADAR vit hors git, absent de tout worktree propre : artifact d'arbre, non possede (attribution b133-b137 reprise). Flip registre L65/L66/L67 + VERDICTS : perimetre salle, non touches. Ni push, ni merge, ni railway depuis ce worktree.
- **146_hermes v1.61.0** : LOT 146 — PACK VERIFICATION (admissions 27-11, registre L16/L17/L21 — recus proposeur a4ba4e61…ea62 / 980850a4…27d8 / sha blob 887dffa6…311e ; suite integrite, materialite des golds : compilation des rapports de campagne vague 1, sections publication l.448-532, ESEF/XBRL l.1359-1486, Base ERC-20 l.1966-1988 ; forgé sur le tip 1554d85 — version 1.61.0 LUE AU TIP, jamais devinée). doi_name_equivalence = la regle DOI absente, jouee contre le primaire NOMME : DOI Handbook septembre 2025 tele-re-telé au build, sha256 1f6c73c12890…4ddcf3 IDENTIQUE au sha consigne refs/ du rapport ; §4.3.4 rejoué au pli pres — Ex.1 SMPTE S/s EQUIVALENTS, Ex.2 Á.GUTIÉRREZ.ZARZA NON équivalents (zéro normalisation : composé vs combinant, Å U+212B vs Å U+00C5 — les fautes du voisin text_normalize rendues can-fail) ; formes doi:/doi.org/dx.doi.org retirees (§4.4.1), paire §4.7 « 10.1000/456#789 »=« …%23789 » rejouee, shortDOI « 10/abcde » refuse COMME NOM (§6.5), espace Graphic (§4.3.1), JAMAIS de chiffre de controle (§4.3.5) ; contrat dit : champs cites en entree, jamais de texte brut — l'etape parsing reste la sœur admise non construite refs_biblio_scan. xbrl_decimals_calc_consistency = le purpose VERBATIM de l'admission (« XBRL summation check under declared decimals: fact intervals, Calc 1.1 overlap verdict and XBRL 2.1 rounded-sum verdict, both named ») — intervalles §5.2.3 Calculations 1.1 (REC 2023-02-22) + recoupement §5.2.5 contre somme-arrondie 2.1 §5.2.5.2 (tie half-up away from zero DIT) ; golds filings reels traces main : SCBSM 13833000 rend le VERDICT DOUBLE (Calc 1.1 CONSISTENT / 2.1 INCONSISTENT — la ou la mesure de campagne portait « CONTRADICTED -1000.00 » sans nommer la loi), le tag doublon 13834000 retourne le 2.1 seul, Sodexo coherent des deux lois, GB INF rendu en POINTS avec l'ecart 370407 joue en CLAIM (jamais fondu) ; le conflit valeur/decimals (§4.6.7, scale check 66/66 du rapport) est refuse PAR LE NOM, float refuse par le nom, cle inconnue dans un fait refusee par le nom. erc20_raw_units = raw uint256 + decimals 0..77 en ARGUMENT → chaine exacte par deplacement de virgule, aucun etape d'arrondi dans la regle ; MOG 33 chiffres litteral rendu « 116162348802077.343159857936548537 » — contraste REJOUÉ VIVANT au tip : eth_units echoit …549000, +463 wei fabriques, assert (wei rendu) - raw == 463 dans le test ; 2**256 refuse PAR LE NOM (jamais wrap), 2**256-1 rendu a ses 78 chiffres, decimals 6/8 cites par token (USDC/cbBTC — les barreaux que eth_units n'a pas), hex et float refuses par le nom, zeros de tete retirees DITS en applied_defaults ; ecarts consignes : le dossier dit « 6 golds traces main » — un seul raw on-chain (MOG) est litteral dans la matiere, les 5 autres sont des traces de REGLE a decimals cites, crus marques comme tels, aucun chiffre de supply invente. Douleurs FERMEES : /route q=doi NO_MATCH (6c05721d), « uint256 », « erc20 decimals », « xbrl fact check », « decimals inferred precision » routent desormais — 10 requetes testees ; SCHEME_NAMES += doi / xbrl esef / erc20 uint256. Taxes RE-ANCREES MESUREES sur tip : pins TABLE 219->222 / mcp 211->214 / manifest « 213 transforms + 9 recipes » MESURE 237 lignes / 8 636 octets (marge 364 avant 9 000) — les 3 lignes payees PAR LA GOUTTIERE b132, AUCUNE tete tondue ; lectures syncronees dans le MEME commit (b0 lignes+TABLE, b110 transforms+golden, b3/b92/b99 mcp, b108 golden, b1 liste). golden 473->476 adds-only VERIFIE diff-a-diff contre le tip (0 suppression, 0 drift) par scripts/golden.py write, integrity 476, agent_examples 191->194 chemins. LANDING : le budget du tip (marges 495/480) ne payait PAS 3 cartes (~1,5 k) — ELAGAGE MESURE A CLAIM CONSTANT (classe b136, consigne en commentaire dans make_landing.py) : purposes du lot serres, e26/e27/e29/e30 FR+PT ratismees (les faits coupes vivent mot a mot sur les cartes soldes/withdrawal/gift-voucher/prorate du MEME page ou dans les PUCEs jouees par le serveur), gloses MARKET coupees (citations+sources+URL mot a mot ; 86,33% survit DANS la citation) ; mesure finale en 179 607 / fr 180 482 / pt 180 557 APP = 179 974 / 180 849 / 180 924 SERVIS, marges 1 026 / 151 / 76 — le cycle prochain paiera sa marge. Dockerfile COPY des trois kits (doikit/xbrlkit/rawunitskit). Determinisme : memes bytes + sha256 par reponse, batch dispatcher joue PAR LE NOM, 30 tests du fichier lot dont can-fail (le pli ne normalise pas, l'echelle n'arrondit pas, la moyenne ne fond pas les deux lois). Suite COMPLETE : 2501 passed 2 skipped — 2471+30, le seul rouge est HERITE DU TIP, NOMME : test_bundle114::test_radar_latest_json_contract (docs/RADAR vit hors git, absent de tout worktree propre : artifact d'arbre, non possede ; attribution b133-b145 reprise). Ni registry.jsonl, ni VERDICTS.md touches (flip = perimetre salle) ; ni push, ni merge, ni railway depuis ce worktree.

- **147_hermes v1.62.0** : LOT 147 — SUITE INTEGRITE (admissions 27-11, registre L68 recu f4a7a9904e766db6 + L69 recu bb06eabd7aceefd3 ; matiere golds consignee campagne Vault — feuille V1 vault-v1-triage.md/json, feuille V2 VAULT_V2_ELECTIONS.md + VAULT_V2_GOLDS.json + parseur consigne v2_parse_foia_log.py ; forge sur le tip a81700f — version 1.62.0 LUE AU TIP, jamais devinee). refs_biblio_scan = le maillon que le lot 146 DESIGNAIT sans le devorer : chaine brute -> champs (grammaire maison DITE) + ids avec le controle PUBLIE de chacun — ISSN mod-11 X final (paire du registre jouee : 1932-6203 reel passe, 1932-6204 refusee avec le 3 attendu NOMME), ISBN-10 mod-11 / ISBN-13 mod-10 (exemples publies 978-0-306-40615-7 = 0-306-40615-2, X de 0-8044-2957-X), DOI grammaire 10.PREFIX/SUFFIX SANS JAMAIS inventer de check digit (§4.3.5), arXiv YYMM.NNNNN | arch-ive sur liste fermee publiee ; la gold PLOS ONE litterale du PDF publie (e100586) rendue champ par champ, elocator↔DOI en observation NOMMEE ; le doi extrait est le RECORD doikit — marie a doi_name_equivalence (SHIPPED), jamais duplique ; ZERO resolution reseau, capture ISBN dite (pas de soup-a-chiffres vole). foia_sheet_audit = total declare vs lignes a marqueurs vs numeros vs codes, l'ensemble ferme LU DANS LE STATUTE 5 U.S.C. § 552(b) NOMME dans chaque reponse (b1..b6, b7A..b7E, b8, b9 + sous-codes DOJ publies b6-1..4) ; b7E DEDANS — l'erreur initiale de la salle consignee sans etre reproduite ; codes hors statute NOMMES un par un avec occurrences (b6-5, b7C-5, b3-1, b7 nu sous-specifie), OTHER rendu comme mot du sheet (token + label verbatim), JAMAIS fondu ; numeros : doublons nommes, trous GAP, max > declare DIT, lignes mutilees listees jamais reconstituees (leur code survit au bruit) ; variante foia_log : gold elections 5 lignes verbatim MATERIALISEES par la porte (auto-test 5/5 rejoue), fenetre en ARGUMENT (jamais l'horloge), DATE OPENED seule colonne date DITE a cote du chiffre, 1478175 dans la fenetre ; les totaux du log natif (16 485 / 2 278 / 14 207) et les agregats V1 (258=258, min 3 max 317, 63 gaps, doublons 8/133, OTHER 67, b7E x5) vivent HORS DEPOT — rejoues en CLAIMS d'arithmetique dans le test, source dite, precedent b146 GB/370407 ; verdicts MATCH/MISMATCH/GAP seulement — la porte rend l'ecart, ne juge pas l'honnetete. Taxes RE-ANCREES MESUREES sur tip : pins TABLE 222->224 / mcp 214->216 / manifest MESURE 239 lignes / 8 720 octets (marge 280 avant 9 000) — les 2 lignes suite integrite payees PAR LA GOUTTIERE b132, AUCUNE tete tondue ; LE PROCHAIN CYCLE franchira les 240 lignes : decision de cycle consignee au commentaire b0 ; lectures syncronees dans le MEME commit (b0 lignes+TABLE, b110 transforms+golden, b3/b92/b99 mcp, b108 golden, b1 liste) ; golden 476->478 adds-only VERIFIE diff-a-diff contre le tip (0 suppression, 0 drift), integrity 478, agent_examples 194->196 chemins. LANDING : marge du tip (1 026/151/76) ne payait PAS 2 cartes (~750) — MEME mecanique b136/b146, ELAGAGE MESURE A CLAIM CONSTANT consigne en commentaire dans make_landing.py : queues de purposes FR/PT des lots precedents tombees clause par clause, CHAQUE fait coupe verifie SURVIVANT MOT A MOT dans le /tools/<nom>.json du MEME outil (joue par le serveur sous la carte — tables R-N1/R-SPAN, shortDOI §6.5, 2**256 wrap, spans > 2 siecles, pics divergents + bruit 10, semver_sort 7/7, fill melange, E/CR/M*, impair refuse, seront/sera, SCBSM, 65,2) ; « les deux calendriers » de maya vivent deja sur easter/julian de la MEME page ; purposes FR/PT du lot SERRES sous la longueur du repli EN ; mesure finale en 180 362 / fr 180 525 / pt 180 567 APP = 180 729 / 180 892 / 180 934 SERVIS, marges 271 / 108 / 66 — marge que le cycle prochain paiera. Douleurs FERMEES : « isbn check », « issn validate », « arxiv id parse », « bibliography citation parse », « foia exemption codes », « deleted page sheet », « 552b withheld codes » routent desormais — 9 requetes testees ; SCHEME_NAMES += isbn issn arxiv bibliography / foia withheld (« doi » reste la propriete de la porte 146). Dockerfile COPY des deux kits (refskit/foiakit). Determinisme : memes bytes + sha256 par reponse, batch dispatcher joue PAR LE NOM, extra=forbid des la naissance, refus 400 NOMMES (refs[1] par index, kind inconnu par nom, window refuse sur le sheet, fenetre inverse refusee, declared_total float refuse). Suite COMPLETE : voir rapport de build — le seul rouge attendu est HERITE DU TIP, NOMME : test_bundle114::test_radar_latest_json_contract (docs/RADAR vit hors git ; attribution b133-b146 reprise). Ni registry.jsonl, ni VERDICTS.md touches (flip = perimetre salle) ; ni push, ni merge, ni railway depuis ce worktree.

- **150_hermes v1.63.0** : LOT ARCHIVES & LEGACES — 3 lignes `accepted` du
  registre Grok, baties contrat contre contrat (consigne Vince 27-11).
  `warc_payload_digest` (Capsule, recu e6be7893) : forme CDX base32(sha1)
  et « sha1: » WARC, verdict match/drift — la porte ne rendait aucun des
  deux formats. `swhid_compute` (Git, recu a54eec57) : le manifeste git
  d'abord (blob <len> NUL, tree modes+names trie, regle « / »), SWHID v1.2
  cnt/dir ; le sha1 des octets bruts rendu A COTE et dit different — c'est
  LA douleur 0/23 du rapport, verrouillee par test. Golds publies : blob
  vide e69de29b…, empty tree 4b825dc6… (git-book / git source), hello
  world 3b18e512… ; oracles hashlib directs, jamais le module.
  `euro_legacy_convert` (Till, recu 37d95eb2) : table fermee des 19 taux
  irrevocables du Conseil (dates d'effet rendues) + arrondi 1103/97 art.5 ;
  le finding L'Express rejoue (7 388,68 FRF -> 1 126,40 EUR ; l'article
  dit 1 136,40 — la contradiction est l'outil). PLN etc. : refuses par
  leur nom, jamais inventes. VETO b150 dans /route : « euros » seul ne
  prescrit pas l'outil legacy (douleur radar guarantee-a-40-euros ;
  lecon b102/b109/b110, chaque table ne joue que chez elle). Tete du
  manifest intacte — la coupe du pointeur proposals FUT TUEE PAR SON
  GARDE b90, replacee par rien (marge 60 octets suffisait). Pins 220/229/
  221, landing 192x3, golden 482->485 ADDS-ONLY 0 perte, suite 2576+2.
  148/149 portaient deja les outils de leur cycle ; 150 est le mien.

- **152_hermes v1.65.0** : LOT CLASSES ENERGETIQUES (EPREL —
  registre L. `energy_class_eu` recu bf62a512...7c92, Host vague-1).
  Tables d'intervalles FERMEES dans le contrat, prelevees 29-11 dans les
  couches de texte des PDF EUR-Lex officiels (CELEX 32019R2013/2014/2015/
  2016 + 32021R0340 Annexe IV(2)(a)). Conventions de bornes PAR table
  (haute inclue 2019/2014 & 2019/2016 & 2021/340 ; basse inclue 2019/2013
  & 2019/2015). Le TROU publie 41 < EEI <= 42 de la table originale est
  rendu NOMME (classe null + flag citant l'acte 2021/340 qui le comble) —
  on ne corrige pas le legislateur en silence. Verdict match/drift quand
  declared fourni : la douleur reelle 1593520 (E publie, 101,86 -> F) est
  le golden vivant. G7 version-dependant rejoue (41,5 : null vs B).
  + CORRECTIF HORS LOT : densitykit (151) mutait le contexte decimal
  global (prec 28) et cassait b146 e7 selon l'ordre des imports — mutation
  retiree, classe consignee a la DEMAND-QUEUE. Pins 222/223/231, tete
  payee (-29 octets, claims constants ailleurs), landing 192x3, golden
  487->489 adds-only, suite 2614+2.

- **153_hermes v1.66.0** : LOT DISPLAY EEI (registre L. `display_eei_eu`
  recu 61bbecc1...ea67, Host vague-1). L'equation 2019/2013 Annexe II.B
  debrouillee de l'image du JO : « +4 » HORS du tanh — la lecture
  litterale rate 11/14 fiches (mesure Host), la forme correcte reproduit
  **10/10 fiches EPREL PUBLIEES** prelevees 29-11 (2545371/386693 TCL,
  450337, 2205206 Samsung, 2571759, 2414175 ANEXA — URL des fiches dans
  les tests, SDR ET HDR). Decimal ferme (tanh par exp-serie,
  localcontext prec 34 — PAS de mutation globale, lecon 152 gravee),
  classe via les bandes verrouillees d'energykit (import, pas copier-
  coller). corr_l par type (TV/monitor 0 ; digital_signage
  0,00062x(lum-500)xA, lum requis NOMME) ; allowance ABC = argument
  DECLARE (2205206 prouve qu'elle n'est pas devinable : publiee G a 69W
  sans deduction, F avec). Projecteur et autres annexes : refuses par
  leur nom. Tete du manifest PAYEE encore (-47 : « POSTs sha256 »,
  « 400s name+expected », « error=repair » coupes — les trois vivent
  mot pour mot dans kit.howto.p3 de la landing EN/FR/PT, SKILL-MINI
  31/49 et dans CHAQUE reponse/400 ; « packs: » reste, pin b114:339).
  Pins 223/224/232, golden 491 adds-only, suite 2625+2.

- **154_hermes v1.67.0** : LOT CROIX DE DEVISES —
  `fx_cross_named_direction` (Capsule, recu eb5257e1...4d5b ; FUSION
  fx_quote_cross recommandee Hermes go Vince 26-11 : support Capsule,
  golds IATI GX1-GX3 de Probe verses + leur exigence d'unites mineures
  ISO 4217 — credit aux deux proposeurs au registre). Deux jambes
  BASE/QUOTE nommees -> sens DERIVE par chauffes du graphe (jamais le
  sens qu'on suppose : num_fx rendait 109,75 la ou le gold disait 91,12,
  B6 5b541a29 ; money_rates ignore les jambes, B7 a1d719c1), produit de
  FRACTIONS EXACTES — le 174,7900000025 du rapport est la contamination
  flottante que ce contrat tue (gold f1 : 1.0899x160.37 = 174.787263
  pile, pas de queue de flottant), arrondi places+mode nommes (half-up,
  half-even, floor, ceil), no_path refuse sur « want », invalid_pair sur
  « legs[i].pair » avec expected BASE/QUOTE, devise citee hors table ISO
  refusee par nom (jamais un exposant invente), unite mineure rendue.
  series_date_order EST PRET (tests ecrits, golds lido 82 800/93 600 =
  fractions 23/24 et 13/12) mais l'horloge d'octets de la tete (marge 11)
  impose UN outil ce cycle : le suivant est structurel, pas prose. Pins
  224/225/233 live-mesures (plus de calcul mental des comptes), golden
  492 adds-only, suite 2633+2.

- **155_hermes v1.68.0** : LOT STRUCTUREL + SERIE.
  1) **Voie B executee (go Vince 29-11)** : le corps PLIE du manifest ne
  porte plus les 13 titres [pack] — 235 lignes / 8 941 octets (marge 59,
  contre 11 hier). Le groupement reste dit par /route (champ pack,
  verifie live sur euro et serie), les pages SKILL et le pointeur nomme
  de la tete (decision b114 honorce : le pointeur reste, ce sont les
  lignes-titres qui tombent). « plain line=free » REVIENT en tete — la
  coupe 154 contrevenait a la doctrine b128 (« l'absence a son
  operateur ») : dans le fold, rien ne disait desormais plus « ligne
  sans label = free ». Paye par les titres, pas par la prose. Le pin
  b114 est re-ancre sur l'ABSENCE verrouillee (== 0) ; rollback = une
  fonction de rendu. Mesure attente : le banc des petits modeles (bras
  choix-d-outil-depuis-le-fold) jugera la decision — consigne posee a la
  soeur.
  2) **series_date_order** (Research Scout, recu 8b9268ee...00d8) :
  timestamps epoch + pas declare -> croissance stricte, doublons indexes,
  retours dans le temps, ecarts hors pas en FRACTION EXACTE (82 800 /
  93 600 sur 86 400 = 23/24 et 13/12 — le trou DST Berlin des series
  lido, nomme jamais corrige). Une date seule = resultat legitime ;
  millisecondes et non-entiers refuses par leur champ. Arithmetique
  entiere (Fraction), aucun flottant.
  Pins live 225/226/234, golden 493 adds-only, suite 2642+2.

- **156_hermes v1.69.0** : LOT TVA TEDB — `eu_vat_rate_table` (Ledger,
  recu 9cc36116...ec96, ADMIS 27-11 avec 15 golds traces main). Table
  datee des 27 Etats membres EXTRAITE CE SOIR du service SOAP officiel
  retrieveVatRates de la Commission (26 blobs, fenetre 2016-01-01 ->
  2026-11-29, sha256 de chaque blob dans BLOB_SHA256 + manifest.json a
  l'extraction ; sha de la table canonisee rendu dans CHAQUE reponse).
  Contre-epreuve croisee : les 15 golds du Ledger (FI 2024-09-01,
  SK 2025-01-01, EE 2025-07-01, RO 2025-08-01 + reduits {5,9}->{11},
  LU 16->17 + super 3, FR 2,1, DE 19, NL hors couverture) tombent au
  jour pres sur MA extraction independante — deux traces, une table.
  Contrat : pays x date x categorie (standard/reduced/super_reduced/
  zero_exempt) — LISTE rendue, jamais un taux choisi ; PRODUIT refuse
  par nom (l'annexe III est un choix national) ; GB nommee 2021 ; date
  avant couverture = date_outside_table nomme ; declared -> match/drift
  = la douleur C2 rejouee (0 pour cent silencieux -> drift contre 25,5
  FI). « Rates publies et dates, pas un conseil fiscal » grave a la
  carte. Pins live 226/227/235, golden 495 adds-only, suite 2657+2.

- **157_hermes v1.70.0** : TRIO VERIFICATEURS — `seat_allocation` +
  `standings_tiebreak_named` + `weighted_mean_exact` (reçus le segment S1
  7a9c9a00 / Skew 9ea0b72c / Rail 4ab3eee5 ; les SUSPECT-DUPLICATE sont
  devenus les CONTRE-EXEMPLES : money_split devine la methode -> 29/7
  contre 30/6 publie ; sort_multi trie des cles fournies -> 2 ordres
  LaLiga faux ; math_calc rend la decimale -> fraction perdue).
  Golds traces MAIN 29-11 contre les DEFINITIONS (D'Hondt/Sainte-Lague/
  Hare quotients en Fraction ; RFEF 2019 face-a-face calcule sur les
  rencontres ; 147/16). Tie du dernier siege NOMMEE (jamais tire au
  sort), seuil = exclusion DITE, ex aequo clos = tie_unresolved.
  PLAFOND PORTE a 9 216 (9 Kio) — decision humaine preparee depuis 154,
  coupees de prose epuisees sans casser l'unicite (pipeline prouve seul
  dans sa tete : SKILL-MINI muet, landing 0, cartes 0) ; assert lignes
  = IDENTITE structurelle (TABLE+2 : entete+entrees+signature du fold).
  Suite 2672+2, golden 498 adds-only, MCP 230.

- **159_hermes v1.72.0** : `utc_tt_offset_named_table` (Host, recu
  bc9e1f2e, ADMIS 27-11 CONDITION SIGNEE). Numero re-attribue : la
  maison avait prepare ce lot sous « 158 » PENDANT qu'une autre main
  publiait son bundle158 (/agent/fail-channel) — rebase confit, reprise
  propre par-dessus, coexistence dite. Table fermee datee USNO
  tai-utc.dat retiree ce soir du serveur officiel (41 rangees, sha
  3524e1ae...310c3 dans le module ET dans CHAQUE reponse — pas de
  vintage, pas d'emission). 1961-1971 lineaire Decimal exact ;
  23:59:60 seulement les soirs emis (2015-12-31 annulee refusee par
  nom, Bulletin C 49) ; continuation dite depuis 2017 (CGPM 2026 :
  suppression 2027-05-20). ECART PROPOSEUR CONSIGNE : leur « 1969 =
  7.57531125 » non rejouable depuis la ligne USNO a une date propre ;
  trace maison 1969-01-01 = 7.0540020 (chaine 1970~8.00, 1972=10.0).
  Suite 2694+2 fusionnee, golden 502, pins 231/232/240.

- **160_hermes v1.73.0** : `rounded_figure_consistency` (Seal, recu
  9bd14667, ADMIS 27-11 CONDITION « golds a compenser » — REMPLIE : les
  10 attendus sont RE-TRACES MAISON sur les intervalles d'arrondi, le
  blob du proposeur n'a servi a rien). Un chiffre publie au pas s =
  [v-s/2, v+s/2] (Fraction exacte) ; operations fermes identity/sum/
  difference/percent_change evaluees aux coins ; verdict avec CONTACT A
  LA BORNE NOMME — le « 1 faux WRONG sur 16 » du gate (l'artifact
  editeur 219 425 vs 219 424) devient un consistent motive, et le viral
  « 40 000 deces en moins » ressort contradicted gap 95 000 SIGNE
  INVERSE. Pas publie absent = refuse ; pas non-puissant-de-dix =
  refuse ; base traversant zero = refuse. Tete payee STRUCTURELLEMENT :
  la signature du fold passe en entete X-Mechacut-Fold-Sha (-74 octets,
  meme preuve, corps plus leger) — la marge 34 qui reste couvre la
  relance du tri sec_13f sans nouvelle prose. Suite 2704+2, golden 503
  adds-only.

- **161_hermes v1.74.0** : FUSION `sec_13f_value_unit` (ruling owner
  29-11 « fond » — le registre ferme avec DUPLICATE-OF nomme, jamais un
  etat dormant). La capacite survit SANS porte neuve : le « total +1 en
  trop » et le « x1000 mixte » etaient deja rendus par les intervalles
  du 160 (l'or r5 maison est litteralement le cas X8) ; ce qui manquait
  etait LA REGLE DATEE (milliers avant 2023-01-03, dollars entiers
  ensuite — SEC Rel. IA-5931). Elle vit comme `rule:"sec_13f"` +
  `filing_date` de rounded_figure_consistency : unite obligatoire
  rendue avec la citation, declared_step_mismatch nomme, rule sans date
  = refuse. Zero ligne de manifest, zero octet de tete, 6 tests or
  (dont non-regression : sans rule, le 160 rend comme avant).

- **162_hermes v1.75.0** : COMPTEUR AGENTS (demande directe Vince
  30-11, apres la question des visites — « ce sont les visites
  humaines, on n'a pas les visites agents »). GET /traffic.json :
  hits par jour UTC en CLASSE declaree (curl/python/node/go/java/
  browser/verifier/cli/no-ua/other) x SURFACE (site/manifest/route/
  mcp/api/pay/autre). Anonymite structurelle, plus stricte encore
  que moovicut : AUCUN identifiant n'existe — pas de sel necessaire,
  rien a saler ; l'IP n'est jamais lue par le compteur (le hook lit
  UA+path seulement), l'UA brut n'est jamais serialise ; les cles de
  sortie sont un vocabulaire ferme (test t1/t2 structurel). 429/404
  comptent (une visite ratee est une visite ; hook en tete de
  rate_limit, ancre t4). Limites dites : classe = UA DECLARÉE — le
  mensonge d'UA atterrit dans le mauvais panier, c'est le prix du
  sans-fingerprint, refuse comme option. Volume /data + TRAFFIC_FILE
  pour survivre aux redeploys ; sans volume, stored:false annonce la
  remise a zero. Zero ligne TABLE, zero octet manifest (marge 3
  preseree ; SKILL-MINI serre de 45 octets pour sa ligne, marge 46).

- **167_hermes v1.81.0** : SERIE RECETTES — 4 SHIPPED, 1 RESTEE.
  recipe_consistency_check (invoice_validate_totals x
  rounded_figure_consistency : un dossier, un CONTRADICTED — les deux
  bras, jamais l'un sans l'autre en 2 appels), recipe_payment_run
  (apply + bilan mensuel, aucun nombre reinvente : « paid » est le mot
  de la brique, pas « settled » — corrige a l'ancre live),
  recipe_contact_verify (champ invalide = fait du dossier 200 nomme,
  erreur de contrat = 400 propage ; postal sans pays refuse),
  recipe_iso_bundle (UNE parse, date+semaine+ancrage ; meant_in sans
  run_in refuse — nanobot #408 traverse la recette).
  recipe_iban_ci RESTEE a la confrontation live, pas a l'opinion :
  check_format ne connait PAS 'iban' (jeu ferme 400 lu) et
  validate_iban fait deja casse/espaces/61 pays/BBAN/mod-97 — zero
  capacite ajoutee, DUPLICATE-OF nomme. La recette ne vole pas le
  vocabulaire de sa brique : 'semaine iso 53' reste a date/week
  (b49) — tag de la recette degrade a dessein, consigne.
  17 tests or ancores sur reponses LIVE (3 golds corriges par les
  briques elles-memes : paid, NONE, W29-1). Pins mesures : 237/16/253,
  mcp 242, golden 522, marge 500, suite 2834+2.

- **172_recipe_number_clean (recette, portal-scout)** : RECETTE numbers — un nombre sale/localise -> decimal non ambigu -> arrondi (decimales OU significant figures) -> rendu locale/style, EN UN POST, zero transcription du float intermediaire. Compose TROIS bricks deja shipped, verifies live ce run (gate anti-dup complet joue : live /api/v1/recipes 16 -> 17, proposals proposees+refusees lues, self-fingerprint checkpoint vide) : num_parse (refuse l'ambiguite PAR LE NOM — « 1,234 » -> 400 unparsable_number, ne devine jamais le separateur) -> num_round (Decimal exact, jamais binaire64) -> num_format (table de locales fermee ; fr-FR = espace insécable U+00A0, pas narrow-U+202F — gold corrige par la brique elle-meme). Sibling de recipe_clean_table/clean_json (dirty->clean). Golds ancres sur reponses LIVE : « 1 234,56 » fr-FR -> 1234.56 -> 3 sig figs « 1230 » -> « 1,230 » en-US ; « 1,234 » ambigu -> refuse (recupere par prefer=decimal -> 1.234) ; « 0.456 » -> « 45,60% » de-DE ; « 1234.5 » EUR -> « 1 234,50 € » fr-FR. 11 tests verts (test_bundle172_hermes.py) dont anti-vol de vocabulaire (route « ambiguous amount decimal separator » -> num_parse d'abord ; « clean significant figure » -> recipe en tete). Pins MESURES (jamais devines) : manifest « 240 transforms + 17 recipes » (recettes deduites de TABLE, bump auto), len(TABLE) 256 -> 257 (partition skill-pack), /api/v1/recipes 17 entrees, golden.json/integrity/agent_examples INCHANGES (recette hors corpus — 528 hashes OK), landing rebakee x3 (make_landing.py, budget respecte, 1 carte ajoutee), MCP tools/list 245 INCHANGE (recette en RECIPE_SPECS, pas en MCP_TOOLS — comme 13 des 16). Suite COMPLETE 2947 passed, 5 pre-existants rouges (114 radar / 52 scroll / 55 creed x3). Verdict porte propose = SUSPECT-DUPLICATE (num_format 12 / money_copycheck 11 / json_coerce 11, attache au contrat pas aux mots — ATTENDU pour une composition). Recu porte 475e5dedce869dd20e513d30760e142b8e05ad77ece933850c8d54ecc376994b. Branche recipe/number-clean c021e55, PR draft #4. Ni merge, ni version bump, ni avis public (regle Vince). 
