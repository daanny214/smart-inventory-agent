from datetime import date, timedelta

import pandas as pd
import pytest

from agent.policy import demand_over, reorder

TODAY = date(2026, 12, 17)


def per_day(value: float, days: int = 14) -> pd.Series:
    return pd.Series([value] * days, index=[TODAY + timedelta(days=i + 1) for i in range(days)])


def decide(on_hand: int, daily: float = 10, arrivals=None, usual: float = 10, **kw):
    return reorder(
        "D01", "S3", 12, 380.0, TODAY, on_hand, arrivals or {}, per_day(daily), usual, 2, **kw
    )


def test_demand_past_the_forecast_keeps_the_last_pace():
    assert demand_over(per_day(10, 7), 10) == pytest.approx(100)


def test_plenty_of_stock_means_no_order():
    assert decide(on_hand=200) is None


def test_low_stock_orders_whole_cases_for_another_week():
    order = decide(on_hand=28)
    assert order.units % 12 == 0
    # Covers the 3 days until it could arrive plus a week (~100), less the 28 on hand.
    assert 84 <= order.units <= 108
    assert order.urgent is False
    assert order.value == order.units * 380.0


def test_almost_empty_is_urgent():
    assert decide(on_hand=5).urgent is True


def test_an_order_on_the_way_counts():
    assert decide(on_hand=20, arrivals={TODAY + timedelta(days=1): 120}) is None


def test_busy_days_are_explained():
    order = decide(on_hand=40, daily=16, usual=10)
    assert order.busy_factor == pytest.approx(1.6)
    assert "1.6× busier than usual" in order.reason


def test_lookahead_finds_orders_due_in_a_few_days():
    assert decide(on_hand=60) is None
    assert decide(on_hand=60, lookahead_days=3) is not None
