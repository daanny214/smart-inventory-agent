from datetime import date

import pytest

from data_center.generate import main
from sources import DataCenterSource, DataSource


@pytest.fixture(scope="module")
def source(tmp_path_factory) -> DataSource:
    folder = tmp_path_factory.mktemp("shop")
    main(["--end", "2026-06-30", "--days", "60", "--out", str(folder)])
    return DataCenterSource(folder)


def test_today_is_the_last_day_of_data(source):
    assert source.today() == date(2026, 6, 30)


def test_sales_filter_by_date(source):
    june = source.sales(start=date(2026, 6, 1), end=date(2026, 6, 30))
    assert june.date.min() == date(2026, 6, 1)
    assert june.date.max() == date(2026, 6, 30)
    assert isinstance(june.date.iloc[0], date)


def test_every_product_has_stock_and_a_supplier(source):
    products = source.products()
    assert set(source.stock().product_id) == set(products.product_id)
    assert set(products.supplier_id) <= set(source.suppliers().supplier_id)


def test_callers_cannot_change_the_cached_data(source):
    products = source.products()
    products.loc[0, "name"] = "changed"
    assert source.products().loc[0, "name"] != "changed"


def test_reads_the_committed_data_by_default():
    assert DataCenterSource().today() == date(2026, 12, 17)
