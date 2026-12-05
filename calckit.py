"""calckit — /api/v1/math/calc : la calculatrice fermée.

Un modèle écrit « 7834*9217 » et DOIT ressortir le produit — donc il le
fabrique. Ici le modèle (ou l'humain) ÉCRIT l'expression, la machine
COMPTE : AST Python fermé, Decimal exact, zéro eval, zéro nom, zéro
attribut, zéro import — tout le reste est refusé PAR LE NOM.

Fermé, ça veut dire :
  opérateurs   +  -  *  /  //  %  **   (parenthèses, unaire ±)
  fonctions    round(x[, n])  sqrt(x)  abs(x)
  nombres      entiers et décimaux pris TELS QU'ÉCRITS (texte source
               du littéral, jamais le binaire float) : 0.1+0.2 = 0.3
  rounding     round()/digits = HALF_UP, déclaré dans chaque réponse
  refus        lettre inconnue, nom, attribut, index, comparaison,
               lambda, guillemets, exposant > 64, nombre 1000+ chiffres

Aucun état module : tout est passé en paramètre (threads FastAPI).
C'est le socle du catalogue de formules (catalogue de formules) : une formule
= une substitution dans expr. Le produit calcule, le modèle relit.
"""
import ast
import re
from decimal import (Decimal, InvalidOperation, ROUND_HALF_UP, ROUND_FLOOR,
                     localcontext)

MAX_EXPR = 512
MAX_DIGITS = 1000
MAX_EXP = 64

OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/",
       ast.FloorDiv: "//", ast.Mod: "%", ast.Pow: "**"}
FUNCS = {"round", "sqrt", "abs"}


class CalcError(Exception):
    pass


def _num_text(source, node):
    """Texte brut du littéral — la virgule flottante binaire du
    parseur ne doit JAMAIS toucher la valeur."""
    t = source[node.col_offset:node.end_col_offset]
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        raise CalcError("numbers only, written plainly")
    if len(t.replace(".", "").lstrip("0")) > MAX_DIGITS:
        raise CalcError("number over %d digits — refused" % MAX_DIGITS)
    # M1/C1: a NON-INTEGER literal over 50 significant digits cannot stay
    # exact at the 50-digit working precision — any later operation (negate,
    # add) silently rounds the fraction away (e.g. -(61-digit .5) % 1000
    # returned 0, oracle 219/2). Guard here, before any arithmetic.
    if "." in t and len(t.replace(".", "").lstrip("0")) > 50:
        raise CalcError("non-integer literal over 50 significant digits — "
                        "cannot stay exact in the working precision; refused")
    try:
        return Decimal(t)
    except InvalidOperation:
        raise CalcError("bad number %r" % t)


def _integral(x):
    """True quand x est un entier fini — test INDÉPENDANT de la précision
    du contexte (un Decimal dont le coefficient dépasse 50 chiffres est
    quand même un entier ; to_integral_value() l'arrondirait)."""
    return x.is_finite() and x.as_tuple().exponent >= 0


def _fits(x):
    """True iff x's coefficient fits the 50-digit working precision, so a
    NON-EXACT decimal operation on it (/, //, %) will not silently round
    low digits away (B4: a 61-digit literal % 1000 returned a wrong result
    because the division rounded at ctx.prec=50)."""
    return x.is_finite() and len(x.as_tuple().digits) <= 50


def _exact_int(v):
    """Un int Python -> Decimal exact, refusant un entier trop grand pour
    être rendu (évite de fabriquer un Decimal/string gigantesque)."""
    if not isinstance(v, int):
        return Decimal(v)
    if v.bit_length() > 3322:  # ~1000 chiffres décimaux
        raise CalcError("result over %d digits — refused" % MAX_DIGITS)
    return Decimal(v)


