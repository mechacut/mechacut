"""seatskit — bundle 157 (registre vague-1, recu 7a9c9a00...02b0).

seat_allocation : repartition de sieges a METHODE NOMMEE. La douleur
tracee : money_split (plus fort reste implicite) rendait 29/7 la ou
l'assemblee publiee etait 30/6 — parce que la methode n'etait pas dite.
Ici la methode est un champ OBLIGATOIRE parmi un jeu ferme :

  dhondt        quotients v/1, v/2, v/3... (diviseurs entiers)
  sainte_lague  quotients v/1, v/3, v/5... (impairs)
  hare_lr       quota = total/sieges, part entiere puis plus forts restes

Tout est FRACTION (le reste de Hare est exact, jamais un arrondi de
complaisance). Egalite au dernier siege = tie NOMMEE : le tie-break
(tirage, aine, tete-a-tete) est une regle NATIONALE, hors methode, et la
porte ne l'invente pas. Seuil = exclusion DITE.
"""
from fractions import Fraction

METHODS = ("dhondt", "sainte_lague", "hare_lr")
# lot 5 §4.2 [choice seats]: candidate-list size bound, seats x admitted
# lists, checked before the list is built. Numeric bound: product limit,
# no source decides it — LOREG art. 163 and Code électoral art. 165bis /
# 167 / 168 (opened 2026-12-13) write the quotient method, the door and
# the diviseur, never an input cap. 50 000 leaves every catalogue
# example, corpus pin and test inside (largest seats x lists in use:
# 40 x lists = 120) and turns the §3.3-1 seed (10 000 000 seats x 2 =
# 20 000 000 candidates; base MemoryError -> HTTP 500, kernel OOM-kill
# unbounded) into a named 400.
SEAT_CANDIDATE_BOUND = 50_000


class SeatError(Exception):
    def __init__(self, msg, field):
        super().__init__(msg)
        self.msg, self.field = msg, field


def _frac(x, field):
    try:
        f = Fraction(str(x).strip().replace(",", "."))
    except Exception:
        raise SeatError("%s must be a plain number (%r is not)"
                        % (field, x), field)
    if f < 0:
        raise SeatError("%s must be >= 0 (%s)" % (field, f), field)
    return f


def _s(f):
    return str(f.numerator) if f.denominator == 1 else str(f)


def allocate(method, seats, votes, threshold=None):
    if str(method).strip().lower() not in METHODS:
        raise SeatError(
            "method is required and must be one of %s — the door does "
            "not guess an electoral system from votes alone; money_split "
            "guessing largest-remainder is exactly the 29/7-vs-30/6 bug"
            % ", ".join(METHODS), "method")
    m = str(method).strip().lower()
    if not isinstance(seats, int) or isinstance(seats, bool) or seats <= 0:
        raise SeatError("seats must be a positive integer, got %r"
                        % (seats,), "seats")
    if not isinstance(votes, dict) or not votes:
        raise SeatError("votes must be a non-empty object "
                        "list -> votes", "votes")
    v = {str(k).strip(): _frac(n, "votes[%s]" % k)
         for k, n in votes.items() if str(k).strip()}
    if not v:
        raise SeatError("votes has no usable list name", "votes")
    # lot 5 §4.2 [choice seats]: the candidate list has seats x lists
    # entries (seatskit.py:83-84 builds one per seat per list, then
    # sorts). The §3.3-1 seed, seats=10 000 000 with two lists, builds
    # 20 000 000 Fractions: the base MemoryErrors (HTTP 500 at 1.6 GB
    # rlimit; the kernel OOM-killed the unbounded run at 6.8 GB). The
    # bound is applied to seats x len(v) BEFORE the door and before the
    # list is built — the smallest admitted-list count is 1, so this is
    # the maximal pre-door candidate size. Numeric bound: product limit,
    # no source decides it (LOREG art. 163 and Code électoral art.
    # 165bis-168 write the quotient method and thresholds, not an input
    # cap).
    if seats * len(v) > SEAT_CANDIDATE_BOUND:
        raise SeatError(
            "seats x lists exceeds the fixed input-size bound "
            "(%d candidates): %d x %d = %d; refused before the "
            "candidate list is built" % (SEAT_CANDIDATE_BOUND, seats,
                                         len(v), seats * len(v)),
            "seats")

    excluded, kept = [], dict(v)
    if threshold is not None:
        thr = _frac(threshold, "threshold")
        if thr > 1:  # "5" se lit 5 pour cent ; "0.05" aussi
            thr = thr / 100
        total = sum(v.values())
        for k in sorted(kept):
            if total == 0 or kept[k] / total < thr:
                excluded.append({"list": k,
                                 "share": _s(kept[k] / total * 100
                                            if total else Fraction(0)),
                                 "reason": "under threshold %s%%"
                                           % _s(thr * 100)})
                del kept[k]
        if not kept:
            raise SeatError("every list is under the threshold — no seat "
                            "can be allocated to nobody", "threshold")

    out, trace, tie = {k: 0 for k in v}, [], None
    if m in ("dhondt", "sainte_lague"):
        step = 1 if m == "dhondt" else 2
        cand = [(kept[k] / (1 + step * (i - 1)), k, 1 + step * (i - 1))
                for k in sorted(kept) for i in range(1, seats + 1)]
        cand.sort(key=lambda t: (-t[0], t[1], t[2]))
        winners = cand[:seats]
        contested = len(cand) > seats and cand[seats][0] == winners[-1][0]
        if contested:
            q = winners[-1][0]
            free = [t for t in cand if t[0] > q]
            pool = sorted({t[1] for t in cand if t[0] == q})
            for _, k, d in free:
                out[k] += 1
            trace = ["%s/%s" % (k, d) for _, k, d in free]
            tie = ("the last %d seat(s) tie at quotient %s between %s — "
                   "the divisor method stops here; the tie-break (lot, "
                   "oldest candidate, head-to-head) is a national rule, "
                   "named not invented"
                   % (seats - len(free), _s(q), ", ".join(pool)))
        else:
            for _, k, d in winners:
                out[k] += 1
            trace = ["%s/%s" % (k, d) for _, k, d in winners]
    else:
        total = sum(kept.values())
        quota = total / seats
        base = {k: int(kept[k] / quota) for k in kept}
        rem = sorted(((kept[k] - base[k] * quota, k) for k in sorted(kept)),
                     key=lambda t: (-t[0], t[1]))
        rest = seats - sum(base.values())
        if rest > 0 and len(rem) > rest and rem[rest - 1][0] == rem[rest][0]:
            front = rem[rest - 1][0]
            safe = [k for r, k in rem if r > front]
            border = sorted(k for r, k in rem if r == front)
            out = dict(base)
            for k in safe:
                out[k] += 1
            trace = ["quota=%s" % _s(quota)]
            tie = ("the last %d seat(s) tie on remainder %s between %s — "
                   "largest-remainder stops here; the tie-break is a "
                   "national rule, named not invented"
                   % (rest - len(safe), _s(front), ", ".join(border)))
        else:
            out = dict(base)
            for _, k in rem[:rest]:
                out[k] += 1
            trace = ["quota=%s" % _s(quota)]
    res = {"seats": out, "method": m,
           "total_seats": sum(out.values())}
    if m == "hare_lr":
        res["quota"] = _s(sum(kept.values()) / seats)
    if trace:
        res["trace"] = trace[:seats]
    if excluded:
        res["excluded"] = excluded
    if tie:
        res["tie"] = tie
    return res


