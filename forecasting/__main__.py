"""Today's stockout outlook: what runs out in the next two weeks.

python -m forecasting
"""

import argparse
from pathlib import Path

from data_center.generate import DEFAULT_OUT
from sources import DataCenterSource

from .forecast import forecast
from .stockout import stockout_outlook


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="What runs out in the next two weeks.")
    parser.add_argument("--data", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--all", action="store_true", help="show every product")
    args = parser.parse_args(argv)

    source = DataCenterSource(args.data)
    outlook = stockout_outlook(source.stock(), source.open_orders(), forecast(source))
    outlook = outlook.merge(source.products()[["product_id", "name"]], on="product_id")
    outlook = outlook.sort_values(["early_warning", "days_of_cover"], na_position="last")
    if not args.all:
        outlook = outlook[outlook.early_warning.notna()]

    columns = ["name", "on_hand", "on_order", "daily_forecast", "early_warning", "likely_out"]
    print(f"Stock outlook from {source.today()}, next 14 days\n")
    print(outlook[columns].to_string(index=False) if len(outlook) else "Nothing runs out.")


if __name__ == "__main__":
    main()
