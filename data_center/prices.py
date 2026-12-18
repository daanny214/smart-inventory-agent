"""Prices: steady inflation, fuel price jumps, and how a shop rounds its prices."""

import math
from datetime import date

# Product costs in the catalogue are for this date.
COST_REFERENCE = date(2026, 1, 1)

MONTHLY_INFLATION = 0.02
DAYS_PER_MONTH = 30.44

# Fuel price increases push every supplier's prices up overnight.
FUEL_SHOCKS = ((date(2026, 3, 9), 1.04), (date(2026, 8, 3), 1.05))


def inflation_index(day: date) -> float:
    """General price level on a day, relative to COST_REFERENCE (1.0)."""
    months = (day - COST_REFERENCE).days / DAYS_PER_MONTH
    shocks = math.prod(f for d, f in FUEL_SHOCKS if COST_REFERENCE <= d <= day)
    return (1 + MONTHLY_INFLATION) ** months * shocks


def cost_on(unit_cost: float, day: date, extra_monthly_drift: float = 0.0) -> float:
    """A product's wholesale cost on a day. Some products rise faster than others."""
    months = (day - COST_REFERENCE).days / DAYS_PER_MONTH
    return unit_cost * inflation_index(day) * (1 + extra_monthly_drift) ** months


def shop_price(amount: float) -> int:
    """Round up the way shops price things: to ₦10, ₦50 or ₦100."""
    step = 10 if amount <= 500 else 50 if amount <= 5000 else 100
    return int(math.ceil(amount / step) * step)
