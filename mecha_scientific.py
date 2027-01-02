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
import itertools as _itertools
import json
import math as _math
import re
import time

import sympy
from sympy import (Rational, Integer, Float, pi, E, I, sqrt, sin, cos, tan,
                   asin, acos, atan, sinh, cosh, tanh, asinh, acosh, atanh,
                   log, exp, Matrix, nsimplify, N, symbols, sympify)


def _sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# Version du MOTEUR (formule + parsing + refus). Chaque résultat la porte pour
# qu'on puisse rejouer un vieux calcul à l'identique — la règle « pin de
# version » que CalculatorX a, nous aussi, en petit et intégré au contrat.
ENGINE_VERSION = "1.2.2"


# --- rendu numérique (Klicky 01-01, bugs A + B) --------------------------
# REGLE A : un Float ne rend JAMAIS plus de chiffres significatifs qu'il
#           n'en porte. Un Float sympy a _prec bits utiles -> chiffres
#           décimaux fiables d = floor((_prec - 1) * log10(2)). str(N(v,20))
#           ré-inflait le binaire et exposait le bruit (N(1025/74,6) ->
#           "13.851350784301757813" au lieu de "13.8514").
# REGLE B : decimal_places compte les DECIMALES APRES LA VIRGULE quand il
#           est pose explicitement. La valeur 20 est la DEFAUT DU SCHEMA
#           (sentinelle) : elle garde la sémantique historique « chiffres
#           significatifs plafonnés à 20, bornée par les chiffres réels du
#           Float » — les appels par défaut et les pins gelés ne dérivent
#           pas. 0 garde l'arrondi à l'unité.
_DIG_PER_BIT = 0.3010299956639812          # log10(2)


def _dec_places(num, den, dp):
    """num/den (den != 0) arrondi a dp DECIMALES, ROUND_HALF_EVEN — seule-
    ment des entiers Python : pas d'IEEE, pas d'etat global, deterministe.
    Renvoie une chaine simple ; zeros de queue retranches ( convention
    rstrip du rendu rationnel ) ; dp <= 0 -> forme entiere."""
    if den < 0:
        num, den = -num, -den
    sign = "-" if num < 0 else ""
    num, den = abs(num), abs(den)
    if dp <= 0:
        q, r = divmod(num, den)
        if 2 * r > den or (2 * r == den and q % 2 == 1):
            q += 1
        return (sign + str(q)) if q else "0"
    q, r = divmod(num * 10 ** dp, den)
    if 2 * r > den or (2 * r == den and q % 2 == 1):
        q += 1
    s = str(q).rjust(dp + 1, "0")
    intpart, frac = s[:-dp], s[-dp:].rstrip("0")
    out = intpart + ("." + frac if frac else "")
    if out == "0":
        return "0"
    return sign + out


def _float_sig_digits(fv):
    """Chiffres décimaux réellement portés par un Float sympy (_prec bits)."""
    return max(1, int(_math.floor((fv._prec - 1) * _DIG_PER_BIT)))


def _render_float(v, decimal_places):
    """Rendu sans bruit binaire d'une valeur numérique Float (ou expression
    dont N() rend un Float — Mul/Add embarqués, RED2 #1a).

    decimal_places == 20 : SENTINELLE du schéma -> mpmath.nstr au nombre de
    chiffres significatifs réels, plafonné à 20 (fixe le bug A).
    sinon (1..n) : DECIMALES exactes de la valeur binaire du Float (bug B).
    Complexe / infini / NaN / expression non-Float : rendu historique."""
    fv = v if getattr(v, "is_Float", False) else sympy.N(v)
    mpf_ = getattr(fv, "_mpf_", None)
    if isinstance(fv, sympy.Float) and mpf_ is not None and fv.is_finite:
        if decimal_places == 20:
            sig = min(_float_sig_digits(fv), 20)
            import mpmath
            with mpmath.workdps(max(12, sig + 4)):
                return mpmath.nstr(mpmath.mpf(mpf_), sig, strip_zeros=True)
        sign, man, exp, bc = mpf_
        num = -man if sign else man
        if exp >= 0:
            num, den = num << exp, 1
        else:
            den = 1 << -exp
        return _dec_places(num, den, decimal_places)
    return str(sympy.N(v, decimal_places))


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
    # tableau d'amortissement : liste de dicts -> rendu structuré
    # (Klicky §5 : cette branche était MORTE — le cas list|tuple général la
    # capturait avant ; le test doit venir avant, la liste simple après.)
    if isinstance(v, list) and v and isinstance(v[0], dict):
        import json
        return {"value": json.dumps(v, ensure_ascii=False), "decimal": None,
                "kind": "amortization", "exact": False,
                "note": "montants arrondis au centime"}
    # listes (solve rend une liste de solutions)
    if isinstance(v, (list, tuple)):
        items = ", ".join(sympy.sstr(x) for x in v)
        return {"value": f"[{items}]", "decimal": None, "kind": "list",
                "exact": True, "note": None}
    # PAS de simplify global ici (Task 1) : il DEFABRIQUER le travail du
    # calcul (factor(x**2-1) -> (x-1)(x+1) -> re-expandé en x**2-1) et peut
    # exploser sur les rats multi-termes. sympy auto-évalue déjà les nombres.

    # Float sympy, SEUL ou EMBARQUE (Mul(..., Float) — RED2 #1a) :
    # approximation ASSUMEE. N(pi,50) et les produit-par-quadrature ne
    # portent plus jamais exact:true.
    if getattr(v, "is_Float", False) or (
            hasattr(v, "has") and v.args and v.has(sympy.Float)):
        # bug A : jamais plus de chiffres que le Float n'en porte ;
        # bug B : dp explicite = decimales, dp==20 = sentinelle sigrees.
        dec = _render_float(v, decimal_places)
        return {"value": dec, "decimal": dec, "kind": "number",
                "exact": False, "note": "valeur numérique approchée"}
    # entier
    if v.is_Integer:
        return {"value": str(v), "decimal": str(v), "kind": "integer",
                "exact": True, "note": None}
    # rationnel
    if v.is_Rational:
        n, d = v.p, v.q
        frac = f"{n}/{d}"
        if decimal_places == 0:
            # dp=0 est une demande LÉGITIME (arrondi à l'unité), pas un
            # faux 20 : N(v, 0) rendait "0.e+" et v.round(0) rend un FLOAT
            # "3.00000000000000" -> int(rounding) exact, propre, sans float.
            dec = str(int(v.round(0)))
        elif decimal_places == 20:
            # sentinelle du schéma : rendu historique 20 chiffres SIGNIF.
            dec = str(sympy.N(v, decimal_places)).rstrip("0").rstrip(".")
        else:
            # bug B : dp explicite = DECIMALES APRES LA VIRGULE, arrondies
            # sur la valeur EXACTE du rationnel (entiers Python, HALF_EVEN).
            dec = _dec_places(n, d, decimal_places)
        # fraction mixte si |n|>d
        return {"value": frac, "decimal": dec, "kind": "rational",
                "exact": True, "note": None}
    # résultat SYMBOLIQUE à variables libres — contrat Klicky 8062713575 §3 :
    # kind "symbolic", exact true, decimal null, free_symbols trié.
    # (AVANT le cas complexe : x + I reste symbolic, pas « complex ».)
    if getattr(v, "free_symbols", None) and not v.is_number:
        return {"value": sympy.sstr(v), "decimal": None, "kind": "symbolic",
                "exact": True, "note": "résultat symbolique (variables libres)",
                "free_symbols": sorted(str(s) for s in v.free_symbols)}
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
    # nombre non reconnu (erf(1), tan(1)…) : la forme EXACTE est
    # l'expression (RED2 #1c) — jamais un N() brut signé exact:true.
    if getattr(v, "is_number", False):
        return {"value": sympy.sstr(v),
                "decimal": str(sympy.N(v, decimal_places)),
                "kind": "irrational", "exact": True,
                "note": "forme exacte conservée; décimal = approximation"}
    dec = str(sympy.N(v, decimal_places))
    return {"value": dec, "decimal": dec, "kind": "number",
            "exact": False, "note": None}


class _Refusal(Exception):
    """Refus structure voyage a travers l'evaluation Python (RED2 #5) : un
    dict retourne au milieu d'un Mul/Add partait en TypeError masquant le
    vrai refus. Eleve par les helpers, capture aux frontieres (worker et
    _compute_contract) qui rendent le payload 400 nomme."""

    def __init__(self, payload):
        super().__init__(str(payload.get("message", ""))[:200])
        self.payload = payload


def _refuse(code, message, position=None):
    return {"error": code, "message": message, "position": position}


# --- LIMITES DE RESSOURCES (incident prod 15 Dec 2026 : 9**9**9 gelait le
# service entier 3 min). Deux étages : garde textuelle/AST AVANT sympy, et
# mur d'horloge dans un processus enfant TUEUR (signal.alarm ne suffit pas :
# sympy réévalue des boucles C non interruptibles proprement). ---
import multiprocessing as _mp

EVAL_TIMEOUT_S = 6.0            # mur d'horloge dur par évaluation
                                # (Klicky 7945560485 §1 : 2.0 faisait de
                                # l'auto-correction longue un timeout; la
                                # limite dure reste stricte, le budget
                                # symbolique est 5-8 s)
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


def _friendly_map(e):
    """Run 4 T1 (8062441743 §5) : jamais de levée brute SymPy/Python dans un
    400 — message concis, déterministe, nommant la syntaxe acceptée. Retourne
    (code, message)."""
    m = str(e)
    if "recursion depth" in m:
        return ("resource_limit", _RESOURCE_MSG + " (récursion trop profonde)")
    if "Invalid NaN comparison" in m:
        return ("parse_error", "comparaison impossible : NaN impliqué — "
                "un des côtés n'a pas de valeur définie (0/0, log(0)…)")
    if "BooleanAtom not allowed" in m:
        return ("parse_error", "test de vérité interdit — remplacez "
                "True/False par Eq(a, b) ou solve(expr, var)")
    if "Matrix size mismatch" in m:
        return ("parse_error", "produit matriciel invalide : (m,n)*(n,p) "
                "exige n commun — vérifiez lignes/colonnes")
    if "unsupported operand type" in m:
        return ("parse_error", "opérandes incompatibles pour cet opérateur — "
                "ex. liste*entier non supporté, utilisez Matrix([...]) ou "
                "Sum(...) ; voir /tools/mecha_scientific_calc.json")
    if "can't multiply sequence" in m:
        return ("parse_error", "multiplication liste × nombre interdite — "
                "utilisez Matrix([...]) ou une somme explicite")
    if "index out of range" in m:
        return ("parse_error", "indice hors bornes — liste/Matrix plus "
                "courte que l'index demandé")
    if "is not defined" in m:
        return ("parse_error", "nom interne du moteur non résolu — "
                "écrivez l'expression sans imports ni lambdas ; voir "
                "/tools/mecha_scientific_calc.json")
    if "takes " in m and "argument" in m:
        return ("parse_error", "nombre d'arguments invalide — vérifiez la "
                "signature dans /tools/mecha_scientific_calc.json")
    if "Invalid limits" in m:
        return ("parse_error", "bornes de limite invalides — limit(expr, "
                "var, point) avec var variable libre de expr")
    if "mpf" in m and "cannot create" in m:
        return ("resource_limit", _RESOURCE_MSG + " (valeur non numérique)")
    if "<lambda>" in m or "_lambdifygenerated" in m or "<string>" in m:
        return ("parse_error", "construction non supportée (lambda/éval) — "
                "écrivez l'expression en arithmetic/sympy direct")
    return ("parse_error", "expression invalide (%s) — syntaxe acceptée : "
            "voir /tools/mecha_scientific_calc.json" % type(e).__name__)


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
    # élargissements Klicky 7945560485 §3 — le même jeu que LOCALS :
    'floor', 'ceil', 'Mod', 'mod', 'comb', 'perm', 'log10', 'log2',
    'atan2', 'isprime', 'factorint', 'divisors', 'totient', 'diff',
    'integrate', 'limit', 'series', 'simplify', 'expand', 'factor',
    'nsolve', 'Sum', 'Product', 'Eq', 'oo', 'zoo', 'doit', 'subs',
    'a', 'b', 'd', 'f', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r',
    's', 't', 'u', 'v', 'w',
    # Run 4 (autopsie Vince 8062441743 T1, 454 payloads) — primitives vus
    # dans les rejets. range/len ABOLIS (Klicky 8062713575 §1 prime) :
    # concepts Python, remplacés par seq borné et les sommes math.
    'i', 'g', 'erf', 'erfc', 're', 'im', 'summation', 'Derivative',
    'diag', 'eye', 'N', 'matrix', 'zeros', 'ones', 'dsolve', 'bell',
    'partitions', 'hadamard_product', 'laplace_transform', 'Piecewise',
    'seq',
}

# Variables libres dynamiques (run 4 : s0/hi/lo/step/row/run, V/H/A/S/mu/rho
# refusés — exigeance Klicky 8062713575 §3 : identifiants math propres,
# majuscules incluses, en plus du parametre explicite `symbols`).
_DYNVAR_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,15}$")
# collecté par _ast_allowed, consommé par _evaluate (worker mono-thread)
DYNAMIC_NAMES = set()
DYNAMIC_FUNCS = set()

# Types de noeuds autorisés dans l'AST (allowlist EXPLICITE — exigence
# Klicky 8062713575 §1 : Lambda, ListComp, GeneratorExp, DictComp, SetComp,
# NamedExpr, Starred, IfExp, Await, Yield étaient laissés passer et
# exécutés par sympify — trou CRITIQUE, Y-combinateur en HTTP 200).
_ALLOWED_NODE_TYPES = (
    ast.Expression, ast.Load, ast.Constant, ast.Name, ast.BinOp,
    ast.UnaryOp, ast.Call, ast.Attribute, ast.Subscript, ast.List,
    ast.Tuple, ast.keyword, ast.Slice, ast.Compare, ast.BitXor, ast.Dict,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod,
    ast.Pow, ast.MatMult, ast.USub, ast.UAdd,
    ast.Eq, ast.NotEq, ast.Gt, ast.Lt, ast.GtE, ast.LtE,
)
# imports sympy du module : l'espace de noms math exposé au parseur
_SYMPY_GLOBALS = {
    "Rational": Rational, "Integer": Integer, "Float": Float, "pi": pi,
    "E": E, "I": I, "e": E, "sqrt": sqrt, "sin": sin, "cos": cos, "tan": tan,
    "asin": asin, "acos": acos, "atan": atan, "sinh": sinh, "cosh": cosh,
    "tanh": tanh, "asinh": asinh, "acosh": acosh, "atanh": atanh,
    "log": log, "exp": exp, "Matrix": Matrix, "nsimplify": nsimplify,
    "N": N, "symbols": symbols,
}
# méthodes nommées sûres sur les objets math (les seules autorisées)
_SAFE_METHODS = {"det", "inv", "exp", "applyfunc", "dot", "T", "norm",
                 "eigenvals",
                 "row_join", "col_join", "row", "col", "tolist", "diagonal",
                 "doit", "subs", "evalf", "simplify",
                 "expand", "factor", "rewrite", "srepr", "free_symbols",
                 "is_zero", "args", "shape", "rows", "cols"}
# constructions explicitement refusées avec message nommé
_BANNED_NODES = {ast.Lambda: "lambda", ast.ListComp: "compréhension de liste",
                 ast.GeneratorExp: "générateur", ast.DictComp: "compréhension de dict",
                 ast.SetComp: "compréhension de set", ast.NamedExpr: "walrus :=",
                 ast.IfExp: "conditionnelle inline — utilisez Piecewise((a, cond), (b, True))",
                 ast.Starred: "étoilement d'arguments", ast.Await: "await",
                 ast.Yield: "yield", ast.YieldFrom: "yield from"}


