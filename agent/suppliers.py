"""How long suppliers really take, learned from past deliveries rather than their promises."""

import math

import pandas as pd

SAFE_QUANTILE = 0.9


def supplier_performance(deliveries: pd.DataFrame, suppliers: pd.DataFrame) -> pd.DataFrame:
    """One row per supplier, indexed by supplier_id:

    - promised_days: what they say
    - typical_days: the usual (median) time from order to delivery
    - safe_days: 9 times in 10 it arrives within this; the agent plans with this
    - on_time_rate: share delivered by the promised date
    - deliveries: how many past deliveries this is based on
    """
    taken = pd.DataFrame(
        {
            "supplier_id": deliveries.supplier_id,
            "days": [
                (d - o).days
                for d, o in zip(deliveries.delivered_date, deliveries.order_date, strict=True)
            ],
            "on_time": deliveries.delivered_date <= deliveries.expected_date,
        }
    )
    rows = []
    for supplier in suppliers.itertuples():
        mine = taken[taken.supplier_id == supplier.supplier_id]
        promised = int(supplier.lead_time_days)
        if mine.empty:  # no history yet: trust the promise, plus a day
            rows.append((supplier.supplier_id, promised, promised, promised + 1, None, 0))
            continue
        rows.append(
            (
                supplier.supplier_id,
                promised,
                int(mine.days.median()),
                max(promised, math.ceil(mine.days.quantile(SAFE_QUANTILE))),
                round(float(mine.on_time.mean()), 2),
                len(mine),
            )
        )
    columns = ["supplier_id", "promised_days", "typical_days", "safe_days", "on_time_rate"]
    return pd.DataFrame(rows, columns=[*columns, "deliveries"]).set_index("supplier_id")
