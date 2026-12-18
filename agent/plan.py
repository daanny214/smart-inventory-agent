"""The morning plan: what to order from whom and why, and which prices to look at."""

from dataclasses import dataclass
from datetime import date

import pandas as pd

from forecasting.forecast import forecast
from forecasting.history import product_histories
from forecasting.models import MovingAverage
from sources import DataSource

from .batching import SupplierOrder, batch_by_supplier
from .policy import Reorder, reorder
from .prices import price_alerts
from .settings import Settings
from .suppliers import supplier_performance

TOP_UP_DAYS = 3


@dataclass
class DailyPlan:
    day: date
    orders: list[SupplierOrder]
    price_alerts: pd.DataFrame
    names: dict[str, str]
    suppliers: dict[str, str]

    def to_dict(self) -> dict:
        def line(r: Reorder, top_up: bool) -> dict:
            return {
                "product_id": r.product_id,
                "name": self.names[r.product_id],
                "cases": r.cases,
                "units": r.units,
                "unit_cost": r.unit_cost,
                "value": round(r.value, 2),
                "urgent": r.urgent,
                "top_up": top_up,
                "reason": r.reason,
            }

        return {
            "day": self.day.isoformat(),
            "orders": [
                {
                    "supplier_id": o.supplier_id,
                    "supplier": self.suppliers[o.supplier_id],
                    "status": o.status,
                    "total": round(o.total, 2),
                    "min_order": o.min_order,
                    "lines": [line(r, False) for r in o.lines] + [line(r, True) for r in o.top_ups],
                }
                for o in self.orders
            ],
            "price_alerts": self.price_alerts.assign(
                name=self.price_alerts.product_id.map(self.names)
            ).to_dict("records"),
        }


def make_plan(source: DataSource, settings: Settings | None = None) -> DailyPlan:
    settings = settings or Settings()
    today = source.today()
    products = source.products().set_index("product_id")
    suppliers = source.suppliers().set_index("supplier_id")
    performance = supplier_performance(source.deliveries(), source.suppliers())
    stock = source.stock().set_index("product_id").on_hand
    open_orders = source.open_orders()
    forecasts = forecast(source, end=today)
    histories = product_histories(source, today)

    needed, soon = [], []
    forecast_ids = set(forecasts.product_id)
    for product_id, row in products.iterrows():
        if product_id not in forecast_ids:
            continue  # a new product without enough sales to plan from
        mine = open_orders[open_orders.product_id == product_id]
        args = dict(
            product_id=product_id,
            supplier_id=row.supplier_id,
            case_size=int(row.case_size),
            unit_cost=float(row.cost_price),
            today=today,
            on_hand=int(stock.get(product_id, 0)),
            arrivals=mine.groupby("expected_date").quantity.sum().to_dict(),
            forecast=forecasts[forecasts.product_id == product_id].set_index("date").forecast,
            usual=float(MovingAverage().fit(histories[product_id]).predict([today])[0]),
            safe_days=int(performance.loc[row.supplier_id, "safe_days"]),
            service_level=settings.service_level,
            extra_cover_days=settings.extra_cover_days,
            urgent_chance=settings.urgent_chance,
        )
        if order := reorder(**args):
            needed.append(order)
        elif order := reorder(**args, lookahead_days=TOP_UP_DAYS):
            soon.append(order)

    return DailyPlan(
        day=today,
        orders=batch_by_supplier(needed, soon, suppliers.min_order_naira.to_dict()),
        price_alerts=price_alerts(source.products(), source.competitor_prices()),
        names=products.name.to_dict(),
        suppliers=suppliers.name.to_dict(),
    )


def render(plan: DailyPlan) -> str:
    """The plan as plain text for the owner."""
    data = plan.to_dict()
    out = [f"Plan for {plan.day:%A %d %B %Y}", ""]
    if not data["orders"]:
        out.append("No orders needed today.")
    for order in data["orders"]:
        minimum = f"₦{order['min_order']:,.0f} minimum"
        status = {
            "order": "send today",
            "order_below_minimum": f"send today: urgent, below the {minimum}",
            "wait": f"wait: below the {minimum} and nothing urgent",
        }[order["status"]]
        out.append(f"{order['supplier']}: ₦{order['total']:,.0f} ({status})")
        for line in order["lines"]:
            flags = (" URGENT" if line["urgent"] else "") + (" (top-up)" if line["top_up"] else "")
            out.append(
                f"  {line['cases']:>3} × case of {line['name']}: ₦{line['value']:,.0f}{flags}"
            )
            out.append(f"        {line['reason']}")
        out.append("")
    if data["price_alerts"]:
        out.append("Prices to look at:")
        for alert in data["price_alerts"]:
            word = "dearer" if alert["alert"] == "dearer" else "cheaper"
            out.append(
                f"  {alert['name']}: ₦{alert['our_price']:,} vs ₦{alert['competitor_avg']:,.0f} "
                f"({abs(alert['gap']):.0%} {word} than competitors)"
            )
    return "\n".join(out)