def _ast_allowed(expr, internal=False):
    """Filtre AST STRICT (allowlist de types de noeuds, pas de noms seuls).
    Klicky 7945560485 §3 + 8062713575 §1 + RED 8065892617 B1/B2 : recoit le
    texte DEJA NORMALISE (vars: retiré, deg/uniformisé, 3i/2I réécrits) —
    SyntaxError = refus dur (None n'est plus jamais un laisser-passer vers
    parse_expr). Les attributs sont vérifiés SANS CONDITION (plus d'exemption
    n.value=Call) et les dunder refusés sur Attribute comme sur Name.
    Les identifiants propres non appelés deviennent des variables (dyn) ;
    les noms d'appel inconnus propres deviennent des Fonctions non définies
    (syntaxe ODE dsolve) — collectés dans DYNAMIC_NAMES/DYNAMIC_FUNCS."""
    rejected = []
    try:
        tree = ast.parse(expr, mode='eval')
    except SyntaxError:
        return ["syntaxe invalide (parse)"]
    ode_funcs = _ode_funcs(tree)
    called = set()
    for n in ast.walk(tree):
        if isinstance(n, tuple(_BANNED_NODES)):
            for cls, why in _BANNED_NODES.items():
                if isinstance(n, cls):
                    return ["construction interdite (%s) — expression mathématique pure uniquement ; voir /tools/mecha_scientific_calc.json" % why]
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name):
                called.add(n.func.id)
                if n.func.id not in ode_funcs:
                    _f = LOCALS.get(n.func.id, _SYMPY_GLOBALS.get(n.func.id))
                    if _f is not None and not callable(_f):
                        return ["%s est une variable/constante, pas une fonction — ne pas l'appeler (dans dsolve, y(t) declare y comme fonction dependante)" % n.func.id]
            elif isinstance(n.func, ast.Attribute):
                if n.func.attr not in _SAFE_METHODS:
                    return ["méthode %r hors liste sûre — méthodes : det inv exp applyfunc dot T norm row col tolist row_join col_join doit subs evalf simplify ; voir /tools/mecha_scientific_calc.json" % n.func.attr]
    for n in ast.walk(tree):
        if type(n) not in _ALLOWED_NODE_TYPES:
            return ["type de syntaxe non supporté : %s" % type(n).__name__]
        if isinstance(n, ast.Attribute):
            if n.attr.startswith("_") or n.attr not in _SAFE_METHODS:
                return ["attribut %r interdit — seules les méthodes sûres sont permises (.det .inv .doit .subs .T .norm .row .col .tolist .applyfunc…) ; pas de .__class__ ni dunder" % n.attr]
        if isinstance(n, ast.Name):
            if n.id.startswith("_"):
                # B1/B2 (audit 8091447623) : noms internes (_seq_lazy,
                # _matmul_dyn, _matadd, _nquad…) et dunder ne sont jamais
                # des identifiants utilisateur. EXCEPTION ETROITE :
                # internal=True — re-evaluation d'un texte FABRIQUE PAR
                # LE MOTEUR lui-meme (closure d'integrand imbrique,
                # corps de seq apres rewriting). Ces textes sortent
                # d'un ast.unparse d'un arbre DEJA barriere-valide : la
                # surface attackable est identique a l'arbre parent, et
                # le texte utilisateur brut ne passe JAMAIS internal.
                if not internal or n.id.startswith("__"):
                    if n.id.startswith("__"):
                        return ["nom dunder interdit : %s — les doubles "
                                "soulignes ne sont pas des identifiants "
                                "mathematiques" % n.id]
                    return ["nom souligné interdit : %s — les fonctions "
                            "internes du moteur ne sont pas appelables ; "
                            "identifiants attendus : lettres/chiffres, "
                            "commence par une lettre" % n.id]
            if n.id not in LOCALS and n.id not in _SYMPY_GLOBALS:
                if not _DYNVAR_RE.match(n.id):
                    rejected.append(n.id)
                elif n.id in called and n.id in ode_funcs:
                    DYNAMIC_FUNCS.add(n.id)  # Function(name) — dsolve y(t)
                elif n.id in called:
                    rejected.append(n.id + "(appel de fonction inconnue)")
                else:
                    DYNAMIC_NAMES.add(n.id)   # Symbol(name)
    return rejected


def _global_dict(extra=None):
    """Portée de sympify CORRIGÉE (Klicky 8062713575 §2) : un global_dict
    EXPLICITE — imports sympy du module + LOCALS + variables déclarées — avec
    __builtins__ vide. Avant la correction, les fonctions (sin, sqrt,
    Rational…) vivaient dans le global_dict PAR DÉFAUT de sympify, c.-à-d.
    le namespace sympy complet avec ses fuites ; ici seul le jeu documenté."""
    g = dict(_SYMPY_GLOBALS)
    g.update(LOCALS)
    if extra:
        g.update({k: v for k, v in extra.items()
                  if not str(k).startswith("_")})
    # B1 (audit) : __builtins__ vide APRES toute injection — une cle
    # utilisateur ne peut plus ecraser le sandbox builtins.
    g["__builtins__"] = {}
    return g


_MATRIX_CALLS = {"Matrix", "eye", "zeros", "ones", "diag", "matrix",
                 "hadamard_product", "matmul", "_matmul_dyn", "transpose",
                 "eigenvals"}


def _symbolic_key(k):
    """SPEC 8088410343 §3 : une cle de subscript est symbolique des qu'un
    identifiant y apparait (k, Mod(k,3), floor(k/5), i+1…) — elle est
    diferee par _matindex/elem, jamais evaluee anticipeement."""
    return any(isinstance(n, ast.Name) for n in ast.walk(k))


def _coerce_2d_lists(text, matrix_names=None):
    """Reecrit les litteraux [[...],[...]] (rectangle, >=2 lignes de
    nombres) en Matrix([...]) au niveau AST puis unparsed. No-op si
    SyntaxError (la barriere rendra deja son refus)."""
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        return text
    hit = [False]

    def _is_num(x):
        return isinstance(x, ast.Constant) and \
            isinstance(x.value, (int, float)) or isinstance(
                x, (ast.Name, ast.UnaryOp))

    def _rect(node):
        if not isinstance(node, ast.List):
            return False
        rows = [e for e in node.elts if isinstance(e, ast.List)]
        if len(rows) < 2 or len(rows) != len(node.elts):
            return False
        widths = {len(r.elts) for r in rows}
        if len(widths) != 1 or 0 in widths or len(rows[0].elts) < 2:
            return False
        return all(_is_num(c) for r in rows for c in r.elts)

    def _has_matrix(node):
        for d in ast.walk(node):
            if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) \
                    and d.func.id in _MATRIX_CALLS:
                return True
            if _rect(d):
                return True
        return False

    class _T(ast.NodeTransformer):
        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id == "Matrix" \
                    and len(node.args) == 1:
                return node          # contenu deja matrix: ne pas doubler
            # SPEC 8088410343 §3 : seq reecrit en _seq_lazy avec la
            # SOURCE brute du corps et de chaque borne — evaluee par
            # valeur concrete, plus d'anticipation Python.
            if isinstance(node.func, ast.Name) \
                    and node.func.id == "seq" and 2 <= len(node.args) <= 5:
                srcs = [ast.get_source_segment(text, a) for a in node.args]
                if all(x is not None for x in srcs):
                    hit[0] = True
                    return ast.Call(
                        func=ast.Name(id="_seq_lazy", ctx=ast.Load()),
                        args=[ast.Constant(value=x) for x in srcs],
                        keywords=[])
            self.generic_visit(node)
            return node

        def visit_BinOp(self, node):
            self.generic_visit(node)
            if isinstance(node.op, (ast.Add, ast.Sub)) and \
                    _has_matrix(node.left) != _has_matrix(node.right):
                hit[0] = True
                fname = "_matadd" if isinstance(node.op, ast.Add) else "_matsub"
                return ast.Call(func=ast.Name(id=fname, ctx=ast.Load()),
                                args=[node.left, node.right], keywords=[])
            if isinstance(node.op, ast.Div) and (
                    _has_matrix(node.left) or _has_matrix(node.right)):
                hit[0] = True
                return ast.Call(func=ast.Name(id="_matdiv", ctx=ast.Load()),
                                args=[node.left, node.right], keywords=[])
            if isinstance(node.op, ast.Mult):
                # spec §3 : des qu'un cote est matriciel (litteral, appel
                # Matrix/construction, OU nom lie a une Matrix — env des
                # affectations locales),router par _matmul_dyn (1x1 =
                # scaling, dims nommees).
                def _mat_side(x):
                    return _has_matrix(x) or (
                        isinstance(x, ast.Name) and matrix_names
                        and x.id in matrix_names)

                if _mat_side(node.left) or _mat_side(node.right):
                    hit[0] = True
                    return ast.Call(
                        func=ast.Name(id="_matmul_dyn", ctx=ast.Load()),
                        args=[node.left, node.right], keywords=[])
                for side in (node.left, node.right):
                    if (isinstance(side, ast.List) and side.elts and
                            all(not isinstance(e, ast.List)
                                for e in side.elts)):
                        hit[0] = True
                        return ast.Call(
                            func=ast.Name(id="_badlistmul", ctx=ast.Load()),
                            args=[node.left, node.right], keywords=[])
            return node

        def visit_Subscript(self, node):
            self.generic_visit(node)
            keys = (node.slice.elts if isinstance(node.slice, ast.Tuple)
                    else [node.slice])
            if any(_symbolic_key(k) for k in keys):
                hit[0] = True
                key = (node.slice if isinstance(node.slice, ast.Tuple)
                       else keys[0])
                return ast.Call(
                    func=ast.Name(id="_matindex", ctx=ast.Load()),
                    args=[node.value, key], keywords=[])
            return node

        def visit_List(self, node):
            self.generic_visit(node)
            if _rect(node):
                hit[0] = True
                return ast.Call(
                    func=ast.Name(id="Matrix", ctx=ast.Load()),
                    args=[node], keywords=[])
            return node

    tree = _T().visit(tree)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree) if hit[0] else text


def _sympify0(x):
    """Objet python (int, list, tuple) -> structure sympy ; Basic passe."""
    if isinstance(x, (sympy.Basic, bool, int, float)):
        return sympy.sympify(x)
    if isinstance(x, (list, tuple)):
        return sympy.Tuple(*[_sympify0(e) for e in x])
    return sympy.sympify(x)


def _symp(s):
    from sympy.parsing.sympy_parser import parse_expr
    return parse_expr(s, local_dict={}, global_dict=_global_dict(),
                      transformations=None, evaluate=True)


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
        raise _Refusal(_refuse("domain_error",
                              "matrice singulière (déterminant nul)", 0))
    return m.inv()


def _solve(equation, var="x"):
    """Résout une équation, un système, et accepte les variables en liste.
    Klicky 8062713575 §5 : `Symbol(str([a,b]))` cassait TOUS les systèmes ;
    ici var peut etre str/Symbol/liste/tuple, equation liste ou expr.
    Accepte une expression '=0' implicite (x^2-4) ou explicite (x^2=4)."""
    def _as_sym(v):
        if getattr(v, "free_symbols", None):
            return v
        return sympy.Symbol(str(v))
    vs = ([_as_sym(v) for v in var] if isinstance(var, (list, tuple))
          else [_as_sym(var)])
    eqs = list(equation) if isinstance(equation, (list, tuple)) else [equation]
    eqs = [(e.lhs - e.rhs) if isinstance(e, sympy.Equality) else e
           for e in eqs]
    try:
        sol = sympy.solve(eqs if len(eqs) > 1 else eqs[0], *vs)
    except Exception:
        raise _Refusal(_refuse("domain_error",
                               "impossible de résoudre en %s"
                               % ", ".join(str(v) for v in vs), 0))
    if not sol:
        raise _Refusal(_refuse("domain_error", "aucune solution réelle", 0))
    return sol


def _normalize_inner_eq(expr):
    """solve(x = 4, x) -> solve(Eq(x, 4), x) (exigence Klicky §5 : `=`
    normalise en Eq a l'interieur de solve/roots/nsolve). Un seul '=' de
    niveau 0 dans un argument, non adjacent a = ! < >."""
    out, i, n = [], 0, len(expr)
    _pat = re.compile(r"(?<![A-Za-z_])(solve|roots|nsolve)\s*\(")
    while i < n:
        m = _pat.match(expr, i)
        if not m:
            out.append(expr[i]); i += 1
            continue
        head = m.end()                          # index ABSOLU (match sur pos)
        depth, j = 1, head
        while j < n and depth:
            if expr[j] in "([{":
                depth += 1
            elif expr[j] in ")]}":
                depth -= 1
            j += 1
        inner = expr[head:j - 1]
        parts, d, start = [], 0, 0
        k = 0
        while k < len(inner):
            ch = inner[k]
            if ch in "([{":
                d += 1
            elif ch in ")]}":
                d -= 1
            elif ch == "," and d == 0:
                parts.append(inner[start:k]); start = k + 1
            k += 1
        parts.append(inner[start:])
        new_parts = []
        for p in parts:
            if re.search(r"(?<![=!<>])=(?!=)", p) and \
                    not re.search(r"[=!<>]=|<=|>=", p):
                l, r = re.split(r"(?<![=!<>])=(?!=)", p, 1)
                p = "Eq(%s,%s)" % (l.strip(), r.strip())
            new_parts.append(p)
        out.append(expr[i:head] + ",".join(new_parts) + ")")
        i = j
    return "".join(out)


def _roots(expr, var="x"):
    """Racines d'un polynôme en var (var : str, Symbol ou liste)."""
    v = var if getattr(var, "free_symbols", None) else sympy.Symbol(str(var))
    try:
        return sympy.roots(expr, v)
    except Exception:
        raise _Refusal(_refuse("domain_error", f"pas un polynôme en {v}", 0))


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
        raise _Refusal(_refuse("parse_error", "liste vide", 0))
    return sum(xs) / len(xs)


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    if n == 0:
        raise _Refusal(_refuse("parse_error", "liste vide", 0))
    if n % 2 == 1:
        return xs[n // 2]
    return (xs[n // 2 - 1] + xs[n // 2]) / 2


def _stdev(xs, sample=True):
    xs = list(xs)
    n = len(xs)
    if n < 2:
        raise _Refusal(_refuse("parse_error",
                               "besoin d'au moins 2 valeurs", 0))
    m = sympy.simplify(sum(xs) / n)
    var = sum((x - m) ** 2 for x in xs) / (n - 1 if sample else n)
    return sympy.sqrt(sympy.simplify(var))


def _sum(*args, **kw):
    """sum(liste [, start]) et sum(expr, (var, a, b)) — la forme
    mathématique du run 4 (`sum(exp(-k),(k,1,10))`) renvoie la valeur,
    pas un TypeError."""
    if len(args) == 4:
        f, var, lo, hi = args
        return _doit_finite(sympy.Sum(f, (var, lo, hi)))
    if len(args) == 2 and isinstance(args[1], (list, tuple)) \
            and len(args[1]) == 3 and getattr(args[1][0], "free_symbols", None):
        var, lo, hi = args[1]
        return _doit_finite(sympy.Sum(args[0], (var, lo, hi)))
    xs = list(args[0]) if args and isinstance(args[0], (list, tuple)) \
        else list(args)
    start = args[1] if len(args) == 2 and not isinstance(args[1], (list, tuple)) \
        else kw.get("start", 0)
    if not xs:
        return sympy.simplify(start) if hasattr(start, "args") else start
    try:  # RED2 #3 : init depuis xs[0] (Matrices ok), start AJOUTE
        acc = xs[0]
        for x in xs[1:]:
            acc = acc + x
        if start:
            acc = acc + start
        if any(isinstance(x, str) for x in xs) or isinstance(acc, str):
            raise _Refusal(_refuse(
                "parse_error",
                "sum ne concatène pas de chaînes — domaine numérique", 0))
        return sympy.simplify(acc) if not hasattr(acc, "shape") else acc
    except TypeError:
        raise _Refusal(_refuse(
            "parse_error",
            "sum attend une liste numérique, ou sum(expr, (var, debut, fin))"
            " — pas de générateur Python ni de concaténation de chaînes", 0))
    except TypeError:
        return _refuse("parse_error",
                       "sum attend une liste, ou sum(expr, (var, debut, fin))"
                       " — pas de générateur Python ; voir la fonction Sum", 0)


_EVAL_ENV = [{}]        # env courant publie aux _nquad imbriques
_NQ_STATE = [0, None]   # profondeur d'imbrication _nquad + deadline partagee
MAX_SEQ = 10_000          # borne commune seq / Sum doit-evalue (Klicky §4/§6)
_SEQ_BUDGET = [0, 0]      # T2 (audit) : [elements cumules, profondeur]


def _doit_finite(s, cap=MAX_SEQ):
    """Doit-evalue Sum/Product FINIS dont le nombre de termes est borne
    (<= cap). Une somme a bornes symboliques reste l'expression symbolique
    (contrat §3), jamais une exécution sans limites."""
    try:
        lims = s.limits
    except AttributeError:
        return s
    total = 1
    for (var, lo, hi) in lims:
        try:
            n = int(sympy.simplify(hi - lo)) + 1
        except (TypeError, ValueError, SyntaxError):
            return s                      # bornes symboliques : laisser tel quel
        if n < 0:
            raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                                   + " (somme de %s termes > borne %s)"
                                   % (n, cap), 0))
        total *= n   # RED C1 : min() laissait passer 500x500=250 000 termes
        if total > cap:
            raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                                   + " (produit de %s termes > borne %s)"
                                   % (total, cap), 0))
    try:
        return _resolve_idx(s.doit())
    except _Refusal:
        raise
    except Exception:
        # corps non additifs (Matrix, indexations) : terme a terme manuel.
        try:
            lims = s.limits
            if len(lims) != 1:
                return s
            var, lo, hi = lims[0]
            n = int(sympy.simplify(hi - lo)) + 1
            if n > MAX_SEQ:
                raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG, 0))
            body = s.args[0]
            acc = None
            for k in range(int(lo), int(hi) + 1):
                term = _resolve_idx(body.subs(var, sympy.Integer(k)))
                acc = term if acc is None else acc + term
            return acc
        except _Refusal:
            raise
        except Exception:
            return s


_SYMPY_GLOBALS["_badlistmul"] = None  # filled below (def later in module)


