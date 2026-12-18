"""The one interface the agent reads shop data through."""

from datetime import date
from typing import Protocol

import pandas as pd


class DataSource(Protocol):
    """Everything a shop owner knows. Dates are `datetime.date`; money is naira."""

    def today(self) -> date:
        """The last day with data: the agent plans from here."""
        ...

    def products(self) -> pd.DataFrame:
        """product_id, name, category, unit, case_size, supplier_id, cost_price, selling_price"""
        ...

    def suppliers(self) -> pd.DataFrame:
        """supplier_id, name, area, lead_time_days, min_order_naira"""
        ...

    def sales(self, start: date | None = None, end: date | None = None) -> pd.DataFrame:
        """date, product_id, units_sold, unit_price, sold_out (one row per product per day)"""
        ...

    def stock(self) -> pd.DataFrame:
        """product_id, on_hand, as_of"""
        ...

    def open_orders(self) -> pd.DataFrame:
        """Ordered but not delivered: order_date, expected_date, product_id, supplier_id,
        quantity, unit_cost"""
        ...

    def deliveries(self) -> pd.DataFrame:
        """Past orders: the open_orders columns plus delivered_date"""
        ...

    def competitor_prices(self) -> pd.DataFrame:
        """date, product_id, competitor, price (weekly)"""
        ...
