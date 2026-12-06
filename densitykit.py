"""densitykit — /api/v1/kitchen/density : le poids d'une tasse, SOURCÉ,
jamais « une moyenne » devinée par un modèle.

La douleur (lentille HUMAIN, preuves lues 29-11) : quand un modèle passe
d'une recette en « cups » à des grammes, il INVENTE une densité —
recipyapp.com/blog (juin-2026) : « One cup of flour weighs anywhere from
120g to 142g depending on how it was packed and which brand published
the conversion. ChatGPT picks an average. » ; bakersmath.co : « A cup of
flour can weigh 110g (loosely spooned) to 150g (scooped and packed).
That's a 35% difference in the same volume. » dothecalculation.com
publie la table fermée « grams per US cup ». La même conversion est
demandée des milliers de fois par semaine et chaque réponse libre
arrondit une densité différente. Le NOYAU qui compte n'est PAS le goût
(hors contrat) : c'est la table de densité PUBLIÉE, en ARGUMENT, avec la
source nommée — exactement ce qu'aucun chat n'écrit.

Ancrage (Q3, lu au source 29-11) : King Arthur Baking « Ingredient
Weight Chart » — kingarthurbaking.com/learn/ingredient-weight-chart —
table verbatim (grams par volume nommé). Chaque ligne ci-dessous est la
valeur KA. Quand le chart publie une FOURCHETTE (ex. « 5 to 6 oz »),
la table porte les DEUX bornes, jamais un milieu inventé ; une ligne
fourchette rend min et max et DÉCLARE qu'aucun chiffre unique n'existe.

Volume de référence (US, légal) : 1 cup = 236,5882365 mL (NIST SP 811
App. B, déjà porté dans units.py cup_us = gal_us/16 =
3,785411784 L/16). La table stocke grams/cup ; toute unité dérive de ce
canon par facteur exact (1 tbsp = cup/16, 1 tsp = cup/48), jamais une
chaîne de flottants.

CLOS = :
  ingrédient  nom canonique seul ; un nom hors table est REFUSÉ PAR NOM
              avec la liste — « sucre » seul est refusé : granulated
              (198 g/cup) et confectioners' (113 g/cup) sont DEUX poids
              publiés différents, on ne choisit pas à la place du client.
  unités      g kg oz lb cup tbsp tsp — volume vers masse et l'inverse ;
              une conversion dans la MÊME famille (cup<->tbsp, g<->kg)
              ne passe pas par la densité (c'est units/convert) et est
              refusée ici par le NOM. Ce module EST le pont
              volume<->masse, sa seule raison d'être.
  refus       quantité <= 0, flottant binaire, signe, ingrédient inconnu,
              unité inconnue, même famille (aucune densité en jeu).

Déterministe : même ingrédient, même volume -> mêmes grammes, pour
toujours. Aucun état module, aucune horloge, aucun réseau.
"""
import re
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

# b152 CORRECTIF : ce module avait pose « getcontext().prec = 28 » au
# niveau global — un etat d'interstate partage qui ECRASAIT le prec=30
# d'amortize/crosskit selon l'ordre des imports et cassait un golden
# documente (b146 e7). La division de _show tient en 4 decimales : le
# contexte par defaut lui suffit. Aucun module ne touche le contexte
# global. La classe (mutations globales de decimal) est consignee a la
# DEMAND-QUEUE pour un lot de durcissement, nommee.

# grams par US cup (canon) — King Arthur Ingredient Weight Chart, lu
# 29-11. key -> (g_min, g_max, ref_volume_en_fraction_de_cup, label).
CUP = Fraction(1)

