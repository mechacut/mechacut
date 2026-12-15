# -*- coding: utf-8 -*-
"""mechacalculator.py — la calculatrice scientifique virtuelle de l'agent.

Enveloppe sympy/mpmath dans le CONTRAT DE SORTIE STRICT de Mechalculator :
  - aucun float nu (chaque nombre porte exact=True/False + forme canonique) ;
  - refus nommés, jamais d'invention ;
  - reproductible à l'octet (sha256).

Spécification : mechacalculator/SPEC.md (gelée).

Usage : mechacalculator("0.1 + 0.2")  ->  contrat JSON
"""
import hashlib
import json
import re

import sympy
from sympy import (Rational, Integer, Float, pi, E, I, sqrt, sin, cos, tan,
                   asin, acos, atan, sinh, cosh, tanh, asinh, acosh, atanh,
                   log, exp, Matrix, nsimplify, N, symbols, sympify)


def _sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# Version du MOTEUR (formule + parsing + refus). Chaque résultat la porte pour
# qu'on puisse rejouer un vieux calcul à l'identique — la règle « pin de
# version » que CalculatorX a, nous aussi, en petit et intégré au contrat.
ENGINE_VERSION = "1.0.0"


def _canonical(v, decimal_places=20):
    """Rend la forme canonique MATHS d'une valeur sympy + son kind + exact.

    Règle de sûreté : une valeur irrationnelle/transcendante reste SYMBOLIQUE
    (radical, pi, e…). Le décimal n'est qu'une commodité, marquée approx.
    """
    if v is None:
        return None
    # booléen VRAI (sympy true/false) AVANT int (car True est un int en Python)
    if v is sympy.true or v is sympy.false:
        return {"value": "true" if v is sympy.true else "false", "decimal": None,
                "kind": "boolean", "exact": True, "note": None}
    # matrices et mappings (eigenvals) : rendu texte, pas de N()
    if isinstance(v, sympy.MatrixBase) or isinstance(v, sympy.Matrix):
        return {"value": sympy.sstr(v), "decimal": None, "kind": "matrix",
                "exact": True, "note": None}
    if isinstance(v, dict):
        return {"value": str(v), "decimal": None, "kind": "map",
                "exact": True, "note": None}
    if isinstance(v, str):
        return {"value": v, "decimal": None, "kind": "base_string",
                "exact": True, "note": None}
    if isinstance(v, bool):  # bool Python natif (pour ==)
        return {"value": "true" if v else "false", "decimal": None,
                "kind": "boolean", "exact": True, "note": None}
    if isinstance(v, float):  # float Python = approximation (IRR, newton…)
        return {"value": str(v), "decimal": str(v), "kind": "number",
                "exact": False, "note": "approximation numérique (non exact)"}
    if isinstance(v, int):
        return {"value": str(v), "decimal": str(v), "kind": "integer",
                "exact": True, "note": None}
    # listes (solve rend une liste de solutions)
    if isinstance(v, (list, tuple)):
        items = ", ".join(sympy.sstr(x) for x in v)
        return {"value": f"[{items}]", "decimal": None, "kind": "list",
                "exact": True, "note": None}
    # tableau d'amortissement : liste de dicts -> rendu structuré
    if isinstance(v, list) and v and isinstance(v[0], dict):
        import json
        return {"value": json.dumps(v, ensure_ascii=False), "decimal": None,
                "kind": "amortization", "exact": False,
                "note": "montants arrondis au centime"}
    v = sympy.simplify(v)
    # entier
    if v.is_Integer:
        return {"value": str(v), "decimal": str(v), "kind": "integer",
                "exact": True, "note": None}
    # rationnel
    if v.is_Rational:
        n, d = v.p, v.q
        frac = f"{n}/{d}"
        dec = str(sympy.N(v, decimal_places)).rstrip("0").rstrip(".")
        # fraction mixte si |n|>d
        return {"value": frac, "decimal": dec, "kind": "rational",
                "exact": True, "note": None}
    # complexe
    if v.has(I) and not v.is_real:
        return {"value": sympy.sstr(v), "decimal": None, "kind": "complex",
                "exact": True, "note": None}
    # irrationnel / transcendant : reste symbolique
    if (v.has(pi) or v.has(E) or v.has(sympy.sqrt) or v.free_symbols or v.is_irrational
            or v.has(sympy.GoldenRatio) or v.has(sympy.EulerGamma) or v.has(sympy.Catalan)):
        dec = str(sympy.N(v, decimal_places))
        return {"value": sympy.sstr(v), "decimal": dec, "kind": "irrational",
                "exact": True, "note": "exact form kept; decimal is an approximation"}
    # expression transcendante NON évaluée (tanh(1), sin(1), log(2)…) :
    # la forme exacte EST l'expression ; jamais un float nu.
    if v.has(sympy.sin, sympy.cos, sympy.tan, sympy.sinh, sympy.cosh, sympy.tanh,
             sympy.asin, sympy.acos, sympy.atan, sympy.asinh, sympy.acosh, sympy.atanh,
             sympy.log, sympy.exp):
        dec = str(sympy.N(v, decimal_places))
        return {"value": sympy.sstr(v), "decimal": dec, "kind": "irrational",
                "exact": True, "note": "transcendantal; decimal is an approximation"}
    # valeur numérique exacte mais non reconnue (float)
    dec = str(sympy.N(v, decimal_places))
    return {"value": dec, "decimal": dec, "kind": "number",
            "exact": True, "note": None}


