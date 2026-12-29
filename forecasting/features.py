"""Calendar features the forecaster learns from.

These are public facts any Nigerian shopkeeper knows: when salaries land, when schools resume,
when Ramadan and Easter fall. They're flags (is it salary week?), not effects: how much each
one matters is what the model learns from the sales, product by product.
"""

from collections.abc import Iterable
from datetime import date, timedelta
from functools import lru_cache

import numpy as np
import pandas as pd

# Islamic dates are approximate: they depend on the moon sighting.
RAMADAN = {
    2025: (date(2025, 3, 1), date(2025, 3, 29)),
    2026: (date(2026, 2, 18), date(2026, 3, 19)),
    2027: (date(2027, 2, 8), date(2027, 3, 9)),
}
EIDS = {
    2025: (date(2025, 3, 30), date(2025, 6, 6)),
    2026: (date(2026, 3, 20), date(2026, 5, 27)),
    2027: (date(2027, 3, 10), date(2027, 5, 16)),
}
EASTER_SUNDAY = {2025: date(2025, 4, 20), 2026: date(2026, 4, 5), 2027: date(2027, 3, 28)}
SCHOOL_RESUMPTION = ((1, 5), (4, 27), (9, 14))
SCHOOL_RUSH_DAYS = 12

WEEKDAYS = ("tue", "wed", "thu", "fri", "sat", "sun")  # Monday is the baseline
FLAGS = (
    "payday",
    "mid_month",
    "december_build",
    "december_rush",
    "holiday_closed",
    "new_year_eve",
    "school_prep",
    "school_rush",
    "ramadan",
    "eid",
    "easter",
    "holy_week",
)
COLUMNS = WEEKDAYS + FLAGS


def _in_school_window(day: date, before: bool) -> bool:
    for month, start_day in SCHOOL_RESUMPTION:
        start = date(day.year, month, start_day)
        if before and start - timedelta(days=7) <= day < start:
            return True
        if not before and start <= day < start + timedelta(days=SCHOOL_RUSH_DAYS):
            return True
    return False


def _flags(day: date) -> dict[str, bool]:
    ramadan = RAMADAN.get(day.year)
    eids = EIDS.get(day.year, ())
    easter = EASTER_SUNDAY.get(day.year)
    good_friday = easter - timedelta(days=2) if easter else None
    return {
        "payday": day.day >= 25 or day.day <= 3,
        "mid_month": 15 <= day.day <= 22,
        "december_build": day.month == 12 and day.day <= 14,
        "december_rush": day.month == 12 and 15 <= day.day <= 24,
        "holiday_closed": (day.month, day.day) in ((12, 25), (12, 26), (1, 1)),
        "new_year_eve": day.month == 12 and day.day >= 27,
        "school_prep": _in_school_window(day, before=True),
        "school_rush": _in_school_window(day, before=False),
        "ramadan": bool(ramadan) and ramadan[0] <= day <= ramadan[1],
        "eid": any(eid - timedelta(days=1) <= day <= eid for eid in eids),
        "easter": bool(easter) and good_friday <= day <= easter + timedelta(days=1),
        "holy_week": bool(good_friday) and good_friday - timedelta(days=4) <= day < good_friday,
    }


@lru_cache(maxsize=4096)
def _row(day: date) -> tuple[float, ...]:
    """One date's features in COLUMNS order. A date's flags never change, so each is worked out
    once: the replay and the daily plan ask for the same dates thousands of times."""
    flags = _flags(day)
    weekdays = tuple(float(day.weekday() == i + 1) for i in range(len(WEEKDAYS)))
    return weekdays + tuple(float(flags[name]) for name in FLAGS)


def calendar_matrix(dates: Iterable[date]) -> np.ndarray:
    """The same values as calendar_features, as a plain array (rows = dates, COLUMNS order)."""
    dates = list(dates)
    return np.array([_row(day) for day in dates], dtype=float).reshape(len(dates), len(COLUMNS))


def calendar_features(dates: Iterable[date]) -> pd.DataFrame:
    """One row per date, one 0/1 column per weekday and calendar flag."""
    dates = list(dates)
    return pd.DataFrame(
        calendar_matrix(dates), index=pd.Index(dates, name="date"), columns=list(COLUMNS)
    )
