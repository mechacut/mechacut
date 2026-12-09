"""Bundle FIN — money/amortize + money/interest.

Closed-form financial arithmetic on Decimal, no floating point drift:
the tests anchor on INVARIANTS that define the objects (balance hits
exactly zero; principal = sum of amortizations; total interest =
payments - principal) plus hand-checkable tiny cases — not on tables of
numbers recalled from memory, which is where loan-calc bugs are born.

No advice, no rates invented: every rate is an argument. A rate of 0
has its own honest branch instead of a division crash.
"""
from decimal import Decimal, ROUND_HALF_EVEN, getcontext

import creditlaw

getcontext().prec = 30

CENT = Decimal("0.01")


class MoneyError(Exception):
    pass


def _d(value, name):
    try:
        x = Decimal(str(value))
    except Exception:
        raise MoneyError("%s must be a number, got %r" % (name, value))
    return x


# The payment figures are not Annex III. DLMF 4.4
# (https://dlmf.nist.gov/4.4) is special values and limits of ln and
# exp (4.4.1 through 4.4.19). It does not state the ordinary annuity
# or A = P(1+r/m)^(mt). Directive 2008/48/EC is repealed from
# 20 November 2026 (2023/2225 Art. 47); its APR was Annex I. The APRC
# added beside these figures is Directive (EU) 2023/2225 Annex III.
_DLMF = "https://dlmf.nist.gov/4.4"
_ANNEX = ("https://eur-lex.europa.eu/legal-content/EN/TXT/"
          "?uri=CELEX%3A32023L2225")
_ZERO_SOURCE = (
    "The payment and the schedule are the principal divided by the "
    "month count, half-even to the cent, last line the remainder so "
    "the balance is 0.00. Annex III does not state this installment. "
    "DLMF 4.4 does not state it either. " + _DLMF)
_ANNUITY_SOURCE = (
    "The payment, the schedule, the totals and the monthly rate are "
    "the ordinary annuity P*i*(1+i)^n/((1+i)^n-1), i = nominal annual "
    "rate / 12, half-even to the cent, last line forced to balance "
    "0.00. Annex III does not state this installment. DLMF 4.4 does "
    "not state it either. " + _DLMF)
_COMPOUND_SOURCE = (
    "final_amount, interest_earned and effective_annual_rate_pct follow "
    "A = P(1 + r/m)^(mt) and EAR = (1 + r/m)^m - 1, half-even to the "
    "cent. Annex III does not govern these figures. DLMF 4.4 does not "
    "state them. The cent rounding of the repayment passed to the APRC "
    "is ROUND_HALF_EVEN; Annex III does not state that rounding. "
    + _DLMF)
_APRC_OMITTED = ("charges not given; the Annex III APRC is not "
                 "computed (an omitted list is not [])")
_ANNUITY_SILENT = ("The installments are this tool's constant annuity "
                   "(amortize.py:132-134), not an Annex III formula.")
_ZERO_SILENT = ("The installments are this tool's zero-rate equal "
                "shares, last line the remainder, not an Annex III "
                "formula.")
_COMPOUND_SILENT = (
    "The single repayment is this tool's compound amount "
    "A = P(1 + r/m)^(mt), half-even to the cent, not an Annex III "
    "formula. The cent rounding is stated here; Annex III does not "
    "state it.")


def _attach_aprc(result, principal, repayments, charges, silent):
    """Add the Annex III rate beside figures the annex does not govern.
    An omitted charges list is not []. No APRC is computed, and the
    call is not refused."""
    if charges is None:
        result["aprc"] = None
        result["aprc_silence"] = _APRC_OMITTED
        return result
    aprc = creditlaw.aprc_eu(
        [{"amount": format(principal, "f"), "t_years": "0"}],
        repayments, charges, "12_equal_months")
    aprc["silent"] = silent
    aprc["governing"] = ("Directive (EU) 2023/2225 Article 30 and "
                         "Annex III")
    aprc["url"] = _ANNEX
    result["aprc"] = aprc
    return result


