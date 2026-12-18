from datetime import date

from data_center.catalogue import DRINKS, FESTIVE, RAMADAN, SCHOOL, SNACKS, STATIONERY, TOILETRIES
from data_center.seasons import demand_multiplier, factors

# 2026-11-11 is an ordinary Wednesday: no paydays, holidays or school rush.
ORDINARY = date(2026, 11, 11)


def test_an_ordinary_day_has_no_effects():
    assert demand_multiplier(ORDINARY, TOILETRIES) == 1.0


def test_saturday_beats_sunday():
    assert (
        factors(date(2026, 11, 14), DRINKS)["weekday"]
        > factors(date(2026, 11, 15), DRINKS)["weekday"]
    )


def test_salary_week_lifts_and_mid_month_dips():
    assert factors(date(2026, 11, 27), DRINKS)["payday"] > 1
    assert factors(date(2026, 11, 18), DRINKS)["payday"] < 1


def test_christmas_rush_hits_festive_products_hardest():
    rush = date(2026, 12, 20)
    assert factors(rush, DRINKS, (FESTIVE,))["december"] > factors(rush, TOILETRIES)["december"] > 1
    assert factors(date(2026, 12, 25), DRINKS, (FESTIVE,))["december"] < 1


def test_school_resumption_sells_stationery():
    assert factors(date(2026, 9, 15), STATIONERY, (SCHOOL,))["school"] == 3.0
    assert factors(date(2026, 9, 10), STATIONERY, (SCHOOL,))["school"] > 1  # the week before
    assert factors(date(2026, 10, 15), STATIONERY, (SCHOOL,))["school"] == 1.0


def test_ramadan_sells_dates():
    assert factors(date(2026, 3, 1), SNACKS, (RAMADAN,))["ramadan"] == 3.0
    assert factors(date(2026, 5, 1), SNACKS, (RAMADAN,))["ramadan"] == 1.0


def test_eid_and_easter_lift_festive_products():
    assert factors(date(2026, 3, 20), DRINKS, (FESTIVE,))["eid"] > 1
    assert factors(date(2026, 4, 3), DRINKS, (FESTIVE,))["easter"] > 1


def test_unknown_years_have_no_moveable_feasts():
    assert factors(date(2030, 3, 1), SNACKS, (RAMADAN,))["ramadan"] == 1.0
