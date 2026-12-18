"""Turn a data source into one daily history per product, ready for a model."""

from datetime import date

import numpy as np
import pandas as pd

from sources import DataSource


def product_histories(source: DataSource, end: date | None = None) -> dict[str, pd.DataFrame]:
    """For each product: one row per day up to `end`, indexed by date, with

    - units_sold
    - sold_out: the shelf was empty at closing, so true demand was probably higher
    - log_price_ratio: log(our price / competitors' average); above 0 means we're dearer
    """
    sales = source.sales(end=end)
    competitors = source.competitor_prices()
    if end:
        competitors = competitors[competitors.date <= end]
    rivals = competitors.groupby(["product_id", "date"]).price.mean()

    histories = {}
    for product_id, rows in sales.groupby("product_id"):
        rows = rows.set_index("date").sort_index()
        rival = rivals.get(product_id, pd.Series(dtype=float))
        # Competitor prices are weekly: carry each one forward to the following days.
        rival = rival.reindex(rival.index.union(rows.index)).sort_index().ffill()
        rival = rival.reindex(rows.index).bfill()
        ratio = np.log(rows.unit_price / rival).fillna(0.0)
        histories[product_id] = pd.DataFrame(
            {
                "units_sold": rows.units_sold.astype(float),
                "sold_out": rows.sold_out.astype(bool),
                "log_price_ratio": ratio,
            }
        )
    return histories
