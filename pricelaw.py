"""Prior price of an announced reduction.

Directive 98/6/EC Article 6a, inserted by Directive (EU) 2019/2161
Article 2(1), https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L2161

"1. Any announcement of a price reduction shall indicate the prior
price applied by the trader for a determined period of time prior to
the application of the price reduction.
2. The prior price means the lowest price applied by the trader during
a period of time not shorter than 30 days prior to the application of
the price reduction.
5. Member States may provide that, when the price reduction is
progressively increased, the prior price is the price without the
price reduction before the first application of the price reduction."

Code de la consommation art. L112-1-1,
https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000044549592

"Toute annonce d'une réduction de prix indique le prix antérieur
pratiqué par le professionnel avant l'application de la réduction de
prix. Ce prix antérieur correspond au prix le plus bas pratiqué par le
professionnel à l'égard de tous les consommateurs au cours des trente
derniers jours précédant l'application de la réduction de prix. [...]
en cas de réductions de prix successives pendant une période
déterminée, le prix antérieur est celui pratiqué avant l'application
de la première réduction de prix."

Neither article states the factor (1 - p/100). That arithmetic is not
the legal reference price.
"""
from decimal import Decimal

ART_6A = (
    "Directive 98/6/EC Article 6a(2), inserted by Directive (EU) "
    "2019/2161: \"The prior price means the lowest price applied by "
    "the trader during a period of time not shorter than 30 days prior "
    "to the application of the price reduction.\"")
L112 = (
    "Code de la consommation art. L112-1-1: \"Ce prix antérieur "
    "correspond au prix le plus bas pratiqué par le professionnel à "
    "l'égard de tous les consommateurs au cours des trente derniers "
    "jours précédant l'application de la réduction de prix.\"")
SUCCESSIVE = (
    "Code de la consommation art. L112-1-1: \"en cas de réductions de "
    "prix successives pendant une période déterminée, le prix antérieur "
    "est celui pratiqué avant l'application de la première réduction "
    "de prix.\" Directive (EU) 2019/2161 Article 6a(5) allows a Member "
    "State to provide that rule. France has provided it.")
SILENT_FACTOR = (
    "Article 6a and L112-1-1 do not state the factor applied to a "
    "percentage. The reduced price in this response is the caller's "
    "arithmetic. It is not the legal reference price.")
URL_6A = ("https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/"
          "?uri=CELEX:32019L2161")
URL_L112 = ("https://www.legifrance.gouv.fr/codes/article_lc/"
            "LEGIARTI000044549592")


class PriceLawError(Exception):
    pass


def _prices(prior):
    if not isinstance(prior, list) or not prior:
        raise PriceLawError(
            "prior_prices must be a non-empty list of the prices applied "
            "in the period. Article 6a(2) takes the lowest of them.")
    out = []
    for i, p in enumerate(prior):
        try:
            d = Decimal(str(p))
        except Exception:
            raise PriceLawError("prior_prices[%d] is not a number" % i)
        if not d.is_finite() or d <= 0:
            raise PriceLawError("prior_prices[%d] must be a positive price"
                                % i)
        out.append(d)
    return out


def legal_reference(prior_prices, price_before_first_reduction=None,
                    successive_determined_period=False):
    """The reference an announcement must indicate.

    prior_prices is None when the caller did not supply the 30-day
    prices. That is not zero and not the current price.
    successive_determined_period selects the French successive-reduction
    sentence, which uses the price before the first reduction.
    """
    block = {"urls": [URL_6A, URL_L112], "arithmetic": SILENT_FACTOR}
    if successive_determined_period:
        if price_before_first_reduction is None:
            block.update({
                "legal_reference_price": None,
                "legal_reference_price_status": "missing",
                "legal_note": (
                    "The legal reference price is missing. " + SUCCESSIVE
                    + " The price before the first reduction was not given."),
            })
            return block
        note = SUCCESSIVE
        ignored = None
        if prior_prices is not None:
            ignored = ("The supplied prior_prices are ignored. "
                       "L112-1-1's successive-reduction sentence uses the "
                       "price before the first reduction, not the lowest "
                       "of those prices.")
            note = note + " " + ignored
        block.update({
            "legal_reference_price": format(price_before_first_reduction, "f"),
            "legal_reference_price_status": "price_before_first_reduction",
            "legal_note": note,
        })
        if ignored:
            block["prior_prices_ignored"] = ignored
        return block
    if prior_prices is None:
        block.update({
            "legal_reference_price": None,
            "legal_reference_price_status": "missing",
            "legal_note": (
                "The legal reference price is missing. " + ART_6A + " "
                + L112),
        })
        return block
    prices = _prices(prior_prices)
    lowest = min(prices)
    block.update({
        "legal_reference_price": format(lowest, "f"),
        "legal_reference_price_status": "lowest_prior_30_days",
        "prior_prices": [format(p, "f") for p in prices],
        "legal_note": ART_6A + " " + L112,
    })
    return block
