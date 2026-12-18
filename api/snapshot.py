"""Everything the dashboard shows for one day, worked out once and kept until the data changes."""

from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import cached_property

import pandas as pd

from agent.plan import DailyPlan, make_plan
from agent.prices import price_alerts
from agent.settings import Settings
from agent.suppliers import supplier_performance
from forecasting.forecast import forecast
from forecasting.history import product_histories
from forecasting.stockout import stockout_outlook
from sources import DataSource

HISTORY_DAYS = 56
SOON_DAYS = 3
WEEK_DAYS = 7


def _status(likely_out: date | None, today: date) -> str:
    """critical: likely empty within 3 days; warning: within a week; ok otherwise."""
    if likely_out is None:
        return "ok"
    days = (likely_out - today).days
    return "critical" if days <= SOON_DAYS else "warning" if days <= WEEK_DAYS else "ok"


@dataclass
class Snapshot:
    source: DataSource
    settings: Settings = field(default_factory=Settings)

    def refresh(self, *names: str) -> None:
        """Forget worked-out parts so they're read again (e.g. "stock" after a sale)."""
        for name in names:
            self.__dict__.pop(name, None)

    @cached_property
    def today(self) -> date:
        return self.source.today()

    @cached_property
    def forecasts(self) -> pd.DataFrame:
        return forecast(self.source, end=self.today)

    @cached_property
    def plan(self) -> DailyPlan:
        return make_plan(self.source, self.settings)

    @cached_property
    def products(self) -> pd.DataFrame:
        return self.source.products().set_index("product_id")

    @cached_property
    def stock(self) -> list[dict]:
        outlook = stockout_outlook(self.source.stock(), self.source.open_orders(), self.forecasts)
        rows = []
        for row in outlook.itertuples():
            product = self.products.loc[row.product_id]
            rows.append(
                {
                    "product_id": row.product_id,
                    "name": product["name"],
                    "category": product.category,
                    "on_hand": int(row.on_hand),
                    "on_order": int(row.on_order),
                    "daily_forecast": float(row.daily_forecast),
                    "days_of_cover": None if pd.isna(row.days_of_cover) else row.days_of_cover,
                    "early_warning": row.early_warning,
                    "likely_out": row.likely_out,
                    "status": _status(row.likely_out, self.today),
                }
            )
        stock = self.source.stock().set_index("product_id").on_hand
        for product_id in self.products.index.difference([r["product_id"] for r in rows]):
            product = self.products.loc[product_id]
            rows.append(
                {
                    "product_id": product_id,
                    "name": product["name"],
                    "category": product.category,
                    "on_hand": int(stock.get(product_id, 0)),
                    "on_order": 0,
                    "daily_forecast": 0.0,
                    "days_of_cover": None,
                    "early_warning": None,
                    "likely_out": None,
                    "status": "new",
                }
            )
        order = {"critical": 0, "warning": 1, "ok": 2, "new": 3}
        far = self.today + timedelta(days=365)
        return sorted(rows, key=lambda r: (order[r["status"]], r["likely_out"] or far))

    @cached_property
    def prices(self) -> list[dict]:
        alerts = price_alerts(self.source.products(), self.source.competitor_prices())
        alerts["name"] = alerts.product_id.map(self.products["name"])
        return alerts.to_dict("records")

    @cached_property
    def suppliers(self) -> pd.DataFrame:
        table = self.source.suppliers().set_index("supplier_id")
        return table.join(supplier_performance(self.source.deliveries(), self.source.suppliers()))

    def decision(self, product_id: str) -> dict | None:
        """What today's plan decided for this product, if it is in an order."""
        for order in self.plan.to_dict()["orders"]:
            for line in order["lines"]:
                if line["product_id"] == product_id:
                    return {**line, "supplier": order["supplier"], "order_status": order["status"]}
        return None

    def product(self, product_id: str) -> dict:
        if product_id not in self.products.index:
            raise KeyError(product_id)
        histories = product_histories(self.source, self.today)
        history = histories[product_id].tail(HISTORY_DAYS) if product_id in histories else None
        ahead = self.forecasts[self.forecasts.product_id == product_id]
        orders = self.source.open_orders()
        orders = orders[orders.product_id == product_id]
        stock = next(r for r in self.stock if r["product_id"] == product_id)
        info = self.products.loc[product_id]
        prices = self.source.competitor_prices()
        prices = prices[(prices.product_id == product_id) & (prices.date == prices.date.max())]
        return {
            **stock,
            "unit": info.unit,
            "case_size": int(info.case_size),
            "cost_price": float(info.cost_price),
            "selling_price": float(info.selling_price),
            "supplier_id": info.supplier_id,
            "supplier": self.suppliers.loc[info.supplier_id, "name"],
            "competitors": [
                {"name": row.competitor, "price": float(row.price)} for row in prices.itertuples()
            ],
            "decision": self.decision(product_id),
            "history": [
                {"date": day, "sold": int(row.units_sold), "sold_out": bool(row.sold_out)}
                for day, row in (history.iterrows() if history is not None else [])
            ],
            "forecast": [
                {"date": row.date, "value": round(float(row.forecast), 2)}
                for row in ahead.itertuples()
            ],
            "arrivals": [
                {"date": row.expected_date, "units": int(row.quantity)}
                for row in orders.itertuples()
            ],
        }
