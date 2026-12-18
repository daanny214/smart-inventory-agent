from datetime import date

import pytest

from data_center.generate import main
from forecasting.history import product_histories
from sources import DataCenterSource


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shop")
    main(["--end", "2026-06-30", "--days", "60", "--out", str(folder)])
    return DataCenterSource(folder)


def test_one_daily_history_per_product(source):
    histories = product_histories(source)
    assert set(histories) == set(source.products().product_id)
    indomie = histories["N01"]
    assert len(indomie) == 60
    assert list(indomie.columns) == ["units_sold", "sold_out", "log_price_ratio"]
    assert not indomie.log_price_ratio.isna().any()


def test_history_stops_at_end(source):
    histories = product_histories(source, end=date(2026, 6, 15))
    assert histories["N01"].index.max() == date(2026, 6, 15)
