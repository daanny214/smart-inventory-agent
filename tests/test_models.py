from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from forecasting.models import CalendarPoisson, MovingAverage

START = date(2026, 1, 5)  # a Monday


def history(days: int, sales, sold_out=None) -> pd.DataFrame:
    dates = [START + timedelta(days=i) for i in range(days)]
    return pd.DataFrame(
        {
            "units_sold": [float(sales(d)) for d in dates],
            "sold_out": [bool(sold_out and sold_out(d)) for d in dates],
            "log_price_ratio": 0.0,
        },
        index=pd.Index(dates, name="date"),
    )


def test_moving_average_ignores_sold_out_days():
    h = history(28, lambda d: 2 if d.day % 2 else 10, sold_out=lambda d: d.day % 2)
    assert MovingAverage().fit(h).predict([date(2026, 3, 1)])[0] == 10


def test_poisson_learns_saturdays():
    rng = np.random.default_rng(0)
    h = history(180, lambda d: rng.poisson(20 if d.weekday() == 5 else 10))
    model = CalendarPoisson().fit(h)
    saturday, wednesday = date(2026, 7, 11), date(2026, 7, 8)
    sat, wed = model.predict([saturday, wednesday])
    assert sat / wed == pytest.approx(2, rel=0.15)
    assert wed == pytest.approx(10, rel=0.15)


def test_poisson_learns_that_dearer_sells_less():
    rng = np.random.default_rng(1)
    dates = [START + timedelta(days=i) for i in range(200)]
    ratio = rng.uniform(-0.2, 0.2, len(dates))
    h = pd.DataFrame(
        {
            "units_sold": rng.poisson(10 * np.exp(-1.5 * ratio)).astype(float),
            "sold_out": False,
            "log_price_ratio": ratio,
        },
        index=pd.Index(dates, name="date"),
    )
    model = CalendarPoisson().fit(h)
    day = [date(2026, 8, 5)]
    assert model.predict(day, 0.2)[0] < model.predict(day, -0.2)[0]


def test_poisson_falls_back_with_little_history():
    h = history(10, lambda d: 5)
    assert CalendarPoisson().fit(h).predict([date(2026, 2, 1)])[0] == 5