# --- Spain and Belgium. seat_allocation above is unchanged. ---
#
# Spain. Ley Orgánica 5/1985, de 19 de junio, del Régimen Electoral
# General (LOREG), artículo 163, consolidated text opened at
# https://www.boe.es/buscar/act.php?id=BOE-A-1985-11672
# (última actualización publicada el 02/07/2026). Word for word:
#
# «1. La atribución de los escaños en función de los resultados del
# escrutinio se realiza conforme a las siguientes reglas:
# a) No se tienen en cuenta aquellas candidaturas que no hubieran
# obtenido, al menos, el 3 por 100 de los votos válidos emitidos en la
# circunscripción.
# b) Se ordenan de mayor a menor, en una columna, las cifras de votos
# obtenidos por las restantes candidaturas.
# c) Se divide el número de votos obtenidos por cada candidatura por 1,
# 2, 3, etcétera, hasta un número igual al de escaños correspondientes a
# la circunscripción, formándose un cuadro similar al que aparece en el
# ejemplo práctico. Los escaños se atribuyen a las candidaturas que
# obtengan los cocientes mayores en el cuadro, atendiendo a un orden
# decreciente.
# d) Cuando en la relación de cocientes coincidan dos correspondientes a
# distintas candidaturas, el escaño se atribuirá a la que mayor número
# total de votos hubiese obtenido. Si hubiera dos candidaturas con igual
# número total de votos, el primer empate se resolverá por sorteo y los
# sucesivos de forma alternativa.
# e) Los escaños correspondientes a cada candidatura se adjudican a los
# candidatos incluidos en ella, por el orden de colocación en que
# aparezcan.
# 2. En las circunscripciones de Ceuta y Melilla será proclamado electo
# el candidato que mayor número de votos hubiese obtenido.»
#
# Artículo 108.4, same law, defines the votos válidos the threshold
# uses: «a cuyos efectos se computarán como votos válidos los obtenidos
# por cada candidatura más los votos en blanco.»
#
# Belgium. Code électoral of 12 April 1894, Justel consolidation opened
# at https://www.ejustice.just.fgov.be/eli/loi/1894/04/12/1894041255/justel
# (mise à jour au 15-07-2025). The amendment markers are part of the
# text Justel shows. Word for word:
#
# «Art. 165bis.[1 Sont seules admises à la répartition des sièges, les
# listes qui ont obtenu au moins 5 % du total général des votes
# valablement exprimés dans la circonscription électorale.]1»
#
# «Art. 166. Le total des bulletins valables favorables à une liste
# constitue le chiffre électoral de celle-ci. Ce total est déterminé,
# pour chaque liste, par l'addition des bulletins de chacune des
# [quatre] sous-catégories visées à l'article 156, § 1, alinéa 2.»
#
# «Art. 167. Le bureau principal de la circonscription électorale
# [1 ...]1 divise successivement par 1, 2, 3, 4, 5, etc. le chiffre
# électoral de chacune des listes et range les quotients dans l'ordre de
# leur importance jusqu'à concurrence d'un nombre total de quotients
# égal à celui des membres à élire. Le dernier quotient sert de diviseur
# électoral. La répartition entre les listes s'opère en attribuant à
# chacune d'elles autant de sièges que son chiffre électoral comprend de
# fois ce diviseur, sauf application de l'article 168. Si une liste
# obtient plus de sièges qu'elle ne porte de candidats, [titulaires et
# suppléants], les sièges non attribués sont ajoutés à ceux revenant aux
# autres listes; la répartition entre celles-ci se fait en poursuivant
# l'opération indiquée à l'alinéa 1, chaque quotient nouveau déterminant,
# en faveur de la liste à laquelle il appartient, l'attribution d'un
# siège.»
#
# «Art. 168. Lorsqu'un siège revient à titre égal à plusieurs listes, il
# est attribué à celle qui a obtenu le chiffre électoral le plus élevé
# et, en cas de parité des chiffres électoraux, à la liste où figure le
# candidat qui, parmi les candidats dont l'élection est en cause, a
# obtenu le plus de [1 suffrages nominatifs,]1 ou subsidiairement, qui
# est le plus âgé.»

