from datetime import date

import pandas as pd
import pytest

from data_center.catalogue import PRODUCTS
from data_center.simulate import simulate

END = date(2026, 12, 17)


@pytest.fixture(scope="module")
def shop():
    return simulate(END, days=365, seed=7)


def test_same_seed_same_data(shop):
    again = simulate(END, days=365, seed=7)
    pd.testing.assert_frame_equal(shop.sales, again.sales)


def test_one_sales_row_per_product_per_day(shop):
    assert len(shop.sales) == 365 * len(PRODUCTS)
    assert shop.sales.date.min() == date(2025, 12, 18)
    assert shop.sales.date.max() == END


def test_never_sells_more_than_customers_wanted(shop):
    demand = shop.truth["demand"].demand
    assert (shop.sales.units_sold <= demand).all()
    assert (shop.stock.on_hand >= 0).all()


def test_the_shop_sometimes_runs_out(shop):
    # The owner's rule of thumb misses busy days: that's what the agent must fix.
    assert 0.02 < shop.sales.sold_out.mean() < 0.15


def test_suppliers_are_sometimes_late(shop):
    late = shop.deliveries.delivered_date > shop.deliveries.expected_date
    assert 0.05 < late.mean() < 0.4


def test_christmas_rush_shows_in_demand(shop):
    demand = shop.truth["demand"]
    coke = demand[demand.product_id == "D01"].set_index("date").demand
    rush = coke[date(2025, 12, 15) : date(2025, 12, 24)].mean()
    november = coke[date(2026, 11, 2) : date(2026, 11, 13)].mean()
    assert rush > 1.3 * november


def test_prices_rise_over_the_year(shop):
    rice = shop.sales[shop.sales.product_id == "S03"]
    assert rice.unit_price.iloc[-1] > rice.unit_price.iloc[0] * 1.15


def test_hidden_truth_is_kept_apart(shop):
    assert "base_daily" not in shop.products.columns
    assert "on_time_rate" not in shop.suppliers.columns
    assert set(shop.truth) == {"demand", "products", "suppliers"}
