from datetime import date

import pytest

from data_center.generate import main
from forecasting.backtest import backtest, cutoffs, read_truth, score
from sources import DataCenterSource


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shop")
    main(["--end", "2026-10-31", "--days", "240", "--out", str(folder)])
    source = DataCenterSource(folder)
    days = cutoffs(source.today(), count=3)
    return backtest(source, read_truth(folder), days=days)


def test_cutoffs_leave_a_full_forecast_to_check():
    days = cutoffs(date(2026, 12, 17), count=3)
    assert days == [date(2026, 11, 5), date(2026, 11, 19), date(2026, 12, 3)]


def test_every_forecast_has_an_actual(results):
    assert not results.actual.isna().any()
    assert set(results.model) == {"moving_average", "calendar_poisson", "best_possible"}


def test_the_model_beats_the_rule_of_thumb_but_not_the_best_possible(results):
    wape = score(results).wape
    assert wape["best_possible"] < wape["calendar_poisson"] < wape["moving_average"]