DENSITY = {
    # farines — la famille la plus trompée (120 vs 142 vs 113)
    "all-purpose flour": (120, 120, CUP, "1 cup"),
    "bread flour": (120, 120, CUP, "1 cup"),
    "cake flour (unbleached)": (120, 120, CUP, "1 cup"),
    "whole wheat flour": (113, 113, CUP, "1 cup"),
    "pastry flour": (106, 106, CUP, "1 cup"),
    "almond flour": (96, 96, CUP, "1 cup"),
    "buckwheat flour": (120, 120, CUP, "1 cup"),
    "coconut flour": (128, 128, CUP, "1 cup"),
    "gluten-free all-purpose flour": (156, 156, CUP, "1 cup"),
    "rice flour (white)": (142, 142, CUP, "1 cup"),
    "oat flour": (92, 92, CUP, "1 cup"),
    "barley flour": (85, 85, CUP, "1 cup"),
    # sucres — 198 granulated vs 113 confectioners' vs 213 brun tassé
    "granulated sugar": (198, 198, CUP, "1 cup (7 oz)"),
    "confectioners sugar (unsifted)": (113, 113, CUP, "1 cup"),
    "brown sugar (packed)": (213, 213, CUP, "1 cup"),
    "superfine sugar (caster)": (190, 190, CUP, "1 cup"),
    "turbinado sugar (raw)": (180, 180, CUP, "1 cup"),
    "demerara sugar": (220, 220, CUP, "1 cup"),
    # liquides & corps gras — proche de l'eau mais pas exactement
    "water": (227, 227, CUP, "1 cup"),
    "milk (fresh)": (227, 227, CUP, "1 cup"),
    "buttermilk": (227, 227, CUP, "1 cup"),
    "vegetable oil": (198, 198, CUP, "1 cup"),
    "corn syrup": (312, 312, CUP, "1 cup"),
    "cream (heavy)": (227, 227, CUP, "1 cup"),
    "sour cream": (227, 227, CUP, "1 cup"),
    "yogurt": (227, 227, CUP, "1 cup"),
    "applesauce": (255, 255, CUP, "1 cup"),
    "mashed banana": (227, 227, CUP, "1 cup"),
    "pumpkin puree": (227, 227, CUP, "1 cup"),
    # matières sèches granuleuses
    "cocoa (unsweetened)": (42, 42, Fraction(1, 2), "1/2 cup = 42 g"),
    "cornstarch": (28, 28, Fraction(1, 4), "1/4 cup = 28 g"),
    "rolled oats": (89, 89, CUP, "1 cup (3 1/8 oz, old-fashioned)"),
    "shredded coconut (sweetened)": (85, 85, CUP, "1 cup"),
    "chocolate chips": (170, 170, CUP, "1 cup"),
    "chopped walnuts": (113, 113, CUP, "1 cup"),
    "sliced almonds": (43, 43, Fraction(1, 2), "1/2 cup = 43 g"),
    "peanut butter": (135, 135, Fraction(1, 2), "1/2 cup = 135 g"),
    "peanuts (shelled)": (142, 142, CUP, "1 cup"),
    # poudres — grammes par la mesure NOMINALE du chart (jamais recopiés)
    "baking powder": (4, 4, Fraction(1, 48), "1 tsp = 4 g"),
    "baking soda": (3, 3, Fraction(1, 96), "1/2 tsp = 3 g"),
    "kosher salt (diamond crystal)": (8, 8, Fraction(1, 16), "1 tbsp = 8 g"),
    "table salt": (18, 18, Fraction(1, 16), "1 tbsp = 18 g"),
    "instant yeast": (9, 9, Fraction(1, 16), "1 tbsp = 9 g"),
    # huile & miel — grammes par la mesure NOMINALE (densités ≠ eau)
    "olive oil": (50, 50, Fraction(1, 4), "1/4 cup = 50 g"),
    "maple syrup": (156, 156, Fraction(1, 2), "1/2 cup = 156 g"),
    "molasses": (85, 85, Fraction(1, 4), "1/4 cup = 85 g"),
    "honey": (21, 21, Fraction(1, 16), "1 tbsp = 21 g"),
    # beurre — le chart donne 1/2 cup (1 stick) = 113 g, PAS 1 cup
    "butter": (113, 113, Fraction(1, 2), "1/2 cup (1 stick) = 113 g"),
    # œuf — une PIÈCE ; le chart donne 50 g/large (pas par cup)
    "egg (large, shelled)": (50, 50, CUP, "1 large egg (piece, not cup)"),
}
ALIASES = {
    "flour": "all-purpose flour",
    "ap flour": "all-purpose flour",
    "a.p. flour": "all-purpose flour",
    "plain flour": "all-purpose flour",
    "sugar": "granulated sugar",
    "white sugar": "granulated sugar",
    "powdered sugar": "confectioners sugar (unsifted)",
    "icing sugar": "confectioners sugar (unsifted)",
    "castor sugar": "superfine sugar (caster)",
    "caster sugar": "superfine sugar (caster)",
    "milk": "milk (fresh)",
    "oil": "vegetable oil",
    "walnuts": "chopped walnuts",
    "coconut": "shredded coconut (sweetened)",
    "chips": "chocolate chips",
    "salt": "table salt",
    "yeast": "instant yeast",
    "egg": "egg (large, shelled)",
}

