from datetime import date, timedelta

import pandas as pd

from agent.suppliers import supplier_performance

SUPPLIERS = pd.DataFrame({"supplier_id": ["S1", "S2"], "lead_time_days": [2, 3]})


def delivery(supplier: str, took: int, promised: int) -> dict:
    ordered = date(2026, 5, 1)
    return {
        "supplier_id": supplier,
        "order_date": ordered,
        "expected_date": ordered + timedelta(days=promised),
        "delivered_date": ordered + timedelta(days=took),
    }


def test_learns_how_late_a_supplier_really_is():
    deliveries = pd.DataFrame([delivery("S1", 2, 2)] * 7 + [delivery("S1", 5, 2)] * 3)
    perf = supplier_performance(deliveries, SUPPLIERS).loc["S1"]
    assert perf.typical_days == 2
    assert perf.safe_days == 5
    assert perf.on_time_rate == 0.7
    assert perf.deliveries == 10


def test_a_new_supplier_gets_its_promise_plus_a_day():
    perf = supplier_performance(pd.DataFrame([delivery("S1", 2, 2)]), SUPPLIERS).loc["S2"]
    assert perf.safe_days == 4
    assert perf.deliveries == 0
