from datetime import date

from forecasting.features import COLUMNS, calendar_features


def flags(day: date) -> set[str]:
    row = calendar_features([day]).iloc[0]
    return {name for name in COLUMNS if row[name] == 1}


def test_one_row_per_date_and_all_columns():
    days = [date(2026, 11, 9), date(2026, 11, 10)]
    frame = calendar_features(days)
    assert list(frame.index) == days
    assert list(frame.columns) == list(COLUMNS)


def test_an_ordinary_monday_has_no_flags():
    assert flags(date(2026, 11, 9)) == set()


def test_salary_week_and_weekday():
    assert flags(date(2026, 11, 28)) == {"sat", "payday"}


def test_december():
    assert "december_rush" in flags(date(2026, 12, 20))
    assert "holiday_closed" in flags(date(2026, 12, 25))
    assert "new_year_eve" in flags(date(2026, 12, 30))


def test_school_ramadan_eid_easter():
    assert "school_prep" in flags(date(2026, 9, 10))
    assert "school_rush" in flags(date(2026, 9, 15))
    assert "ramadan" in flags(date(2026, 3, 1))
    assert "eid" in flags(date(2026, 5, 27))
    assert "easter" in flags(date(2026, 4, 3))
    assert "holy_week" in flags(date(2026, 3, 31))