# unités de volume (fraction de cup) et de masse (grammes)
VOLUME = {"cup": Fraction(1), "tbsp": Fraction(1, 16),
          "tsp": Fraction(1, 48)}
MASS = {"g": Decimal(1), "kg": Decimal(1000),
        "oz": Decimal("28.349523125"), "lb": Decimal("453.59237")}

# ingrédients comptés à la PIÈCE (jamais par cup) — l'œuf du chart KA
# (« 1 large egg (piece, not cup) ») : une pièce n'est pas un volume.
PIECES = {"egg (large, shelled)"}


class DensityError(Exception):
    def __init__(self, field, msg, expected=None):
        self.field = field
        self.msg = msg
        self.expected = expected
        super().__init__(msg)


def _resolve(name):
    n = name.strip().lower()
    if n in DENSITY:
        return n
    if n in ALIASES:
        return ALIASES[n]
    raise DensityError(
        "ingredient", "« %s » hors table fermée — on ne devine pas une "
        "densité (granulated sugar 198 et confectioners' 113 g/cup sont "
        "DEUX poids publiés différents)" % name,
        expected="un nom de la table (voir la table complète dans la "
                 "réponse d'une conversion valide)")


def _parse_qty(text, field):
    if isinstance(text, bool):
        raise DensityError(field, "booléen refusé — passez la valeur "
                           "ÉCRITE en chaîne")
    if isinstance(text, float):
        raise DensityError(field, "flottant binaire refusé (0.1 binaire "
                           "vaut 0.30000000000000004 — passez la chaîne)")
    if isinstance(text, int):
        s = str(text)
    elif isinstance(text, str):
        s = text.strip()
    else:
        raise DensityError(field, "un nombre en chaîne")
    if not s:
        raise DensityError(field, "vide")
    if len(s) > 30:
        raise DensityError(field, "30 caractères max")
    if s[0] in "+-":
        raise DensityError(field, "signe refusé — on convertit des "
                           "quantités, pas des dettes")
    m = re.match(r"^(\d+)\s+(\d+)/(\d+)$", s)
    if m:
        if int(m.group(3)) == 0:
            raise DensityError(field, "dénominateur nul")
        return Fraction(int(m.group(1)) * int(m.group(3)) + int(m.group(2)),
                        int(m.group(3)))
    m = re.match(r"^(\d+)/(\d+)$", s)
    if m:
        if int(m.group(2)) == 0:
            raise DensityError(field, "dénominateur nul")
        return Fraction(int(m.group(1)), int(m.group(2)))
    m = re.match(r"^(\d+)\.(\d+)$", s)
    if m:
        return Fraction(s)
    m = re.match(r"^\d+$", s)
    if m:
        return Fraction(int(s))
    raise DensityError(field, "« %s » n'est ni un entier, ni une fraction "
                       "« a/b », ni une mixte « a b/c »" % s)


def _show(fr):
    """Fraction -> « 120 », « 133.3333 », « 2.5 » (4 décimales déclarées,
    zéros superflus coupés)."""
    d = Decimal(fr.numerator) / Decimal(fr.denominator)
    d = d.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    s = format(d, "f").rstrip("0").rstrip(".")
    return s or "0"


