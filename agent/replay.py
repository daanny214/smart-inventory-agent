"""Replay the last months of the shop twice, with the same customers: once with the owner
ordering by rule of thumb, once with the agent. Did the agent keep the shelves fuller,
without just hoarding stock?

    python -m agent.replay              # the last 120 days

Customers come from truth/demand.csv: everyone who wanted to buy, including those the real
shop turned away. Suppliers are late as often as they really are (truth/suppliers.csv).
"""

import argparse
import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from data_center.generate import DEFAULT_OUT
from data_center.simulate import OWNER_COVER_DAYS, OWNER_FORGETS_CHANCE, OWNER_SAFETY_DAYS
from forecasting.forecast import HORIZON_DAYS
from forecasting.history import product_histories
from forecasting.models import CalendarPoisson, MovingAverage
from sources import DataCenterSource, DataSource

from .batching import WAIT, batch_by_supplier
from .policy import reorder
from .suppliers import supplier_performance

TOP_UP_DAYS = 3


@dataclass
class _Order:
    product_id: str
    supplier_id: str
    order_date: date
    expected: date
    arrival: date
    units: int


@dataclass
class _Shop:
    on_hand: dict[str, int]
    pending: list[_Order] = field(default_factory=list)

    def arriving(self, product_id: str) -> dict[date, int]:
        out: dict[date, int] = {}
        for o in self.pending:
            if o.product_id == product_id:
                out[o.expected] = out.get(o.expected, 0) + o.units
        return out


class OwnerRule:
    """The owner from the simulation: reorders ~10 days' usual sales when the shelf looks low,
    and forgets now and then. Knows each product's usual sales and the promised lead times."""

    name = "owner"

    def __init__(self, products, suppliers, usual: dict[str, float], seed: int):
        self.products, self.usual = products, usual
        self.lead = suppliers.set_index("supplier_id").lead_time_days.to_dict()
        self.rng = np.random.default_rng(seed)

    def decide(self, day: date, shop: _Shop) -> list[tuple[str, int]]:
        orders = []
        for p in self.products.itertuples():
            usual = self.usual[p.product_id]
            low = shop.on_hand[p.product_id] < usual * (
                self.lead[p.supplier_id] + OWNER_SAFETY_DAYS
            )
            waiting = any(o.product_id == p.product_id for o in shop.pending)
            if low and not waiting and self.rng.random() > OWNER_FORGETS_CHANCE:
                cases = math.ceil(usual * OWNER_COVER_DAYS / p.case_size)
                orders.append((p.product_id, cases * p.case_size))
        return orders


class Agent:
    """The agent's policy, refitting its forecasts each Monday on what it has seen so far."""

    name = "agent"

    def __init__(self, source: DataSource, start: date):
        self.products = source.products()
        self.histories = product_histories(source)
        self.safe_days = supplier_performance(
            source.deliveries()[source.deliveries().delivered_date < start], source.suppliers()
        ).safe_days.to_dict()
        self.min_orders = source.suppliers().set_index("supplier_id").min_order_naira.to_dict()
        self.models: dict = {}

    def record(self, day: date, product_id: str, sold: int, sold_out: bool) -> None:
        # .at writes one cell without the label lookup work .loc does for a list of columns;
        # this runs for every product on every replayed day.
        history = self.histories[product_id]
        history.at[day, "units_sold"] = float(sold)
        history.at[day, "sold_out"] = sold_out

    def decide(self, day: date, shop: _Shop) -> list[tuple[str, int]]:
        days = [day + timedelta(days=i) for i in range(1, HORIZON_DAYS + 1)]
        refit = day.weekday() == 0 or not self.models
        needed, soon = [], []
        for p in self.products.itertuples():
            seen = self.histories[p.product_id].loc[:day]
            if refit:
                previous = self.models.get(p.product_id)
                self.models[p.product_id] = CalendarPoisson().fit(
                    seen, start_params=previous.params if previous else None
                )
            ratio = float(seen.log_price_ratio.iloc[-1])
            forecast = pd.Series(self.models[p.product_id].predict(days, ratio), index=days)
            args = dict(
                product_id=p.product_id,
                supplier_id=p.supplier_id,
                case_size=int(p.case_size),
                unit_cost=float(p.cost_price),
                today=day,
                on_hand=shop.on_hand[p.product_id],
                arrivals=shop.arriving(p.product_id),
                forecast=forecast,
                usual=float(MovingAverage().fit(seen).predict([day])[0]),
                safe_days=int(self.safe_days[p.supplier_id]),
            )
            if order := reorder(**args):
                needed.append(order)
            elif order := reorder(**args, lookahead_days=TOP_UP_DAYS):
                soon.append(order)
        orders = []
        for batch in batch_by_supplier(needed, soon, self.min_orders):
            if batch.status != WAIT:
                orders += [(line.product_id, line.units) for line in batch.lines + batch.top_ups]
        return orders


