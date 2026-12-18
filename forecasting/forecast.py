"""Forecast every product in a shop."""

from collections.abc import Callable
from datetime import date, timedelta

import pandas as pd

from sources import DataSource

from .history import product_histories
from .models import CalendarPoisson, Model

HORIZON_DAYS = 14


# Fewer days of sales than this and a product isn't forecast (it was only just added).
MIN_HISTORY_DAYS = 14


def forecast(
    source: DataSource,
    horizon: int = HORIZON_DAYS,
    model: Callable[[], Model] = CalendarPoisson,
    end: date | None = None,
) -> pd.DataFrame:
    """Expected demand per product per day for the `horizon` days after `end` (default: today).

    Columns: date, product_id, forecast. Prices are assumed to stay where they are.
    """
    end = end or source.today()
    days = [end + timedelta(days=i) for i in range(1, horizon + 1)]
    rows = []
    for product_id, history in product_histories(source, end).items():
        if len(history) < MIN_HISTORY_DAYS:
            continue  # a new product: too little to learn from yet
        fitted = model().fit(history)
        current_ratio = float(history.log_price_ratio.iloc[-1])
        for day, value in zip(days, fitted.predict(days, current_ratio), strict=True):
            rows.append((day, product_id, float(value)))
    return pd.DataFrame(rows, columns=["date", "product_id", "forecast"])