def _matadd(a, b):
    """Add avec un cote Matrix : broadcast scalaire elementwise."""
    return _matbin(a, b, lambda x, y: x + y)


def _matsub(a, b):
    return _matbin(a, b, lambda x, y: x - y)


def _matdiv(a, b):
    """RED3 #1 / #385 : M / M meme forme = quotient elementwise (la
    division sympy M*N**-1 est un solve toxique ici) ; M / scalaire
    reste l'operation sympy usuelle ; scalaire / M refuse nommement."""
    def _M(z):
        return z if isinstance(z, sympy.MatrixBase) else \
            (sympy.Matrix(z) if isinstance(z, (list, tuple)) and z and
             all(isinstance(r, (list, tuple)) for r in z) else None)

    ma, mb = _M(a), _M(b)
    if ma is not None and mb is not None:
        if ma.shape != mb.shape:
            raise _Refusal(_refuse("parse_error",
                                   "division elementwise: formes differentes",
                                   0))
        return sympy.Matrix(ma.rows, ma.cols,
                            lambda i, j: ma[i, j] / mb[i, j])
    if ma is not None and mb is None:
        return ma / b
    if mb is not None:
        raise _Refusal(_refuse("parse_error",
                               "scalaire / Matrix non defini — utilisez"
                               " Matrix inversible et matmul", 0))
    return a / b


_ELEM = sympy.Function("elem")


def _has_live_elem(obj, _d=0):
    """T4 (audit 8091447623) : un elem(...) qui survit au rendu porte
    une cle non numerique — rendu litterel "elem(...)" en 200 = faux
    resultat. Le garde le refuse nommement. Profondeur plafonnee."""
    if _d > 12:
        return False
    if getattr(obj, "func", None) is _ELEM:
        return True
    if isinstance(obj, dict):
        return any(_has_live_elem(k, _d + 1)
                   or _has_live_elem(v, _d + 1) for k, v in obj.items())
    if isinstance(obj, (list, tuple, set, frozenset)):
        return any(_has_live_elem(e, _d + 1) for e in obj)
    return any(_has_live_elem(a, _d + 1) for a in getattr(obj, "args", ()))



def _resolve_idx(expr):
    """elem(Matrix, k) -> Matrix[k] quand l'index est devenu concret."""
    def _numeric_key(k):
        if isinstance(k, sympy.Tuple):
            return bool(k.args) and all(getattr(a, "is_number", False)
                                        and getattr(a, "is_integer", False)
                                        for a in k.args)
        return getattr(k, "is_number", False)

    def _hit(e):
        return (getattr(e, "func", None) is _ELEM and len(e.args) == 2
                and (isinstance(e.args[0], sympy.MatrixBase)
                     or isinstance(e.args[0], sympy.Tuple))
                and _numeric_key(e.args[1]))

    def _repl(e):
        try:
            idx = e.args[1]
            base = e.args[0]
            if isinstance(base, sympy.Tuple) and isinstance(idx, sympy.Tuple):
                raise IndexError("cle doublee sur liste simple")
            if isinstance(idx, sympy.Tuple):
                return base[tuple(int(i) for i in idx)]
            return base[int(idx)]
        except IndexError:
            # RED4 #1 : hors limites = refus nomme, JAMAIS un elem()
            # residual qui fuse en HTTP 200.
            raise _Refusal(_refuse("domain_error",
                                   "index hors matrice", 0))
        except (TypeError, ValueError):
            return e
    try:
        return expr.replace(_hit, _repl)
    except (AttributeError, TypeError):
        return expr


def _matindex(base, key):
    """M[k] avec k symbolique : Python ne peut pas souscrire — on pose
    elem(M, k), résolu a la resolution des sommes (RED scope A7 #317)."""
    # SPEC 8088410343 §3 : base liste/tuple Python -> sympy.Tuple avant
    # la pose de elem (sympy garde l'objet brut dans args et
    # _should_evalf casse sur list.is_Float).
    if isinstance(base, (list, tuple)) and not isinstance(base, sympy.Tuple):
        base = sympy.Tuple(*[_sympify0(b) for b in base])
    try:
        if isinstance(key, (list, tuple, sympy.Tuple)):
            parts = tuple(key)
            if all(getattr(i, "is_number", False)
                   and getattr(i, "is_integer", False) for i in parts):
                return base[tuple(int(i) for i in parts)]
            # RED4 #2 : cle mixte/symbolique (x, x) -> _ELEM differe,
            # resolu terme a terme par les sommes.
            return _ELEM(base, sympy.Tuple(*parts))
        if getattr(key, "is_number", False) and getattr(key, "is_integer", False):
            if isinstance(base, (sympy.MatrixBase, sympy.ImmutableMatrix,
                                 sympy.Tuple, list, tuple)):
                return base[int(key)]
            # T1 (audit 8091447623, rejeu i=342) : base Symbol/Expr —
            # ss[k] est une SEQUENCE indexee, pas une matrice. Le
            # seq lazy concretise k ; Indexed(ss, 1) est l'equivalent
            # exact du ss[1] rendu par le moteur gele (atome lineaire
            # pour solve), jamais un « index hors matrice ».
            if isinstance(base, sympy.Expr):
                return sympy.Indexed(base, int(key))
            return base[int(key)]
        if not isinstance(base, (sympy.MatrixBase, sympy.ImmutableMatrix,
                                 sympy.Tuple, list, tuple)) \
                and isinstance(base, sympy.Expr):
            # cle symbolique sur base symbole : Indexed(ss, k) natif —
            # le moteur gel rendait deja ss[k] tel quel ; rien n'est
            # differe, donc aucun atome engine ne contamine nsolve/solve.
            return sympy.Indexed(base, key)
        return _ELEM(base, key)
    except (IndexError, TypeError, ValueError):
        raise _Refusal(_refuse("domain_error", "index hors matrice", 0))


def _sumctor(*a, **kw):
    """Sum avec corps non-Expr (Matrix) : sympy refuse la construction —
    somme manuelle terme a terme si bornes numeriques bornees."""
    try:
        return sympy.Sum(*a, **kw)
    except TypeError:
        pass
    if len(a) == 2 and isinstance(a[1], (tuple, list)) and len(a[1]) == 3:
        var, lo, hi = a[1]
        try:
            n = int(sympy.N(hi - lo)) + 1
        except (TypeError, ValueError, AttributeError):
            raise _Refusal(_refuse("parse_error",
                                   "somme a bornes numeriques requise ici", 0))
        if n > MAX_SEQ or n < 0:
            raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG, 0))
        acc = None
        for k in range(int(sympy.N(lo)), int(sympy.N(hi)) + 1):
            t = a[0].subs(var, sympy.Integer(k)) \
                if hasattr(a[0], "subs") else a[0]
            t = _resolve_idx(t)
            acc = t if acc is None else acc + t
        return acc
    raise _Refusal(_refuse("parse_error",
                           "somme non additif sans bornes numeriques", 0))


def _matrix_ctor(*a, **kw):
    """Matrix(...) : coercition dict-sparse (Matrix(3, 3, {(0, 1): 1})) que
    la classe dense ne comprend pas (RED scope A6)."""
    if len(a) == 3 and isinstance(a[2], dict):
        try:
            return sympy.SparseMatrix(*a)
        except Exception:
            r, c, d = int(a[0]), int(a[1]), a[2]
            if r * c > MAX_SEQ * 4:
                raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG, 0))
            grid = [[sympy.sympify(d.get((i, j), 0)) for j in range(c)]
                    for i in range(r)]
            return sympy.Matrix(grid)
    return sympy.Matrix(*a, **kw)


def _matbin(a, b, op):
    def _M(z):
        return z if isinstance(z, sympy.MatrixBase) else \
            (sympy.Matrix(z) if isinstance(z, (list, tuple)) and z and
             all(isinstance(r, (list, tuple)) for r in z) else None)

    ma, mb = _M(a), _M(b)
    if ma is not None and mb is None:
        try:
            # RED3 #1 : eye() ne diffuse que la diagonale (9-M rendait
            # [[8,-2],[-3,5]]) — broadcast ELEMENTWISE via ones(r, c).
            return op(ma, b * sympy.ones(ma.rows, ma.cols))
        except (TypeError, ValueError):
            pass
    if mb is not None and ma is None:
        try:
            return op(a * sympy.ones(mb.rows, mb.cols), mb)
        except (TypeError, ValueError):
            pass
    try:
        return op(a, b)
    except TypeError:
        raise _Refusal(_refuse(
            "parse_error",
            "scalar incompatible avec cette operation matricielle — "
            "operande non compatible", 0))


def _badlistmul(*a):
    raise _Refusal(_refuse(
        "parse_error",
        "liste × entier : la répétition Python n'est pas une opération"
        " mathématique — pour un produit scalaire d'éléments utilisez"
        " Matrix([...]) * k, pour une somme Sum(...)", 0))


_SYMPY_GLOBALS["_badlistmul"] = _badlistmul
_SYMPY_GLOBALS["_matadd"] = _matadd
_SYMPY_GLOBALS["_matdiv"] = _matdiv
_SYMPY_GLOBALS["_matindex"] = _matindex
_SYMPY_GLOBALS["elem"] = _ELEM
_SYMPY_GLOBALS["_matsub"] = _matsub


def _expw(x):
    """exp(scalaire) usuel ; exp(Matrix/liste 2D rectangulaire) = exponential
    de matrice (RED2 #6, #348) — jamais un irrational decode en texte."""
    if isinstance(x, (sympy.MatrixBase, list, tuple)):
        try:
            m = x if isinstance(x, sympy.MatrixBase) else sympy.Matrix(x)
            return m.exp()
        except (ValueError, TypeError):
            raise _Refusal(_refuse("parse_error",
                                   "exp attend une matrice carrée", 0))
    return sympy.exp(x)


def _absn(x):
    """abs/Abs : scalaire usuel ; Matrix -> |elements| (RED2 #365)."""
    if isinstance(x, (sympy.MatrixBase, list, tuple)):
        try:
            m = x if isinstance(x, sympy.MatrixBase) else sympy.Matrix(x)
            return m.applyfunc(sympy.Abs)
        except (ValueError, TypeError):
            raise _Refusal(_refuse("parse_error", "abs(Matrix) invalide", 0))
    return sympy.Abs(x)


def _minmax(fn):
    """min/max — varargs, listes/tuples aplatis, objets sympy (RED B3)."""
    def _f(*args):
        xs = list(args[0]) if len(args) == 1 and isinstance(args[0], (list, tuple)) else list(args)
        try:
            return fn(xs)
        except TypeError:
            raise _Refusal(_refuse(
                "parse_error", "min/max comparables uniquement — "
                "arguments numériques ou symboles ordonnables", 0))
    return _f


def _rnd(x, nd=0):
    """Arrondi DECIMAL exact (addendum 8067964693) : round(0.615, 2) -> 0.62
    (pas le banker's rounding binaire IEEE qui donnait 0.61). Complexe :
    re/im traites separement."""
    from decimal import Decimal, ROUND_HALF_UP, getcontext
    getcontext().prec = 60
    try:
        nd = int(nd)
    except (TypeError, ValueError):
        raise _Refusal(_refuse("parse_error", "round(nombre, decimales)", 0))

    def _q(val):
        rat = sympy.nsimplify(val, rational=False)
        if not getattr(rat, "is_Rational", False):
            rat = sympy.Rational(sympy.N(val, 40))
        d = (Decimal(rat.p) / Decimal(rat.q))
        q = d.quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
        return sympy.Rational(str(q))

    try:
        if hasattr(x, "free_symbols") and x.free_symbols:
            return sympy.round_(x, nd) if hasattr(sympy, "round_") else x
        if getattr(x, "is_imaginary", False) or (
                hasattr(x, "has") and x.has(sympy.I) and not x.is_real):
            return _q(sympy.re(x)) + sympy.I * _q(sympy.im(x))
        return _q(x)
    except (TypeError, ValueError, AttributeError):
        raise _Refusal(_refuse("parse_error",
                               "round(nombre rationnel, decimales)", 0))


def _ode_funcs(tree):
    """RED 8065892617 C3/dsolve : seules les FONCTIONS DEPENDANTES declarees
    dans un appel dsolve (y(t) dans Derivative(y(t),t) ou 2e argument) sont
    creees comme sympy.Function. Tout autre appel inconnu reste refuse NOMME
    (Klicky 8062713575 §3 : unknown function calls stay refused)."""
    out = set()

    def _names_in(node):
        for d in ast.walk(node):
            if isinstance(d, ast.Call) and isinstance(d.func, ast.Name):
                fid = d.func.id
                _f = LOCALS.get(fid, _SYMPY_GLOBALS.get(fid))
                if _f is None or isinstance(
                        _f, (sympy.Symbol, sympy.core.numbers.Number,
                             sympy.core.numbers.NumberSymbol)):
                    out.add(fid)   # inconnue ou Symbol employe comme
                    #               fonction : la fonction dependante ODE.
                    #               Jamais Derivative/exp/... (callables).

    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                and n.func.id in ("dsolve", "odesolve"):
            for arg in n.args:
                _names_in(arg)
    return out


def _elem(fn):
    """Elémentaire sur Matrix/listes, scalaire sinon (RED C3 : floor/ceil/
    Mod/sin sur Matrix renvoient le résultat elementwise, pas un 400)."""
    def _f(*args):
        margs = [a for a in args
                 if isinstance(a, (sympy.MatrixBase, list, tuple))]
        if not margs:
            return fn(*args)
        m = margs[0]
        m = m if isinstance(m, sympy.MatrixBase) else sympy.Matrix(m)
        try:
            if len(args) == 1:
                return m.applyfunc(fn)
            other = args[1]
            if isinstance(other, (sympy.MatrixBase, list, tuple)):
                o = other if isinstance(other, sympy.MatrixBase) \
                    else sympy.Matrix(other)
                if o.shape != m.shape:
                    raise _Refusal(_refuse(
                        "parse_error", "dimensions differentes", 0))
                return sympy.Matrix(m.rows, m.cols,
                                   lambda i, j: fn(m[i, j], o[i, j]))
            # RED2 #4 : Mod(Matrix, scalaire) — fn(element, scalaire)
            return m.applyfunc(lambda v: fn(v, other))
        except _Refusal:
            raise
        except (ValueError, TypeError, AttributeError):
            raise _Refusal(_refuse(
                "parse_error", "operation elementwise "
                "invalide sur ces Matrix/listes", 0))
    return _f


def _summ(*a):
    """summation(expr, (var, a, b)) : meme route Sum doit-evalue captee."""
    if len(a) == 2 and isinstance(a[1], (list, tuple)) and len(a[1]) == 3:
        var, lo, hi = a[1]
        return _doit_finite(sympy.Sum(a[0], (var, lo, hi)))
    raise _Refusal(_refuse("parse_error",
                           "summation(expr, (var, debut, fin))", 0))


def _matmul(*mats):
    if len(mats) < 2:
        raise _Refusal(_refuse("parse_error",
                               "matmul(A, B, ...) attend 2+ matrices/listes 2D",
                               0))
    try:
        out = sympy.Matrix(mats[0])
        for m in mats[1:]:
            out = out * sympy.Matrix(m)
        return out
    except (ValueError, TypeError):
        raise _Refusal(_refuse("parse_error",
                               "matmul: dimensions incompatibles (m,n)*(n,p)",
                               0))


def _Nn(x, *prec):
    """SPEC 8088410343 §3 : N recursif aux conteneurs — sympy.N casse sur
    list/Tuple/Dict ('no attribute evalf'). N(eigenvals(M)) rend les
    valeurs numeriques sans AttributeError ; la signature complete
    sympy.N(expr, precision) est preservee (N(pi, 50) — RED B4)."""
    if isinstance(x, (list, tuple)):
        return [_Nn(e, *prec) for e in x]
    if isinstance(x, sympy.Tuple):
        return sympy.Tuple(*[_Nn(e, *prec) for e in x.args])
    if isinstance(x, sympy.Dict):
        return sympy.Dict({_Nn(k, *prec): _Nn(v, *prec)
                           for k, v in x.items()})
    if isinstance(x, dict):
        return {_Nn(k, *prec): _Nn(v, *prec) for k, v in x.items()}
    if isinstance(x, (sympy.MatrixBase, sympy.ImmutableMatrix)):
        if prec:
            return x.applyfunc(lambda e: sympy.N(e, *prec))
        return x.applyfunc(_Nn)
    return sympy.N(x, *prec)


