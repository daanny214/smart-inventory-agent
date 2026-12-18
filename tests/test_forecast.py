from datetime import date, timedelta

import pandas as pd
import pytest

from data_center.generate import main
from forecasting.forecast import forecast
from forecasting.models import MovingAverage
from forecasting.stockout import stockout_outlook
from sources import DataCenterSource

TODAY = date(2026, 6, 30)


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shop")
    main(["--end", TODAY.isoformat(), "--days", "120", "--out", str(folder)])
    return DataCenterSource(folder)


def test_forecasts_every_product_for_the_next_two_weeks(source):
    result = forecast(source)
    assert len(result) == 14 * len(source.products())
    assert result.date.min() == TODAY + timedelta(days=1)
    assert (result.forecast >= 0).all()


def test_forecast_can_start_from_an_earlier_day(source):
    result = forecast(source, horizon=7, model=MovingAverage, end=date(2026, 6, 1))
    assert result.date.min() == date(2026, 6, 2)


def outlook(on_hand: int, per_day: float, arrivals: dict | None = None) -> pd.Series:
    days = [TODAY + timedelta(days=i) for i in range(1, 15)]
    forecasts = pd.DataFrame({"date": days, "product_id": "P", "forecast": per_day})
    stock = pd.DataFrame({"product_id": ["P"], "on_hand": [on_hand]})
    orders = pd.DataFrame(
        [
            {"product_id": "P", "expected_date": TODAY + timedelta(days=d), "quantity": q}
            for d, q in (arrivals or {}).items()
        ],
        columns=["product_id", "expected_date", "quantity"],
    )
    return stockout_outlook(stock, orders, forecasts).iloc[0]


def test_runs_out_when_demand_passes_stock():
    row = outlook(on_hand=50, per_day=10)
    assert row.days_of_cover == 5
    assert row.early_warning <= row.likely_out
    assert row.likely_out == TODAY + timedelta(days=5)


def test_an_order_on_the_way_pushes_the_date_back():
    row = outlook(on_hand=50, per_day=10, arrivals={3: 50})
    assert row.on_order == 50
    assert row.likely_out == TODAY + timedelta(days=10)
    assert outlook(on_hand=50, per_day=10, arrivals={3: 200}).likely_out is None


def test_plenty_of_stock_never_runs_out():
    row = outlook(on_hand=1000, per_day=10)
    assert row.likely_out is None and row.early_warning is None
