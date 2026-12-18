"""Reads the data center's CSV files. Never reads truth/: the agent can't see the answers."""

from datetime import date
from functools import cache
from pathlib import Path

import pandas as pd

from data_center.generate import DEFAULT_OUT

_DATE_COLUMNS = {
    "sales": ["date"],
    "stock": ["as_of"],
    "open_orders": ["order_date", "expected_date"],
    "deliveries": ["order_date", "expected_date", "delivered_date"],
    "competitor_prices": ["date"],
}


class DataCenterSource:
    def __init__(self, folder: Path = DEFAULT_OUT):
        self.folder = Path(folder)

    @cache  # noqa: B019 - one source per folder, kept for the life of the program
    def _read(self, name: str) -> pd.DataFrame:
        frame = pd.read_csv(self.folder / f"{name}.csv")
        for column in _DATE_COLUMNS.get(name, []):
            frame[column] = pd.to_datetime(frame[column]).dt.date
        return frame

    def today(self) -> date:
        return self._read("stock").as_of.max()

    def products(self) -> pd.DataFrame:
        return self._read("products").copy()

    def suppliers(self) -> pd.DataFrame:
        return self._read("suppliers").copy()

    def sales(self, start: date | None = None, end: date | None = None) -> pd.DataFrame:
        sales = self._read("sales")
        keep = pd.Series(True, index=sales.index)
        if start:
            keep &= sales.date >= start
        if end:
            keep &= sales.date <= end
        return sales[keep].reset_index(drop=True)

    def stock(self) -> pd.DataFrame:
        return self._read("stock").copy()

    def open_orders(self) -> pd.DataFrame:
        return self._read("open_orders").copy()

    def deliveries(self) -> pd.DataFrame:
        return self._read("deliveries").copy()

    def competitor_prices(self) -> pd.DataFrame:
        return self._read("competitor_prices").copy()