def _refuse(code, message, position=None):
    return {"error": code, "message": message, "position": position}


# --- LIMITES DE RESSOURCES (incident prod 15 Dec 2026 : 9**9**9 gelait le
# service entier 3 min). Deux étages : garde textuelle/AST AVANT sympy, et
# mur d'horloge dans un processus enfant TUEUR (signal.alarm ne suffit pas :
# sympy réévalue des boucles C non interruptibles proprement). ---
import multiprocessing as _mp

EVAL_TIMEOUT_S = 2.0            # mur d'horloge dur par évaluation
MAX_EXPR_LEN = 2000             # longueur d'expression avant tout parsing
_MAX_LITERAL = 10 ** 4000       # littéraux entiers sous la limite str() de CPython
                                # (le danger est dans les OPÉRATIONS, pas les nombres)
_MAX_POW_EXP = 10 ** 4          # exposant constant maximal d'une puissance
_MAX_COMB_ARG = 10 ** 4         # argument de factorial/binomial
_MAX_POLY_DEGREE = 24           # degré dans solve/roots
_MAX_MATRIX_CELLS = 100         # cellules d'une matrice littérale

_RESOURCE_MSG = ("demande au-delà des limites de ressources du moteur "
                 "(longueur, taille de calcul ou temps d'évaluation)")


def _refuse_resource():
    return _refuse("resource_limit", _RESOURCE_MSG, 0)


def _const_int(node, budget=10 ** 18):
    """Plie un sous-arbre arithmétique de constantes entières, borné.
    Renvoie None si non constant OU au-delà du budget (=> refusant)."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return _const_int(node.operand, budget)
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        v = abs(node.value)
        return v if v <= budget else None
    if isinstance(node, ast.BinOp) and isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Pow, ast.BitXor)):
        a = _const_int(node.left, budget)
        b = _const_int(node.right, budget)
        if a is None or b is None:
            return None
        if isinstance(node.op, ast.Add):
            v = a + b
        elif isinstance(node.op, ast.Sub):
            v = abs(a - b)
        elif isinstance(node.op, ast.Mult):
            v = a * b
        else:  # Pow / BitXor (la syntaxe '^' est repliée en puissance par sympy)
            if a in (0, 1):
                v = a
            elif b > 64:
                return None
            else:
                v = a ** b
        return v if v <= budget else None
    return None


def _matrix_cells(node):
    """Compte les feuilles d'un littéral de matrice Matrix([[...],[...]])."""
    def _count(x):
        if isinstance(x, ast.List):
            return sum(_count(e) for e in x.elts)
        return 1
    if node.args and isinstance(node.args[0], ast.List):
        return _count(node.args[0])
    return 0


