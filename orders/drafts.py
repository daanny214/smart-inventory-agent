"""Turn the morning plan into one purchase order per supplier."""

from dataclasses import dataclass, field
from datetime import date, timedelta

import pandas as pd

from agent.batching import WAIT
from agent.plan import DailyPlan

DRAFT = "draft"


@dataclass
class OrderLine:
    product_id: str
    name: str
    cases: int
    case_size: int
    units: int
    unit_cost: float
    value: float
    urgent: bool
    top_up: bool
    reason: str


@dataclass
class PurchaseOrder:
    number: str
    day: date
    supplier_id: str
    supplier: str
    expected_date: date
    lines: list[OrderLine]
    below_minimum: bool = False
    status: str = DRAFT
    message: str | None = None
    message_source: str | None = None
    history: list[dict] = field(default_factory=list)

    @property
    def total(self) -> float:
        return round(sum(line.value for line in self.lines), 2)


def draft_orders(plan: DailyPlan, suppliers: pd.DataFrame) -> list[PurchaseOrder]:
    """Orders the plan says to send today. Suppliers it says to wait for are left out."""
    lead = suppliers.set_index("supplier_id").lead_time_days.to_dict()
    drafts = []
    for order in plan.to_dict()["orders"]:
        if order["status"] == WAIT:
            continue
        lines = [
            OrderLine(
                product_id=line["product_id"],
                name=line["name"],
                cases=line["cases"],
                case_size=line["units"] // line["cases"],
                units=line["units"],
                unit_cost=line["unit_cost"],
                value=line["value"],
                urgent=line["urgent"],
                top_up=line["top_up"],
                reason=line["reason"],
            )
            for line in order["lines"]
        ]
        drafts.append(
            PurchaseOrder(
                number=f"PO-{plan.day:%Y%m%d}-{order['supplier_id']}",
                day=plan.day,
                supplier_id=order["supplier_id"],
                supplier=order["supplier"],
                expected_date=plan.day + timedelta(days=int(lead[order["supplier_id"]])),
                lines=lines,
                below_minimum=order["status"] != "order",
            )
        )
    return drafts
