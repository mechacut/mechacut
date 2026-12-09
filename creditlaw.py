"""Annual percentage rate of charge, two markets.

EU: Directive (EU) 2023/2225 Article 30 and Annex III.
    https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32023L2225
    Article 30(1): "The annual percentage rate of charge shall be
    calculated in accordance with the mathematical formula set out in
    Part I of Annex III. It shall equate, on an annual basis, to the
    present value of all commitments (drawdowns, repayments and
    charges), future or existing, agreed by the creditor and the
    consumer."
    Annex III, Part I: "The basic equation, which establishes the
    annual percentage rate of charge (APR), equates, on an annual
    basis, the total present value of drawdowns on the one hand and
    the total present value of repayments and payments of charges on
    the other hand". The summation glyph did not survive text
    extraction. The symbols the annex defines are used as printed:
    C_k (1+X)^(-t_k) on the drawdown side, D_l (1+X)^(-s_l) on the
    repayment-and-charge side. Remark (e): the single-sum balance of
    flows S is zero when the flows are equivalent.
    Remark (c): "A year is presumed to have 365 days (or 366 days for
    leap years), 52 weeks or 12 equal months. A month is presumed to
    have 30,41666 days (i.e. 365/12) regardless of whether or not it
    is a leap year."
    Remark (d): "The result of the calculation shall be expressed with
    an accuracy of at least one decimal place. If the figure at the
    following decimal place is greater than or equal to 5, the figure
    at that particular decimal place shall be increased by one."

US: 12 CFR Part 1026 Appendix J.
    https://www.ecfr.gov/current/title-12/chapter-X/part-1026/appendix-Appendix%20J%20to%20Part%201026
    (a)(1): "the annual percentage rate for other than open-end credit
    transactions shall be determined in accordance with either the
    actuarial method or the United States Rule method."
    (a)(2): "Under the actuarial method, at the end of each unit-period
    (or fractional unit-period) the unpaid balance of the amount
    financed is increased by the finance charge earned during that
    period and is decreased by the total payment (if any) made at the
    end of that period."
    (a)(3): "under the United States Rule method, at the end of each
    payment period, the unpaid balance of the amount financed is
    increased by the finance charge earned during that payment period
    and is decreased by the payment made at the end of that payment
    period. If the payment is less than the finance charge earned, the
    adjustment of the unpaid balance of the amount financed is
    postponed until the end of the next payment period."
    (b)(1): "The annual percentage rate shall be the nominal annual
    percentage rate determined by multiplying the unit-period rate by
    the number of unit-periods in a year."
    (b)(5)(ii): "If the unit-period is a month, there are 12
    unit-periods per year."
    (b)(6): "The percentage rate of finance charge for a fraction (less
    than 1) of a unit-period shall be equal to such fraction multiplied
    by the percentage rate of finance charge per unit-period."
    The summation figure in (b)(8) is an image and was not recovered as
    text. The rate solved here is the unit-period rate that brings the
    (a)(2) or (a)(3) balance to zero, which (a)(2) says is consistent
    with (b)(8). The figure's notation is not invented.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

EU_URL = ("https://eur-lex.europa.eu/legal-content/EN/TXT/"
          "?uri=CELEX%3A32023L2225")
US_URL = ("https://www.ecfr.gov/current/title-12/chapter-X/part-1026/"
          "appendix-Appendix%20J%20to%20Part%201026")

EU_BASES = ("365_days", "366_days", "52_weeks", "12_equal_months")
US_METHODS = ("actuarial", "united_states_rule")


class CreditLawError(Exception):
    pass


def _d(value, name):
    try:
        x = Decimal(str(value))
    except Exception:
        raise CreditLawError("%s must be a number, got %r" % (name, value))
    if not x.is_finite():
        raise CreditLawError("%s must be finite" % name)
    return x


def _flows(items, name):
    if not isinstance(items, list):
        raise CreditLawError("%s must be a list of {amount, t_years}" % name)
    out = []
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            raise CreditLawError("%s[%d] must be an object" % (name, i))
        amt = _d(item.get("amount"), "%s[%d].amount" % (name, i))
        if amt < 0:
            raise CreditLawError("%s[%d].amount is negative" % (name, i))
        t = _d(item.get("t_years"), "%s[%d].t_years" % (name, i))
        if t < 0:
            raise CreditLawError("%s[%d].t_years is negative — Annex III "
                                 "measures the interval from the first "
                                 "drawdown, and t1 = 0" % (name, i))
        out.append((amt, t))
    return out


def _one_decimal(percent):
    """Annex III remark (d): at least one decimal; the next digit >= 5
    increases that decimal by one. ROUND_HALF_UP is that rule."""
    q = percent.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    # A residual that quantizes to zero must not print as "-0.0".
    return q.copy_abs() if q == 0 else q


def _solve_rate(signed, lo, hi):
    """signed: list of (amount, t) with drawdowns positive and payments
    negative. Find X in (lo, hi) such that the present-value sum is 0."""
    def s(x):
        base = Decimal(1) + x
        total = Decimal(0)
        for amt, t in signed:
            total += amt * (base ** (-t))
        return total

    # Annex III remark (e): S, the present balance of flows, is zero.
    # When the flows already balance at X = 0, that root is the rate.
    # This is the same equation, not a second formula.
    at_zero = s(Decimal(0))
    if at_zero == 0:
        return Decimal(0)
    flo, fhi = s(lo), s(hi)
    if flo == 0:
        return lo
    if fhi == 0:
        return hi
    if flo * fhi > 0:
        return None
    with localcontext() as ctx:
        ctx.prec = 50
        a, b = lo, hi
        fa = s(a)
        for _ in range(200):
            mid = (a + b) / 2
            fm = s(mid)
            if fm == 0 or abs(b - a) < Decimal("1e-24"):
                return mid
            if fa * fm <= 0:
                b = mid
            else:
                a, fa = mid, fm
        return (a + b) / 2


def aprc_eu(drawdowns, repayments, charges, interval_basis):
    """Annex III APRC. charges must be a list (possibly empty). None
    means the request did not state the charges the annex includes, and
    no rate is computed."""
    if interval_basis not in EU_BASES:
        raise CreditLawError(
            "interval_basis must be one of %s. Annex III remark (c): "
            "\"A year is presumed to have 365 days (or 366 days for leap "
            "years), 52 weeks or 12 equal months.\" The annex states "
            "three presumptions and does not choose one. No presumption "
            "is invented." % ", ".join(EU_BASES))
    if charges is None:
        raise CreditLawError(
            "charges is missing. Annex III Part I includes \"repayments "
            "and payments of charges\" in the present value that the APR "
            "equates to the drawdowns. An omitted charge list is not the "
            "same as no charges. Pass charges: [] only when the agreement "
            "states none. No APRC is computed.")
    c = _flows(drawdowns, "drawdowns")
    d = _flows(repayments, "repayments")
    g = _flows(charges, "charges")
    if not c:
        raise CreditLawError("drawdowns must contain the first drawdown "
                             "(Annex III: t1 = 0)")
    if not any(t == 0 for _, t in c):
        raise CreditLawError(
            "no drawdown has t_years = 0. Annex III: \"t1 = 0\" and "
            "remark (b) \"The starting date shall be that of the first "
            "drawdown.\"")
    signed = ([(amt, t) for amt, t in c]
              + [(-amt, t) for amt, t in d]
              + [(-amt, t) for amt, t in g])
    with localcontext() as ctx:
        ctx.prec = 50
        x = _solve_rate(signed, Decimal("-0.999999"), Decimal("10"))
    silent = (
        "The summation glyph of Annex III Part I did not survive text "
        "extraction. The equation used is the one the prose states: the "
        "present value of drawdowns C_k (1+X)^(-t_k) equals the present "
        "value of repayments and payments of charges D_l (1+X)^(-s_l). "
        "Remark (e): S, the present balance of flows, is zero. "
        "Remark (c) allows 365 days, 366 days, 52 weeks, or 12 equal "
        "months; the intervals in t_years are the caller's, under the "
        "named presumption. The annex does not state a formula that "
        "turns a nominal rate into an installment, so no installment "
        "is invented.")
    base = {
        "governing": "Directive (EU) 2023/2225 Article 30 and Annex III",
        "url": EU_URL,
        "interval_basis": interval_basis,
        "charges_included": True,
        "charge_count": len(g),
        "silent": silent,
    }
    if x is None:
        base["aprc"] = None
        base["status"] = (
            "no rate in (-99.9999 %, 1000 %) makes the Annex III present "
            "values equal. No other rate is invented.")
        return base
    pct = x * 100
    # residual at the solved rate
    with localcontext() as ctx:
        ctx.prec = 40
        residual = Decimal(0)
        base_x = Decimal(1) + x
        for amt, t in signed:
            residual += amt * (base_x ** (-t))
    base.update({
        "status": "solved",
        "X": format(x, "f"),
        "apr_percent_solved": format(pct, "f"),
        "apr_percent": str(_one_decimal(pct)),
        "rounding": ("Annex III remark (d): at least one decimal place; "
                     "the following digit >= 5 increases that place by one"),
        "present_value_residual": format(residual, "f"),
        "flows": {
            "drawdowns": [{"amount": format(a, "f"), "t_years": format(t, "f"),
                           "side": "C_k"} for a, t in c],
            "repayments": [{"amount": format(a, "f"), "t_years": format(t, "f"),
                            "side": "D_l"} for a, t in d],
            "charges": [{"amount": format(a, "f"), "t_years": format(t, "f"),
                         "side": "D_l payment of charges"} for a, t in g],
        },
    })
    return base


def _us_events(amount_financed, payments):
    """payments: list of {amount, unit_periods} measured from the start
    of the term. (b)(6) applies the fraction of a unit-period."""
    amt = _d(amount_financed, "amount_financed")
    if amt <= 0:
        raise CreditLawError("amount_financed must be positive")
    if not isinstance(payments, list) or not payments:
        raise CreditLawError("payments must be a non-empty list of "
                             "{amount, unit_periods}")
    events = []
    for i, p in enumerate(payments):
        if not isinstance(p, dict):
            raise CreditLawError("payments[%d] must be an object" % i)
        a = _d(p.get("amount"), "payments[%d].amount" % i)
        u = _d(p.get("unit_periods"), "payments[%d].unit_periods" % i)
        if a < 0 or u < 0:
            raise CreditLawError("payments[%d] has a negative amount or "
                                 "unit_periods" % i)
        events.append((u, a))
    events.sort(key=lambda e: (e[0],))
    return amt, events


def _walk_us(amount, events, i, method):
    """Return (final_balance, rows). Exact Decimal. Appendix J does not
    state a rounding of the finance charge to the cent, so none is
    applied."""
    bal = amount
    t_prev = Decimal(0)
    rows = []
    # United States Rule: postponed finance charge and payments.
    held_charge = Decimal(0)
    held_pay = Decimal(0)
    for u, pay in events:
        frac = u - t_prev
        if frac < 0:
            raise CreditLawError("unit_periods went backwards")
        charge = bal * i * frac
        if method == "actuarial":
            # (a)(2): increase by the finance charge, then decrease by
            # the payment, at the end of the unit-period or fraction.
            bal = bal + charge - pay
            rows.append({"unit_periods": format(u, "f"),
                         "fraction": format(frac, "f"),
                         "finance_charge": format(charge, "f"),
                         "payment": format(pay, "f"),
                         "balance": format(bal, "f"),
                         "postponed": False})
        else:
            # (a)(3): if the payment is less than the finance charge
            # earned, postpone the adjustment.
            held_charge += charge
            held_pay += pay
            if held_pay < held_charge:
                rows.append({"unit_periods": format(u, "f"),
                             "fraction": format(frac, "f"),
                             "finance_charge": format(charge, "f"),
                             "payment": format(pay, "f"),
                             "balance": format(bal, "f"),
                             "postponed": True})
            else:
                bal = bal + held_charge - held_pay
                rows.append({"unit_periods": format(u, "f"),
                             "fraction": format(frac, "f"),
                             "finance_charge": format(charge, "f"),
                             "payment": format(pay, "f"),
                             "balance": format(bal, "f"),
                             "postponed": False})
                held_charge = Decimal(0)
                held_pay = Decimal(0)
        t_prev = u
    if method == "united_states_rule" and (held_charge or held_pay):
        # The appendix does not say what to do with a postponement that
        # is still open after the last payment. The balance is left
        # unadjusted and that silence is reported by the caller.
        rows.append({"open_postponement": True,
                     "held_finance_charge": format(held_charge, "f"),
                     "held_payment": format(held_pay, "f")})
    return bal, rows


def _solve_unit_rate(amount, events, method):
    paid = sum((a for _, a in events), Decimal(0))
    if paid < amount:
        raise CreditLawError(
            "payments_below_amount_financed — the sum of the payments "
            "is below the amount financed. Appendix J does not yield a "
            "unit-period rate for that case. No rate is invented.")

    def final(i):
        bal, _ = _walk_us(amount, events, i, method)
        return bal

    lo, hi = Decimal("-0.999999"), Decimal("10")
    flo, fhi = final(lo), final(hi)
    if flo == 0:
        return lo
    if flo * fhi > 0 and fhi != 0:
        # try to bracket: at a high rate the balance should rise
        return None
    a, b = lo, hi
    fa = flo
    for _ in range(200):
        mid = (a + b) / 2
        fm = final(mid)
        if abs(b - a) < Decimal("1e-24") or fm == 0:
            return mid
        if fa * fm <= 0:
            b = mid
        else:
            a, fa = mid, fm
    return (a + b) / 2


def appendix_j(amount_financed, payments, unit_periods_per_year, method,
               unit_period_rate=None):
    if method not in US_METHODS:
        raise CreditLawError(
            "method must be actuarial or united_states_rule. "
            "Appendix J (a)(1) names those two and no other.")
    n = unit_periods_per_year
    if not isinstance(n, int) or n < 1:
        raise CreditLawError(
            "unit_periods_per_year must be a positive integer. "
            "(b)(5)(ii): \"If the unit-period is a month, there are 12 "
            "unit-periods per year.\" The appendix does not invent the "
            "count for a unit-period the caller does not name.")
    amount, events = _us_events(amount_financed, payments)
    solved = unit_period_rate is None
    if solved:
        i = _solve_unit_rate(amount, events, method)
    else:
        i = _d(unit_period_rate, "unit_period_rate")
    silent = (
        "The general equation in Appendix J (b)(8) is a figure and was "
        "not recovered as text. The balance follows (a)(2) or (a)(3), "
        "which (a)(2) says is consistent with that equation. "
        "(b)(1) reports the nominal annual percentage rate: the "
        "unit-period rate multiplied by the number of unit-periods in "
        "a year, not an effective annual rate. "
        "Appendix J does not state a rounding of the finance charge to "
        "the cent, so the charges below are exact and no cent is "
        "invented. "
        "A charge that Regulation Z keeps out of the amount financed "
        "must already be reflected in amount_financed; the appendix "
        "does not add a separate EU-style charge list inside (a)(2).")
    out = {
        "governing": "12 CFR 1026 Appendix J",
        "url": US_URL,
        "method": method,
        "unit_periods_per_year": n,
        "amount_financed": format(amount, "f"),
        "silent": silent,
    }
    if i is None:
        out["unit_period_rate"] = None
        out["annual_percentage_rate_percent"] = None
        out["status"] = (
            "no unit-period rate in (-99.9999 %, 1000 % per period) "
            "brings the Appendix J balance to zero. No rate is invented.")
        return out
    bal, rows = _walk_us(amount, events, i, method)
    # (b)(1) nominal APR
    nominal = i * Decimal(n) * 100
    out.update({
        "status": "solved" if solved else "schedule",
        "unit_period_rate": format(i, "f"),
        "annual_percentage_rate_percent": format(nominal, "f"),
        "nominal": ("(b)(1): unit-period rate × unit-periods in a year"),
        "final_balance": format(bal, "f"),
        "schedule": rows,
    })
    if method == "united_states_rule":
        out["united_states_rule"] = (
            "(a)(3): if the payment is less than the finance charge "
            "earned, the adjustment of the unpaid balance is postponed. "
            "The appendix does not state what to do with a postponement "
            "still open after the last payment; that row is reported "
            "and not forced to zero.")
    return out