ES_URL = "https://www.boe.es/buscar/act.php?id=BOE-A-1985-11672"
BE_URL = ("https://www.ejustice.just.fgov.be/eli/loi/1894/04/12/"
          "1894041255/justel")

ES_GOVERNED = (
    "This allocation is governed by Spain's own law: Ley Orgánica "
    "5/1985, de 19 de junio, del Régimen Electoral General (LOREG), "
    "artículo 163, the rule for the Congreso de los Diputados (Título II). "
    "Municipal seats (art. 180, 5 por 100) and the European Parliament "
    "(art. 216, without 163.1.a) are not applied (%s)." % ES_URL)
BE_GOVERNED = (
    "This allocation is governed by Belgium's own law: Code électoral "
    "belge, Chapter V «De la répartition des sièges pour l'élection du "
    "Sénat et pour l'élection de la Chambre des représentants», "
    "art. 165bis, 167 and 168 (%s)." % BE_URL)

# Artículo 163.1.d, second sentence. A draw is not performed.
ES_SORTEO = (
    "Si hubiera dos candidaturas con igual número total de votos, "
    "el primer empate se resolverá por sorteo y los sucesivos de "
    "forma alternativa.")
# Artículo 163.1.d, first sentence.
ES_MORE_VOTES = (
    "Cuando en la relación de cocientes coincidan dos correspondientes "
    "a distintas candidaturas, el escaño se atribuirá a la que mayor "
    "número total de votos hubiese obtenido.")
# Art. 168, Justel, markers kept.
BE_TIE = (
    "Lorsqu'un siège revient à titre égal à plusieurs listes, il est "
    "attribué à celle qui a obtenu le chiffre électoral le plus élevé "
    "et, en cas de parité des chiffres électoraux, à la liste où figure "
    "le candidat qui, parmi les candidats dont l'élection est en cause, "
    "a obtenu le plus de [1 suffrages nominatifs,]1 ou subsidiairement, "
    "qui est le plus âgé.")
BE_CAP = (
    "Si une liste obtient plus de sièges qu'elle ne porte de candidats, "
    "[titulaires et suppléants], les sièges non attribués sont ajoutés "
    "à ceux revenant aux autres listes; la répartition entre celles-ci "
    "se fait en poursuivant l'opération indiquée à l'alinéa 1, chaque "
    "quotient nouveau déterminant, en faveur de la liste à laquelle il "
    "appartient, l'attribution d'un siège.")


def _seats(seats):
    if not isinstance(seats, int) or isinstance(seats, bool) or seats <= 0:
        raise SeatError("seats must be a positive integer, got %r"
                        % (seats,), "seats")
    return seats


def _lists(votes):
    if not isinstance(votes, dict) or not votes:
        raise SeatError("votes must be a non-empty object "
                        "list -> votes", "votes")
    out = {}
    for k, n in votes.items():
        name = str(k).strip()
        if not name:
            continue
        if name in out:
            raise SeatError("duplicate list name %r" % (name,), "votes")
        out[name] = _frac(n, "votes[%s]" % name)
    if not out:
        raise SeatError("votes has no usable list name", "votes")
    return out


def _optional_number(value, field):
    if value is None:
        return None
    return _frac(value, field)


def _pop_quotient(available, name, value):
    best_i, best_d = None, None
    for i, (q, n, d) in enumerate(available):
        if n == name and q == value and (best_d is None or d < best_d):
            best_i, best_d = i, d
    if best_i is None:
        raise SeatError("internal: quotient missing for %s" % name, "votes")
    return available.pop(best_i)