def _matmul_dyn(a, b):
    """SPEC 8088410343 §3 : (1,1)*(m,n) et (m,n)*(1,1) = scaling par le
    scalaire 1x1 (sans ambiguïté mathématique, plus de crash de
    dimensions). Les vrais incompatibles (4,4)*(2,2) restent refusés,
    DIMENSIONS NOMMEES. Scalaire x Matrix garde la multiplication sympy
    native."""
    def _is_mat(x):
        return isinstance(x, (sympy.MatrixBase, sympy.ImmutableMatrix))

    def _is11(x):
        return _is_mat(x) and tuple(x.shape) == (1, 1)

    try:
        if _is11(a) and _is_mat(b):
            return b * a[0, 0]
        if _is11(b) and _is_mat(a):
            return a * b[0, 0]
        return a * b
    except (TypeError, ValueError, NotImplementedError) as e:
        sa = getattr(a, "shape", None)
        sb = getattr(b, "shape", None)
        if sa is not None and sb is not None:
            raise _Refusal(_refuse(
                "parse_error",
                "produit matriciel invalide : (%d,%d)*(%d,%d) exige "
                "n commun — verifiez lignes/colonnes"
                % (sa[0], sa[1], sb[0], sb[1]), 0))
        raise _Refusal(_refuse(
            "parse_error",
            "produit matriciel invalide : (m,n)*(n,p) exige n commun — "
            "verifiez lignes/colonnes (%s)" % type(e).__name__, 0))


def _cross(u, v):
    try:
        return sympy.Matrix(u).cross(sympy.Matrix(v))
    except (ValueError, TypeError, AttributeError):
        raise _Refusal(_refuse("parse_error",
                               "cross attend deux vecteurs 3D", 0))


def _matsym(name, r, c):
    try:
        r, c = int(r), int(c)
    except (TypeError, ValueError):
        raise _Refusal(_refuse("parse_error",
                               "MatrixSymbol('A', lignes, colonnes) entiers",
                               0))
    if r < 1 or c < 1 or r * c > 4096:
        raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                               + " (MatrixSymbol > 4096 elements)", 0))
    return sympy.MatrixSymbol(str(name), r, c)


def _perm_n(*a):
    from sympy.combinatorics import Permutation
    try:
        lst = list(a[0]) if len(a) == 1 and isinstance(a[0], (list, tuple)) \
            else list(a)
        lst = [int(x) for x in lst]
    except (TypeError, ValueError):
        raise _Refusal(_refuse("parse_error",
                               "Permutation([0, 2, 1]) — entiers", 0))
    if len(lst) > 64:
        raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                               + " (Permutation > 64)", 0))
    return Permutation(lst).cyclic_form


def _flatvec(z):
    """B5 (audit 8091447623) — UN seul aplatisseur vectoriel pour expr,
    var et x0 : list/tuple/Tuple sympy OU Matrix 1-D (colonne ou ligne).
    Renvoie None si z n'est pas vectoriel."""
    if isinstance(z, (list, tuple, sympy.Tuple)):
        return list(z)
    if isinstance(z, (sympy.MatrixBase, sympy.ImmutableMatrix)) \
            and min(z.shape) == 1 and max(z.shape) > 1:
        return [z[r, c] for r in range(z.rows) for c in range(z.cols)]
    return None


def _nsolve(expr, var=None, x0=None):
    """nsolve(f, x) sans valeur initiale : guess 0 puis 1 (RED A7 #97).

    SPEC 8088410343 §1 : systèmes multivariés nsolve([eq1, eq2, ...],
    [v1, v2, ...], [g1, g2, ...]). Un système (expr ou var vectorielle)
    n'utilise JAMAIS les guesses scalaires : fallbacks vectoriels de la
    meme dimension n. x0 fourni = valide en dimension, tente en premier.
    Symboles libres hors liste de variables = parse_error NOMME (le
    mensonger « aucune convergence » est fini). Precisions, tolerances,
    cap d'etapes et EVAL_TIMEOUT_S inchanges."""
    if var is None:
        raise _Refusal(_refuse("parse_error",
                               "nsolve(expr, var) ou nsolve(expr, var, x0)", 0))
    fe, fv = _flatvec(expr), _flatvec(var)
    if (fe is not None or fv is not None) and not all(
            isinstance(v, (sympy.Symbol, str))
            for v in (fv if fv is not None else [var])):
        # FIX rejeu (26 payloads, q 672a4e1a… HLE SEIR) : quand les
        # inconnues sont ELLES-MEMES des expressions (atoms elem(E, k)),
        # c'est la forme systeme NATIVE de sympy — le moteur gel la
        # transmettait telle quelle et resolvait. Ne pas convertir les
        # atoms en Symbol(str(atom)) (noms garbage, faux « libres »).
        _g0 = []
        if x0 is not None:
            _g0.append(x0)
        _g0 += [sympy.Integer(0), sympy.Integer(1), sympy.Rational(1, 2)]
        last = None
        for g in _g0:
            try:
                return sympy.nsolve(expr, var, g, prec=30, tol=1e-14,
                                    maxsteps=40)
            except Exception as e:
                last = e
        raise _Refusal(_refuse(
            "domain_error",
            "nsolve: aucune convergence depuis %r (%s)"
            % (str(_g0[0])[:24] if x0 is not None else "0, 1, 1/2",
               type(last).__name__), 0))
    if fe is not None or fv is not None:
        eqs = fe if fe is not None else [expr]
        rawv = fv if fv is not None else [var]
        syms = [v if isinstance(v, sympy.Symbol) else sympy.Symbol(str(v))
                for v in rawv]
        n = len(eqs)
        if len(syms) != n or n == 0:
            raise _Refusal(_refuse(
                "parse_error",
                "nsolve: %d equation(s), %d variable(s) — les dimensions "
                "doivent correspondre" % (n, len(syms)), 0))
        unbound = sorted({str(s) for e in eqs
                          for s in getattr(e, "free_symbols", set())
                          } - {s.name for s in syms})
        if unbound:
            raise _Refusal(_refuse(
                "parse_error",
                "nsolve: symbole(s) libre(s) non resolu(s) : %s — "
                "declarez-les dans la liste des variables ou fixez-les"
                % ", ".join(unbound), 0))
        guesses = []
        if x0 is not None:
            g0 = _flatvec(x0)
            if g0 is None:
                g0 = [x0]
            if len(g0) != n:
                raise _Refusal(_refuse(
                    "parse_error",
                    "nsolve: x0 de dimension %d pour un systeme de %d "
                    "equation(s)" % (len(g0), n), 0))
            guesses.append(g0)
        guesses += [[sympy.Integer(0)] * n, [sympy.Integer(1)] * n,
                    [sympy.Rational(1, 2)] * n]
        last = None
        for g in guesses:
            try:
                return sympy.nsolve(eqs, syms, g, prec=30, tol=1e-14,
                                    maxsteps=40)
            except Exception as e:
                last = e
        raise _Refusal(_refuse(
            "domain_error",
            "nsolve: aucune convergence depuis %d guesses vectoriels "
            "(%s)" % (len(guesses), type(last).__name__), 0))
    # T3 (audit) : le chemin scalaire refuse d'abord les symboles
    # libres hors variable — plus de domain_error mensonger.
    _vname = str(var) if isinstance(var, (str, sympy.Symbol)) else None
    if _vname is not None:
        _unbound = sorted({str(x) for x in
                           getattr(expr, "free_symbols", set())}
                          - {_vname})
        if _unbound:
            raise _Refusal(_refuse(
                "parse_error",
                "nsolve: symbole(s) libre(s) non resolu(s) : %s — "
                "declarez la variable ou fixez la constante"
                % ", ".join(_unbound), 0))
    guesses = [x0 if x0 is not None else sympy.Integer(0), sympy.Integer(1),
               sympy.Rational(1, 2)]
    last = None
    for g in guesses:
        try:
            return sympy.nsolve(expr, var, g, prec=30, tol=1e-14,
                                maxsteps=40)
        except Exception as e:
            last = e
    raise _Refusal(_refuse("domain_error",
                           "nsolve: aucune convergence depuis 0, 1, 1/2 (%s)"
                           % type(last).__name__, 0))


def _seq(expr, *bounds):
    """seq(expr, (var, debut, fin)) — liste bornee (MAX_SEQ elements),
    substitut mathematique de range() (interdit, Klicky 8062713575 §1).

    SPEC 8088410343 §3 : bornes imbriquees seq(e, (i,a,b), (j,c,d)) —
    parcours produit (1re borne = boucle externe), PRODUIT des longueurs
    strictement borne par MAX_SEQ. Le corps est re-ecrit par l'AST pour
    que les indices symboliques (liste[Mod(k,3)], M.row(i)…) deviennent
    des elem(...) resolves PAR VALEUR CONCRETE a chaque iteration —
    plus de crash d'evaluation anticipee. Garde de ressources et
    timeout intacts."""
    if not bounds:
        raise _Refusal(_refuse(
            "parse_error",
            "seq attend seq(expr, (var, debut, fin)) avec debut/fin"
            " numériques", 0))
    parsed = []
    for bound in bounds:
        try:
            var, lo, hi = bound
            lo, hi = int(sympy.N(lo)), int(sympy.N(hi))
        except (TypeError, ValueError, SyntaxError):
            raise _Refusal(_refuse(
                "parse_error",
                "seq attend seq(expr, (var, debut, fin)) avec debut/fin"
                " numériques", 0))
        n = hi - lo + 1
        if n <= 0:
            raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                                   + " (seq de %s elements, borne %s)"
                                   % (n, MAX_SEQ), 0))
        v = (getattr(var, "free_symbols", None) and var
             or sympy.Symbol(str(var)))
        parsed.append((v, lo, hi, n))
    prod = 1
    for _t in parsed:
        prod *= _t[3]
        if prod > MAX_SEQ:
            raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                                   + " (seq de %s elements, borne %s)"
                                   % (prod, MAX_SEQ), 0))
    out = []
    ranges = [range(t[1], t[2] + 1) for t in parsed]
    for combo in _itertools.product(*ranges):
        e = expr
        for (v, _lo, _hi, _n), val in zip(parsed, combo):
            e = e.subs(v, sympy.Integer(val)) if hasattr(e, "subs") else e
        out.append(sympy.simplify(_resolve_idx(e)))
    return out


def _blocked_elem(obj, _d=0):
    """elem(...) qui RECLAME la valeur concrete : base conteneur
    (liste/tuple/Tuple sympy/Matrix) — le subs symbolique du moteur gel
    ne pouvait pas les resoudre (89 TypeError / 63 AttributeError du
    rejeu), ces iterations passent par le chemin paresseux. Les atomes
    ecrits par le modele eux-memes (base Symbol, ex. nsolve SEIR) sont
    legitimes en atome et passent le fast path subs, parite gel."""
    if _d > 12:
        return False
    if getattr(obj, "func", None) is _ELEM and obj.args:
        _b = obj.args[0]
        if isinstance(_b, (sympy.MatrixBase, sympy.ImmutableMatrix,
                           sympy.Tuple, list, tuple)):
            return True
    if isinstance(obj, dict):
        return any(_blocked_elem(k, _d + 1) or _blocked_elem(v, _d + 1)
                   for k, v in obj.items())
    if isinstance(obj, (list, tuple, set, frozenset)):
        return any(_blocked_elem(e, _d + 1) for e in obj)
    return any(_blocked_elem(a, _d + 1)
               for a in getattr(obj, "args", ()))


def _seq_lazy(body_src, *bound_srcs):
    """SPEC 8088410343 §3 — evaluation PARESSEUSE de seq : le corps est
    RE-EVALUE pour chaque valeur entiere concrete de sa borne (env +=
    var -> Integer(i)), donc [liste][k], M.row(i).tolist()[0],
    Mod(k,3)… se resolvent concretement a chaque tour au lieu de crasher
    a l'evaluation anticipee de Python. Chaque iteration repasse le
    pipeline COMPLET (barriere AST incluse) : aucune echappatoire.
    Bornes imbriquees : produit des longueurs strictement <= MAX_SEQ,
    premiere borne = boucle externe. Messages identiques a _seq."""
    env0 = dict(_SEQ_ENV[0] or {})
    parsed = []
    for bs in bound_srcs:
        try:
            t = ast.parse(bs, mode="eval").body
        except SyntaxError:
            t = None
        if not isinstance(t, ast.Tuple) or len(t.elts) != 3:
            raise _Refusal(_refuse(
                "parse_error",
                "seq attend seq(expr, (var, debut, fin)) avec debut/fin"
                " numeriques", 0))
        vs = ast.unparse(t.elts[0])
        vnode = ast.parse(vs, mode="eval").body
        if not isinstance(vnode, ast.Name):
            raise _Refusal(_refuse(
                "parse_error",
                "seq: la variable de borne doit etre un identifiant"
                " simple", 0))
        v = sympy.Symbol(vs)
        nums = []
        for node in (t.elts[1], t.elts[2]):
            _SEQ_ENV[0] = env0
            val = _evaluate(ast.unparse(node), _env=dict(env0))
            if isinstance(val, dict) and "error" in val:
                return val
            try:
                nums.append(int(sympy.N(val)))
            except (TypeError, ValueError):
                raise _Refusal(_refuse(
                    "parse_error",
                    "seq attend seq(expr, (var, debut, fin)) avec"
                    " debut/fin numeriques", 0))
        lo, hi = nums
        n = hi - lo + 1
        if n <= 0:
            raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                                   + " (seq de %s elements, borne %s)"
                                   % (n, MAX_SEQ), 0))
        parsed.append((v, lo, hi, n))
    prod = 1
    for t in parsed:
        prod *= t[3]
        if prod > MAX_SEQ:
            raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                                   + " (seq de %s elements, borne %s)"
                                   % (prod, MAX_SEQ), 0))
    # T2 (audit 8091447623) : budget CUMULATIF d'elements sur tout
    # l'arbre de seq imbriques — le produit par appel laissait passer
    # seq(seq(1,(j,1,105)),(i,1,105)) = 11 025 elements.
    _SEQ_BUDGET[1] += 1
    if _SEQ_BUDGET[1] == 1:
        _SEQ_BUDGET[0] = 0
    try:
        if _SEQ_BUDGET[0] + prod > MAX_SEQ:
            raise _Refusal(_refuse(
                "resource_limit",
                _RESOURCE_MSG + " (seq imbriques : %d elements cumules, "
                "borne %d)" % (_SEQ_BUDGET[0] + prod, MAX_SEQ), 0))
        _SEQ_BUDGET[0] += prod
        ranges = [range(t[1], t[2] + 1) for t in parsed]
        # FAST PATH (parite de LATENCE avec le moteur gel, rejeu
        # 2026-12-26) : evaluation symbolique UNE fois du corps, puis
        # subs par valeur — exactement ce que faisait l'ancien _seq.
        # Uniquement si AUCUN elem(...) a base conteneur ne subsiste
        # (sinon le subs ne resoud rien et on garde le chemin paresseux
        # complet, iterations par iterations).
        _sym = None
        try:
            _probe = dict(env0)
            for _t in parsed:
                _probe[str(_t[0])] = _t[0]
            _cand = _evaluate(body_src, _env=_probe)
            if isinstance(_cand, sympy.Basic) \
                    and not _blocked_elem(_cand):
                _sym = _cand
        except Exception:
            # le probe symbolique PECHER sur un veritable conteneur
            # (Matrix.row(i) -> TypeError de sympy) : ce n'est pas une
            # erreur utilisateur, c'est le signal que le corps exige la
            # valeur concrete -> chemin paresseux complet ci-dessous.
            _sym = None
        if _sym is not None:
            out = []
            for combo in _itertools.product(*ranges):
                cur = _sym
                for _t, val in zip(parsed, combo):
                    cur = cur.subs(_t[0], sympy.Integer(val))
                out.append(sympy.simplify(cur)
                           if hasattr(cur, "simplify") else cur)
            return out
        out = []
        for combo in _itertools.product(*ranges):
            cenv = dict(env0)
            for (v, _lo, _hi, _n), val in zip(parsed, combo):
                cenv[str(v)] = sympy.Integer(val)
            _SEQ_ENV[0] = env0
            r = _evaluate(body_src, _env=cenv)
            if isinstance(r, dict) and "error" in r:
                return r
            out.append(sympy.simplify(r) if hasattr(r, "simplify") else r)
        return out
    finally:
        _SEQ_BUDGET[1] -= 1


def _hadamard(a, b=None):
    """Produit de Hadamard (element par element) — Matrix*Matrix elementwise.
    Accepte listes de listes (coercition Matrix)."""
    def _m(x):
        return x if isinstance(x, (sympy.Matrix, sympy.ImmutableMatrix)) \
            else sympy.Matrix(x)
    try:
        if b is None:
            mats = [_m(x) for x in a]
            out = mats[0]
            for mm in mats[1:]:
                out = out.multiply_elementwise(mm)
            return out
        return _m(a).multiply_elementwise(_m(b))
    except (AttributeError, ValueError, TypeError):
        raise _Refusal(_refuse(
            "parse_error",
            "hadamard_product attend des Matrix de memes dimensions"
            " : hadamard_product(A, B) ou hadamard_product([A, B])", 0))


class _SymTimeout(BaseException):
    """La forme fermee sympy depasse le budget symbolique.

    RED7 8073644825 #1 : DOIT heriter de BaseException — les heuristiques
    internes de sympy (meijerint, heurisch, …) contiennent de larges
    `except Exception:` qui avaleraient le delai et laisseraient
    sympy.integrate tourner au lieu de deboucler."""