def density(args):
    ingredient = args.get("ingredient")
    if not isinstance(ingredient, str) or not ingredient.strip():
        raise DensityError("ingredient", "requis (nom canonique de la "
                           "table fermée)")
    canonical = _resolve(ingredient)
    gmin, gmax, ref_vol, ref_label = DENSITY[canonical]

    qty = _parse_qty(args.get("amount"), "amount")
    if qty <= 0:
        raise DensityError("amount", "strictement positif")

    from_u = str(args.get("from") or "").strip().lower()
    to_u = str(args.get("to") or "").strip().lower()
    if from_u not in VOLUME and from_u not in MASS:
        raise DensityError("from", "unité inconnue « %s » — table fermée "
                           "cup/tbsp/tsp (volume), g/kg/oz/lb (masse)"
                           % from_u)
    if to_u not in VOLUME and to_u not in MASS:
        raise DensityError("to", "unité inconnue « %s » — table fermée "
                           "cup/tbsp/tsp (volume), g/kg/oz/lb (masse)"
                           % to_u)
    if canonical in PIECES:
        if from_u in VOLUME:
            raise DensityError("from", "« %s » est une PIÈCE (50 g/large "
                               "shelled), pas un volume — 'from: %s' est "
                               "refusé" % (canonical, from_u),
                               expected="une conversion qui ne traite pas "
                               "une pièce comme une cup")
        if to_u in VOLUME:
            raise DensityError("to", "« %s » est une PIÈCE — on ne "
                               "convertit pas une pièce en cup/tbsp/tsp"
                               % canonical,
                               expected="to en masse (g/kg/oz/lb)")
    if (from_u in VOLUME) == (to_u in VOLUME):
        # même famille (deux volumes OU deux masses) : aucune densité en
        # jeu, c'est une conversion de facteur — renvoyer vers units/convert
        raise DensityError(
            "to", "de %s à %s : même famille, AUCUNE densité en jeu — "
            "c'est units/convert (facteur exact), pas ce module (le pont "
            "volume<->masse)" % (from_u, to_u),
            expected="une unité de l'AUTRE famille (volume<->masse)")

    def _convert_one(g):
        grams_per_cup = Fraction(g) / ref_vol
        if from_u in VOLUME:            # volume -> masse
            cups = qty * VOLUME[from_u]
            grams = grams_per_cup * cups
        else:                           # masse -> volume
            grams = qty * Fraction(MASS[from_u].normalize())
            cups = grams / grams_per_cup
        if to_u in MASS:                # rend en grammes
            val = Decimal(grams.numerator) / Decimal(grams.denominator) \
                / MASS[to_u]
        else:                           # rend en cups
            val = Decimal(cups.numerator) / Decimal(cups.denominator) \
                / Decimal(VOLUME[to_u].numerator) \
                * Decimal(VOLUME[to_u].denominator)
        return val

    vals = [_convert_one(g) for g in (gmin, gmax)]
    result_min = min(vals)
    result_max = max(vals)

    # grammes par cup, DERIVES de la mesure source (jamais recopiés)
    def _g_per_cup(g):
        return Fraction(g) / ref_vol

    body = {
        "ingredient": canonical,
        "source": "King Arthur Ingredient Weight Chart "
                  "(kingarthurbaking.com/learn/ingredient-weight-chart, "
                  "lu 29-11)",
        "density": {
            "grams_per_cup": {
                "min": _show(_g_per_cup(gmin)),
                "max": _show(_g_per_cup(gmax)),
            },
            "reference": ref_label,
        },
        "amount": "%s %s" % (_show(qty), from_u),
        "result": {
            "min": _show(Fraction(str(result_min))),
            "max": _show(Fraction(str(result_max))),
            "unit": to_u,
        },
    }
    if gmin != gmax:
        body["range_note"] = ("fourchette publiée %s–%s g/cup : le chart "
                              "donne une plage, AUCUN chiffre unique "
                              "n'existe ; bornes rendues, jamais un "
                              "milieu inventé"
                              % (_show(_g_per_cup(gmin)),
                                 _show(_g_per_cup(gmax))))
    body["scope_note"] = ("densité = table PUBLIÉE de King Arthur, "
                          "jamais une moyenne devinée ; une tasse de "
                          "farine « tassée » pèse plus (110–150 g selon "
                          "le scoop) — la table donne le poids spoon-and-"
                          "sweep (méthode du chart) et le DIT ; le goût "
                          "et la réussite de la recette restent hors "
                          "contrat")
    return body