def replay(source: DataSource, truth_folder: Path, days: int = 120, seed: int = 11) -> pd.DataFrame:
    """Scores per policy: sold-out share, lost sales, average stock value, supplier trips."""
    today = source.today()
    start = today - timedelta(days=days - 1)
    demand = pd.read_csv(truth_folder / "demand.csv", parse_dates=["date"])
    demand = demand.set_index([demand.date.dt.date, "product_id"]).demand
    on_time = pd.read_csv(truth_folder / "suppliers.csv").set_index("supplier_id").on_time_rate
    products, suppliers = source.products(), source.suppliers()
    lead = suppliers.set_index("supplier_id").lead_time_days.to_dict()
    supplier_of = products.set_index("product_id").supplier_id.to_dict()
    cost = products.set_index("product_id").cost_price.to_dict()
    price = source.sales().set_index(["date", "product_id"]).unit_price

    before = source.sales(start=start - timedelta(days=28), end=start - timedelta(days=1))
    usual = before[~before.sold_out].groupby("product_id").units_sold.mean().to_dict()
    opening = {pid: round(usual.get(pid, 0) * 7) for pid in products.product_id}

    policies = [OwnerRule(products, suppliers, usual, seed), Agent(source, start)]
    scores = []
    for policy in policies:
        rng = np.random.default_rng(seed + 1)  # same luck with suppliers for both
        shop = _Shop(dict(opening))
        sold_out = lost = lost_naira = wanted = 0
        stock_value, trips = [], set()
        for offset in range(days):
            day = start + timedelta(days=offset)
            for order in [o for o in shop.pending if o.arrival == day]:
                shop.on_hand[order.product_id] += order.units
                shop.pending.remove(order)
            for pid in products.product_id:
                want = int(demand.get((day, pid), 0))
                sold = min(want, shop.on_hand[pid])
                shop.on_hand[pid] -= sold
                empty = shop.on_hand[pid] == 0
                sold_out += empty
                lost += want - sold
                wanted += want
                lost_naira += (want - sold) * float(price.get((day, pid), 0))
                if isinstance(policy, Agent):
                    policy.record(day, pid, sold, empty)
            for pid, units in policy.decide(day, shop):
                supplier = supplier_of[pid]
                expected = day + timedelta(days=int(lead[supplier]))
                late = 0 if rng.random() < on_time[supplier] else int(rng.integers(1, 5))
                shop.pending.append(
                    _Order(pid, supplier, day, expected, expected + timedelta(days=late), units)
                )
                trips.add((supplier, day))
            stock_value.append(sum(q * cost[pid] for pid, q in shop.on_hand.items()))
        scores.append(
            {
                "policy": policy.name,
                "sold_out_days": round(sold_out / (days * len(products)), 3),
                "lost_sales": round(lost / wanted, 3),
                "lost_naira": round(lost_naira),
                "avg_stock_naira": round(float(np.mean(stock_value))),
                "supplier_trips": len(trips),
            }
        )
    return pd.DataFrame(scores).set_index("policy")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Owner vs agent over the same months.")
    parser.add_argument("--data", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--days", type=int, default=120)
    args = parser.parse_args(argv)
    source = DataCenterSource(args.data)
    print(f"Last {args.days} days to {source.today()}, same customers, same supplier luck\n")
    print(replay(source, args.data / "truth", args.days).to_string())


if __name__ == "__main__":
    main()