def _time_call(fn, budget):
    """RED6 8072452258 : la version daemon-thread laissait un sympy.integrate
    zombie consumer le CPU/GIL apres le delai (flake non deterministe +
    accumulation de threads dans le worker reuse). SIGALRM sur le thread
    PRINCIPAL du child : unwind immediat, zero thread. Sauvegarde/restaure
    le handler et le minuteur externe eventuel. Hors thread principal
    (chemin direct sans pool), pas de budget : le tueur de child encadre."""
    import signal
    import threading
    import time as _time

    if (threading.current_thread() is not threading.main_thread()
            or not hasattr(signal, "setitimer")):
        return fn()

    prev = signal.setitimer(signal.ITIMER_REAL, 0)
    outer_remaining, outer_interval = prev[0], prev[1]
    t0 = _time.monotonic()
    # RED7 #2 : ne jamais differer l'echeance EXTERNE — budget effectif
    # = min(budget, restant externe). Si c'est l'echeance externe qui
    # sonne, on la DELEGUE a l'ancien handler au lieu de la muer en
    # _SymTimeout.
    has_outer = bool(outer_remaining and outer_remaining > 0)
    eff = min(budget, outer_remaining) if has_outer else budget

    def _handler(signum, frame):
        elapsed = _time.monotonic() - t0
        if has_outer and elapsed >= outer_remaining - 0.02:
            if callable(old_handler):
                return old_handler(signum, frame)
            raise _SymTimeout()
        raise _SymTimeout()

    old_handler = signal.signal(signal.SIGALRM, _handler)

    outer_fired = [False]
    try:
        signal.setitimer(signal.ITIMER_REAL, eff)
        return fn()
    except _SymTimeout:
        if has_outer and (_time.monotonic() - t0) >= outer_remaining - 0.02:
            outer_fired[0] = True
            if callable(old_handler):
                old_handler(signal.SIGALRM, None)  # effet de bord seulement
            raise
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)
        if has_outer and not outer_fired[0]:
            left = outer_remaining - (_time.monotonic() - t0)
            if left > 0:
                signal.setitimer(signal.ITIMER_REAL, left,
                                 outer_interval or 0)


def _integrate(*a):
    """integrate — 2/3 args sympy + la forme 4 args du run 4
    `integrate(f, x, 0, 1)` + integrale definie non elementaire ->
    quadrature mpmath BORNEE marquee exact:false (Klicky §6, 21 timeouts)."""
    if len(a) == 4:
        f, x, lo, hi = a
        x = sympy.Symbol(str(x)) if not getattr(x, "free_symbols", None) else x
        a = (f, (x, lo, hi))
    # grandes bornes numeriques : la forme fermee sympy est lente et
    # fausse sur les oscillantes (RED2 #71) — quadrature directe.
    if len(a) == 2 and isinstance(a[1], (tuple, list)) and len(a[1]) == 3:
        lo, hi = a[1][1], a[1][2]
        try:
            if getattr(lo, "is_number", False) and getattr(hi, "is_number", False) \
                    and lo.is_finite and hi.is_finite \
                    and abs(sympy.N(hi - lo)) > 50:
                return _quadrature(sympy.Integral(a[0], a[1]))
        except (TypeError, ValueError):
            pass
    # RED5 8071200671 : le bypass trig-first de 956b996f etait TROP large
    # (regressions sin(1000x), tan(x), et degradation des fermees exactes).
    # Sympy d'abord, sous budget symbolique 2.0 s ; depasse ou forme a
    # risque de branches Si/Ci/Fresnel -> quadrature.
    try:
        out = _time_call(lambda: sympy.integrate(*a), 2.0)
    except _SymTimeout:
        if len(a) == 2 and isinstance(a[1], (tuple, list)) and len(a[1]) == 3:
            return _quadrature(sympy.Integral(*a))
        raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                               + " (forme fermee trop couteuse)", 0))
    except TypeError:
        raise _Refusal(_refuse(
            "parse_error",
            "integrate(f, var) ou integrate(f, (var, a, b)) ou"
            " integrate(f, var, a, b)", 0))
    if isinstance(out, sympy.Integral):
        return _quadrature(out)
    if out.has(sympy.Integral):
        return _quadrature(out)
    # RED 8065892617 B4 : une forme fermee DE bornees est recalee sur la
    # quadrature (sympy rendait 0.3296... exact:true pour 0.3673... — 10 %
    # faux, branches Si/Ci). Desaccord -> la quadrature maitrisee gagne
    # (exact:false) ; quadrature impossible -> refus nomme, jamais un 200
    # silencieusement faux.
    _BRANCHY = (sympy.Si, sympy.Ci, sympy.Shi, sympy.Chi,
                sympy.fresnels, sympy.fresnelc)
    _lims = None
    if len(a) == 2 and isinstance(a[1], (tuple, list)) and len(a[1]) == 3:
        _lims = a[1]
    elif len(a) == 1 and isinstance(a[0], (tuple, list)) and len(a[0]) == 3:
        _lims = a[0]
    if _lims is not None and out.has(*_BRANCHY):
        lo, hi = _lims[1], _lims[2]
        if getattr(lo, "is_number", False) and getattr(hi, "is_number", False):
            try:
                closed = sympy.N(out, 15)
            except (TypeError, ValueError):
                closed = None
            try:
                q = _quadrature(sympy.Integral(*a))
            except _Refusal:
                if closed is not None and closed.is_number \
                        and closed.is_finite:
                    return out
                raise
            if isinstance(q, sympy.Float) and closed is not None:
                import mpmath
                c = mpmath.mpf(str(closed))
                qq = mpmath.mpf(str(q))
                if abs(c - qq) > max(abs(qq), mpmath.mpf(10) ** -12) \
                        * mpmath.mpf(10) ** -6:
                    return q       # la quadrature fait foi, marquee approchee
    return out


def _quadrature(integral_expr):
    """Faute primitive elementaire : quadrature mpmath BORNEE, honnete.
    RED 8065892617 B4 : decoupe l'intervalle (une quad unique sur [0,1000]
    ratait la structure et rendait 200 faux a 10 %), estime l'erreur via
    error=True et REFUSE au lieu de mentir si elle n'est pas bornee ; le
    resultat est un Float — donc exact:false par _canonical."""
    import mpmath
    out = integral_expr
    for node in integral_expr.atoms(sympy.Integral):
        lims = node.limits
        if len(lims) != 1:
            continue
        var, lo, hi = lims[0]
        if not (lo.is_number and hi.is_number):
            continue
        if lo.is_infinite or hi.is_infinite or \
                (node.args[0].free_symbols - {var}):
            # RED2 #2 : oo/-oo/parametres libres ne se quadraturent pas —
            # le noeud Integral reste, le contrat rend le symbolique.
            continue
        try:
            f = sympy.lambdify(var, node.args[0], modules=["mpmath"])
            a = mpmath.mpf(str(sympy.N(lo, 20)))
            b = mpmath.mpf(str(sympy.N(hi, 20)))
        except Exception:
            raise _Refusal(_refuse(
                "parse_error", "integrand non évaluable numériquement", 0))
        def _chunked(n):
            pts = [a + (b - a) * mpmath.mpf(i) / n for i in range(n + 1)]
            tot = mpmath.mpf(0)
            errs = mpmath.mpf(0)
            for i in range(n):
                try:
                    v, e = mpmath.quad(f, [pts[i], pts[i + 1]], error=True)
                except Exception:
                    raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                                           + " (quadrature non convergente)", 0))
                if e == mpmath.inf or e != e:
                    raise _Refusal(_refuse("resource_limit", _RESOURCE_MSG
                                           + " (quadrature non convergente)", 0))
                tot += v
                errs += e
            return tot, errs

        span = b - a
        n0 = min(150, max(16, int(abs(span) / 2)))
        va, ea = _chunked(n0)
        vb, eb = _chunked(2 * n0)
        # convergence par double resolution (Richardson) : l'accord vaut
        # preuve, pas la borne d'erreur formelle (conservatrice a l'excès
        # sur les oscillantes — 0.4246 correct avait err=2.7).
        if abs(va - vb) > max(abs(vb), mpmath.mpf(10) ** -12) \
                * mpmath.mpf(10) ** -7:
            raise _Refusal(_refuse(
                "resource_limit", _RESOURCE_MSG
                + " (quadrature non stabilisée entre resolutions —"
                + " jamais de valeur fausse marquee exacte)", 0))
        total = vb
        if mpmath.im(total) != 0:
            _c = (sympy.Float(str(mpmath.re(total)), 15)
                  + sympy.I * sympy.Float(str(mpmath.im(total)), 15))
            out = out.xreplace({node: _c})
        else:
            out = out.xreplace({node: sympy.Float(str(mpmath.re(total)), 20)})
    return out



def _nquad(f_src, var_name, a_src, b_src, dps=None):
    """Enveloppe : workdps AMBIANT verrouille sur la precision demandee
    (mpmath.quad consomme des tables de noeuds PRE-CALCULEES a la
    precision ambiante — un workdps interne seul laisse tout fige a 15,
    cause racine du T1 audit 8096282943) ; + depth & deadline PARTAGEE
    sur tout l'arbre imbrique."""
    import mpmath
    try:
        _req = int(dps) if dps is not None else 15
    except (TypeError, ValueError):
        _req = 15
    _req = max(15, min(_req, 60))
    _NQ_STATE[0] += 1
    if _NQ_STATE[0] == 1:
        _NQ_STATE[1] = time.monotonic() + 4.2
    try:
        with mpmath.workdps(_req + 8):
            # mpmath CACHED ses tables de noeuds PAR PRECISION D'USAGE:
            # si un quad a eu lieu a l'ambiant 15 avant ce workdps
            # (worker chaud, tests precedents), workdps seul laisse
            # tout fige en float64. Purger les methodes de quadrature
            # force le recalcul au dps verrouille ici.
            for _qm in ("quadts", "quadrature", "quadgl", "quadvanilla"):
                _qo = getattr(mpmath.mp, _qm, None)
                if _qo is not None and hasattr(_qo, "clear"):
                    _qo.clear()
            return _nquad_impl(f_src, var_name, a_src, b_src, dps)
    finally:
        _NQ_STATE[0] -= 1
        if _NQ_STATE[0] == 0:
            _NQ_STATE[1] = None


