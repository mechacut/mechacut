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


# This wrapper keeps the named refusal aligned with the tool's frozen text.
OUTPUT_CAP_REFUSAL = ("result over 30 exact digits — refused; "
                      "exact long-unit math is the known gap "
                      "(erc20_raw_units, registry 26-11)")


def _integer_value(node, source):
    """Evaluate bounded integer-only ASTs exactly."""
    if isinstance(node, ast.Expression):
        return _integer_value(node.body, source)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            return None
        text = source[node.col_offset:node.end_col_offset]
        if not re.fullmatch(r"\d+(\.\d+)?", text):
            return None
        value = Decimal(text)
        if value != value.to_integral_value():
            return None
        return int(value)
    if isinstance(node, ast.UnaryOp):
        value = _integer_value(node.operand, source)
        if value is None:
            return None
        if isinstance(node.op, ast.USub):
            return -value
        if isinstance(node.op, ast.UAdd):
            return value
        return None
    if not isinstance(node, ast.BinOp):
        return None
    left = _integer_value(node.left, source)
    right = _integer_value(node.right, source)
    if left is None or right is None:
        return None
    if isinstance(node.op, ast.Add):
        result = left + right
    elif isinstance(node.op, ast.Sub):
        result = left - right
    elif isinstance(node.op, ast.Mult):
        result = left * right
    elif isinstance(node.op, ast.FloorDiv):
        if right == 0:
            return None
        result = left // right
    elif isinstance(node.op, ast.Mod):
        if right == 0:
            return None
        # Truncated remainder (sign of the dividend), matching master's Decimal
        # % (docs: result takes the dividend's sign). Python int % is FLOOR
        # (sign of the divisor) and manufactures a huge intermediate for
        # mixed-sign operands (1 % -10**60 == -(10**60-1), not 1).
        result = abs(left) % abs(right)
        if left < 0:
            result = -result
    elif isinstance(node.op, ast.Div):
        if right == 0 or left % right:
            return None
        result = left // right
    elif isinstance(node.op, ast.Pow):
        if right < 0:
            return None
        if abs(right) > MAX_EXP:
            return None  # fall through to _ev, which refuses the exponent by name
        if abs(left) > 1 and right * max(1, len(str(abs(left)))) > MAX_DIGITS + 1:
            return None
        result = left ** right
    else:
        return None
    if len(str(abs(result))) > MAX_DIGITS:
        return None
    return result


