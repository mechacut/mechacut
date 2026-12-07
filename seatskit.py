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

    # M6: zero total votes must refuse for EVERY method — d'Hondt and
    # Sainte-Laguë used to hand seats to zero-vote lists (200).
    if sum(kept.values()) == 0:
        raise SeatError(
            "total vote is zero — no list has any votes, so a seat "
            "cannot be allocated to nobody (refuse, never divide by a "
            "zero quota)", "votes")

    out, trace, tie = {k: 0 for k in v}, [], None
    if m in ("dhondt", "sainte_lague"):
        step = 1 if m == "dhondt" else 2
        # Gate MONEY_A_FINAL (7464445811 pt 5): the master's full trace — one
        # entry per awarded seat — is the public contract. The heap variant
        # kept the same seats but trimmed the trace; reverted to master.
        # Where no master answer exists at all (it TIMEOUTS on 10**30 seats,
        # same case in the register) a per-seat trace cannot materialise:
        # refuse by name. The sources are silent on a seat maximum — D4 —
        # so this bound is the tool's own, not a domain limit.
        if seats > 10 ** 6:
            raise SeatError(
                "seats %d exceeds 10**6 — a full one-entry-per-seat trace "
                "cannot be materialised and the reference itself never "
                "answers beyond it (TIMEOUT recorded on this very case); "
                "the sources are silent on a seat maximum, this is the "
                "tool's own trace bound" % seats, "seats")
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
        if total == 0:
            raise SeatError(
                "total vote is zero — no list has any votes, so a seat "
                "cannot be allocated to nobody (refuse, never divide by a "
                "zero quota)", "votes")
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