class _QuotientPool:
    """lot 5 mismatch fix (structure only, zero semantic drift):
    allocate_es/allocate_be selected the next quotient with max() over
    the whole candidate LIST, once per seat — O(seats^2 x lists).
    Measured on a04d46d3: allocate_es(5000, two lists, valid_votes)
    = 36.4 s; 25 000 did not finish in 150 s. The 50 000 candidate
    bound of §4.2 does not make that a terminating budget, so the
    selection structure is fixed at the cause. This class keeps the
    exact multiset semantics of the old list:
      - names_at order = admitted-insertion order = first-seen order
        in the old list build (`for n in admitted for d in ...`),
      - pop(n, q) returns the smallest live d for (n, q), the old
        _pop_quotient pick,
      - count(n, q) = multiplicity of (n, q) (zero-vote lists hold
        many equal quotients; multiplicity is preserved),
      - best(allowed) = max live quotient, optionally ignoring
        capped names, matching the old pool_src filter,
      - kth(k) = the k-th largest quotient counting duplicates
        (the art. 167 diviseur, previously ranked[k-1][0]).
    Quotients are the same Fraction values in the same order of
    construction; no float is introduced."""

    def __init__(self, admitted, seats):
        self.order = list(admitted)
        self.deques = [None] * len(self.order)
        self.idx = {n: i for i, n in enumerate(self.order)}
        self.live = {}                  # q -> count
        for n in self.order:
            dmap = {}
            for d in range(1, seats + 1):
                q = admitted[n] / d
                dq = dmap.get(q)
                if dq is None:
                    dq = dmap[q] = __import__("collections").deque()
                dq.append(d)
                self.live[q] = self.live.get(q, 0) + 1
            self.deques[self.idx[n]] = dmap
        self.vals = sorted(self.live, reverse=True)
        self._vi = 0

    def _advance(self):
        while self._vi < len(self.vals) and self.live[self.vals[self._vi]] == 0:
            self._vi += 1

    def best(self, allowed=None):
        self._advance()
        for i in range(self._vi, len(self.vals)):
            q = self.vals[i]
            if self.live[q] == 0:
                continue
            if allowed is None:
                return q
            for j, dmap in enumerate(self.deques):
                if allowed(self.order[j]) and dmap.get(q):
                    return q
        return None

    def names_at(self, q, allowed=None):
        out = []
        for j, n in enumerate(self.order):
            dmap = self.deques[j]
            if dmap.get(q) and (allowed is None or allowed(n)):
                out.append(n)
        return out

    def count(self, n, q):
        dq = self.deques[self.idx[n]].get(q)
        return len(dq) if dq else 0

    def pop(self, n, q):
        dmap = self.deques[self.idx[n]]
        dq = dmap.get(q)
        if not dq:
            raise SeatError("internal: quotient missing for %s" % n,
                            "votes")
        d = dq.popleft()
        if not dq:
            del dmap[q]
        self.live[q] -= 1
        return (q, n, d)

    def kth(self, k):
        """k-th largest counting duplicates (1-based)."""
        run = 0
        for q in self.vals:
            run += self.live[q]
            if run >= k:
                return q
        raise SeatError("internal: fewer quotients than seats", "seats")


def _names_at(available, value):
    seen = []
    for q, n, _d in available:
        if q == value and n not in seen:
            seen.append(n)
    return seen


def _count_at(available, name, value):
    return sum(1 for q, n, _d in available if n == name and q == value)


def _whole_ballots(votes, valid, blank):
    """A voto and a bulletin are one ballot each. Called only from
    allocate_es and allocate_be; allocate keeps using _frac as before."""
    bad = []
    for name, n in votes.items():
        if n.denominator != 1:
            bad.append("votes[%s]" % name)
    if valid is not None and valid.denominator != 1:
        bad.append("valid_votes")
    if blank is not None and blank.denominator != 1:
        bad.append("blank")
    if bad:
        raise SeatError(
            "art. 163 counts «votos», art. 166 counts «bulletins "
            "valables», and neither article defines a fraction of a "
            "ballot, so no quotient is formed",
            bad[0])


