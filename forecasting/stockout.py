"""When will each product run out?

Stock today, plus orders due in, minus forecast demand, day by day. Demand is uncertain, so
this gives a chance of running out each day rather than a single guess: the agent can act early
on a product with a 20% chance of running out this week.
"""

from datetime import date

import pandas as pd

LIKELY = 0.5
EARLY_WARNING = 0.2


def _first_day(chances: pd.Series, threshold: float) -> date | None:
    over = chances[chances >= threshold]
    return over.index[0] if len(over) else None


def stockout_outlook(
    stock: pd.DataFrame, open_orders: pd.DataFrame, forecasts: pd.DataFrame
) -> pd.DataFrame:
    """One row per product:

    - on_hand, on_order: units on the shelf, and ordered but not delivered
    - daily_forecast: average expected demand per day over the forecast
    - days_of_cover: how long today's shelf lasts at that rate
    - early_warning: first day with at least a 20% chance the shelf is empty by closing
    - likely_out: first day with at least a 50% chance
    Dates are empty (None) when it lasts past the forecast.

    Orders are assumed to arrive on their expected date, before the shop opens.
    """
    # Loaded on first use: scipy.stats is slow to import and most commands never need it.
    from scipy.stats import poisson

    rows = []
    for product_id, days in forecasts.groupby("product_id"):
        days = days.set_index("date").sort_index()
        on_hand = int(stock.loc[stock.product_id == product_id, "on_hand"].sum())
        orders = open_orders[open_orders.product_id == product_id]
        arrivals = orders.groupby("expected_date").quantity.sum()

        available = pd.Series(
            [on_hand + arrivals[arrivals.index <= d].sum() for d in days.index], index=days.index
        )
        demand_so_far = days.forecast.cumsum()
        # Empty by closing on day d means customers wanted at least everything available.
        chances = pd.Series(poisson.sf(available - 1, demand_so_far), index=days.index)

        daily = float(days.forecast.mean())
        rows.append(
            {
                "product_id": product_id,
                "on_hand": on_hand,
                "on_order": int(orders.quantity.sum()),
                "daily_forecast": round(daily, 2),
                "days_of_cover": round(on_hand / daily, 1) if daily > 0 else None,
                "early_warning": _first_day(chances, EARLY_WARNING),
                "likely_out": _first_day(chances, LIKELY),
            }
        )
    return pd.DataFrame(rows)