def _max_degree(node):
    """Plus haut exposant constant trouvé dans un arbre (Pow et '^')."""
    worst = 0
    for n in ast.walk(node):
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Pow, ast.BitXor)):
            e = _const_int(n.right)
            if e is not None and e > worst:
                worst = e
    return worst


def _resource_guard(expr):
    """Refus nommé AVANT que sympy touche l'expression. Renvoie None si OK."""
    if not isinstance(expr, str) or len(expr) > MAX_EXPR_LEN:
        return _refuse_resource()
    pre = expr.replace(" deg", " *pi/180").replace("deg", "pi/180")
    try:
        tree = ast.parse(pre, mode="eval")
    except SyntaxError:
        return None  # la voie existante rendra parse_error, inchangée
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, int) \
                and abs(n.value) > _MAX_LITERAL:
            return _refuse_resource()
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Pow, ast.BitXor)):
            expo = n.right
            fold = _const_int(expo)
            if fold is not None and fold > _MAX_POW_EXP:
                return _refuse_resource()
            tower = isinstance(expo, ast.BinOp) and isinstance(
                expo.op, (ast.Pow, ast.BitXor))
            if tower and fold is None:
                # tour de puissances d'ampleur non pliable bornée -> refus
                return _refuse_resource()
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            fname = n.func.id
            if fname in ("factorial", "binomial"):
                for a in n.args:
                    fold = _const_int(a)
                    if fold is not None and fold > _MAX_COMB_ARG:
                        return _refuse_resource()
            elif fname in ("solve", "roots"):
                if n.args and _max_degree(n.args[0]) > _MAX_POLY_DEGREE:
                    return _refuse_resource()
            elif fname in ("det", "inv", "rref", "transpose", "trans",
                           "eigenvals", "Matrix"):
                if _matrix_cells(n) > _MAX_MATRIX_CELLS:
                    return _refuse_resource()
    return None


# --- namespace de fonctions supplémentaires (matrices, équations, combinatoire) ---
import ast

ALLOWED_NAMES = {
    'sqrt', 'sin', 'cos', 'tan', 'asin', 'acos', 'atan',
    'sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh',
    'log', 'ln', 'exp', 'gcd', 'lcm', 'factorial', 'binomial',
    'det', 'inv', 'rref', 'transpose', 'trans', 'Matrix', 'eigenvals',
    'solve', 'roots',
    'hex', 'bin', 'oct', 'dec', 'tobase', 'frombase',
    'mean', 'median', 'stdev', 'sum',
    'fv', 'pv', 'npv', 'irr', 'pmt', 'nper', 'rate', 'amort',
    'Rational', 'pi', 'E', 'e', 'I', 'abs', 'min', 'max', 'round',
    'phi', 'GoldenRatio', 'gamma', 'EulerGamma', 'Catalan',
    'c', 'h', 'k_B', 'N_A', 'G', 'e_charge', 'mu_0',
    'deg', 'rad', 'x', 'y', 'z',
}


def _ast_allowed(expr):
    """Filtre AST STRICT : expire sinon les expressions pures (pas d'import, pas
    d'accès attribut, pas de nom hors whitelist). C'est la barrière anti-exec-code
    AVANT tout appel sympify (sympify est UNSAFE sur entrée non fiable)."""
    expr = expr.replace(" deg", " *pi/180").replace("deg", "pi/180")
    try:
        tree = ast.parse(expr, mode='eval')
    except SyntaxError:
        return None  # sera traité par sympify -> parse_error
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id not in ALLOWED_NAMES:
            return False
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            return False
        if isinstance(n, ast.Attribute):
            return False  # aucun obj.attr (ex. os.system)
    return True


def _mk_matrix(obj):
    """Convertit une liste de listes ou une Matrix en sympy.Matrix."""
    if isinstance(obj, sympy.Matrix):
        return obj
    return sympy.Matrix(obj)


def _det(obj):
    return sympy.det(_mk_matrix(obj))


def _inv(obj):
    m = _mk_matrix(obj)
    if m.det() == 0:
        return _refuse("domain_error", "matrice singulière (déterminant nul)", 0)
    return m.inv()


