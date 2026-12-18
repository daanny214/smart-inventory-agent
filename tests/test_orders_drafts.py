from datetime import date

import pandas as pd

from agent.batching import ORDER, WAIT, SupplierOrder
from agent.plan import DailyPlan
from agent.policy import Reorder
from orders.drafts import draft_orders

DAY = date(2026, 12, 17)


def line(product: str, supplier: str, cases: int, urgent=False) -> Reorder:
    return Reorder(product, supplier, cases, cases * 12, 400.0, 30.0, 10, 1.0, urgent)


def plan() -> DailyPlan:
    return DailyPlan(
        day=DAY,
        orders=[
            SupplierOrder("S3", 40_000, [line("D01", "S3", 30, urgent=True)], status=ORDER),
            SupplierOrder("S4", 60_000, [line("H01", "S4", 1)], status=WAIT),
        ],
        price_alerts=pd.DataFrame(columns=["product_id"]),
        names={"D01": "Coca-Cola 50cl", "H01": "Hypo Bleach 1L"},
        suppliers={"S3": "Ikeja Drinks Distributor", "S4": "Ola Household Supplies"},
    )


SUPPLIERS = pd.DataFrame({"supplier_id": ["S3", "S4"], "lead_time_days": [1, 4]})


def test_one_draft_per_supplier_sending_today():
    drafts = draft_orders(plan(), SUPPLIERS)
    assert [d.number for d in drafts] == ["PO-20261217-S3"]
    po = drafts[0]
    assert po.status == "draft"
    assert po.expected_date == date(2026, 12, 18)
    assert po.total == 30 * 12 * 400
    assert po.lines[0].case_size == 12
    assert po.lines[0].urgent