def money_amortize(principal, annual_rate_pct, months, when="end",
                   rounding=CENT, charges=None):
    """Ordinary annuity, plus the Annex III APRC when charges is a list.

    The annuity is not Annex III. Directive (EU) 2023/2225 Article 30
    and Annex III govern only the added aprc object.
    """
    p = _d(principal, "principal")
    r = _d(annual_rate_pct, "annual_rate_pct")
    n = months
    if not isinstance(n, int) or n < 1 or n > 600:
        raise MoneyError("months must be an integer 1-600")
    if p <= 0:
        raise MoneyError("principal must be positive")
    if r < 0:
        raise MoneyError("negative rates refused: the closed form "
                         "inverts sign meaning (verdict, not math)")
    i = r / Decimal(100) / Decimal(12)
    if i == 0:
        base = (p / Decimal(n)).quantize(rounding, ROUND_HALF_EVEN)
        schedule = []
        bal = p
        for k in range(1, n + 1):
            pay = bal if k == n else base
            bal -= pay
            schedule.append({"month": k, "payment": str(pay),
                             "interest": "0.00",
                             "amortization": str(pay),
                             "balance": str(bal.quantize(rounding))})
        out = {"mode": "zero_rate", "payment": str(base),
               "total_interest": "0.00",
               "total_paid": str(p), "schedule": schedule,
               "final_balance": str(schedule[-1]["balance"]),
               "formula_source": _ZERO_SOURCE}
        repayments = [{"amount": row["payment"],
                        "t_years": str(Decimal(row["month"]) / Decimal(12))}
                       for row in schedule]
        return _attach_aprc(out, p, repayments, charges, _ZERO_SILENT)
    # French practice: when=end (échéance à terme échu) default
    growth = (1 + i) ** n
    pay = (p * i * growth / (growth - 1)).quantize(rounding,
                                                   ROUND_HALF_EVEN)
    bal = p
    schedule = []
    tot_int = Decimal(0)
    for k in range(1, n + 1):
        interest = (bal * i).quantize(rounding, ROUND_HALF_EVEN)
        amort = pay - interest
        if k == n:
            amort = bal
            actual = amort + interest
        else:
            actual = pay
        bal = (bal - amort).quantize(rounding)
        tot_int += interest
        schedule.append({"month": k, "payment": str(actual),
                         "interest": str(interest),
                         "amortization": str(amort),
                         "balance": str(bal)})
    out = {"payment": str(pay),
           "total_paid": str((p + tot_int).quantize(rounding)),
           "total_interest": str(tot_int.quantize(rounding)),
           "monthly_rate": str(i.quantize(Decimal("1e-10"))),
           "schedule": schedule,
           "final_balance": str(bal),
           "convention": "annuity, monthly compounding, last line "
                         "absorbs rounding to hit balance 0.00 exactly",
           "formula_source": _ANNUITY_SOURCE}
    repayments = [{"amount": row["payment"],
                    "t_years": str(Decimal(row["month"]) / Decimal(12))}
                   for row in schedule]
    return _attach_aprc(out, p, repayments, charges, _ANNUITY_SILENT)


def money_interest(principal, annual_rate_pct, years, compounds_per_year=12,
                   charges=None):
    """Compound interest and EAR, plus the Annex III APRC when charges
    is a list. Annex III does not govern the compound-interest figures.
    """
    p = _d(principal, "principal")
    r = _d(annual_rate_pct, "annual_rate_pct") / Decimal(100)
    t = _d(years, "years")
    m = compounds_per_year
    if not isinstance(m, int) or m < 1 or m > 365:
        raise MoneyError("compounds_per_year must be an integer 1-365")
    # F12 (audit Cursor 04-12): NaN <= 0 SIGNAIT InvalidOperation — un
    # 500 sur une entree de donnee. La finitude est dite avant.
    if not (p.is_finite() and r.is_finite() and t.is_finite()):
        raise MoneyError("principal, rate and years must be finite")
    if p <= 0 or t < 0:
        raise MoneyError("principal>0 and years>=0 required")
    amount = p * (1 + r / Decimal(m)) ** (Decimal(m) * t)
    # effective annual rate (taux effectif annuel) — same closed form
    eff = (1 + r / Decimal(m)) ** Decimal(m) - 1
    # Half-even to the cent is this tool's rounding of the displayed
    # amount. Annex III does not state it. The APRC uses that same
    # displayed repayment, and the rounding is named on formula_source.
    repayment = amount.quantize(CENT, ROUND_HALF_EVEN)
    out = {"final_amount": str(repayment),
           "interest_earned":
               str((amount - p).quantize(CENT, ROUND_HALF_EVEN)),
           "effective_annual_rate_pct":
               str((eff * 100).quantize(Decimal("1e-8"))),
           "formula": "A = P(1 + r/m)^(mt); EAR = (1 + r/m)^m - 1",
           "inputs": {"principal": str(p), "nominal_pct": str(r * 100),
                      "years": str(t), "compounds": m},
           "formula_source": _COMPOUND_SOURCE}
    return _attach_aprc(
        out, p, [{"amount": format(repayment, "f"),
                  "t_years": format(t, "f")}], charges, _COMPOUND_SILENT)
