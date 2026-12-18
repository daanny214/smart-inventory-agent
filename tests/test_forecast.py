from datetime import date, timedelta

import pytest

from data_center.generate import main
from forecasting.forecast import forecast
from forecasting.models import MovingAverage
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

