"""Simulate a shop day by day: customers buy, stock runs down, the owner reorders, suppliers
deliver (sometimes late).

The owner reorders by rule of thumb, ignoring seasons, so the shop runs out at busy times.
That's the problem the agent is meant to fix.
"""

import math
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd

from .catalogue import PRODUCTS, Product
from .competitors import weekly_prices
from .prices import cost_on, shop_price
from .seasons import demand_multiplier
from .suppliers import SUPPLIERS, Supplier

RAIN_CHANCE_WET = 0.10  # April to October
RAIN_CHANCE_DRY = 0.02
RAIN_EFFECT = 0.7
PARTY_ORDER_CHANCE = 0.004  # someone buys for an event
PARTY_ORDER_SIZE = 4
OWNER_FORGETS_CHANCE = 0.25
OWNER_COVER_DAYS = 10  # an order should last about this long
OWNER_SAFETY_DAYS = 1


@dataclass
class _Order:
    product_id: str
    supplier_id: str
    order_date: date
    expected_date: date
    arrival_date: date
    quantity: int
    unit_cost: float


@dataclass
class ShopData:
    """Everything the shop knows, plus the hidden truth used to score the agent."""

    products: pd.DataFrame
    suppliers: pd.DataFrame
    sales: pd.DataFrame
    deliveries: pd.DataFrame
    open_orders: pd.DataFrame
    stock: pd.DataFrame
    competitor_prices: pd.DataFrame
    truth: dict[str, pd.DataFrame] = field(default_factory=dict)


def _relative_price_effect(product: Product, price: int, competitor: dict[str, int]) -> float:
    """Customers buy less when we're dearer than the competition, and more when cheaper."""
    ratio = price / np.mean(list(competitor.values()))
    return float(np.clip(ratio**-product.elasticity, 0.5, 1.5))


def _place_order(
    product: Product, supplier: Supplier, day: date, cost: float, rng: np.random.Generator
) -> _Order:
    cases = math.ceil(product.base_daily * OWNER_COVER_DAYS / product.case_size)
    expected = day + timedelta(days=supplier.lead_time_days)
    late_by = 0 if rng.random() < supplier.on_time_rate else int(rng.integers(1, 5))
    return _Order(
        product_id=product.id,
        supplier_id=supplier.id,
        order_date=day,
        expected_date=expected,
        arrival_date=expected + timedelta(days=late_by),
        quantity=cases * product.case_size,
        unit_cost=round(cost, 2),
    )


def simulate(end: date, days: int = 365, seed: int = 7) -> ShopData:
    """Run the shop for `days` days up to and including `end`. Same seed, same data."""
    rng = np.random.default_rng(seed)
    start = end - timedelta(days=days - 1)
    suppliers = {s.id: s for s in SUPPLIERS}
    drift = {p.id: rng.uniform(-0.005, 0.01) for p in PRODUCTS}

    on_hand = {p.id: round(p.base_daily * 7) for p in PRODUCTS}
    pending: list[_Order] = []
    price: dict[str, int] = {}
    competitor: dict[str, dict[str, int]] = {}

    sales, truth, deliveries, competitor_rows = [], [], [], []

    for offset in range(days):
        day = start + timedelta(days=offset)
        wet = 4 <= day.month <= 10
        rain = RAIN_EFFECT if rng.random() < (RAIN_CHANCE_WET if wet else RAIN_CHANCE_DRY) else 1.0

        # Deliveries arrive before the shop opens.
        for order in [o for o in pending if o.arrival_date == day]:
            on_hand[order.product_id] += order.quantity
            deliveries.append(order)
            pending.remove(order)

        # Prices are reviewed on Mondays (and on the first day).
        if day.weekday() == 0 or offset == 0:
            for p in PRODUCTS:
                cost = cost_on(p.unit_cost, day, drift[p.id])
                price[p.id] = shop_price(cost * p.markup)
                competitor[p.id] = weekly_prices(p, cost, rng)
                for name, amount in competitor[p.id].items():
                    competitor_rows.append((day, p.id, name, amount))

        for p in PRODUCTS:
            expected = (
                p.base_daily
                * demand_multiplier(day, p.category, p.tags)
                * rain
                * _relative_price_effect(p, price[p.id], competitor[p.id])
            )
            demand = int(rng.poisson(expected))
            if rng.random() < PARTY_ORDER_CHANCE:
                demand += int(rng.poisson(max(p.base_daily, 1) * PARTY_ORDER_SIZE))

            sold = min(demand, on_hand[p.id])
            on_hand[p.id] -= sold
            sales.append((day, p.id, sold, price[p.id], on_hand[p.id] == 0))
            truth.append((day, p.id, demand, round(expected, 3)))

            # The owner checks the shelf at closing and reorders by rule of thumb.
            supplier = suppliers[p.supplier_id]
            waiting = any(o.product_id == p.id for o in pending)
            low = on_hand[p.id] < p.base_daily * (supplier.lead_time_days + OWNER_SAFETY_DAYS)
            if low and not waiting and rng.random() > OWNER_FORGETS_CHANCE:
                cost = cost_on(p.unit_cost, day, drift[p.id])
                pending.append(_place_order(p, supplier, day, cost, rng))

    return _to_frames(
        end, on_hand, pending, price, sales, truth, deliveries, competitor_rows, drift
    )