def allocate_es(seats, votes, valid_votes=None, blank=None):
    """LOREG art. 163, word for word (BOE-A-1985-11672).

    No se tienen en cuenta aquellas candidaturas que no hubieran obtenido, al menos, el 3 por 100 de los votos válidos emitidos en la circunscripción.
    Se ordenan de mayor a menor, en una columna, las cifras de votos obtenidos por las restantes candidaturas.
    Se divide el número de votos obtenidos por cada candidatura por 1, 2, 3, etcétera, hasta un número igual al de escaños correspondientes a la circunscripción, formándose un cuadro similar al que aparece en el ejemplo práctico. Los escaños se atribuyen a las candidaturas que obtengan los cocientes mayores en el cuadro, atendiendo a un orden decreciente.
    Cuando en la relación de cocientes coincidan dos correspondientes a distintas candidaturas, el escaño se atribuirá a la que mayor número total de votos hubiese obtenido. Si hubiera dos candidaturas con igual número total de votos, el primer empate se resolverá por sorteo y los sucesivos de forma alternativa.
    Los escaños correspondientes a cada candidatura se adjudican a los candidatos incluidos en ella, por el orden de colocación en que aparezcan.
    En las circunscripciones de Ceuta y Melilla será proclamado electo el candidato que mayor número de votos hubiese obtenido.
    Art. 108.4: se computarán como votos válidos los obtenidos por cada candidatura más los votos en blanco.
    """
    seats = _seats(seats)
    votes = _lists(votes)
    valid = _optional_number(valid_votes, "valid_votes")
    blancos = _optional_number(blank, "blank")
    _whole_ballots(votes, valid, blancos)
    total = sum(votes.values())
    out = {k: 0 for k in votes}
    not_supplied = [
        "Art. 163.1.e: «Los escaños correspondientes a cada candidatura "
        "se adjudican a los candidatos incluidos en ella, por el orden "
        "de colocación en que aparezcan.» The order of the candidates "
        "was not supplied, so no candidate is named.",
        "Art. 163.2: «En las circunscripciones de Ceuta y Melilla será "
        "proclamado electo el candidato que mayor número de votos "
        "hubiese obtenido.» This transform applies artículo 163.1. "
        "Apartado 2 is a different rule and is not applied.",
    ]
    base = {
        "governed_by": ES_GOVERNED,
        "law_url": ES_URL,
        "seats": out,
        "total_seats": 0,
        "not_supplied": not_supplied,
    }
    if valid is None and blancos is None:
        base["missing"] = [
            "Art. 163.1.a needs the votos válidos emitidos en la "
            "circunscripción («No se tienen en cuenta aquellas "
            "candidaturas que no hubieran obtenido, al menos, el 3 por "
            "100 de los votos válidos emitidos en la circunscripción.»). "
            "They were not supplied. Art. 108.4 counts them as the votes "
            "of each candidature plus the votos en blanco. Neither "
            "valid_votes nor blank was supplied, so the 3 por 100 "
            "exclusion is not applied and no seat is attributed."]
        base["threshold"] = {"applied": False, "rule": "3 por 100"}
        return base
    if blancos is not None:
        computed = total + blancos
    else:
        computed = None
    if valid is not None and computed is not None and valid != computed:
        raise SeatError(
            "valid_votes (%s) is not the candidature votes plus the "
            "votos en blanco (%s). Art. 108.4: «se computarán como votos "
            "válidos los obtenidos por cada candidatura más los votos en "
            "blanco.»" % (_s(valid), _s(computed)), "valid_votes")
    if valid is None:
        valid = computed
        basis = ("art. 108.4: votos de cada candidatura más los votos "
                 "en blanco supplied")
    else:
        basis = "valid_votes supplied as the votos válidos emitidos"
    if valid < total:
        raise SeatError(
            "votos válidos emitidos (%s) are less than the sum of the "
            "candidature votes (%s). Art. 108.4 counts the candidature "
            "votes plus the votos en blanco." % (_s(valid), _s(total)),
            "valid_votes")
    if valid == 0:
        raise SeatError(
            "votos válidos emitidos are 0. Art. 163.1.a states the 3 por "
            "100 of that figure, and the percentage of 0 is not defined "
            "by the article.", "valid_votes")
    thr = Fraction(3, 100)
    excluded, admitted = [], {}
    for name, n in votes.items():
        if n / valid < thr:
            excluded.append({
                "list": name,
                "votes": _s(n),
                "share": _s(n / valid * 100),
                "reason": "under 3 por 100 of the votos válidos emitidos "
                          "(art. 163.1.a)",
            })
        else:
            admitted[name] = n
    # Art. 163.1.b: column, greatest votes first. Equal totals are not
    # ranked by the article; the name order below awards no seat.
    column = sorted(admitted, key=lambda n: (-admitted[n], n))
    # lot 5 [choice seats]: bound the 20 000 000-Fraction build of
    # §3.3-1 before it happens (see SEAT_CANDIDATE_BOUND).
    if seats * len(admitted) > SEAT_CANDIDATE_BOUND:
        raise SeatError(
            "seats x admitted lists exceeds the fixed input-size "
            "bound (%d candidates): %d x %d = %d; refused before the "
            "cuadro de art. 163.1.c is built"
            % (SEAT_CANDIDATE_BOUND, seats, len(admitted),
               seats * len(admitted)), "seats")
    res = dict(base)
    res["threshold"] = {
        "applied": True,
        "rule": "3 por 100",
        "valid_votes": _s(valid),
        "basis": basis,
    }
    res["column"] = column
    if any(admitted[a] == admitted[b]
           for i, a in enumerate(column) for b in column[i + 1:]):
        res["column_order"] = (
            "Art. 163.1.b orders the column by votes. It does not rank "
            "equal totals. Names with equal votes are listed "
            "alphabetically and that order attributes no seat.")
    if excluded:
        res["excluded"] = excluded
    if not admitted:
        res["missing"] = [
            "Art. 163.1.c has no remaining candidature: every list is "
            "under the 3 por 100. No quotient is formed."]
        return res
    available = _QuotientPool(admitted, seats)
    remaining = seats
    trace = []
    paired = False
    more_votes = False
    tie_lists, unresolved = None, 0
    while remaining:
        best = available.best()
        if best is None:
            break
        pool = available.names_at(best)
        top = max(votes[n] for n in pool)
        leaders = [n for n in pool if votes[n] == top]
        if len(leaders) == 1:
            n = leaders[0]
            _q, _n, d = available.pop(n, best)
            out[n] += 1
            trace.append("%s/%s" % (n, d))
            remaining -= 1
            if len(pool) > 1:
                more_votes = True
            continue
        if len(leaders) > 2 and remaining >= len(leaders):
            for n in sorted(leaders):
                _q, _n, d = available.pop(n, best)
                out[n] += 1
                trace.append("%s/%s" % (n, d))
            remaining -= len(leaders)
            continue
        if len(leaders) > 2:
            tie_lists = sorted(leaders)
            unresolved = remaining
            res["note"] = (
                "%s unresolved because art. 163.1.d states the "
                "tie-break for two candidatures and states no rule for "
                "more than two equal lists."
                % ("The remaining seat is" if remaining == 1
                   else "The remaining %d seats are" % remaining))
            break
        a, b = leaders
        while (available.count(a, best)
               and available.count(b, best) and remaining >= 2):
            for n in sorted((a, b)):
                _q, _n, d = available.pop(n, best)
                out[n] += 1
                trace.append("%s/%s" % (n, d))
            remaining -= 2
            paired = True
        if (remaining >= 1 and available.count(a, best)
                and available.count(b, best)):
            tie_lists = sorted((a, b))
            unresolved = remaining
            break
    res["total_seats"] = sum(out.values())
    if trace:
        res["trace"] = trace
    if more_votes:
        res["quotient_tie_by_total_votes"] = ES_MORE_VOTES
    if paired:
        res["lot_does_not_change_counts"] = (
            "Art. 163.1.d draws the first tie by lot and alternates the "
            "following ones. An even number of those tied seats between "
            "the same two candidatures gives each the same count, so "
            "the draw does not change the counts. The trace lists each "
            "such pair in list-name order and does not draw the lot.")
    if tie_lists:
        res["tie"] = ES_SORTEO
        res["tie_lists"] = tie_lists
        res["unresolved_seats"] = unresolved
    return res