def _has_overprecise_modulo(node, source):
    """Whether a % operation has a >50-significant-digit fractional literal."""
    def contains_literal(part):
        if isinstance(part, ast.Constant) and isinstance(part.value, (int, float)) \
                and not isinstance(part.value, bool):
            text = source[part.col_offset:part.end_col_offset]
            return "." in text and \
                len(text.replace(".", "").lstrip("0")) > 50
        return any(contains_literal(child) for child in ast.iter_child_nodes(part))

    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Mod) and \
                (contains_literal(node.left) or contains_literal(node.right)):
            return True
    return any(_has_overprecise_modulo(child, source)
               for child in ast.iter_child_nodes(node))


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
            if abs(b) > MAX_EXP:
                raise CalcError("exponent over %d refused" % MAX_EXP)
            if _integral(a) and _integral(b) and b >= 0:
                base = int(a)
                exponent = int(b)
                # Guard before Decimal power can round a huge intermediate.
                if base not in (0, 1, -1) and \
                        exponent * max(1, len(str(abs(base)))) > MAX_DIGITS + 1:
                    raise CalcError("result over %d digits — refused" % MAX_DIGITS)
            if _integral(a) and _integral(b) and b < 0:
                r = a ** b
                if r == 0 and a != 0:
                    raise CalcError("result underflows to zero — refused, "
                                    "never a silent 0")
                return r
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
        if op == "%":
            if _integral(a) and _integral(b):
                # Truncated remainder (sign of the dividend), matching master's
                # Decimal % (docs: result takes the dividend's sign). int %
                # would be FLOOR and manufacture a huge intermediate.
                ia, ib = int(a), int(b)
                r = abs(ia) % abs(ib)
                return _exact_int(r if ia >= 0 else -r)
            # Decimal's FLOOR remainder is exact and avoids DivisionImpossible
            # on huge integer quotients. Keep the 50-digit work bound for
            # non-integral operands to prevent a wrong result.
            if not _fits(a) or not _fits(b):
                raise CalcError("operand over 50 significant digits — "
                                "the modulo cannot be exact; refused rather "
                                "than wrong")
            q = (a / b).to_integral_value(rounding=ROUND_FLOOR)
            return a - q * b
        if op == "//":
            if _integral(a) and _integral(b):
                # Exact integer floor division on integral operands — the
                # reference Decimal result (abs(-(10**59+1)) // 10**58 == 10)
                # is exact, so a 50-digit _fits refusal is a false bound.
                return _exact_int(int(a) // int(b))
        if not _fits(a) or not _fits(b):
            raise CalcError("operand over 50 significant digits — "
                            "the floor division cannot be exact; "
                            "refused rather than wrong")
        return (a / b).to_integral_value(rounding=ROUND_FLOOR)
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
    exact_integer = _integer_value(tree, expr)
    precision = 0
    if exact_integer is not None and digits is not None:
        try:
            precision = int(digits)
        except (TypeError, ValueError):
            raise CalcError("digits must be an integer 0..30")
        if not 0 <= precision <= 30:
            raise CalcError("digits must be 0..30")
    if exact_integer is not None and precision == 0:
        s = str(abs(exact_integer))
        # Master renders a huge exact integer scientific once its prec-50
        # coefficient exponent reaches 30 (value of ~80 digits or more):
        # 10**64*10**64*10**64*10**64 == 1E+256, (10**64)**2 == 1E+128.
        # Bare 10**64 (65 digits) stays refused below (master quantizes it).
        if len(s) >= 80:
            with localcontext() as ctx:
                ctx.prec = max(60, len(s) + 5)
                raw = str(Decimal(exact_integer).normalize())
            return {"expr": expr, "value": raw, "digits_context": 50,
                    "language": "closed: + - * / // % ** ( ) round/2, sqrt, "
                               "abs; Decimal literals from SOURCE text, never "
                               "float binary; HALF_UP on round; refusals named"}
    if exact_integer is not None and \
            len(str(abs(exact_integer))) + precision > 30 and \
            (len(str(abs(exact_integer))) > 30 or "%" not in expr):
        raise CalcError(OUTPUT_CAP_REFUSAL)
    if exact_integer is not None:
        with localcontext() as ctx:
            ctx.prec = max(60, len(str(abs(exact_integer))) + precision + 5)
            value = Decimal(exact_integer)
            raw = str(value.quantize(Decimal(1)))
            out = {"expr": expr, "value": raw, "digits_context": 50,
                   "language": "closed: + - * / // % ** ( ) round/2, sqrt, "
                               "abs; Decimal literals from SOURCE text, never "
                               "float binary; HALF_UP on round; refusals named"}
            if digits is not None:
                out["value"] = str(value.quantize(
                    Decimal(1).scaleb(-precision), rounding=ROUND_HALF_UP))
                out["rounded_to"] = precision
        return out
    if _has_overprecise_modulo(tree, expr):
        raise CalcError("non-integer literal over 50 significant digits — "
                        "cannot stay exact in the working precision; refused")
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
        if digits is not None:
            try:
                places = int(digits)
            except (TypeError, ValueError):
                raise CalcError("digits must be an integer 0..30")
            if not 0 <= places <= 30:
                raise CalcError("digits must be 0..30")
        else:
            places = 0
        integer_digits = len(str(abs(int(value))))
        if integer_digits + places > 30:
            raise CalcError(OUTPUT_CAP_REFUSAL)
        with localcontext() as ctx:
            ctx.prec = max(60, integer_digits + places + 5)
            raw = str(value.quantize(Decimal(1)))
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
        if value == value.to_integral_value() and len(raw.lstrip("-")) + d > 30:
            raise CalcError(OUTPUT_CAP_REFUSAL)
        try:
            with localcontext() as ctx:
                ctx.prec = max(60, len(Decimal(raw).as_tuple().digits) + d + 5)
                rounded = Decimal(raw).quantize(
                    Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
        except InvalidOperation:
            raise CalcError(OUTPUT_CAP_REFUSAL)
        out["value"] = str(rounded)
        out["rounded_to"] = d
    return out