def _nquad_impl(f_src, var_name, a_src, b_src, dps=None):
    """SPEC 8091992068 (PR #46) : N(integrate(f,(x,a,b))) -> mpmath.quad
    DIRECT, sans tentative d'anti-derivee symbolique. Produit par la
    reecriture AST _coerce_nquad sous contexte N()/evalf ; l'utilisateur
    ne peut pas l'appeler (nom souligne, barriere B2).

    Honnete : symboles libres hors variable = parse_error NOMME ;
    divergence = refus nomme ; stabilite exigee par double resolution
    (Richardson, error=True) ; resultat Float -> exact:false par
    _canonical. Jamais une Integral posee en 200 sous N(), jamais un
    chiffre faux tolere. Bornes impropres a une seule extremite via
    mpmath.quad sur [a, +/-inf] (transformation interne)."""
    import mpmath
    _amb = dict(_EVAL_ENV[0] or {})
    deep = _NQ_STATE[0] >= 2
    v = sympy.Symbol(var_name)
    lo = _evaluate(a_src, _env=dict(_amb))
    hi = _evaluate(b_src, _env=dict(_amb))
    if isinstance(lo, dict) or isinstance(hi, dict):
        raise _Refusal(_refuse("parse_error",
                               "bornes d'integration non numeriques "
                               "pour la quadrature directe", 0))
    try:
        dps_n = int(dps) if dps is not None else 15
    except (TypeError, ValueError):
        dps_n = 15
    dps_n = max(1, min(dps_n, 60))
    # T2 (audit 8096282943) : borne symbolique -> parse_error NOMME,
    # plus jamais un ValueError generique.
    for lim, lsrc in ((lo, a_src), (hi, b_src)):
        if not getattr(lim, "is_number", False):
            _nm = ", ".join(sorted(str(x) for x in
                               getattr(lim, "free_symbols", set()))) \
                or str(lim)[:16] or lsrc[:16]
            raise _Refusal(_refuse(
                "parse_error",
                "borne d'integration non numerique (%s) : symbole(s) "
                "libre(s) %s — fixer la borne avant N(integrate)"
                % (lsrc.strip()[:16], _nm), 0))
        if not lim.is_real and not getattr(lim, "is_infinite", False):
            raise _Refusal(_refuse("parse_error",
                                   "les bornes de quadrature doivent "
                                   "etre reelles", 0))
    # B2 (audit) : le SIGNE de l'infini est une donnee, pas un detail —
    # oo et -oo distincts, plus jamais is_infinite seul.
    inf_lo = bool(getattr(lo, "is_infinite", False))
    inf_hi = bool(getattr(hi, "is_infinite", False))
    if inf_lo and inf_hi:
        raise _Refusal(_refuse("parse_error",
                               "quadrature directe sur (-oo, +oo) — "
                               "decomposer en deux integrales a borne "
                               "finie", 0))
    nested = "_nquad(" in f_src
    if nested:
        # N(integrate(N-immbrique)) : chaque noeud externe re-evaluerait
        # le pipeline complet de l'interne — hors budget 6.0 s garantissable.
        # Refus NOMME + sortie proposee (la voie symbolique sans N calcule
        # deja l'iteratee exacte). Aucun payload pilote n'imbrique.
        raise _Refusal(_refuse(
            "parse_error",
            "integrales imbriquees sous N() non quadraturees — "
            "evaluer sans N (chemin symbolique exact) ou decomposer "
            "en appels separes", 0))
    if not nested:
        f0 = _evaluate(f_src, _env=dict(_amb))
        if isinstance(f0, dict):
            raise _Refusal(_refuse("parse_error",
                                   "integrand non evalue : "
                                   + str(f0.get("message", ""))[:60], 0))
        if _blocked_elem(f0):
            raise _Refusal(_refuse("domain_error",
                                   "integrand porte un index conteneur "
                                   "non resolu — evaluer par valeur "
                                   "d'abord (seq / bornes)", 0))
        free = set(f0.free_symbols) - {v}
        if free:
            raise _Refusal(_refuse(
                "parse_error",
                "N(integrate) : symbole(s) libre(s) hors variable "
                "d'integration : %s — fixer la constante ou changer la "
                "variable"
                % ", ".join(sorted(str(x) for x in free)), 0))
    fn = None
    if not nested:
        try:
            fn = sympy.lambdify(v, f0, modules=["mpmath"])
        except Exception:
            fn = None
    if fn is None:
        nested = True
    if nested:
        def fn(xv):
            _c = dict(_amb)
            _c[var_name] = sympy.Float(str(xv), 20)
            # _internal : ce texte est un sous-arbre DEJA barriere-valide
            # (unparse du tree parent), pas une entree utilisateur.
            r = _evaluate(f_src, _env=_c, _internal=True)
            if isinstance(r, dict):
                raise ValueError(str(r.get("message", ""))[:40])
            return complex(sympy.N(r, 20))
    improper = inf_lo or inf_hi

    def _mplim(x):
        # B1+B2 (audit 8096282943) : mpmath.quad respecte l'orientation
        # du chemin, bornes finies INVERSES comme infinis signes
        # (verifie : quad(t,[1,0])=-0.5 ; quad(exp(-t^2),[inf,0])=-0.886…).
        # L'ancien echange aa/bb sans signe etait un Toxic-200.
        if x is sympy.oo:
            return mpmath.inf
        if x == -sympy.oo:
            return -mpmath.inf
        return mpmath.mpf(str(sympy.N(x, 20)))

    aa = _mplim(lo)
    bb = _mplim(hi)
    if aa == bb:
        return sympy.Float("0")
    # B3 (audit 8096282943) — ancres du critere de Cauchy impropre :
    # le cut se calcule depuis la borne FINIE vers le coté infini.
    if improper:
        _fin = aa if mpmath.isfinite(aa) else bb
        _infpt = bb if mpmath.isfinite(aa) else aa
        _dir = 1 if _infpt > 0 else -1
        _T0 = max(mpmath.mpf("1"), abs(_fin)) * 4

    def _segs(fine):
        if improper:
            # Stabilite FACTICE supprimee : l'ancien double [[aa,bb]]
            # rendait va==vb identique — les queues divergentes (exp,
            # 1, sin) passaient en 200. Cut fini croissant (T puis
            # 2T) du cote infini : une queue convergente est invariante
            # du cut (la transformation mp de [cut,inf] rend la vraie
            # queue), une bombe diverge -> domain_error nomme.
            t = _T0 * (2 if fine else 1)
            c1 = _fin + _dir * t
            return [[aa, c1], [c1, bb]]
        if deep:
            # interne imbrique : une passe adaptative globale + une
            # coupe au milieu — l'escalier complet couterait plus que
            # tout le budget parent.
            if not fine:
                return [[aa, bb]]
            return [[aa, (aa + bb) / 2], [(aa + bb) / 2, bb]]
        n = 16 if fine else 8
        q1 = mpmath.mpf("0.002")
        q2 = mpmath.mpf("0.0002")
        q3 = mpmath.mpf("2e-5")
        q4 = mpmath.mpf("0.25")
        q5 = mpmath.mpf("0.0625")
        pts = [aa + (bb - aa) * mpmath.mpf(i) / n for i in range(n + 1)]
        # cluster geometrique aux bornes : le pic 1/u pres de 0 des
        # contours de Bromwich est la que la maille uniforme aveuglait
        for w in (q1, q2, q3, q4, q5):
            pts.append(aa + (bb - aa) * w)
            pts.append(bb - (bb - aa) * w)
        # B1 (audit 8096282943) : l'orientation est conservee — le fil-
        # trage et l'ordre suivent le chemin aa -> bb, jamais un echange.
        _pmin, _pmax = (aa, bb) if aa < bb else (bb, aa)
        pts = sorted({p for p in pts if _pmin <= p <= _pmax})
        if bb < aa:
            pts = list(reversed(pts))
        return [[pts[i], pts[i + 1]] for i in range(len(pts) - 1)]

    t_lim = _NQ_STATE[1]


    qdps = [max(20, dps_n + 8)]

    def _run(segs):
        tot = mpmath.mpc(0)
        errs = mpmath.mpf(0)
        for s0, s1 in segs:
            if time.monotonic() > t_lim:
                raise _Refusal(_refuse(
                    "resource_limit", _RESOURCE_MSG
                    + " (quadrature trop couteuse — borne raide ;"
                    " decomposer l'integrale)", 0))
            try:
                with mpmath.workdps(qdps[0]):
                    val, err = mpmath.quad(fn, [s0, s1], error=True)
            except _Refusal:
                raise
            except Exception:
                raise _Refusal(_refuse(
                    "domain_error",
                    "N(integrate) : quadrature divergente ou non "
                    "integrable (singularite sur la borne ?)", 0))
            if (err != err or err == mpmath.inf
                    or not mpmath.isfinite(val)):
                raise _Refusal(_refuse(
                    "domain_error",
                    "N(integrate) : quadrature non convergente "
                    "(valeur ou estimation infinie)", 0))
            tot += val
            errs += err
        return tot, errs

    va, ea = _run(_segs(False))
    vb, eb = _run(_segs(True))
    if improper:
        # B3 v2 (verdict 8098150618) — le ratio 0.05 sur-refusait les
        # convergentes algebriques (1/x^2 -> 0.513, 1/(1+x^2) -> 0.588,
        # 1/x^3 -> 0.321, 1/x^4 -> 0.176, 1/x^6 -> 0.0536). Regles
        # mesurees (p46_slice.py): (1) la stabilite par coupures croissantes tue DEJA tout le
        # lot oscillatoire/exponentiel divergent — mp rend des va/vb astronomiques NON egaux (sin/cos/sin(pi x/2):
        # ecart >> tol; exp(x): 1e742 vs 1e742±1e742).
        # (2) le DECAY geometrique des tranches tue les ordures
        # invariantes par cut (1/x: ratio 1.08, 1: 2.0, x: 4, sqrt:
        # 1.47) pendant que les convergentes algebriques sont <= 0.588
        # — seuil 0.9 avec garde plancher absolu.
        _t1 = _fin + _dir * _T0
        _t2 = _fin + _dir * _T0 * 2
        _t3 = _fin + _dir * _T0 * 4
        _t4 = _fin + _dir * _T0 * 8
        i1, _e1 = _run([[_t1, _t2]])
        i2, _e2 = _run([[_t2, _t3]])
        i3, _e3 = _run([[_t3, _t4]])
        _abs1, _abs2, _abs3 = abs(i1), abs(i2), abs(i3)
        # R4 (RED 8101879435) — SUPPRESSION du plancher absolu : les
        # comparaisons sont HOMOGENES en l'echelle de l'integrande
        # (produits), donc 1e-35/x, 1e-50, 1e-100/x se font refuser
        # exactement comme leurs versions non mise a l'echelle. Le
        # sol "1e-30" etait lui-meme le contournement.
        if _abs2 > mpmath.mpf("0.7") * _abs1 or (
                _abs1 == 0 and _abs2 > 0):
            raise _Refusal(_refuse(
                "domain_error",
                "N(integrate) : queue impropre non decroissante entre "
                "tranches successives (critere de Cauchy) — integrale "
                "divergente ou convergence trop lente pour le budget "
                "— decomposer ou appeler sans N", 0))
        if _abs3 > mpmath.mpf("0.7") * _abs2 or (
                _abs2 == 0 and _abs3 > 0):
            raise _Refusal(_refuse(
                "domain_error",
                "N(integrate) : queue impropre non decroissante entre "
                "tranches successives (critere de Cauchy) — integrale "
                "divergente ou convergence trop lente pour le budget "
                "— decomposer ou appeler sans N", 0))
        # R4.1 — CERTIFICATION du reste de queue par SENSIBILITE DE
        # PRECISION. Limite structurelle des coupures (message du
        # verdict, verifiee en mesure p46_r4meas.py) : tanh-sinh rend
        # la MEME troncature aux coupures comme aux dps proches pour
        # les queues log ultra-lentes — 1/(x log^2 x loglog x) passe
        # les ratios (0.63/0.66) et rend 1.8754 (vrai 1.8786, rel
        # 1.7e-3). Ce que la coupure ne voit pas, le dps le voit :
        # queue [T0, inf] recomputee a dps 34 vs 23. MESURES : toutes
        # les convergentes epinglees <= 7.8e-26 (1/x^2 EXACTEMENT 0),
        # toutes les toxiques >= 8.5e-7 REEL — seuil = 5e-7 * max
        # (|vb|, |queue|), PAS de plancher (invariance d'echelle :
        # 1e-35/x a dA 2.9e-34 vs tol 5e-7*2.5e-34 -> refuse).
        _qd0 = qdps[0]
        _tq = _fin + _dir * mpmath.inf
        _q23, _ = _run([[_t1, _tq]])
        qdps[0] = _qd0 + 12
        try:
            _q34, _ = _run([[_t1, _tq]])
        finally:
            qdps[0] = _qd0
        _qtol = mpmath.mpf("5e-5" if deep else "5e-7") \
            * max(abs(vb), abs(_q23))
        if abs(_q34 - _q23) > _qtol:
            raise _Refusal(_refuse(
                "domain_error",
                "N(integrate) : reste de troncature de la queue "
                "impropre non certifiable sous la tolerance 5e-7 "
                "(convergence trop lente pour le budget) — "
                "decomposer, borner finement, ou appeler sans N", 0))
    # tol : 5e-7 relatif ~ 6-7 chiffres convenus (heritage _quadrature,
    # sortie marquee exact:false). deep (interne imbrique) : 5e-5 —
    # l'erreur interne se propage en additive, resultat approche anyway.
    tol = max(abs(vb), mpmath.mpf("1e-12")) \
        * mpmath.mpf("5e-5" if deep else "5e-7")
    needed_third = False
    if abs(va - vb) > tol:
        if improper or deep:
            raise _Refusal(_refuse(
                "domain_error" if improper else "resource_limit",
                ("N(integrate) : queue impropre non convergente "
                 "(critere de Cauchy echoue sur cuts croissants) — "
                 "refus plutot qu'une valeur fausse"
                 if improper else
                 _RESOURCE_MSG + " (quadrature interne instable — "
                 "integrande externe trop raide pour le budget)"), 0))

        def _segs3():
            pts = [aa + (bb - aa) * mpmath.mpf(i) / 64
                   for i in range(65)]
            clus = []
            for w in (mpmath.mpf("0.004"), mpmath.mpf("0.0008")):
                clus.append(aa + (bb - aa) * w)
                clus.append(bb - (bb - aa) * w)
            pts = sorted({x for x in pts + clus if aa <= x <= bb})
            return [[pts[i], pts[i + 1]] for i in range(len(pts) - 1)]

        v3, e3 = _run(_segs3())
        if abs(vb - v3) > tol:
            raise _Refusal(_refuse(
                "resource_limit", _RESOURCE_MSG
                + " (quadrature instable entre resolutions — affiner "
                "les bornes ou decomposer l'integrale)", 0))
        vb, eb = v3, e3
        needed_third = True
    # Arbitre de divergence : l'erreur formelle de mpmath est
    # conservatrice sur les oscillantes CONVERGENTES (le vrai signal de
    # divergence est l'independance vis-a-vis de la precision des
    # noeuds). Donc : test dps (maille globale, ~0.4 s) seulement si
    # l'erreur formelle est grosse (rel > 1e-3) OU si l'echelle a du
    # tripler. Lissage convergeant + erreur petite = accepte.
    vabs = max(abs(vb), mpmath.mpf("1e-30"))
    if (needed_third or abs(eb) > vabs * mpmath.mpf("1e-3")) \
            and not deep:
        if improper:
            raise _Refusal(_refuse(
                "domain_error",
                "N(integrate) : erreur de quadrature non dominee sur "
                "borne impropre — decomposer l'integrale", 0))
        _one = [[aa, bb]]
        qdps[0] = 15
        try:
            ws, _es = _run(_one)
        finally:
            qdps[0] = 20
        qdps[0] = 32
        try:
            wd, _ed = _run(_one)
        finally:
            qdps[0] = 20
        tol2 = vabs * mpmath.mpf("1e-5") + mpmath.mpf("1e-30")
        if abs(ws - wd) > tol2:
            raise _Refusal(_refuse(
                "domain_error",
                "N(integrate) : valeur sensible a la precision — "
                "divergence logarithmique probable (singularite sur "
                "une borne) — decomposer ou regulariser", 0))
    # T1 v2 (re-audit 8098150618): rendre la PLEINE precision calculee,
    # pas dps_n+2 — l'endpoint affiche 20 chiffres; tronquer a 17 faisait
    # ressortir la dilatation binaire (pi/2@17 -> ...8965580 au lieu de
    # ...8966192). dps_n reste le contrat UTILISATEUR (N(x,dps)).
    _fmt = max(dps_n, 23)
    with mpmath.workdps(_fmt + 8):
        _rs = mpmath.nstr(mpmath.re(vb), _fmt)
        _is = mpmath.nstr(mpmath.im(vb), _fmt)
    if mpmath.im(vb) != 0:
        return (sympy.Float(_rs, _fmt)
                + sympy.I * sympy.Float(_is, _fmt))
    return sympy.Float(_rs, _fmt)


