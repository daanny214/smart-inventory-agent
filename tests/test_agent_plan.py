import json

import pytest

from agent.plan import make_plan, render
from data_center.generate import main
from sources import DataCenterSource


@pytest.fixture(scope="module")
def plan(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shop")
    main(["--end", "2026-12-17", "--days", "180", "--out", str(folder)])
    return make_plan(DataCenterSource(folder))


def test_plans_orders_by_supplier(plan):
    assert plan.orders
    for order in plan.orders:
        assert order.lines
        assert all(line.supplier_id == order.supplier_id for line in order.lines + order.top_ups)
        assert all(line.units % 1 == 0 and line.cases > 0 for line in order.lines)


def test_plan_is_json_ready_and_readable(plan):
    data = json.loads(json.dumps(plan.to_dict(), default=str))
    assert data["day"] == "2026-12-17"
    text = render(plan)
    assert text.startswith("Plan for Thursday 17 December 2026")
    assert "case of" in text