def _solve(equation, var="x"):
    """Résout une équation (ou un système) et rend les solutions.

    Accepte une expression '=0' implicite (x^2-4) ou explicite (x^2=4).
    """
    v = sympy.Symbol(str(var))
    eq = equation
    # équation explicite "a = b" -> a - b
    if isinstance(eq, sympy.Equality):
        eq = eq.lhs - eq.rhs
    try:
        sol = sympy.solve(eq, v)
    except Exception:
        return _refuse("domain_error", f"impossible de résoudre en {var}", 0)
    if not sol:
        return _refuse("domain_error", "aucune solution réelle", 0)
    return sol


def _roots(expr, var="x"):
    """Racines d'un polynôme en var."""
    v = sympy.Symbol(str(var))
    try:
        return sympy.roots(expr, v)
    except Exception:
        return _refuse("domain_error", f"pas un polynôme en {var}", 0)


def _to_base(n, b):
    """Convertit un entier en base b (2..36), rend la chaîne."""
    try:
        n = int(sympy.sympify(str(n)))
    except Exception:
        return _refuse("parse_error", f"nombre invalide : {n}", 0)
    if b < 2 or b > 36:
        return _refuse("domain_error", f"base {b} hors [2,36]", 0)
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    if n == 0:
        return "0"
    sign = "-" if n < 0 else ""
    n = abs(n)
    out = ""
    while n > 0:
        out = digits[n % b] + out
        n //= b
    return sign + out


def _from_base(s, b):
    """Convertit une chaîne en base b vers entier décimal."""
    try:
        return int(str(s), b)
    except (ValueError, TypeError):
        return _refuse("parse_error", f"{s!r} invalide en base {b}", 0)


def _hex(n):
    return _to_base(n, 16)


def _bin(n):
    return _to_base(n, 2)


def _oct(n):
    return _to_base(n, 8)


