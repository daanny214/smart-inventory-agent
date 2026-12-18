"""Prices out of line with competitors: dearer loses customers, much cheaper leaves money behind."""

import pandas as pd

GAP = 0.08


def price_alerts(products: pd.DataFrame, competitor_prices: pd.DataFrame) -> pd.DataFrame:
    """Products priced more than 8% above or below the competitors' latest average.

    Columns: product_id, our_price, competitor_avg, gap (0.12 = 12% dearer), alert
    ("dearer" or "cheaper").
    """
    latest = competitor_prices[competitor_prices.date == competitor_prices.date.max()]
    rivals = latest.groupby("product_id").price.mean().rename("competitor_avg")
    prices = products.set_index("product_id").selling_price.rename("our_price").to_frame()
    prices = prices.join(rivals, how="inner")
    prices["gap"] = (prices.our_price / prices.competitor_avg - 1).round(3)
    prices["competitor_avg"] = prices.competitor_avg.round()
    alerts = prices[prices.gap.abs() > GAP].copy()
    alerts["alert"] = alerts.gap.map(lambda gap: "dearer" if gap > 0 else "cheaper")
    return alerts.reset_index().sort_values("gap", ascending=False, ignore_index=True)