def _ev(node, source):
    if isinstance(node, ast.Expression):
        return _ev(node.body, source)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            raise CalcError("booleans are not numbers")
        if isinstance(node.value, (int, float)):
            return _num_text(source, node)
        raise CalcError("only numbers — no %s"
                        % type(node.value).__name__)
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        a, b = _ev(node.left, source), _ev(node.right, source)
        op = OPS[type(node.op)]
        if op == "**":
            if b != b.to_integral_value():
                raise CalcError("fractional exponents refused")
            if _integral(a) and _integral(b):
                if b < 0:
                    # Negative integer exponent: the exact reciprocal.
                    # int**int would yield a float (2**-1 -> 0.5, then
                    # .bit_length() crashes); Decimal keeps it exact.
                    r = a ** b
                    # C4: 2**-999999999 underflows SILENTLY to 0 — refuse it
                    # by name instead of a fake success (master named 400).
                    if r == 0 and a != 0:
                        raise CalcError("result underflows to zero — refused, "
                                        "never a silent 0")
                    return r
                # Bound by RESULT SIZE, not exponent magnitude: 2**1000 is
                # ~302 digits (fine), 10**1000000 is not. log10(a^b) <=
                # b * len(str(a)), a safe upper bound on the digit count.
                ab = int(a)
                if ab not in (0, 1, -1):
                    est = int(b) * max(1, len(str(abs(ab))))
                    if est > MAX_DIGITS + 1:
                        raise CalcError("result over %d digits — refused"
                                        % MAX_DIGITS)
                n = ab ** int(b)
                if n.bit_length() > 3322:
                    raise CalcError("result over %d digits — refused"
                                    % MAX_DIGITS)
                return Decimal(n)
            # non-integral base: 0.5**999999999 underflows to 0 (C4)
            r = a ** b
            if r == 0 and a != 0:
                raise CalcError("result underflows to zero — refused, "
                                "never a silent 0")
            return r
        if op in ("/", "//", "%") and b == 0:
            raise CalcError("division by zero — refused, not infinity")
        if op == "+":
            if _integral(a) and _integral(b):
                return _exact_int(int(a) + int(b))
            # M1/C1: a non-integer + with a huge-magnitude operand rounds the
            # fraction away (10**60 + 0.5 -> 1E+60, silently losing 0.5).
            if a.adjusted() > 50 or b.adjusted() > 50:
                raise CalcError("operand magnitude over 50 digits — the "
                                "non-integer sum cannot be exact; refused")
            return a + b
        if op == "-":
            if _integral(a) and _integral(b):
                return _exact_int(int(a) - int(b))
            if a.adjusted() > 50 or b.adjusted() > 50:
                raise CalcError("operand magnitude over 50 digits — the "
                                "non-integer difference cannot be exact; "
                                "refused")
            return a - b
        if op == "*":
            if _integral(a) and _integral(b):
                return _exact_int(int(a) * int(b))
            if a.adjusted() > 50 or b.adjusted() > 50:
                raise CalcError("operand magnitude over 50 digits — the "
                                "non-integer product cannot be exact; refused")
            return a * b
        if op == "/":
            if _integral(a) and _integral(b):
                # C3: an EXACT integer quotient must not be refused by the
                # 50-digit guard — 10**60 / 10**58 == 100 (both operands are
                # integrals over 50 digits, but the quotient is exact).
                q, r = divmod(int(a), int(b))
                if r == 0:
                    return _exact_int(q)
            if not _fits(a) or not _fits(b):
                raise CalcError("operand over 50 significant digits — "
                                "the non-integer division cannot be exact; "
                                "refused rather than wrong")
            return a / b
        if op == "//":
            # Python integer floor division: -7 // 2 == -4, while Decimal's
            # `//` truncates toward zero (-3). For integral operands do it in
            # exact int arithmetic (a Decimal division rounds at ctx.prec).
            if _integral(a) and _integral(b):
                return _exact_int(int(a) // int(b))
            if not _fits(a) or not _fits(b):
                raise CalcError("operand over 50 significant digits — "
                                "the floor division cannot be exact; "
                                "refused rather than wrong")
            return (a / b).to_integral_value(rounding=ROUND_FLOOR)
        # % is DEFINED from that floor quotient: a - floor(a/b) * b (Python
        # semantics, e.g. -7 % 4 == 1), never Decimal's sign-toward-dividend.
        if _integral(a) and _integral(b):
            return _exact_int(int(a) % int(b))
        if not _fits(a) or not _fits(b):
            raise CalcError("operand over 50 significant digits — "
                            "the modulo cannot be exact; refused rather "
                            "than wrong")
        q = (a / b).to_integral_value(rounding=ROUND_FLOOR)
        return a - q * b
    if isinstance(node, ast.UnaryOp):
        v = _ev(node.operand, source)
        if isinstance(node.op, ast.USub):
            # Exact negation: Decimal.__neg__ rounds at ctx.prec for >50-digit
            # integral values (it turns -(10**60+3) into -1.0000...E+60 and
            # silently drops the +3). Go through int when exact.
            if _integral(v):
                return _exact_int(-int(v))
            return -v
        if isinstance(node.op, ast.UAdd):
            return v
        raise CalcError("only +/- unary signs")
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or \
                node.func.id not in FUNCS:
            raise CalcError("functions allowed: round, sqrt, abs — "
                            "by name, nothing else")
        name = node.func.id
        args = [_ev(a, source) for a in node.args]
        if name == "round":
            if not 1 <= len(args) <= 2:
                raise CalcError("round(x) or round(x, n)")
            n = int(args[1]) if len(args) == 2 else 0
            if abs(n) > 30:
                raise CalcError("round digits over 30 refused")
            q = (Decimal(1).scaleb(-n) if n > 0 else Decimal(1)
                 if n == 0 else Decimal("1e%d" % -n))
            return args[0].quantize(q, rounding=ROUND_HALF_UP)
        if len(args) != 1:
            raise CalcError("%s takes exactly one argument" % name)
        if name == "sqrt":
            if args[0] < 0:
                raise CalcError("sqrt of a negative — refused, no i")
            return args[0].sqrt()
        # abs(): exact on integrals (Decimal.copy_abs() rounds at ctx.prec
        # for >50-digit values, dropping low digits).
        if _integral(args[0]):
            return _exact_int(abs(int(args[0])))
        return abs(args[0])
    raise CalcError("expression language is closed: numbers, + - * / "
                    "// % ** ( ) round/sqrt/abs only")


def calc(expr, digits=None):
    if not isinstance(expr, str) or not expr.strip():
        raise CalcError('expr: a string like "round(7834*9217/100, 2)"')
    if len(expr) > MAX_EXPR:
        raise CalcError("expression over %d chars — refused" % MAX_EXPR)
    for stray in re.findall(r"[a-zA-Z_][a-zA-Z_0-9]*", expr.lower()):
        if stray not in FUNCS:
            raise CalcError("name %r is not in the closed language"
                            % stray)
    if "__" in expr or '"' in expr or "'" in expr:
        raise CalcError("strings/dunder refused by construction")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise CalcError("not a valid expression: %s" % e.msg)
    with localcontext() as ctx:
        ctx.prec = 50
        try:
            value = _ev(tree, expr)
        except ArithmeticError as e:
            # 0**-1 -> ZeroDivisionError, round(x) on an over-precise value
            # -> InvalidOperation; a 500 here would leak a raw crash instead
            # of the named refusal the closed language promises.
            raise CalcError("cannot compute %r exactly: %s"
                            % (expr, e.__class__.__name__))
        if not value.is_finite():
            # 0.0**-1 yields a non-signalled Infinity in Decimal (the trap
            # is off), which then crashes later (abs('F') on the exponent).
            # Refuse it by name, same as B2/F28.
            raise CalcError("cannot compute %r exactly: infinite result "
                            "(division by zero)" % expr)
        norm_value = None
        if "round(" not in expr:
            # normalize INSIDE the raised context: outside it, normalize()
            # re-rounds to the 28-digit default context and silently drops
            # the declared digits (F08).
            norm_value = value.normalize() if value.copy_abs() >= 1 or \
                value == 0 else value
    if value == value.to_integral_value() and \
            abs(value.as_tuple().exponent) < 30:
        # value is an integer that must render bare. quantize(Decimal(1))
        # runs under the DEFAULT 28-digit context here (outside the raised
        # one) and so failed on an exact 30-significant-digit integer (B9,
        # -(2**1000)%10**30). int() is exact and precision-independent, but
        # the closed language still refuses any bare result over 30 exact
        # digits (B3): named 400, never a silent clip nor a 500.
        raw = str(int(value))
        # C2: the sign is not a digit — -(10**29) is a 30-digit result and
        # must render; counting the "-" pushed it over the bound.
        if len(raw.lstrip("-")) > 30:
            raise CalcError("result over 30 exact digits — refused; "
                            "exact long-unit math is the known gap "
                            "(erc20_raw_units, registry 26-11)")
    else:
        if "round(" in expr:
            # B12 (vague Grok 27-11) : round(x, n) DECLARE une echelle ;
            # normalize() la niait (« 2.50 » rendu « 2.5 ») pendant que
            # digits= la gardait. Une seule loi : l'echelle dite est
            # rendue. Sans round dans l'expression, rien ne change.
            raw = format(value, "f")
        else:
            raw = str(norm_value)
    out = {"expr": expr, "value": raw, "digits_context": 50,
           "language": "closed: + - * / // % ** ( ) round/2, sqrt, "
                       "abs; Decimal literals from SOURCE text, never "
                       "float binary; HALF_UP on round; refusals named"}
    if digits is not None:
        try:
            d = int(digits)
        except (TypeError, ValueError):
            raise CalcError("digits must be an integer 0..30")
        if not 0 <= d <= 30:
            raise CalcError("digits must be 0..30")
        # C5: a 28+-digit integer with digits= quantized at the default 28-digit
        # context raised InvalidOperation (500). Quantize under a context sized
        # from the result.
        with localcontext() as ctx:
            ctx.prec = max(60, len(raw.lstrip("-")) + d + 5)
            out["value"] = str(Decimal(raw).quantize(
                Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))
        out["rounded_to"] = d
    return out