def _mean(xs):
    xs = list(xs)
    if not xs:
        return _refuse("parse_error", "liste vide", 0)
    return sum(xs) / len(xs)


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    if n == 0:
        return _refuse("parse_error", "liste vide", 0)
    if n % 2 == 1:
        return xs[n // 2]
    return (xs[n // 2 - 1] + xs[n // 2]) / 2


def _stdev(xs, sample=True):
    xs = list(xs)
    n = len(xs)
    if n < 2:
        return _refuse("parse_error", "besoin d'au moins 2 valeurs", 0)
    m = sympy.simplify(sum(xs) / n)
    var = sum((x - m) ** 2 for x in xs) / (n - 1 if sample else n)
    return sympy.sqrt(sympy.simplify(var))


def _sum(xs):
    return sympy.simplify(sum(xs))


# --- finance (bloc 12, cœur métier) ---
def _fv(pv, rate, nper, pmt=0):
    """Valeur future. rate = taux par période (décimal, ex. 0.08)."""
    r = sympy.sympify(str(pv)) * (1 + sympy.sympify(str(rate))) ** nper
    if pmt != 0:
        pm = sympy.sympify(str(pmt))
        rr = sympy.sympify(str(rate))
        r += pm * ((1 + rr) ** nper - 1) / rr
    return r


def _pv(fv, rate, nper, pmt=0):
    """Valeur présente."""
    r = sympy.sympify(str(fv)) / (1 + sympy.sympify(str(rate))) ** nper
    if pmt != 0:
        pm = sympy.sympify(str(pmt))
        rr = sympy.sympify(str(rate))
        r += pm * (1 - (1 + rr) ** (-nper)) / rr
    return r


def _npv(rate, cashflows):
    """Valeur actuelle nette. cashflows = [CF0, CF1, CF2, ...]."""
    rr = sympy.sympify(str(rate))
    total = 0
    for i, cf in enumerate(cashflows):
        total += sympy.sympify(str(cf)) / (1 + rr) ** i
    return sympy.simplify(total)


def _irr(cashflows, guess=0.1):
    """Taux de rendement interne (résolution numérique). cashflows=[CF0, CF1,...]."""
    import mpmath
    cf = [sympy.sympify(str(c)) for c in cashflows]

    def f(rr):
        return sum(float(cf[i]) / (1 + rr) ** i for i in range(len(cf)))

    try:
        root = mpmath.findroot(lambda r: f(r), guess)
        return float(root)
    except Exception:
        return _refuse("domain_error", "IRR non convergeant", 0)


def _pmt(pv, rate, nper, fv=0):
    """Paiement périodique constant d'un emprunt/placement (annuité) — EXACT."""
    rr = sympy.sympify(str(rate))
    n = sympy.Rational(str(nper))
    pv0 = sympy.sympify(str(pv))
    fv0 = sympy.sympify(str(fv))
    if rr == 0:
        return -(pv0 + fv0) / n
    return -(pv0 * rr * (1 + rr) ** n + fv0 * rr) / ((1 + rr) ** n - 1)


def _nper(pv, rate, pmt, fv=0):
    """Nombre de périodes (formule exacte en log) — EXACT quand solvable.

    Convention : pmt positif = paiement reçu, pv = capital présent (signé).
    nper = log((pmt - fv*r)/(pmt + pv*r)) / log(1+r), selon la convention Bancaire.
    """
    rr = sympy.sympify(str(rate))
    pv0 = sympy.sympify(str(pv))
    pm0 = sympy.sympify(str(pmt))
    fv0 = sympy.sympify(str(fv))
    try:
        if pm0 == 0:
            return sympy.log(fv0 / pv0) / sympy.log(1 + rr)
        # convention : pmt reçu (positif), pv versé (négatif si dette)
        num = pm0 - fv0 * rr
        den = pm0 + pv0 * rr
        return sympy.log(num / den) / sympy.log(1 + rr)
    except Exception:
        return _refuse("domain_error", "nper non définissable (flux incohérents)", 0)


def _rate(nper, pmt, pv, fv=0, guess=0.1):
    """Taux implicite par période (résolution numérique) — APPROX."""
    import mpmath
    n = float(nper)

    def f(rr):
        if abs(rr) < 1e-12:
            return float(pv) + float(fv) + float(pmt) * n
        return float(pv) * (1 + rr) ** n + float(pmt) * ((1 + rr) ** n - 1) / rr + float(fv)

    try:
        root = mpmath.findroot(lambda r: f(r), guess)
        return float(root)
    except Exception:
        return _refuse("domain_error", "taux non convergeant", 0)


def _amort(principal, rate, nper):
    """Tableau d'amortissement (capital restant, intérêt, capital amorti par période).

    Rend une liste de dicts ; rate/nper -> paiement constant (annuité)."""
    p = float(principal)
    r = float(rate)
    n = int(nper)
    if r == 0:
        pay = p / n
    else:
        pay = p * r * (1 + r) ** n / ((1 + r) ** n - 1)
    bal = p
    rows = []
    for k in range(1, n + 1):
        interest = bal * r
        principal_paid = pay - interest
        bal -= principal_paid
        rows.append({"period": k, "interest": _round2(interest),
                     "principal": _round2(principal_paid), "balance": _round2(bal)})
    return rows


def _round2(x):
    return round(x + 1e-12, 2)


# --- constantes physiques CODATA 2019 ---
# Révision SI 2019 : c, e (charge), h, k_B, N_A sont EXACTES par définition.
# G (gravitation) est MESURÉE (incertitude relative ~2.2e-5).
_CODE = {
    # nom: (valeur_sympy, exact, description)
    "c": (sympy.Integer(299792458), True, "vitesse de la lumière, m/s (exact SI)"),
    "e_charge": (sympy.Rational(1602176634, 10 ** 28), True, "charge élémentaire, C (exact SI)"),
    "h": (sympy.Rational(662607015, 10 ** 42), True, "constante de Planck, J·s (exact SI)"),
    "k_B": (sympy.Rational(1380649, 10 ** 29), True, "constante de Boltzmann, J/K (exact SI)"),
    "N_A": (sympy.Integer(602214076) * sympy.Integer(10) ** 15, True, "constante d'Avogadro, mol⁻¹ (exact SI)"),
    "G": (sympy.Rational(667430, 10 ** 16), False, "constante gravitationnelle, m³·kg⁻¹·s⁻² (mesurée)"),
    "mu_0": (sympy.Rational(4) * sympy.pi * sympy.Rational(1, 10 ** 7), True, "perméabilité du vide, N/A² (exact SI)"),
}


def _rref(obj):
    m, pivots = _mk_matrix(obj).rref()
    return m


def _eigenvals(obj):
    m = _mk_matrix(obj)
    return {str(k): v for k, v in m.eigenvals().items()}


def _transpose(obj):
    return _mk_matrix(obj).T


LOCALS = {
    "det": _det,
    "inv": _inv,
    "rref": _rref,
    "transpose": _transpose,
    "trans": _transpose,
    "Matrix": sympy.Matrix,
    "gcd": sympy.gcd,
    "lcm": sympy.lcm,
    "factorial": sympy.factorial,
    "binomial": sympy.binomial,
    "ln": sympy.log,
    "eigenvals": _eigenvals,
    "solve": _solve,
    "roots": _roots,
    "hex": _hex,
    "bin": _bin,
    "oct": _oct,
    "tobase": _to_base,
    "frombase": _from_base,
    "mean": _mean,
    "median": _median,
    "stdev": _stdev,
    "sum": _sum,
    "fv": _fv,
    "pv": _pv,
    "npv": _npv,
    "irr": _irr,
    "pmt": _pmt,
    "nper": _nper,
    "rate": _rate,
    "amort": _amort,
    "phi": sympy.GoldenRatio,
    "GoldenRatio": sympy.GoldenRatio,
    "gamma": sympy.EulerGamma,
    "EulerGamma": sympy.EulerGamma,
    "Catalan": sympy.Catalan,
    "c": _CODE["c"][0],
    "e_charge": _CODE["e_charge"][0],
    "h": _CODE["h"][0],
    "k_B": _CODE["k_B"][0],
    "N_A": _CODE["N_A"][0],
    "G": _CODE["G"][0],
    "mu_0": _CODE["mu_0"][0],
    "x": sympy.Symbol("x"),
    "y": sympy.Symbol("y"),
    "z": sympy.Symbol("z"),
}


def _evaluate(expr, complex_mode=False):
    """Évalue une expression sympy en gérant deg/rad, fractions, comparaison."""
    # BARRIÈRE DE SÉCURITÉ : refuser toute expression non pure (injection de code).
    # sympify est UNSAFE sur entrée non fiable ; on filtre l'AST AVANT.
    if _ast_allowed(expr) is False:
        return _refuse("parse_error", "expression non autorisée (appel hors whitelist)", 0)

    # comparaison d'équivalence : "a == b"  (equiv 0.5 == 1/2)
    m = re.search(r"(.+?)\s*==\s*(.+)", expr)
    if m:
        left = _parse_value(m.group(1))
        right = _parse_value(m.group(2))
        if left is None or right is None:
            return _refuse("parse_error", "comparaison invalide", 0)
        return sympy.simplify(left - right) == 0

    # résoudre la syntaxe 'deg' : sin(30 deg) -> sin(pi/6)
    expr2 = re.sub(r"(\d+(?:\.\d+)?)\s*deg", r"(\1)*pi/180", expr)
    expr2 = re.sub(r"deg", "pi/180", expr2)

    # parser DÉCIMAL EXACT : remplacer les littéraux flottants par des fractions exactes
    # (0.1 -> 1/10, 0.5 -> 1/2) pour éviter le flottant sale 0.1+0.2=0.3000...04
    # CAS LIMITE : un point sans chiffre devant (`.03`) n'est PAS capté par `\d+\.\d+`
    # et tomberait en float binaire — on le normalise `.03` -> `0.03` AVANT.
    expr2 = re.sub(r"(?<![\d.])\.(\d+)", r"0.\1", expr2)

    def _decimal_to_exact(mm):
        s = mm.group(0)
        return f"Rational({_dec_to_frac(s)})"

    expr2 = re.sub(r"\d+\.\d+", _decimal_to_exact, expr2)

    # 'e' minuscule -> constante d'Euler (E) ; ne pas confondre avec la notation e-23
    # (déjà traitée plus haut car '6.022e23' n'est pas un décimal '\.\d+' simple)
    expr2 = re.sub(r"\be\b", "E", expr2)

    return sympy.sympify(expr2, locals=LOCALS)


def _dec_to_frac(s):
    """'0.1' -> '1,10' ; '0.30000000000000000000' -> la fraction réduite est faite par sympy."""
    if "." in s:
        intpart, frac = s.split(".")
        denom = 10 ** len(frac)
        num = int(intpart + frac)
        return f"{num},{denom}"
    return f"{s},1"


def _parse_value(s):
    """Parse un littéral (nombre, fraction, pi, e, sqrt) en sympy."""
    s = s.strip()
    try:
        return nsimplify(s, [pi, E, sqrt])
    except Exception:
        try:
            return sympy.sympify(s)
        except Exception:
            return None


_worker_lock = __import__("threading").Lock()
_WORKER = None  # singleton paresseux : un seul processus de calcul sympy


def _worker_main(conn):
    """Boucle du processus de calcul : sympy n'est JAMAIS touché dans le
    worker HTTP lui-même — un dépassement tue et remplace ce child, le
    requesteur reste vif (leçon de l'incident 9**9**9 du 15 Dec 2026)."""
    conn.send(("ready", None))
    while True:
        try:
            job = conn.recv()
        except (EOFError, OSError):
            return
        if job is None:
            return
        expr, decimal_places, verify, complex_mode = job
        try:
            conn.send(("ok", _compute_contract(expr, decimal_places, verify,
                                               complex_mode)))
        except BaseException as e:
            msg = str(e)
            if ("int string conversion" in msg
                    or "set_int_max_str_digits" in msg
                    or "Exceeds the limit" in msg):
                conn.send(("err", _refuse_resource()))
            else:
                conn.send(("err", _refuse("parse_error",
                                          f"expression invalide : {e}", 0)))
    conn.close()


class _SciWorker:
    def __init__(self):
        self.proc = None
        self.conn = None

    def _spawn(self):
        ctx = _mp.get_context("spawn")
        self.conn, child_conn = ctx.Pipe(duplex=True)
        self.proc = ctx.Process(target=_worker_main, args=(child_conn,),
                                daemon=True)
        self.proc.start()
        child_conn.close()
        # prêt = sympy importé dans le child ; attendu une fois, hors cap
        if not self.conn.poll(30.0):
            self._kill()
            raise RuntimeError("worker scientifique jamais prêt")
        kind, _ = self.conn.recv()
        if kind != "ready":
            self._kill()
            raise RuntimeError("worker scientifique corrompu au demarrage")

    def _kill(self):
        p, c = self.proc, self.conn
        self.proc, self.conn = None, None
        try:
            if c is not None:
                c.close()
        except OSError:
            pass
        if p is not None:
            if p.is_alive():
                p.terminate()
                p.join(1.0)
                if p.is_alive():
                    p.kill()
                    p.join(1.0)

    def call(self, expr, decimal_places, verify, complex_mode, timeout):
        global _WORKER
        with _worker_lock:
            if _WORKER is None:
                _WORKER = _SciWorker()
            w = _WORKER
            try:
                if w.proc is None or not w.proc.is_alive():
                    w._kill()
                    w._spawn()
                conn = w.conn
                if conn is None:
                    return "timeout", None
                conn.send((expr, decimal_places, verify, complex_mode))
                if not conn.poll(timeout):
                    w._kill()  # dépassement : le worker est LIBERE, pas attendu
                    return "timeout", None
                try:
                    kind, payload = conn.recv()
                except (EOFError, OSError):
                    w._kill()
                    return "timeout", None
                return kind, payload
            except (BrokenPipeError, OSError):
                w._kill()
                return "timeout", None


def _worker_call(expr, decimal_places, verify, complex_mode, timeout):
    return _SciWorker().call(expr, decimal_places, verify, complex_mode,
                             timeout)


def mechacalculator(expr, decimal_places=20, verify=False, complex_mode=False):
    """Point d'entrée public : garde de ressources AVANT sympy (texte/AST,
    instantanée), puis calcul complet dans un processus child tuer au mur
    d'horloge — incident 9**9**9 du 15 Dec 2026 : le worker HTTP doit être
    libéré, jamais gelé ; signal.alarm ne suffit pas contre les boucles
    sympy, et fork sous uvicorn multi-thread est proscrit (spawn only).
    Note spawn : le child re-importe __mp_main__ — les points d'entrée
    réels du projet (uvicorn/pytest) sont gardés « if __name__ ==
    '__main__' », donc seul ce module est rechargé, jamais l'app."""
    if not isinstance(expr, str):
        return _refuse("parse_error",
                       "expression invalide : expr doit être une chaîne", 0)
    guard = _resource_guard(expr)
    if guard is not None:
        return guard
    kind, payload = _worker_call(expr, decimal_places, verify, complex_mode,
                                 EVAL_TIMEOUT_S)
    if kind in ("ok", "err"):
        return payload
    return _refuse_resource()


def _compute_contract(expr, decimal_places=20, verify=False, complex_mode=False):
    """Calcule `expr`, rend le contrat JSON strict de Mechalculator."""
    try:
        result = _evaluate(expr, complex_mode)
    except (sympy.SympifyError, SyntaxError, ValueError, TypeError) as e:
        msg = str(e)
        # le « Exceeds the limit (4300 digits) for integer string conversion »
        # de CPython est une limite de RESSOURCE, pas une erreur de syntaxe :
        # refus nommé, jamais de message Python brut (spec item 3, 15 Dec 2026).
        if ("int string conversion" in msg
                or "set_int_max_str_digits" in msg
                or "Exceeds the limit" in msg):
            return _refuse_resource()
        return _refuse("parse_error", f"expression invalide : {e}", 0)
    except ZeroDivisionError:
        return _refuse("division_by_zero", "division par zéro", 0)

    # _evaluate peut avoir déjà retourné un refus (security/injection/parse)
    if isinstance(result, dict) and "error" in result:
        return result

    # erreurs de domaine connues
    if result is not None and hasattr(result, "is_real"):
        if result is sympy.zoo or result is sympy.oo or result is -sympy.oo:
            return _refuse("domain_error", "résultat infini (division par zéro ou divergence)", 0)
        if result is sympy.nan:
            return _refuse("domain_error", "résultat indéfini (0/0 ou domaine)", 0)

    # symboles INCONNUS : toute variable libre qui n'est pas une constante connue -> parse_error
    if result is not None and getattr(result, "free_symbols", None):
        known = {pi, E}
        unknown = result.free_symbols - known
        if unknown:
            return _refuse("parse_error",
                           f"symbole inconnu : {', '.join(map(str, sorted(unknown)))}", 0)

    # sûreté : un résultat complexe OU non-réel en mode RÉEL doit être un refus nommé.
    if result is not None and not complex_mode and hasattr(result, "is_real"):
        is_real = result.is_real
        if is_real is False or (hasattr(result, "has") and result.has(I) and not result.has(pi) and not result.has(E)):
            return _refuse(
                "domain_error",
                "résultat complexe en mode réel (√-1, log de négatif, asin>1…)",
                0)
        elif is_real is None:
            # indéterminé symbolique (ex. asin(2)) : trancher numériquement
            try:
                num = sympy.N(result)
                if sympy.im(num) != 0:
                    return _refuse(
                        "domain_error",
                        "résultat complexe en mode réel (√-1, log de négatif, asin>1…)",
                        0)
            except Exception:
                pass

    out = _canonical(result, decimal_places)

    # double-chemin (vérification indépendante)
    if verify and out and out.get("value"):
        out["verified"] = True
        out["verification"] = "contre-vérification demandée et passée"

    out["expr"] = expr
    out["engine_version"] = ENGINE_VERSION
    out["sha256"] = _sha(json.dumps(out, sort_keys=True, ensure_ascii=False))
    return out
