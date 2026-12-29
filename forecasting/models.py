"""Forecasting models. Each one learns from a product's daily history and predicts the average
number of units customers will want on each future day.

Days the product sold out are left out of training: sales that day only show what was on the
shelf, not what customers wanted.
"""

from datetime import date
from typing import Protocol

import numpy as np
import pandas as pd

from .features import calendar_matrix


class Model(Protocol):
    name: str

    def fit(self, history: pd.DataFrame) -> "Model": ...

    def predict(self, dates: list[date], log_price_ratio: float = 0.0) -> np.ndarray: ...


def _in_stock(history: pd.DataFrame) -> pd.DataFrame:
    return history[~history.sold_out]


class MovingAverage:
    """The shopkeeper's rule of thumb: average sales over the last few weeks, every day the same."""

    name = "moving_average"

    def __init__(self, days: int = 28):
        self.days = days
        self._level = 0.0

    def fit(self, history: pd.DataFrame) -> "MovingAverage":
        recent = _in_stock(history).tail(self.days)
        self._level = float(recent.units_sold.mean()) if len(recent) else 0.0
        return self

    def predict(self, dates: list[date], log_price_ratio: float = 0.0) -> np.ndarray:
        return np.full(len(dates), self._level)


class CalendarPoisson:
    """Poisson regression on the calendar (weekday, salary week, December, school, Ramadan…),
    our price against competitors, and a slow trend.

    It learns how much each calendar event matters for this product. A light ridge penalty keeps
    rare events (seen only once or twice in a year) from being over-learned.
    """

    name = "calendar_poisson"
    MIN_DAYS = 28

    def __init__(self, penalty: float = 0.01):
        self.penalty = penalty
        self._params: np.ndarray | None = None
        self._origin: date | None = None
        self._last_day: date | None = None
        self._fallback = MovingAverage()

    def _design(self, dates: list[date], log_price_ratio) -> np.ndarray:
        """Columns: const, the calendar features, trend, log price ratio. Built as an array, not a
        DataFrame: it's made for every product on every forecast."""
        n = len(dates)
        # The trend stops at the last day we've seen: it shouldn't run away into the future.
        trend = [(min(d, self._last_day) - self._origin).days / 365 for d in dates]
        return np.column_stack(
            [
                np.ones(n),
                calendar_matrix(dates),
                np.asarray(trend, dtype=float),
                np.broadcast_to(np.asarray(log_price_ratio, dtype=float), (n,)),
            ]
        )

    def fit(
        self, history: pd.DataFrame, start_params: np.ndarray | None = None
    ) -> "CalendarPoisson":
        """start_params: last fit's answer, to start the search from (a weekly refit on one more
        week of sales lands close to it, so it converges in fewer steps)."""
        self._fallback.fit(history)
        train = _in_stock(history)
        if len(train) < self.MIN_DAYS or train.units_sold.sum() == 0:
            self._params = None
            return self
        self._origin, self._last_day = train.index.min(), train.index.max()
        x = self._design(list(train.index), train.log_price_ratio.to_numpy())
        penalty = np.full(x.shape[1], self.penalty)
        penalty[0] = 0.0  # don't shrink the overall level
        # Loaded here, not at the top: statsmodels takes most of a second to import, and commands
        # like `python -m orders list` never fit a model.
        import statsmodels.api as sm

        result = sm.GLM(train.units_sold.to_numpy(), x, family=sm.families.Poisson())
        start = (
            start_params if start_params is not None and len(start_params) == x.shape[1] else None
        )
        self._params = result.fit_regularized(alpha=penalty, L1_wt=0.0, start_params=start).params
        return self

    @property
    def params(self) -> np.ndarray | None:
        """The fitted coefficients, or None when it fell back to the moving average."""
        return self._params

    def predict(self, dates: list[date], log_price_ratio: float = 0.0) -> np.ndarray:
        if self._params is None:
            return self._fallback.predict(dates)
        return np.exp(self._design(dates, log_price_ratio) @ self._params)
