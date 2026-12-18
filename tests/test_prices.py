from datetime import date

import numpy as np
import pytest

from data_center.catalogue import PRODUCTS
from data_center.competitors import COMPETITORS, weekly_prices
from data_center.prices import COST_REFERENCE, cost_on, inflation_index, shop_price


def test_inflation_starts_at_one_and_rises():
    assert inflation_index(COST_REFERENCE) == pytest.approx(1.0)
    assert inflation_index(date(2026, 6, 1)) > inflation_index(date(2026, 3, 1)) > 1


def test_fuel_shock_jumps_prices_overnight():
    before, after = inflation_index(date(2026, 3, 8)), inflation_index(date(2026, 3, 9))
    assert after / before > 1.03


def test_cost_drifts_with_extra_inflation():
    assert cost_on(1000, date(2026, 12, 1), 0.01) > cost_on(1000, date(2026, 12, 1))


@pytest.mark.parametrize(("amount", "price"), [(312, 320), (500, 500), (1730, 1750), (9810, 9900)])
def test_shop_prices_round_up(amount, price):
    assert shop_price(amount) == price


def test_competitors_price_near_the_fair_price():
    rng = np.random.default_rng(1)
    product = PRODUCTS[0]
    prices = weekly_prices(product, product.unit_cost, rng)
    fair = product.unit_cost * product.markup
    assert set(prices) == {c for c, _ in COMPETITORS}
    assert all(0.75 * fair < p < 1.3 * fair for p in prices.values())