def _to_frames(end, on_hand, pending, price, sales, truth, deliveries, competitor_rows, drift):
    def order_rows(orders: list[_Order], delivered: bool) -> pd.DataFrame:
        columns = ["order_date", "expected_date", "product_id", "supplier_id", "quantity"]
        columns += ["unit_cost", "delivered_date"] if delivered else ["unit_cost"]
        rows = [
            (o.order_date, o.expected_date, o.product_id, o.supplier_id, o.quantity, o.unit_cost)
            + ((o.arrival_date,) if delivered else ())
            for o in orders
        ]
        return pd.DataFrame(rows, columns=columns)

    products = pd.DataFrame(
        {
            "product_id": p.id,
            "name": p.name,
            "category": p.category,
            "unit": p.unit,
            "case_size": p.case_size,
            "supplier_id": p.supplier_id,
            "cost_price": round(cost_on(p.unit_cost, end, drift[p.id]), 2),
            "selling_price": price[p.id],
        }
        for p in PRODUCTS
    )
    suppliers = pd.DataFrame(
        {
            "supplier_id": s.id,
            "name": s.name,
            "area": s.area,
            "lead_time_days": s.lead_time_days,
            "min_order_naira": s.min_order_naira,
        }
        for s in SUPPLIERS
    )
    hidden = pd.DataFrame(
        [
            {
                "product_id": p.id,
                "base_daily": p.base_daily,
                "elasticity": p.elasticity,
                "monthly_drift": round(drift[p.id], 5),
            }
            for p in PRODUCTS
        ]
    )
    supplier_truth = pd.DataFrame(
        [{"supplier_id": s.id, "on_time_rate": s.on_time_rate} for s in SUPPLIERS]
    )
    return ShopData(
        products=products,
        suppliers=suppliers,
        sales=pd.DataFrame(
            sales, columns=["date", "product_id", "units_sold", "unit_price", "sold_out"]
        ),
        deliveries=order_rows(deliveries, delivered=True),
        open_orders=order_rows(pending, delivered=False),
        stock=pd.DataFrame(
            {"product_id": pid, "on_hand": qty, "as_of": end} for pid, qty in on_hand.items()
        ),
        competitor_prices=pd.DataFrame(
            competitor_rows, columns=["date", "product_id", "competitor", "price"]
        ),
        truth={
            "demand": pd.DataFrame(
                truth, columns=["date", "product_id", "demand", "expected_demand"]
            ),
            "products": hidden,
            "suppliers": supplier_truth,
        },
    )
