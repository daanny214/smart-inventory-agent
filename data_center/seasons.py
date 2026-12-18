"""When Nigerians buy more or less: the patterns the forecaster has to find.

`factors()` returns each effect by name, so a day's demand can be explained, not just computed.
"""

from datetime import date, timedelta
from math import prod

from .catalogue import (
    BEVERAGES,
    COOKING,
    DRINKS,
    FESTIVE,
    NOODLES,
    RAMADAN,
    SCHOOL,
    SNACKS,
    STAPLES,
    TOILETRIES,
)

# Monday .. Sunday. Saturday is market day; Sunday mornings are church.
WEEKDAY = (1.0, 0.95, 1.0, 1.0, 1.15, 1.3, 0.8)

# Moveable dates. Islamic dates are approximate: they depend on the moon sighting.
RAMADAN_DATES = {
    2025: (date(2025, 3, 1), date(2025, 3, 29)),
    2026: (date(2026, 2, 18), date(2026, 3, 19)),
    2027: (date(2027, 2, 8), date(2027, 3, 9)),
}
EID_AL_FITR = {2025: date(2025, 3, 30), 2026: date(2026, 3, 20), 2027: date(2027, 3, 10)}
EID_AL_ADHA = {2025: date(2025, 6, 6), 2026: date(2026, 5, 27), 2027: date(2027, 5, 16)}
EASTER_SUNDAY = {2025: date(2025, 4, 20), 2026: date(2026, 4, 5), 2027: date(2027, 3, 28)}

# Term starts (month, day), roughly; schools vary by a week or so.
SCHOOL_RESUMPTION = ((1, 5), (4, 27), (9, 14))
SCHOOL_RUSH_DAYS = 12


def _payday(day: date) -> float:
    # Salaries land around the 25th; money runs low mid-month.
    if day.day >= 25 or day.day <= 3:
        return 1.2
    if 15 <= day.day <= 22:
        return 0.9
    return 1.0


def _december(day: date, category: str, tags: tuple[str, ...]) -> float:
    festive = FESTIVE in tags
    if day.month == 1 and day.day == 1:
        return 0.5  # New Year's Day: most people stay home
    if day.month != 12:
        return 1.0
    if day.day == 25:
        return 0.5  # Christmas Day: open half the day
    if day.day == 26:
        return 0.8
    if 15 <= day.day <= 24:
        return 1.7 if festive else (1.3 if category in (STAPLES, COOKING) else 1.15)
    if day.day >= 27:
        return 1.3 if festive else 1.1  # New Year's Eve shopping
    return 1.15 if festive else 1.05


def _school(day: date, category: str, tags: tuple[str, ...]) -> float:
    for month, start_day in SCHOOL_RESUMPTION:
        start = date(day.year, month, start_day)
        if start <= day < start + timedelta(days=SCHOOL_RUSH_DAYS):
            if SCHOOL in tags:
                return 3.0
            return {NOODLES: 1.3, SNACKS: 1.3, BEVERAGES: 1.2, TOILETRIES: 1.1}.get(category, 1.0)
        if start - timedelta(days=7) <= day < start and SCHOOL in tags:
            return 1.8  # parents buy the week before
    return 1.0


def _ramadan(day: date, category: str, tags: tuple[str, ...]) -> float:
    span = RAMADAN_DATES.get(day.year)
    if not span or not span[0] <= day <= span[1]:
        return 1.0
    if RAMADAN in tags:
        return 3.0
    return {BEVERAGES: 1.15, DRINKS: 1.1, SNACKS: 0.9}.get(category, 1.0)


def _eid(day: date, category: str, tags: tuple[str, ...]) -> float:
    for eid in (EID_AL_FITR.get(day.year), EID_AL_ADHA.get(day.year)):
        if eid and eid - timedelta(days=1) <= day <= eid:
            if FESTIVE in tags:
                return 1.5
            return {STAPLES: 1.3, COOKING: 1.3, DRINKS: 1.4}.get(category, 1.0)
    return 1.0


def _easter(day: date, category: str, tags: tuple[str, ...]) -> float:
    sunday = EASTER_SUNDAY.get(day.year)
    if not sunday:
        return 1.0
    good_friday, easter_monday = sunday - timedelta(days=2), sunday + timedelta(days=1)
    if good_friday <= day <= easter_monday:
        if FESTIVE in tags:
            return 1.4
        return 1.3 if category == DRINKS else 1.0
    if good_friday - timedelta(days=4) <= day < good_friday and FESTIVE in tags:
        return 1.15
    return 1.0


def factors(day: date, category: str, tags: tuple[str, ...] = ()) -> dict[str, float]:
    """Every effect on a product's demand that day, by name (1.0 = no effect)."""
    return {
        "weekday": WEEKDAY[day.weekday()],
        "payday": _payday(day),
        "december": _december(day, category, tags),
        "school": _school(day, category, tags),
        "ramadan": _ramadan(day, category, tags),
        "eid": _eid(day, category, tags),
        "easter": _easter(day, category, tags),
    }


def demand_multiplier(day: date, category: str, tags: tuple[str, ...] = ()) -> float:
    """How much more (or less) than an ordinary day this product sells, from the calendar."""
    return prod(factors(day, category, tags).values())