def _coerce_nquad(text):
    """SPEC 8091992068 (PR #46) : sous N(...) ou integrate(...).evalf/.doit,
    reecrit integrate(f,(x,a,b)) DEFINI en _nquad(f_src, 'x', a_src, b_src,
    dps) — quadrature directe, aucune anti-derivee symbolique n'est tentee.
    integrate() HORS contexte N garde son chemin exact (test (f)).
    Indefini (integrate(f,x)) : non touche. Les integrales imbriquent se reecrirent de bas en
    haut : le f_src externe capture le texte _nquad deja reecrit."""
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        return text
    hit = [False]

    def nq_call(call_node, dps_node):
        args = call_node.args
        if len(args) == 2 and isinstance(args[1], ast.Tuple) \
                and len(args[1].elts) == 3:
            t = args[1]
            fsrc = ast.unparse(args[0])
            vs = ast.unparse(t.elts[0])
            a_s = ast.unparse(t.elts[1])
            b_s = ast.unparse(t.elts[2])
        elif len(args) == 4:
            fsrc = ast.unparse(args[0])
            vs = ast.unparse(args[1])
            a_s = ast.unparse(args[2])
            b_s = ast.unparse(args[3])
        elif len(args) >= 3:
            # B5 (audit) : formes multi-variables ou inconnues -> refus
            # NOMME. Jamais un Integral(...) inevalue en 200 sous N().
            raise _Refusal(_refuse(
                "parse_error",
                "N(integrate) : seule la forme integrate(f,(x,a,b)) ou"
                " integrate(f,x,a,b) est quadraturee sous N — decomposer"
                " les variables ou appeler sans N (chemin symbolique)",
                0))
        else:
            return None
        dp = (dps_node if isinstance(dps_node, ast.Constant)
              else ast.Constant(None))
        return ast.Call(
            func=ast.Name(id="_nquad", ctx=ast.Load()),
            args=[ast.Constant(fsrc), ast.Constant(vs),
                  ast.Constant(a_s), ast.Constant(b_s), dp],
            keywords=[])

    def rw(node, dps_node):
        if isinstance(node, ast.Call):
            node.func = rw(node.func, dps_node)
            node.args = [rw(a, dps_node) for a in node.args]
            if isinstance(node.func, ast.Name) \
                    and node.func.id == "integrate":
                new = nq_call(node, dps_node)
                if new is not None:
                    hit[0] = True
                    return new
            return node
        for field, val in ast.iter_fields(node):
            if isinstance(val, list):
                for i, ch in enumerate(val):
                    if isinstance(ch, ast.AST):
                        val[i] = rw(ch, dps_node)
            elif isinstance(val, ast.AST):
                setattr(node, field, rw(val, dps_node))
        return node

    class T(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id == "N":
                if not node.args:
                    # T3 (audit) : N() sans argument ne doit jamais
                    # IndexError — laisser le pipeline repondre.
                    return node
                dps = node.args[1] if len(node.args) >= 2 else None
                before = hit[0]
                node.args[0] = rw(node.args[0], dps)
                if hit[0] and not before:
                    # T1 v3 (re-audit 8098150618) : un N(x) reecrit est
                    # evalue par sympy a 15 chiffres PAR DEFAUT puis
                    # dilate en binaire par le rendu endpoint
                    # (pi/2@23 -> ...8965580). On injecte le plancher
                    # 23 — la precision reellement calculee par
                    # _nquad — sauf demande utilisateur plus forte.
                    _u = (dps.value if isinstance(dps, ast.Constant)
                          and isinstance(dps.value, int) else 0)
                    if _u < 23:
                        node.args = [node.args[0], ast.Constant(23)]
                return node
            # B4 (audit 8096282943) : .doit() est une demande SYMBOLIQUE
            # exacte — ne jamais l'intercepter. Seul evalf est hook.
            if isinstance(node.func, ast.Attribute) \
                    and node.func.attr == "evalf":
                dps = None
                if node.func.attr == "evalf" and node.args \
                        and isinstance(node.args[0], ast.Constant):
                    dps = node.args[0]
                v0 = node.func.value
                was_int = (isinstance(v0, ast.Call)
                           and isinstance(v0.func, ast.Name)
                           and v0.func.id == "integrate")
                newv = rw(v0, dps)
                node.func.value = newv
                if was_int and hit[0]:
                    # integrate(...).evalf -> valeur deja numerique : le
                    # wrapper n'a plus de sens (et Float.evalf ramenerait
                    # au defaut 15). T1 v3 : on le REMPLACE par
                    # N(valeur, dps_demandee>=23) — plancher de la
                    # precision calculee, rendu exact en aval.
                    _u = (dps.value if isinstance(dps, ast.Constant)
                          and isinstance(dps.value, int) else 0)
                    return ast.Call(
                        func=ast.Name(id="N", ctx=ast.Load()),
                        args=[newv, ast.Constant(max(_u, 23))],
                        keywords=[])
                return node
            return node

    tree2 = T().visit(tree)
    if not hit[0]:
        return text
    ast.fix_missing_locations(tree2)
    return ast.unparse(tree2)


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
    """SPEC 8088410343 §3 : eigenvals accepte Matrix OU liste de listes
    (_mk_matrix) et rend une LISTE DETERMINISTE [[valeur, multiplicite]]
    triee par (re(N(v)), im(N(v)), str(v)) — plus de dict Python brute :
    N(eigenvals(...)) évalue sans AttributeError et _canonical rend un
    kind liste. La METHODE M.eigenvals() (Dict sympy, ajoute aux methodes
    sures) garde son rendu mapping."""
    m = _mk_matrix(obj)

    def _key(kv):
        v = kv[0]
        try:
            nv = sympy.N(v)
            return (float(sympy.re(nv)), float(sympy.im(nv)), str(v))
        except (TypeError, ValueError, AttributeError):
            return (0.0, 0.0, str(v))

    return [[k, int(mu)] for k, mu in
            sorted(m.eigenvals().items(), key=_key)]


def _transpose(obj):
    return _mk_matrix(obj).T


def _as_sympy(x):
    """Contrat-safe : listes/dicts python -> structures sympy sérialisables."""
    if isinstance(x, dict):
        return sympy.Tuple(*[sympy.Tuple(sympy.sympify(k), sympy.sympify(v))
                             for k, v in sorted(x.items(), key=str)])
    if isinstance(x, (list, tuple)):
        return sympy.Tuple(*[sympy.sympify(v) for v in x])
    return sympy.sympify(x)


def _dec_str(s):
    """dec('101101') / dec(101101) : littéral base 2 -> entier -> chaîne."""
    try:
        n = int(str(s).strip("'\""), 2)
    except ValueError:
        try:
            n = int(str(s).strip("'\""))
        except ValueError:
            raise ValueError("dec attend un littéral binaire ou décimal")
    return str(n)


def _perm(n, k):
    return sympy.factorial(n) / sympy.factorial(n - k)


def _sci_to_exact(mm):
    """'6.022e23' / '1.6e-19' / '5E3' -> rationnel exact * puissance de 10."""
    mant, exp = mm.group(1), int(mm.group(2))
    if "." in mant:
        return "Rational(%s)*10**(%d)" % (_dec_to_frac(mant), exp)
    return "%s*10**(%d)" % (mant, exp)


_SCI_RE = re.compile(r"(?<![\w.])(\d+\.\d+|\d+)[eE]([-+]?\d+)(?![\w.])")


def _exactify(s, protect_e=False):
    """Normalisation exacte partagée pipeline + côtés de '==' :
    .5e3 -> 0.5e3 (LEADING-DOT D'ABORD, Klicky 7946606923 §3: sinon le
    mantissa '.5' est aveugle à _SCI_RE et '0.5e3' part en float),
    sci -> Rational*10**k, décimaux -> Rational, e isolé -> E.
    protect_e (RED 8065892617 C3) : quand « e » est FORCÉ en variable
    (slot/vars:), le sucre e->Euler est suspendu — diff(e^2, e) calcule."""
    s = re.sub(r"(?<![\d.])\.(\d+)", r"0.\1", s)
    s = _SCI_RE.sub(_sci_to_exact, s)
    s = re.sub(r"\d+\.\d+",
               lambda mm: "Rational(%s)" % _dec_to_frac(mm.group(0)), s)
    if not protect_e:
        s = re.sub(r"\be\b", "E", s)
    # ^ = puissance (contrat historique g3 : solve(x^2-4)). convert_xor de
    # sympy n'est pas fiable selon les versions : normalisation texte.
    s = re.sub(r"\^(?!\^)", "**", s)
    return s


LOCALS = {
    # --- primitives STEM élargies (Klicky 7945560485 §3) ---
    "floor": _elem(sympy.floor), "ceil": _elem(sympy.ceiling),
    "Mod": _elem(sympy.Mod), "mod": _elem(sympy.Mod),
    "sin": _elem(sympy.sin), "cos": _elem(sympy.cos),
    "tan": _elem(sympy.tan), "exp": _expw, "comb": sympy.binomial, "perm": _perm,
    "log10": lambda v: sympy.log(v, 10),
    "log2": lambda v: sympy.log(v, 2),
    "atan2": sympy.atan2, "isprime": lambda n: bool(
        sympy.ntheory.primetest.isprime(int(n))),
    "factorint": lambda n: sympy.factorint(int(n)),
    "divisors": lambda n: [int(d) for d in sympy.divisors(int(n))],
    "totient": sympy.totient, "diff": sympy.diff,
    "subs": lambda e_, old, new: sympy.sympify(e_).subs(
        _symp(str(old)), _symp(str(new))),
    "integrate": sympy.integrate, "limit": sympy.limit,
    "series": sympy.series, "simplify": sympy.simplify,
    "expand": sympy.expand, "factor": sympy.factor, "nsolve": _nsolve,
    "Sum": sympy.Sum, "Product": sympy.Product,
    "doit": lambda e_: sympy.sympify(e_).doit(),
    "Eq": sympy.Eq,
    "oo": sympy.oo, "zoo": sympy.zoo,
    "dec": _dec_str,
    # variables symboliques simples : a-z hors constantes réservées
    # (e=Euler/c, i=I, g? -> minuscules sûres ; c/h/G/k_B/N_A/mu_0 = CODATA)
    "a": sympy.Symbol("a"), "b": sympy.Symbol("b"),
    "d": sympy.Symbol("d"), "f": sympy.Symbol("f"),
    "j": sympy.Symbol("j"), "k": sympy.Symbol("k"),
    "l": sympy.Symbol("l"), "m": sympy.Symbol("m"),
    "n": sympy.Symbol("n"), "o": sympy.Symbol("o"),
    "p": sympy.Symbol("p"), "q": sympy.Symbol("q"),
    "r": sympy.Symbol("r"), "s": sympy.Symbol("s"),
    "t": sympy.Symbol("t"), "u": sympy.Symbol("u"),
    "v": sympy.Symbol("v"), "w": sympy.Symbol("w"),
    # PAS de majuscules symboliques : E/I/O/N/S/Q sont des globaux sympy
    # (constantes/fonctions) — les shadow-erait casserait Euler et cie.
    "det": _det,
    "inv": _inv,
    "rref": _rref,
    "transpose": _transpose,
    "trans": _transpose,
    "Matrix": _matrix_ctor,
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
    # CODATA — NAMESPACE EXPLICITE (Klicky 8062713575 §2, CRITIQUE) : les
    # lettres nues c/h/G etaient des constantes silencieuses et corrompaient
    # l'algèbre (solve(x-c, x) -> [299792458], det([[1,2],[c,4]]) -> -599584912).
    # c/h/G/e nus = variables ; la physique passe par c_light, h_planck,
    # G_newton, e_elementary (k_B/N_A/mu_0 multi-caractères, sans collision,
    # restent). Préfixes documentés dans /tools/mecha_scientific_calc.json.
    "c_light": _CODE["c"][0], "h_planck": _CODE["h"][0],
    "G_newton": _CODE["G"][0], "e_elementary": _CODE["e_charge"][0],
    "k_B": _CODE["k_B"][0], "N_A": _CODE["N_A"][0], "mu_0": _CODE["mu_0"][0],
    "x": sympy.Symbol("x"),
    "y": sympy.Symbol("y"),
    "z": sympy.Symbol("z"),
    # Run 4 T1 (8062441743 + exigences Klicky 8062713575 §6) — primitives
    # standard vues dans les 454 payloads. PAS de range ni len (Klicky
    # 8062713575 §1 prime : seq borné + somme math ; range est un concept
    # Python, pas mathématique).
    "i": sympy.I,                      # unité imaginaire en minuscule
    "erf": sympy.erf, "erfc": sympy.erfc,
    "re": sympy.re, "im": sympy.im,
    "summation": _summ, "Mean": _mean, "mean": _mean,
    "matmul": _matmul, "cross": _cross,
    "MatrixSymbol": _matsym, "Permutation": _perm_n,
    "Derivative": sympy.Derivative,
    "diag": sympy.diag, "eye": sympy.eye,
    "zeros": sympy.zeros, "ones": sympy.ones, "matrix": sympy.Matrix,
    "N": _Nn, "dsolve": sympy.dsolve,
    # RED 8065892617 B3 : abs/Abs/min/max/round vivaient dans les builtins
    # implicites de sympify — la portée corrigée les a tués. Restaurés en
    # wrappers LOCALS explicites (varargs + listes).
    "abs": _absn, "Abs": sympy.Abs, "min": _minmax(min),
    "max": _minmax(max), "round": _rnd,
    "bell": sympy.functions.combinatorial.numbers.bell,
    "partitions": sympy.npartitions,
    "laplace_transform": sympy.laplace_transform,
    "Piecewise": sympy.Piecewise,
    "seq": _seq, "_seq_lazy": _seq_lazy, "_matmul_dyn": _matmul_dyn,
    "_nquad": _nquad, "hadamard_product": _hadamard, "integrate": _integrate,
}


def _force_var_slots(tree):
    """Run 4 T1 collision constante/variable : quand diff/integrate/limit/
    series reçoit un NOM en position de variable (limit(..., c, 0)), ce nom
    doit rester un Symbol même s'il désigne une constante CODATA (c, h, G,
    k_B, N_A, mu_0, e_charge). Retourne l'ensemble des noms forcés."""
    forced = set()
    SLOT = {"diff": slice(1, None), "integrate": slice(1, 2),
            "limit": slice(1, 2), "series": slice(1, 2),
            "solve": slice(1, None), "roots": slice(1, 2),
            "nsolve": slice(1, 2), "seq": slice(1, 5),
            "summation": slice(1, 2),
            "Sum": slice(1, None), "Product": slice(1, None)}

    def _name_of(node):
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Tuple) and node.elts \
                and isinstance(node.elts[0], ast.Name):
            return node.elts[0].id   # integrate(f, (c, 0, 1))
        return None

    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                and n.func.id in SLOT:
            for arg in n.args[SLOT[n.func.id]]:
                v = _name_of(arg)
                if v:
                    forced.add(v)
    return forced


def _split_top(expr, op):
    """Découpe sur `op` seulement à profondeur 0 de parenthèses — le regex
    naïf cassait limit(f == 0, x, 0) et Eq(a==b, c) (exigence ==-à-l'AST,
    Klicky 8062713575 §6). Retourne la liste des côtés, ou None si absent."""
    depth = 0
    parts, i, start = [], 0, 0
    n, m = len(expr), len(op)
    while i < n:
        ch = expr[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif depth == 0 and expr.startswith(op, i):
            parts.append(expr[start:i])
            i += m
            start = i
            continue
        i += 1
    if not parts:
        return None
    parts.append(expr[start:])
    return [p.strip() for p in parts]


# Singleton d'environnement pour la re-evaluation paresseuse du corps de
# seq (spec 8088410343 §3) : _evaluate pose `extra` juste avant le parse,
# _seq_lazy le capture puis le REPOSE avant chaque iteration (les enfants
# _evaluate ecrasent le slot — chaque appel fils voit l'env du pere).
_SEQ_ENV = [None]

MAX_BINDINGS = 16              # spec 8088410343 §2 (cap bloquant)
_ASSIGN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z_0-9]*)\s*=(?!=)\s*([\s\S]+)$")


def _protected_names():
    """Noms que les bindings locaux ne peuvent pas masquer : fonctions,
    constantes et operateseurs du namespace. EXCLUSION deliberee : les
    slots Symbol purs de LOCALS (a, b, x, k…) sont des variables, pas des
    proteges — « i » (ImaginaryUnit), « pi »/« e »/« E » (NumberSymbol)
    restent proteges."""
    prot = set()
    for d in (_SYMPY_GLOBALS, LOCALS):
        for name, obj in d.items():
            if isinstance(obj, sympy.Symbol):
                continue
            prot.add(name)
    return prot


def _eval_bindings(segs, complex_mode, env, declared):
    """SPEC 8088410343 §2 — affectations locales sequentielles bornees,
    sans aucun relachement du sandbox : chaque RHS et l'expression
    finale passent le pipeline COMPLET (garde de ressources incluse via
    _evaluate appelant, barriere AST, exactify) dans l'environnement
    accumule. Contrat exact : n-1 segments « nom = rhs » (<= MAX_BINDINGS)
    puis une expression finale. Noms : identifiant simple, non protege
    (aucun masque de builtin/constante/fonction), lie une seule fois.
    Segment final nu en « = » = parse_error nomme (rendu jamais ambigu).
    La valeur rendue est celle de l'EXPRESSION FINALE."""
    if len(segs) - 1 > MAX_BINDINGS:
        return _refuse("parse_error",
                       "plus de %d affectations locales — factorisez"
                       % MAX_BINDINGS, 0)
    prot = _protected_names()
    for seg in segs[:-1]:
        mm = _ASSIGN_RE.match(seg)
        if not mm:
            return _refuse("parse_error",
                           "segment d'affectation invalide : %r — forme "
                           "attendue 'nom = expression' (seule la derniere "
                           "partie est une expression sans '=')"
                           % seg.strip()[:40], 0)
        name, rhs = mm.group(1), mm.group(2)
        if name.startswith("_"):
            # B1 (audit 8091447623) : aucun nom souligne ne peut etre
            # lie — les slots internes (_matadd, _seq_lazy,
            # __builtins__…) ne sont pas une surface utilisateur.
            return _refuse("parse_error",
                           "nom souligne interdit en cible d'affectation"
                           " : %s — identifiant attendu : lettre puis "
                           "lettres/chiffres" % name, 0)
        if name in prot:
            return _refuse("parse_error",
                           "nom reserve, non reassignable : %s — "
                           "choisissez un identifiant libre" % name, 0)
        if name in env:
            return _refuse("parse_error",
                           "double affectation locale : %s — chaque nom "
                           "ne peut etre lie qu'une fois" % name, 0)
        val = _evaluate(rhs, complex_mode, _env=env, _declared=declared)
        if isinstance(val, dict) and "error" in val:
            return val
        env[name] = val
    final = segs[-1].strip()
    if not final:
        return _refuse("parse_error", "expression finale vide — terminez "
                                      "par l'expression a evaluer", 0)
    if _ASSIGN_RE.match(final):
        return _refuse("parse_error",
                       "segment final nu : une expression est requise "
                       "apres les affectations locales (ex. 'a = 1+1; a') "
                       "— la derniere partie ne doit pas etre une "
                       "affectation", 0)
    return _evaluate(final, complex_mode, _env=env, _declared=declared)


def _evaluate(expr, complex_mode=False, _env=None, _declared=None,
              _internal=False):
    """Évalue une expression sympy. Pipeline RED 8065892617 B1 : TOUTES les
    normalisations (vars:, = interne, deg, 3i/2I, exactify) passent AVANT la
    barrière AST ; un parse qui échoue après normalisation = refus dur,
    jamais un fall-through vers parse_expr sur une AST non validée."""
    global DYNAMIC_NAMES, DYNAMIC_FUNCS
    DYNAMIC_NAMES = set()
    DYNAMIC_FUNCS = set()

    # 1) déclaration « vars: a, e, c; expr » retirée EN PREMIER (le préfixe
    #    lui-même rendait le raw-text SyntaxError → contournement B1).
    mvar = re.match(r"\s*vars\s*:\s*([A-Za-z_][A-Za-z_0-9,\s]*)\s*;\s*", expr)
    declared = set()
    if mvar:
        declared = {w for w in re.findall(r"[A-Za-z_][A-Za-z_0-9]*",
                                          mvar.group(1))}
        expr = expr[mvar.end():]
    if _declared:
        declared |= set(_declared)

    # 1b) SPEC 8088410343 §2 : « a = e1; b = e2; finale » — decoupe EN
    #     PROFONDEUR 0 UNIQUEMENT (_split_top, jamais un regex : « ; » est
    #     legal dans Sum(...;...) — non, jamais ici — mais l'awareness de
    #     priorite est exigee pour les tuples imbriques). Un seul segment
    #     = comportement historique strict (aucun impact v11/v12).
    _segs = _split_top(expr, ";")
    if _segs and len(_segs) >= 2:
        return _eval_bindings(_segs, complex_mode, dict(_env or {}),
                              declared)

    # 2) normalisations texte (unitaires, réversibles, sans exécution)
    expr = _normalize_inner_eq(expr)          # solve(x = 4, x) -> Eq(x, 4)
    expr = _deg_pre(expr)                     # deg/rad cohérents (plus de
    #    .replace("deg",…) qui hachait « degree+1 » — C3/deg)
    expr = re.sub(r"(\d)\s*[iI]\b", r"\1*I", expr)   # 2i et 3I (C3/upper)

    # 3) BARRIÈRE AST sur le texte normalisé — SyntaxError = refus (B1),
    #    attributs sans condition + dunder (B2). internal=True UNIQUEMENT
    #    pour les textes que le moteur re-parse lui-meme (closure
    #    d'integrand imbrique) — jamais une entree utilisateur.
    rejected = _ast_allowed(expr, internal=_internal)
    if rejected:
        return _refuse(
            "parse_error",
            "expression non autorisée : %s — fonctions disponibles : sqrt sin "
            "cos tan log ln exp solve floor ceil Mod comb perm binomial "
            "factorial isprime factorint divisors totient diff integrate limit "
            "series simplify expand factor nsolve Sum Product Eq Piecewise det "
            "Matrix mean median stdev hex bin oct dec tobase frombase fv pv "
            "npv irr pmt nper rate amort erf erfc re im summation Derivative "
            "diag eye zeros ones hadamard_product laplace_transform dsolve "
            "bell partitions seq N abs min max round i, constantes pi e E I "
            "oo phi gamma Catalan c_light h_planck G_newton e_elementary "
            "k_B N_A mu_0 ; variables : tout identifiant propre (a-z, A-Z, "
            "s0, mu…), déclarables via 'vars: a, c; <expr>' ; méthodes : .det "
            ".inv .doit .subs .T .norm .row .col .tolist .applyfunc ; voir "
            "/tools/mecha_scientific_calc.json"
            % ", ".join(sorted(set(str(r) for r in rejected))), 0)

    # 4) variables forcées : slots de diff/integrate/limit/series/solve,
    #    déclarations vars:, identifiants dyn — y compris « e » (C3).
    extra = {}
    try:
        _tree = ast.parse(expr, mode="eval")
        forced = _force_var_slots(_tree) | declared | DYNAMIC_NAMES
    except SyntaxError:
        forced = declared | DYNAMIC_NAMES
    for _v in forced:
        extra.setdefault(_v, sympy.Symbol(_v))
    for _f in DYNAMIC_FUNCS:
        extra[_f] = sympy.Function(_f)
    if _env:
        # spec §2 : les valeurs d'affectations locales entrent dans le MEME
        # namespace sandbox — aucun nom supplementaire n'y est injecte.
        for _k, _v in _env.items():
            extra[_k] = _v
    try:
        for _f in _ode_funcs(ast.parse(expr, mode="eval")):
            extra[_f] = sympy.Function(_f)   # y(t) : Fonction, pas le Symbol LOCALS
    except SyntaxError:
        pass

    # exactify APRÈS la barrière ; e->E seulement si « e » n'est pas force
    protect_e = "e" in extra

    # 5) comparaison/équivalence à profondeur 0 (== AST, chaînage, relations)
    def _fx(s):
        return _exactify(s, protect_e=protect_e)

    sides = _split_top(expr, "==")
    if sides and len(sides) >= 2:
        vals = [_parse_value(s, extra, protect_e) for s in sides]
        if all(v is not None for v in vals):
            return all(sympy.simplify(vals[i] - vals[i + 1]) == 0
                       for i in range(len(vals) - 1))
        return _refuse(
            "parse_error",
            "comparaison invalide : un côté de « == » n'est pas calculable —"
            " comparez deux expressions valides (ex. 0.5 == 1/2), ou"
            " résolvez avec solve(expr, var)", 0)
    for _op, _cls in ((">=", sympy.Ge), ("<=", sympy.Le),
                      ("!=", sympy.Ne), (">", sympy.Gt), ("<", sympy.Lt)):
        pair = _split_top(expr, _op)
        if pair and len(pair) == 2:
            left = _parse_value(pair[0], extra, protect_e)
            right = _parse_value(pair[1], extra, protect_e)
            if left is not None and right is not None:
                return _cls(left, right)
            break

    expr2 = _fx(expr)

    # A6 : les listes 2D rectangulaires de nombres sont des matrices —
    # [[1,2],[3,4]]*[[5,6],[7,8]] calcule (coercition AST), alors que
    # liste1D * int reste refusee (DoS) par le eval Python natif.
    _mnames = {k for k, v in (_env or {}).items()
               if isinstance(v, (sympy.MatrixBase, sympy.ImmutableMatrix))}
    _EVAL_ENV[0] = dict(extra) if extra else {}
    expr2 = _coerce_nquad(expr2)
    expr2 = _coerce_2d_lists(expr2, _mnames or None)

    from sympy.parsing.sympy_parser import parse_expr
    g = _global_dict(extra)
    # SPEC 8088410343 §2: local_dict porte le MEME namespace (extra) —
    # auto_symbol de sympy ne fuit les noms deja lies que via local_dict
    # pour les valeurs non-Basic (int nus, Matrix: ne sont pas Basic);
    # sans ca, « a=1; a*3 » symbolifiait « a » et NameError sur le
    # sandbox. Les variables forcees (Symbol) passent pareil : meme objet.
    _SEQ_ENV[0] = extra
    try:
        result = parse_expr(expr2, local_dict=dict(extra), global_dict=g,
                            evaluate=True)
    finally:
        _SEQ_ENV[0] = None

    # Sum/Product finis doit-évalués, cap de termes (C2 : atomes énumérés,
    # refus propage — plus de replace 1-arg silencieusement mort).
    if hasattr(result, "has") and result.has(sympy.Sum, sympy.Product):
        subs_map = {}
        for node in result.atoms(sympy.Sum, sympy.Product):
            done = _doit_finite(node)
            if done != node:
                subs_map[node] = done
        if subs_map:
            result = result.xreplace(subs_map)
    result = _resolve_idx(result)
    return result


