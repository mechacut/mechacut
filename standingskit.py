"""standingskit — bundle 157 (registre Skew, recu 9ea0b72c...6a7f).

standings_tiebreak_named : classement sportif dont le DEPARTAGE EST
CALCULE, pas fourni. La douleur mesuree (B9 ee549ecc) : deux ordres
LaLiga faux — les modeles trient sur la difference particuliere
generale quand la regle RFEF 2019 prescrit le face-a-face entre ex
aequo. sort_multi ne peut rien ici : il trie des CLES DONNEES ; le
face-a-face est un CALCUL sur les rencontres.

Registres de regles (jeu ferme, nommes) :
  laliga_rfef_2019      points ; points en rencontres directes entre ex
                        aequo ; difference particuliere directe ; puis
                        difference generale ; puis buts.
  goal_diff_then_goals  points ; difference ; buts.

Un groupe egal apres tous les criteres est rendu tie_unresolved, jamais
un ordre alphabetique invente.
"""


class StandingsError(Exception):
    def __init__(self, msg, field):
        super().__init__(msg)
        self.msg, self.field = msg, field


REGULATIONS = {
    "laliga_rfef_2019": ["points", "head_to_head_points",
                         "head_to_head_goal_diff", "goal_diff",
                         "goals_scored"],
    "goal_diff_then_goals": ["points", "goal_diff", "goals_scored"],
}


def rank(regulation, teams, results=None, points_win=3, points_draw=1):
    reg = str(regulation or "").strip().lower()
    if reg not in REGULATIONS:
        raise StandingsError("regulation must be a NAMED tie-break "
                             "rulebook, one of %s — the door does not "
                             "invent a league's order"
                             % ", ".join(sorted(REGULATIONS)),
                             "regulation")
    if not isinstance(teams, list) or not teams:
        raise StandingsError("teams must be a non-empty list", "teams")
    names = [str(t.get("name", "")).strip() for t in teams]
    if any(not n for n in names) or len(set(names)) != len(names):
        raise StandingsError("teams need unique non-empty names", "teams")
    results = results or []
    for r in results:
        for side in ("home", "away"):
            if r.get(side) not in names:
                raise StandingsError("result references a team absent "
                                     "from the table: %s" % r.get(side),
                                     "results")
    pw, pd = int(points_win), int(points_draw)

    def table(group=None):
        """points/buts : lignes declarees quand il y en a, sinon
        rencontres ; group donne = rencontres DIRECTES uniquement.

        RFEF Reglamento General, CD 24.04.2025, Art. 224.3 b): the
        head-to-head tally considers únicamente the matches played
        among the tied clubs. Season gf/ga/points are not a baseline.
        """
        if group is not None:
            acc = {t["name"]: {"p": 0, "gf": 0, "ga": 0,
                               "declared": False}
                   for t in teams if t["name"] in group}
        else:
            acc = {t["name"]: {"p": int(t.get("won", 0)) * pw +
                               int(t.get("drawn", 0)) * pd,
                               "gf": int(t.get("gf", 0)),
                               "ga": int(t.get("ga", 0)),
                               "declared": any(k in t for k in
                                              ("won", "drawn", "gf"))}
                   for t in teams}
        for r in results:
            if group is not None and not (r["home"] in group and
                                          r["away"] in group):
                continue
            h, a = acc[r["home"]], acc[r["away"]]
            hg, ag = int(r["hg"]), int(r["ag"])
            if group is not None or not h["declared"]:
                h["gf"] += hg
                h["ga"] += ag
                a["gf"] += ag
                a["ga"] += hg
            if group is not None:
                h["p"] += pw if hg > ag else (pd if hg == ag else 0)
                a["p"] += pw if ag > hg else (pd if hg == ag else 0)
            elif not h["declared"]:
                pass  # points deja comptes ci-dessus seulement en h2h ;
                # sans lignes declarees, les points viennent des resultats
        if group is None and not any(x["declared"] for x in acc.values()):
            acc = {t["name"]: {"p": 0, "gf": 0, "ga": 0, "declared": False}
                   for t in teams}
            for r in results:
                h, a = acc[r["home"]], acc[r["away"]]
                hg, ag = int(r["hg"]), int(r["ag"])
                h["gf"] += hg
                h["ga"] += ag
                a["gf"] += ag
                a["ga"] += hg
                h["p"] += pw if hg > ag else (pd if hg == ag else 0)
                a["p"] += pw if ag > hg else (pd if hg == ag else 0)
        return acc

    A = table()
    crit_fun = {
        "points": lambda g, n: A[n]["p"],
        "goal_diff": lambda g, n: A[n]["gf"] - A[n]["ga"],
        "goals_scored": lambda g, n: A[n]["gf"],
    }

    def h2h(field):
        def f(g, n):
            t = table(set(g))
            return t[n]["gf"] - t[n]["ga"] if field == "diff" else t[n]["p"]
        return f
    crit_fun["head_to_head_points"] = h2h("points")
    crit_fun["head_to_head_goal_diff"] = h2h("diff")

    order, decided_by, unresolved = [], {}, []

    def partition(group, crits, depth):
        if len(group) == 1:
            order.append(group[0])
            return
        if not crits:
            block = sorted(group)
            unresolved.extend(block)
            order.extend(block)
            return
        c, rest = crits[0], crits[1:]
        buckets = {}
        for n in group:
            buckets.setdefault(crit_fun[c](group, n), []).append(n)
        for val in sorted(buckets, reverse=True):
            bg = buckets[val]
            if len(bg) == 1:
                order.extend(bg)
                decided_by[bg[0]] = c if depth else "points"
            else:
                # le critere c SEPARAIT ce bloc : il est decide par c
                # seulement si la recursion s'arrete ici faute de suite
                sub = list(order)
                partition(bg, rest, depth + 1)
                if not decided_by.get(bg[0]):
                    for n in bg:
                        decided_by.setdefault(n, c)

    order = []
    # premier niveau : points ; puis departages
    buckets = {}
    for n in names:
        buckets.setdefault(A[n]["p"], []).append(n)
    for val in sorted(buckets, reverse=True):
        bg = sorted(buckets[val], key=lambda n: (-(A[n]["gf"] - A[n]["ga"]),
                                                 -A[n]["gf"], n))
        if len(bg) == 1:
            order.extend(bg)
            decided_by[bg[0]] = "points"
        else:
            before = list(order)
            partition(bg, REGULATIONS[reg][1:], 1)
            for n in bg:
                decided_by.setdefault(n, REGULATIONS[reg][1])
    res = {"order": order, "regulation": reg,
           "points": {n: A[n]["p"] for n in names},
           "decided_by": decided_by}
    if unresolved:
        res["tie_unresolved"] = unresolved
    return res