def _contender_fracs(contenders, names):
    if contenders is None:
        return {}
    if not isinstance(contenders, dict):
        raise SeatError("contenders must be an object list -> "
                        "{suffrages_nominatifs, age}", "contenders")
    out = {}
    for k, raw in contenders.items():
        name = str(k).strip()
        if name not in names:
            raise SeatError("contenders[%s] is not a list in votes"
                            % name, "contenders")
        if not isinstance(raw, dict):
            raise SeatError("contenders[%s] must be an object" % name,
                            "contenders")
        item = {}
        if raw.get("suffrages_nominatifs") is not None:
            item["suffrages_nominatifs"] = _frac(
                raw["suffrages_nominatifs"],
                "contenders[%s].suffrages_nominatifs" % name)
            if item["suffrages_nominatifs"].denominator != 1:
                raise SeatError(
                    "art. 168 compares «suffrages nominatifs», and the "
                    "article defines no fraction of a ballot, so no "
                    "comparison is made",
                    "contenders[%s].suffrages_nominatifs" % name)
        if raw.get("age") is not None:
            item["age"] = _frac(raw["age"], "contenders[%s].age" % name)
            if item["age"] < 0:
                raise SeatError("age must be >= 0", "contenders")
        out[name] = item
    return out


def _resolve_be(pool, votes, contenders, used):
    """Art. 168, one seat. Returns (winner, blocker).

    blocker is None when the article names a list. Otherwise it says
    which input is missing, or that the article has run out of rules.
    """
    top = max(votes[n] for n in pool)
    grp = [n for n in pool if votes[n] == top]
    if len(grp) == 1:
        return grp[0], None
    missing = []
    noms = {}
    for n in grp:
        if n in used:
            missing.append(n)
            continue
        item = contenders.get(n) or {}
        if "suffrages_nominatifs" not in item:
            missing.append(n)
            continue
        noms[n] = item["suffrages_nominatifs"]
    if missing:
        return None, {
            "step": "suffrages_nominatifs",
            "lists": sorted(missing),
        }
    topn = max(noms.values())
    grp2 = [n for n in grp if noms[n] == topn]
    if len(grp2) == 1:
        used.add(grp2[0])
        return grp2[0], None
    missing_age, ages = [], {}
    for n in grp2:
        item = contenders.get(n) or {}
        if "age" not in item:
            missing_age.append(n)
            continue
        ages[n] = item["age"]
    if missing_age:
        return None, {"step": "age", "lists": sorted(missing_age)}
    topa = max(ages.values())
    grp3 = [n for n in grp2 if ages[n] == topa]
    if len(grp3) == 1:
        used.add(grp3[0])
        return grp3[0], None
    return None, {"step": "silent", "lists": sorted(grp3)}