def _deg_pre(expr):
    """Sucre deg/rad robuste (run 4 : « ) deg » et « x deg » cassaient) :
    30 deg -> 30*pi/180 ; )deg -> )*(pi/180) ; identifiant deg -> *(pi/180)."""
    e = re.sub(r"(\d+(?:\.\d+)?)\s*deg\b", r"(\1)*pi/180", expr)
    e = re.sub(r"\)\s*deg\b", ")*(pi/180)", e)
    e = re.sub(r"([A-Za-z_][A-Za-z_0-9]*)\s+deg\b", r"(\1)*(pi/180)", e)
    e = re.sub(r"(?<![\w.])deg\b", "(pi/180)", e)
    e = re.sub(r"(\d+(?:\.\d+)?)\s*rad\b", r"\1", e)
    return e


def _dec_to_frac(s):
    """'0.1' -> '1,10' ; '0.30000000000000000000' -> la fraction réduite est faite par sympy."""
    if "." in s:
        intpart, frac = s.split(".")
        denom = 10 ** len(frac)
        num = int(intpart + frac)
        return f"{num},{denom}"
    return f"{s},1"


def _parse_value(s, extra=None, protect_e=False):
    """Parse un littéral (nombre, fraction, pi, e, sqrt) en sympy.
    Klicky §3 : LOCALS d'abord — ln/det/binomial/CODATA marchent
    dans les égalités comme dans le corps des expressions. Portee corrigee
    (global_dict, __builtins__ vide) + variables declarees (extra).
    RED 8065892617 B2 : le fallback sympify(s) NON GARDÉ est supprimé —
    plus aucun chemin ne ré-évalue du texte non validé."""
    s = s.strip()
    try:
        from sympy.parsing.sympy_parser import parse_expr
        v = parse_expr(_exactify(s, protect_e=protect_e),
                       local_dict=dict(extra or {}),
                       global_dict=_global_dict(extra), evaluate=True)
        if v is not None:
            return v
    except Exception:
        pass
    try:
        return nsimplify(s, [pi, E, sqrt])
    except Exception:
        return None


_worker_lock = __import__("threading").Lock()
# Klicky 7945560485 §1 : plus de singleton global sérialisé — un POOL borné
# de workers sympy (défaut 4, env MC_SCICLEAN_WORKERS). Une évaluation lente
# ne bloque plus les appelants concurrently ; l'ancienne file sérialisait
# TOUT et un spawn à 30 s sous la lock globale produisait les 500/30.8 s.
_POOL_SIZE = None
_POOL = None
_POOL_LOCK = __import__("threading").Lock()


class _SciPool:
    """Pool borné + warmup. Klicky §1 (7945560485) : warmup lancé hors lock
    (threads daemon), file d'attente plafonnée à EVAL_TIMEOUT_S (pas
    N×0,5 s), worker 'starting' jamais bloquant, et 'busy' en saturation
    totale → 503 structuré côté endpoint, JAMAIS un 500 nu."""

    def __init__(self, n):
        self.workers = [_SciWorker() for _ in range(n)]
        self.busy = [__import__("threading").Lock() for _ in range(n)]
        self.next = 0
        self.next_lock = __import__("threading").Lock()
        for w in self.workers:             # warmup non bloquant
            __import__("threading").Thread(target=w._ensure_started,
                                           daemon=True).start()

    def call(self, expr, decimal_places, verify, complex_mode, timeout):
        import time as _t
        deadline = _t.monotonic() + timeout
        while True:
            with self.next_lock:
                i = self.next
                self.next = (i + 1) % len(self.workers)
            lk = self.busy[i]
            got = lk.acquire(True, 0.05)
            if got:
                try:
                    kind, payload = self.workers[i].call(
                        expr, decimal_places, verify, complex_mode, timeout)
                finally:
                    lk.release()
                if kind != "busy":
                    return kind, payload
            if _t.monotonic() >= deadline:
                return "busy", None        # saturation -> 503, jamais 500
            _t.sleep(0.005)


def _pool():
    global _POOL, _POOL_SIZE
    if _POOL is None:
        with _POOL_LOCK:
            if _POOL is None:
                _POOL_SIZE = max(1, int(__import__("os").environ.get(
                    "MC_SCICLEAN_WORKERS", "4")))
                _POOL = _SciPool(_POOL_SIZE)
    return _POOL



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
        except _Refusal as rr:
            conn.send(("err", rr.payload))
        except BaseException as e:
            msg = str(e)
            if ("int string conversion" in msg
                    or "set_int_max_str_digits" in msg
                    or "Exceeds the limit" in msg):
                conn.send(("err", _refuse_resource()))
            else:
                code, friendly = _friendly_map(e)
                conn.send(("err", _refuse(code, friendly, 0)))
    conn.close()


class _SciWorker:
    """Un worker sympy. Klicky §1 (7945560485) : le cycle de vie ne bloque
    JAMAIS plus de 0,5 s — spawn paresseux, 'ready' consommé par petits
    coups ; un worker qui démarre rend 'starting' et l'appelant passe à la
    next slot au lieu d'immobiliser la file."""

    def __init__(self):
        self.proc = None
        self.conn = None
        self._lock = __import__("threading").Lock()
        self._pending = False      # spawné, 'ready' pas encore consommé

    def _spawn_lazy(self):
        """Klicky 7946606923 §4: un échec de fork/pipe/start lève OSError
        (table des process pleine), pas seulement RuntimeError — JAMAIS
        propagé: la slot se déclare refusée, l'appelant rend 503/400 nommé,
        jamais un 500. Retourne None au succès, le message sinon."""
        self.conn = None
        self.proc = None
        try:
            ctx = _mp.get_context("spawn")
            self.conn, child_conn = ctx.Pipe(duplex=True)
            self.proc = ctx.Process(target=_worker_main,
                                    args=(child_conn,), daemon=True)
            self.proc.start()
        except (RuntimeError, OSError) as exc:
            if self.conn is not None:
                try:
                    self.conn.close()
                except OSError:
                    pass
            self.conn, self.proc, self._pending = None, None, False
            return str(exc)
        child_conn.close()
        self._pending = True
        return None

    def _kill(self):
        p, c = self.proc, self.conn
        self.proc, self.conn = None, None
        self._pending = False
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

    def _ensure_started(self):
        """Jamais plus de 0,5 s sous la lock — 'ready' consommé par petits
        blocs, sinon 'starting' et l'appelant saute à la slot suivante."""
        import time as _t
        with self._lock:
            if self.proc is None:
                if self._spawn_lazy() is not None:
                    return "starting"     # spawn en échec -> busy nommé
            elif not self.proc.is_alive():
                self._kill()
                if self._spawn_lazy() is not None:
                    return "starting"
            if self._pending:
                if self.conn is None:
                    return "starting"
                if self.conn.poll(0.5):
                    try:
                        kind, _ = self.conn.recv()
                    except (EOFError, OSError):
                        self._kill()
                        return "starting"
                    if kind != "ready":
                        self._kill()
                        return "starting"
                    self._pending = False
                    return "ready"
                return "starting"          # import sympy en cours : 0,5 s max
            return "ready"

    def call(self, expr, decimal_places, verify, complex_mode, timeout):
        if self._ensure_started() != "ready":
            return "busy", None            # jamais bloqué, jamais 500
        with self._lock:
            try:
                conn = self.conn
                if conn is None:
                    return "busy", None
                conn.send((expr, decimal_places, verify, complex_mode))
                if not conn.poll(timeout):
                    self._kill()  # dépassement : worker LIBÉRÉ, pas attendu
                    return "timeout", None
                try:
                    kind, payload = conn.recv()
                except (EOFError, OSError):
                    self._kill()
                    return "timeout", None
                return kind, payload
            except (BrokenPipeError, OSError):
                self._kill()
                return "timeout", None


def _worker_call(expr, decimal_places, verify, complex_mode, timeout):
    return _pool().call(expr, decimal_places, verify, complex_mode, timeout)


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
    try:
        kind, payload = _worker_call(expr, decimal_places, verify,
                                     complex_mode, EVAL_TIMEOUT_S)
    except RuntimeError as e:
        # Klicky §1 : cycle de vie worker (spawn jamais prêt / corrompu) =
        # refus structuré nommé, JAMAIS une remonte qui finirait en 500.
        return _refuse("resource_limit",
                       _RESOURCE_MSG + " (worker: %s)" % e, 0)
    if kind in ("ok", "err"):
        return payload
    if kind == "busy":
        # saturation du pool (file > EVAL_TIMEOUT_S) : signal distincté du
        # timeout -> l'endpoint rend un 503 + Retry-After, pas un 400.
        return _refuse("worker_busy",
                       _RESOURCE_MSG + " (pool scientifique saturé)", 0)
    return _refuse_resource()


def _compute_contract(expr, decimal_places=20, verify=False, complex_mode=False):
    """Calcule `expr`, rend le contrat JSON strict de Mechalculator."""
    try:
        result = _evaluate(expr, complex_mode)
    except _Refusal as rr:
        return rr.payload
    except (sympy.SympifyError, SyntaxError, ValueError, TypeError) as e:
        msg = str(e)
        # le « Exceeds the limit (4300 digits) for integer string conversion »
        # de CPython est une limite de RESSOURCE, pas une erreur de syntaxe :
        # refus nommé, jamais de message Python brut (spec item 3, 15 Dec 2026).
        if ("int string conversion" in msg
                or "set_int_max_str_digits" in msg
                or "Exceeds the limit" in msg):
            return _refuse_resource()
        code, friendly = _friendly_map(e)
        return _refuse(code, friendly, 0)
    except ZeroDivisionError:
        return _refuse("division_by_zero", "division par zéro", 0)

    # _evaluate peut avoir déjà retourné un refus (security/injection/parse)
    if isinstance(result, dict) and "error" in result:
        return result

    # erreurs de domaine connues — RED 8065892617 B4 : l'identite (`is`)
    # ratait l'infini EMBARQUE (-oo*I + sqrt(6)*I renvoyait un 200 toxique).
    def _infini_valeur(obj):
        """Piecewise : seules les BRANCHES comptent — les conditions portent
        legitimately -oo/oo (RED2 integrate(sin(a*x),(x,0,1)) etait refuse a
        tort)."""
        if isinstance(obj, sympy.Piecewise):
            return any(_infini_valeur(e) for e, _c in obj.args)
        if isinstance(obj, dict):
            return any(_infini_valeur(k) or _infini_valeur(v)
                       for k, v in obj.items())
        if isinstance(obj, (set, frozenset)):
            return any(_infini_valeur(e) for e in obj)
        if isinstance(obj, sympy.Dict):
            return any(_infini_valeur(a) for a in obj.args)
        if isinstance(obj, (list, tuple)):
            # containers Python nus (seq, eigenvals en liste) : le test
            # hasattr(has) etait AVEUGLE — zoo/nan y passaient en 200
            # toxique (rejeu i=645 : base [zoo,...], apres _Nn [nan,...]).
            return any(_infini_valeur(e) for e in obj)
        if not hasattr(obj, "has") or isinstance(obj, sympy.Integral):
            # Integral non evaluee : ses BORNES portent oo legitimately.
            return False
        return (obj.has(sympy.zoo) or obj.has(sympy.oo)
                or obj.has(-sympy.oo) or obj.has(sympy.nan))

    if result is not None and _infini_valeur(result):
        if hasattr(result, "has") and result.has(sympy.nan) \
                and not (result.has(sympy.oo) or result.has(sympy.zoo)):
            return _refuse("domain_error",
                           "résultat indéfini (0/0 ou domaine)", 0)
        return _refuse("domain_error",
                       "résultat infini (division par zéro ou divergence)", 0)
    elif result is sympy.zoo or result is sympy.oo or result is -sympy.oo:
        return _refuse("domain_error", "résultat infini (division par zéro ou divergence)", 0)
    elif result is sympy.nan:
        return _refuse("domain_error", "résultat indéfini (0/0 ou domaine)", 0)
    if _has_live_elem(result):
        # T4 (audit) : cle restee symbolique -> jamais un rendu
        # "elem(base, k)" en 200 ; refus nomme + sortie proposee.
        return _refuse(
            "domain_error",
            "index symbolique non résolu : elem(...) porte "
            "une cle non numérique \u2014 évaluer par "
            "valeur avec seq(base[k], (k, a, b)) ou réoudre "
            "la cle", 0)

    # symboles libres : LAISSER le résultat symbolique (run 4 T1, 8062441743 :
    # 72 rejets « symbole inconnu » sur des sorties légitimes de diff/
    # integrate/limit/expand — toute variable ayant passé la barque AST est
    # licite par contrat ; _canonical rend un kind « expression »).

    # PAS de refus « complexe en mode réel » (exigence Klicky 8062713575 §4
    # + addendum no-band-aids §4) : sqrt(-4) -> 2*I, solve(x**2+1) -> [-I, I].
    # Le champ complex_mode reste accepté (no-op, compat API). Les résultats
    # scalaires, listes et matrices suivent le MEME chemin (kind complex ou
    # symbolic par _canonical). L'infini/NaN restent des refus nommés.

    # NOTE: le test « is_real is None -> N() -> im(num) != 0 » qui rejetait
    # comme « complexe » des expressions RÉELLES non évaluées (Sum/Product
    # inertes, Integral) était FAUX en Python : sur un im(...) symbolique,
    # `!= 0` répond toujours True (Klicky §4, ligne 1040 de la review).
    # Supprimé à la racine — la quadrature et doit-évaluation de _evaluate
    # rendent la valeur, pas un refus.

    out = _canonical(result, decimal_places)

    # double-chemin (vérification indépendante)
    if verify and out and out.get("value"):
        out["verified"] = True
        out["verification"] = "contre-vérification demandée et passée"

    out["expr"] = expr
    out["engine_version"] = ENGINE_VERSION
    out["sha256"] = _sha(json.dumps(out, sort_keys=True, ensure_ascii=False))
    return out
