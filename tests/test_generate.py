from datetime import date

import pandas as pd

from data_center.generate import main


def test_writes_every_file(tmp_path):
    main(["--end", "2026-06-30", "--days", "30", "--out", str(tmp_path)])

    names = {p.name for p in tmp_path.glob("*.csv")}
    assert names == {
        "products.csv",
        "suppliers.csv",
        "sales.csv",
        "deliveries.csv",
        "open_orders.csv",
        "stock.csv",
        "competitor_prices.csv",
    }
    assert {p.name for p in (tmp_path / "truth").glob("*.csv")} == {
        "demand.csv",
        "products.csv",
        "suppliers.csv",
    }
    sales = pd.read_csv(tmp_path / "sales.csv", parse_dates=["date"])
    assert sales.date.max().date() == date(2026, 6, 30)
