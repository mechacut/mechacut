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

A1d (rejeu 650, 06-12) — ENVELOPPE MASTER. Le calcul et le rendu sont le
code de la référence (9d57bbb), opérateur par opérateur : mêmes Decimal,
même contexte prec-50, même formatage de sortie (entier rendu si exposant
< 30, sinon scientifique ; normalize dans le contexte — F08/B12). Deux
mécanismes seulement s'ajoutent à la référence :
  1. là où la référence lève une exception brute (HTTP 500 :
     DivisionImpossible, InvalidOperation, Overflow, ZeroDivisionError),
     l'outil répond un 400 NOMMÉ citant l'exception — « cannot compute
     ... exactly: <Nom> » (mécanisme A1) ; le refus propre de la référence
     (exposant > 64, nombre 1000+ chiffres, B3 « result over 30 exact
     digits », division par zéro) traverse tel quel ;
  2. % suit la référence, octet pour octet — y compris quand le contexte
     prec-50 écrase des chiffres écrits et rend -0 (décision relais
     7473423879 §3 : « % tronque comme le master »; l'exception
     zéro-artefact A1d est annulée).
"""
import ast
import re
from decimal import (Decimal, InvalidOperation, ROUND_HALF_UP,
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


def _integer_value(node, source):
    """Value exacte en entiers Python d'un AST 100 % entier, sinon None.
    Depuis A1d, cet évaluateur ne sert QUE l'exception zéro-artefact de
    calc() : le calcul courant est celui de la référence, verbatim."""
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
        # Truncated remainder (sign of the dividend), matching the
        # reference's Decimal % (the result takes the dividend's sign).
        # Python int % is FLOOR (sign of the divisor) and manufactures a
        # huge intermediate for mixed-sign operands (1 % -10**60 is
        # -(10**60-1), not 1).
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
            return None
        if abs(left) > 1 and right * max(1, len(str(abs(left)))) > MAX_DIGITS + 1:
            return None
        result = left ** right
    else:
        return None
    if len(str(abs(result))) > MAX_DIGITS:
        return None
    return result


def _has_mod(node):
    if isinstance(node, ast.Mod):
        return True
    return any(_has_mod(child) for child in ast.iter_child_nodes(node))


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
            return a ** b
        if op in ("/", "//", "%") and b == 0:
            raise CalcError("division by zero — refused, not infinity")
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            return a / b
        if op == "//":
            return a // b
        return a % b
    if isinstance(node, ast.UnaryOp):
        v = _ev(node.operand, source)
        if isinstance(node.op, ast.USub):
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
            norm_value = None
            if "round(" not in expr:
                # normalize INSIDE the raised context: outside it, normalize()
                # re-rounds to the 28-digit default context and silently drops
                # the declared digits (F08).
                norm_value = value.normalize() if value.copy_abs() >= 1 or \
                    value == 0 else value
        except CalcError:
            raise
        except (ArithmeticError, ValueError, TypeError) as e:
            # The reference's raw crashes (DivisionImpossible on huge
            # integer divisions, InvalidOperation, Overflow,
            # ZeroDivisionError) become a NAMED 400 citing the exception.
            raise CalcError("cannot compute %r exactly: %s"
                            % (expr, e.__class__.__name__))
    # Le rendu se passe dans un contexte prec-30 : c'est le contexte de
    # thread avec lequel la référence a été enregistrée (amortize.py pose
    # getcontext().prec = 30 à l'import, les threads TestClient l'héritent)
    # — la porte « result over 30 exact digits » est littérale, pas 28.
    # Expliciter le contexte rend le byte-match indépendant de l'hébergeur.
    with localcontext() as ctx:
        ctx.prec = 30
        try:
            if value == value.to_integral_value() and \
                    abs(value.as_tuple().exponent) < 30:
                try:
                    raw = str(value.quantize(Decimal(1)))
                except InvalidOperation:
                    # B3 (vague Grok 26-11) : un resultat au-dela des chiffres
                    # exacts rendables sautait en decimal nu -> HTTP 500. Desormais
                    # refus NOMME, avec la porte attendue citee (erc20_raw_units).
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
        except CalcError:
            raise
        except (ArithmeticError, ValueError, TypeError) as e:
            raise CalcError("cannot compute %r exactly: %s"
                            % (expr, e.__class__.__name__))
    out = {"expr": expr, "value": raw, "digits_context": 50,
           "language": "closed: + - * / // % ** ( ) round/2, sqrt, "
                       "abs; Decimal literals from SOURCE text, never "
                       "float binary; HALF_UP on round; refusals named"}

    # (A1d exception zéro-artefact RETIRÉE — contrôle relais 7473423879 §3, décision
    # Décision relais 7473423879 §3 : % est tronqué comme le maitre, y compris le -0 du contexte
    # prec-50. Quatre lignes calcneg_05 / big-int#8/#10/#20 scellées à -0.)

    if digits is not None:
        try:
            d = int(digits)
        except (TypeError, ValueError):
            raise CalcError("digits must be an integer 0..30")
        if not 0 <= d <= 30:
            raise CalcError("digits must be 0..30")
        try:
            with localcontext() as ctx:
                ctx.prec = 30
                out["value"] = str(Decimal(out["value"]).quantize(
                    Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))
        except InvalidOperation:
            # Master's own B3 guard verbatim (calckit.py:148 @9d57bbb) —
            # r5q_00/02/03/13: the refusal propre de la reference traverse
            # tel quel, it is NOT wrapped in the A1d generic message.
            raise CalcError("result over 30 exact digits — refused; "
                            "exact long-unit math is the known gap "
                            "(erc20_raw_units, registry 26-11)")
        except (ArithmeticError, ValueError, TypeError) as e:
            raise CalcError("cannot compute %r exactly: %s"
                            % (expr, e.__class__.__name__))
        out["rounded_to"] = d
    return out
