from datetime import date

import pandas as pd

from agent.prices import price_alerts


def test_flags_prices_out_of_line_with_the_latest_competitor_prices():
    products = pd.DataFrame({"product_id": ["A", "B", "C"], "selling_price": [1200, 800, 1000]})
    competitors = pd.DataFrame(
        {
            "date": [date(2026, 12, 7)] * 3 + [date(2026, 12, 14)] * 3,
            "product_id": ["A", "B", "C"] * 2,
            "price": [5000, 5000, 5000, 1000, 1000, 1000],
        }
    )
    alerts = price_alerts(products, competitors)
    assert list(alerts.product_id) == ["A", "B"]
    assert list(alerts.alert) == ["dearer", "cheaper"]
    assert alerts.gap.iloc[0] == 0.2
