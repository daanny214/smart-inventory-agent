"""What nearby and online shops charge, checked weekly."""

import numpy as np

from .catalogue import BABY, BEVERAGES, DRINKS, HOUSEHOLD, TOILETRIES, Product
from .prices import shop_price

COMPETITORS = (
    ("iya_bisi", "Iya Bisi Store (next street)"),
    ("online", "Online store"),
)

PROMO_CHANCE = 0.06
PROMO_DISCOUNT = 0.88


def _level(competitor: str, category: str) -> float:
    """How a competitor usually prices against a fair shelf price."""
    if competitor == "online":
        # Cheap on packaged goods, dear on cold drinks once delivery is added.
        if category in (TOILETRIES, HOUSEHOLD, BABY, BEVERAGES):
            return 0.92
        return 1.1 if category == DRINKS else 1.0
    return 0.98


def weekly_prices(product: Product, cost: float, rng: np.random.Generator) -> dict[str, int]:
    """Each competitor's price for this product this week, sometimes on promotion."""
    fair = cost * product.markup
    prices = {}
    for competitor, _ in COMPETITORS:
        price = fair * _level(competitor, product.category) * (1 + rng.normal(0, 0.03))
        if rng.random() < PROMO_CHANCE:
            price *= PROMO_DISCOUNT
        prices[competitor] = shop_price(price)
    return prices
