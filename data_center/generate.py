"""Write the shop's data to CSV files.

    python -m data_center.generate                  # a year up to 2026-12-17, seed 7
    python -m data_center.generate --end 2027-01-31 --days 730 --seed 3

Files in truth/ are the hidden answers (real demand, supplier reliability). The agent never
reads them; they're only for scoring forecasts and decisions.
"""

import argparse
from datetime import date
from pathlib import Path

from .simulate import ShopData, simulate

DEFAULT_OUT = Path(__file__).parent / "data"
DEFAULT_END = date(2026, 12, 17)


def write(shop: ShopData, out: Path) -> None:
    (out / "truth").mkdir(parents=True, exist_ok=True)
    for name in (
        "products",
        "suppliers",
        "sales",
        "deliveries",
        "open_orders",
        "stock",
        "competitor_prices",
    ):
        getattr(shop, name).to_csv(out / f"{name}.csv", index=False)
    for name, frame in shop.truth.items():
        frame.to_csv(out / "truth" / f"{name}.csv", index=False)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate a year of shop data.")
    parser.add_argument("--end", type=date.fromisoformat, default=DEFAULT_END)
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    shop = simulate(args.end, args.days, args.seed)
    write(shop, args.out)
    sold_out = shop.sales.sold_out.mean()
    print(
        f"{len(shop.products)} products, {args.days} days to {args.end}: "
        f"{len(shop.sales):,} sales rows, {len(shop.deliveries):,} deliveries, "
        f"sold out {sold_out:.1%} of product-days → {args.out}"
    )


if __name__ == "__main__":
    main()
