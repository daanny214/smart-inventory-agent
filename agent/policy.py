"""Should we order this product today, and how much?

A new order takes `safe_days` to arrive (9 times in 10), and we check again tomorrow. So the
stock we have, plus what's already on the way in that time, must cover customers until then,
with a 95% chance. If it can't, order enough to also last another week, in whole cases.
"""

import math
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

SERVICE_LEVEL = 0.95
REVIEW_DAYS = 1
EXTRA_COVER_DAYS = 7
URGENT_CHANCE = 0.2
BUSY = 1.2


@dataclass(frozen=True)
class Reorder:
    product_id: str
    supplier_id: str
    cases: int
    units: int
    unit_cost: float
    expected_demand: float
    """Units customers are expected to want before a new order arrives."""
    position: int
    """On the shelf plus already on the way in that time."""
    busy_factor: float
    """Coming days' forecast against usual sales: 1.6 means 60% busier than usual."""
    urgent: bool
    """At least a 20% chance of an empty shelf before this order can arrive."""

    @property
    def value(self) -> float:
        return self.units * self.unit_cost

    @property
    def reason(self) -> str:
        busy = f", {self.busy_factor:.1f}× busier than usual" if self.busy_factor >= BUSY else ""
        return (
            f"expect about {self.expected_demand:.0f} sold before a new order arrives{busy}; "
            f"{self.position} on hand or on the way"
        )


def demand_over(forecast: pd.Series, days: int) -> float:
    """Expected units over the next `days` days. Past the forecast, assume its last week's pace."""
    values = forecast.to_numpy()
    if days <= len(values):
        return float(values[:days].sum())
    tail = float(values[-7:].mean()) if len(values) else 0.0
    return float(values.sum()) + tail * (days - len(values))


def reorder(
    product_id: str,
    supplier_id: str,
    case_size: int,
    unit_cost: float,
    today: date,
    on_hand: int,
    arrivals: dict[date, int],
    forecast: pd.Series,
    usual: float,
    safe_days: int,
    lookahead_days: int = 0,
    service_level: float = SERVICE_LEVEL,
    extra_cover_days: int = EXTRA_COVER_DAYS,
    urgent_chance: float = URGENT_CHANCE,
) -> Reorder | None:
    """An order to place today, or None if stock and orders on the way are enough.

    `forecast` is expected demand per day starting tomorrow. `lookahead_days` asks: would we
    need to order within that many days? Used to top up an order to a supplier's minimum.
    """
    # Loaded on first use: scipy.stats is slow to import and most commands never need it.
    from scipy.stats import poisson

    protect = safe_days + REVIEW_DAYS + lookahead_days
    until = today + timedelta(days=protect)
    arriving = sum(q for d, q in arrivals.items() if d <= until)
    expected = demand_over(forecast, protect)
    position = on_hand + arriving
    if position >= poisson.ppf(service_level, expected):
        return None

    target = poisson.ppf(service_level, demand_over(forecast, protect + extra_cover_days))
    shortfall = target - (on_hand + sum(arrivals.values()))
    if shortfall <= 0:
        return None
    cases = math.ceil(shortfall / case_size)

    before_arrival = demand_over(forecast, safe_days)
    arriving_soon = sum(q for d, q in arrivals.items() if d <= today + timedelta(days=safe_days))
    urgent = poisson.sf(on_hand + arriving_soon - 1, before_arrival) >= urgent_chance
    coming = demand_over(forecast, min(protect, len(forecast) or 1)) / max(protect, 1)
    return Reorder(
        product_id=product_id,
        supplier_id=supplier_id,
        cases=cases,
        units=cases * case_size,
        unit_cost=unit_cost,
        expected_demand=round(expected, 1),
        position=int(position),
        busy_factor=round(coming / usual, 2) if usual > 0 else 1.0,
        urgent=bool(urgent),
    )
