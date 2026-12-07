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
import heapq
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
    trace_omitted = None
    if m in ("dhondt", "sainte_lague"):
        step = 1 if m == "dhondt" else 2
        # Gate follow-up 7471117828, both hold: (a) the allocation is A2's fast
        # algorithm for EVERY seat count — no ceiling, no 400 on seats (D4:
        # the sources are silent on a maximum, Gate verified A2 green);
        # (b) the per-seat trace is the master's full one, one entry per
        # seat, up to 10**6 seats — beyond that the response stays 200 with
        # the allocation and the trace is omitted, by a named field.
        if seats > 10 ** 6:
            total = sum(kept.values())
            for k, vote_count in kept.items():
                out[k] = max(0, int(seats * vote_count // total) - 1)
            candidates = []
            for k in sorted(kept):
                divisor = 1 + step * out[k]
                heapq.heappush(candidates, (-kept[k] / divisor, k, divisor))
            remaining = seats - sum(out.values())
            winners = []
            for _ in range(remaining + 1):
                neg_q, k, divisor = heapq.heappop(candidates)
                q = -neg_q
                winners.append((q, k, divisor))
                heapq.heappush(candidates,
                               (-kept[k] / (divisor + step), k,
                                divisor + step))
            if (remaining
                    and winners[remaining - 1][0] == winners[remaining][0]):
                q = winners[remaining - 1][0]
                safe = [w for w in winners[:remaining] if w[0] > q]
                for _, name, _ in safe:
                    out[name] += 1
                pool = sorted({name for wq, name, _ in winners
                               if wq == q})
                tie = ("the last %d seat(s) tie at quotient %s between %s — "
                       "the divisor method stops here; the tie-break (lot, "
                       "oldest candidate, head-to-head) is a national rule, "
                       "named not invented"
                       % (remaining - len(safe), _s(q), ", ".join(pool)))
            else:
                for _, name, divisor in winners[:remaining]:
                    out[name] += 1
            trace_omitted = (
                "per-seat trace omitted beyond 10**6 seats — a full "
                "one-entry-per-seat trace of %d entries cannot "
                "materialise; the allocation above is the same exact-"
                "quotient result the divisor loop produces; the sources "
                "are silent on a seat maximum, this omission bound is "
                "the tool's own" % seats)
        else:
            # Gate MONEY_A_FINAL (7464445811 pt 5): the master's full trace,
            # one entry per awarded seat — the heap variant trimmed it.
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
    if trace_omitted:
        res["trace_omitted"] = trace_omitted
    if excluded:
        res["excluded"] = excluded
    if tie:
        res["tie"] = tie
    return res
