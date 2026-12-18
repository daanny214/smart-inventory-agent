from datetime import date

import pytest

from sources import DataCenterSource
from sources.shop_db import SaleError, ShopDB

TODAY = date(2027, 3, 1)


@pytest.fixture
def db(tmp_path):
    return ShopDB(tmp_path / "shop.db", seed=DataCenterSource(), now=lambda: TODAY)


def test_the_sample_history_is_moved_to_end_yesterday(db):
    sales = db.sales()
    assert sales.date.max() == date(2027, 2, 28)
    assert db.today() == TODAY and len(db.products()) == len(DataCenterSource().products())


def test_a_sale_comes_off_the_shelf_and_shows_tomorrow(db, tmp_path):
    before = int(db.stock().set_index("product_id").on_hand["N01"])
    receipt = db.sell([{"product_id": "N01", "quantity": 2}], "Ada", "cash")
    assert receipt["total"] == 2 * float(db.products().set_index("product_id").selling_price["N01"])
    assert int(db.stock().set_index("product_id").on_hand["N01"]) == before - 2
    assert db.takings(TODAY)["sales"] == 1
    assert TODAY not in set(db.sales().date)  # today isn't over yet

    tomorrow = ShopDB(tmp_path / "shop.db", now=lambda: date(2027, 3, 2))
    today_row = tomorrow.sales(start=TODAY)
    assert int(today_row.set_index("product_id").units_sold["N01"]) == 2
    assert int(today_row.set_index("product_id").units_sold["N02"]) == 0


def test_a_sale_is_all_or_nothing(db):
    before = db.stock().set_index("product_id").on_hand.to_dict()
    with pytest.raises(SaleError):
        db.sell(
            [{"product_id": "N01", "quantity": 1}, {"product_id": "N02", "quantity": 10**6}],
            "",
            "cash",
        )
    assert db.stock().set_index("product_id").on_hand.to_dict() == before
    with pytest.raises(SaleError):
        db.sell([{"product_id": "N01", "quantity": 1}], "", "bitcoin")


def test_sent_orders_are_on_the_way_until_received(db):
    before = int(db.stock().set_index("product_id").on_hand["N01"])
    db.order_sent(
        "PO-1",
        TODAY,
        date(2027, 3, 3),
        "S1",
        [{"product_id": "N01", "units": 40, "unit_cost": 300}],
    )
    assert "PO-1" in set(db.open_orders().order_ref)
    db.receive("PO-1")
    assert "PO-1" not in set(db.open_orders().order_ref)
    assert int(db.stock().set_index("product_id").on_hand["N01"]) == before + 40
    assert db.deliveries().delivered_date.max() == TODAY