def allocate_be(seats, votes, valid_votes=None, candidates=None,
                contenders=None):
    """Code électoral belge art. 165bis, 166, 167 and 168, Justel, word for word, amendment markers kept.

    Art. 165bis.[1 Sont seules admises à la répartition des sièges, les listes qui ont obtenu au moins 5 % du total général des votes valablement exprimés dans la circonscription électorale.]1
    Art. 166. Le total des bulletins valables favorables à une liste constitue le chiffre électoral de celle-ci. Ce total est déterminé, pour chaque liste, par l'addition des bulletins de chacune des [quatre] sous-catégories visées à l'article 156, § 1, alinéa 2.
    Art. 167. Le bureau principal de la circonscription électorale [1 ...]1 divise successivement par 1, 2, 3, 4, 5, etc. le chiffre électoral de chacune des listes et range les quotients dans l'ordre de leur importance jusqu'à concurrence d'un nombre total de quotients égal à celui des membres à élire. Le dernier quotient sert de diviseur électoral. La répartition entre les listes s'opère en attribuant à chacune d'elles autant de sièges que son chiffre électoral comprend de fois ce diviseur, sauf application de l'article 168. Si une liste obtient plus de sièges qu'elle ne porte de candidats, [titulaires et suppléants], les sièges non attribués sont ajoutés à ceux revenant aux autres listes; la répartition entre celles-ci se fait en poursuivant l'opération indiquée à l'alinéa 1, chaque quotient nouveau déterminant, en faveur de la liste à laquelle il appartient, l'attribution d'un siège.
    Art. 168. Lorsqu'un siège revient à titre égal à plusieurs listes, il est attribué à celle qui a obtenu le chiffre électoral le plus élevé et, en cas de parité des chiffres électoraux, à la liste où figure le candidat qui, parmi les candidats dont l'élection est en cause, a obtenu le plus de [1 suffrages nominatifs,]1 ou subsidiairement, qui est le plus âgé.
    """
    seats = _seats(seats)
    votes = _lists(votes)
    valid = _optional_number(valid_votes, "valid_votes")
    _whole_ballots(votes, valid, None)
    info = _contender_fracs(contenders, set(votes))
    out = {k: 0 for k in votes}
    not_supplied = [
        "Art. 166: «Ce total est déterminé, pour chaque liste, par "
        "l'addition des bulletins de chacune des [quatre] "
        "sous-catégories visées à l'article 156, § 1, alinéa 2.» Those "
        "sub-categories were not supplied. The figure supplied for each "
        "list is used as its chiffre électoral. The four sub-categories "
        "are not reconstructed.",
    ]
    base = {
        "governed_by": BE_GOVERNED,
        "law_url": BE_URL,
        "seats": out,
        "total_seats": 0,
        "not_supplied": not_supplied,
    }
    if valid is None:
        base["missing"] = [
            "Art. 165bis needs the total général des votes valablement "
            "exprimés dans la circonscription électorale («Sont seules "
            "admises à la répartition des sièges, les listes qui ont "
            "obtenu au moins 5 % du total général des votes valablement "
            "exprimés dans la circonscription électorale.»). It was not "
            "supplied. The sum of the chiffres électoraux is not that "
            "total, so the 5 % admission is not applied and no seat is "
            "attributed."]
        base["threshold"] = {"applied": False, "rule": "5 %"}
        return base
    total = sum(votes.values())
    if valid < total:
        raise SeatError(
            "the total général des votes valablement exprimés (%s) is "
            "less than the sum of the chiffres électoraux (%s). Art. 166 "
            "makes each chiffre électoral a total of valid ballots for "
            "that list, so it cannot exceed the general total."
            % (_s(valid), _s(total)), "valid_votes")
    if valid == 0:
        raise SeatError(
            "the total général des votes valablement exprimés is 0. "
            "Art. 165bis states 5 % of that total, and the percentage "
            "of 0 is not defined by the article.", "valid_votes")
    caps = None
    if candidates is None:
        not_supplied.append(
            "Art. 167: «%s» The number of candidats titulaires et "
            "suppléants was not supplied, so this cap is not applied."
            % BE_CAP)
    else:
        if not isinstance(candidates, dict):
            raise SeatError(
                "candidates must be an object list -> number of "
                "titulaires et suppléants", "candidates")
        caps = {}
        for k, n in candidates.items():
            name = str(k).strip()
            if name not in votes:
                raise SeatError("candidates[%s] is not a list in votes"
                                % name, "candidates")
            if not isinstance(n, int) or isinstance(n, bool) or n < 0:
                raise SeatError(
                    "candidates[%s] must be a non-negative integer "
                    "(titulaires et suppléants)" % name, "candidates")
            caps[name] = n
        absent = [n for n in votes if n not in caps]
        if absent:
            not_supplied.append(
                "Art. 167 asks for the candidats titulaires et "
                "suppléants of %s. That number was not supplied, so "
                "the cap is not applied to %s."
                % (", ".join(absent), ", ".join(absent)))
    thr = Fraction(5, 100)
    excluded, admitted = [], {}
    for name, n in votes.items():
        if n / valid < thr:
            excluded.append({
                "list": name,
                "votes": _s(n),
                "share": _s(n / valid * 100),
                "reason": "under 5 % of the total général des votes "
                          "valablement exprimés (art. 165bis)",
            })
        else:
            admitted[name] = n
    res = dict(base)
    res["not_supplied"] = not_supplied
    res["threshold"] = {
        "applied": True,
        "rule": "5 %",
        "valid_votes": _s(valid),
        "basis": "valid_votes supplied as the total général des votes "
                 "valablement exprimés",
    }
    if excluded:
        res["excluded"] = excluded
    # lot 5 [choice seats]: same bound as allocate/allocate_es, before
    # the art. 167 quotient list is built.
    if seats * len(admitted) > SEAT_CANDIDATE_BOUND:
        raise SeatError(
            "seats x admitted lists exceeds the fixed input-size "
            "bound (%d candidates): %d x %d = %d; refused before the "
            "rang des quotients d'art. 167 est construit"
            % (SEAT_CANDIDATE_BOUND, seats, len(admitted),
               seats * len(admitted)), "seats")
    if caps is None:
        res["candidate_cap"] = "not applied"
    else:
        res["candidate_cap"] = "applied"
    if not admitted:
        res["missing"] = [
            "Art. 167 has no admitted list: every list is under the "
            "5 % of art. 165bis. No quotient is formed."]
        return res
    available = _QuotientPool(admitted, seats)
    # «Le dernier quotient sert de diviseur électoral.» The value at
    # position `seats` is defined even when several quotients are equal.
    diviseur = available.kth(seats)
    res["diviseur_electoral"] = _s(diviseur)
    if diviseur == 0:
        res["missing"] = [
            "The diviseur électoral is 0. Art. 167 attributes to each "
            "list as many seats as its chiffre électoral contains that "
            "divisor a whole number of times. Division by zero is not "
            "defined by the article, so no seat is attributed."]
        return res
    remaining = seats
    trace = []
    used = set()
    blocker = None
    while remaining:
        allowed = None if caps is None else (
            lambda n: n not in caps or out[n] < caps[n])
        best = available.best(allowed)
        if best is None:
            res["silent"] = (
                "Art. 167 gives the seats a list cannot take, because "
                "it has more seats than candidats [titulaires et "
                "suppléants], to the other lists. Every remaining list "
                "is at the number of candidates supplied. The article "
                "does not name a further recipient, so these seats are "
                "left unattributed.")
            res["unresolved_seats"] = remaining
            break
        pool = available.names_at(best, allowed)
        # Art. 167 gives each list as many seats as its chiffre
        # contains the diviseur. Art. 168 applies only when a seat
        # belongs equally to more lists than can receive it.
        blocker = None
        by_chiffre = {}
        for n in pool:
            by_chiffre.setdefault(votes[n], []).append(n)
        for chiffre in sorted(by_chiffre, reverse=True):
            if remaining == 0:
                break
            grp = by_chiffre[chiffre]
            if len(grp) <= remaining:
                for n in sorted(grp):
                    _q, _n, d = available.pop(n, best)
                    out[n] += 1
                    trace.append("%s/%s" % (n, d))
                    remaining -= 1
                continue
            winner, blocker = _resolve_be(grp, votes, info, used)
            if blocker is not None:
                break
            _q, _n, d = available.pop(winner, best)
            out[winner] += 1
            trace.append("%s/%s" % (winner, d))
            remaining -= 1
            break
        if blocker is not None:
            break
    res["total_seats"] = sum(out.values())
    if trace:
        res["trace"] = trace
    if blocker is not None:
        res["tie"] = BE_TIE
        res["tie_lists"] = blocker["lists"]
        res["unresolved_seats"] = remaining
        if blocker["step"] == "suffrages_nominatifs":
            res["missing"] = [
                "Art. 168 needs the suffrages nominatifs of the "
                "candidate dont l'élection est en cause on %s. They "
                "were not supplied (a further candidate on a list "
                "already compared is not invented). The seat is not "
                "attributed." % ", ".join(blocker["lists"])]
        elif blocker["step"] == "age":
            res["missing"] = [
                "Art. 168, the chiffres électoraux and the suffrages "
                "nominatifs being equal, needs the age of the candidate "
                "dont l'élection est en cause on %s («qui est le plus "
                "âgé»). Age was not supplied. The seat is not "
                "attributed." % ", ".join(blocker["lists"])]
        else:
            res["silent"] = (
                "Art. 168 stops at the oldest candidate. These "
                "candidates are equally old, and the article says "
                "nothing further, so the seat is not attributed: %s."
                % ", ".join(blocker["lists"]))
    return res
