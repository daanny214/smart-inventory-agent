"""The shop's own records in SQLite: products, stock, sales at the till and deliveries.

On first use it is filled from the data center's sample history, moved in time so the history
ends yesterday. From then on every sale, new product and delivery is written here, and the
agent plans from it like from any other source.
"""

import sqlite3
import threading
import uuid
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from .base import DataSource

PAYMENTS = ("cash", "transfer", "card")

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id TEXT PRIMARY KEY, name TEXT NOT NULL, area TEXT NOT NULL,
    lead_time_days INTEGER NOT NULL, min_order_naira REAL NOT NULL);
CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, unit TEXT NOT NULL,
    case_size INTEGER NOT NULL, supplier_id TEXT NOT NULL REFERENCES suppliers,
    cost_price REAL NOT NULL, selling_price REAL NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS stock (
    product_id TEXT PRIMARY KEY REFERENCES products, on_hand INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS history (
    date TEXT NOT NULL, product_id TEXT NOT NULL, units_sold INTEGER NOT NULL,
    unit_price REAL NOT NULL, sold_out INTEGER NOT NULL, PRIMARY KEY (date, product_id));
CREATE TABLE IF NOT EXISTS sellouts (
    day TEXT NOT NULL, product_id TEXT NOT NULL, PRIMARY KEY (day, product_id));
CREATE TABLE IF NOT EXISTS open_orders (
    order_ref TEXT, order_date TEXT NOT NULL, expected_date TEXT NOT NULL,
    product_id TEXT NOT NULL, supplier_id TEXT NOT NULL, quantity INTEGER NOT NULL,
    unit_cost REAL NOT NULL);
CREATE TABLE IF NOT EXISTS deliveries (
    order_ref TEXT, order_date TEXT NOT NULL, expected_date TEXT NOT NULL,
    product_id TEXT NOT NULL, supplier_id TEXT NOT NULL, quantity INTEGER NOT NULL,
    unit_cost REAL NOT NULL, delivered_date TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS competitor_prices (
    date TEXT NOT NULL, product_id TEXT NOT NULL, competitor TEXT NOT NULL, price REAL NOT NULL);
CREATE TABLE IF NOT EXISTS receipts (
    id TEXT PRIMARY KEY, at TEXT NOT NULL, day TEXT NOT NULL, cashier TEXT NOT NULL,
    payment TEXT NOT NULL, total REAL NOT NULL);
CREATE TABLE IF NOT EXISTS receipt_lines (
    receipt_id TEXT NOT NULL REFERENCES receipts, product_id TEXT NOT NULL, name TEXT NOT NULL,
    quantity INTEGER NOT NULL, unit_price REAL NOT NULL);
CREATE INDEX IF NOT EXISTS receipts_day ON receipts (day);
"""

_DATES = {
    "history": ["date"],
    "open_orders": ["order_date", "expected_date"],
    "deliveries": ["order_date", "expected_date", "delivered_date"],
    "competitor_prices": ["date"],
}


class SaleError(ValueError):
    pass


def _iso(d: date) -> str:
    return d.isoformat()


class ShopDB:
    """A DataSource the shop writes to. `now` is replaceable so tests can fix the date."""

    def __init__(
        self, path: Path, seed: DataSource | None = None, now: Callable[[], date] = date.today
    ):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.now = now
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)
        if seed is not None and self._meta("live_start") is None:
            self._seed(seed)

    # ---- setup -------------------------------------------------------------------------------

    def _meta(self, key: str) -> str | None:
        row = self.db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def _seed(self, source: DataSource) -> None:
        """Copy the sample shop, moved so its last day is yesterday."""
        shift = timedelta(days=(self.now() - timedelta(days=1) - source.today()).days)
        start = source.sales().date.min() + shift

        def moved(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
            frame = frame.copy()
            for column in columns:
                frame[column] = frame[column].map(lambda d: _iso(d + shift))
            return frame

        with self.lock, self.db:
            source.suppliers().to_sql("suppliers", self.db, if_exists="append", index=False)
            products = source.products().assign(created=_iso(start))
            products.to_sql("products", self.db, if_exists="append", index=False)
            source.stock()[["product_id", "on_hand"]].to_sql(
                "stock", self.db, if_exists="append", index=False
            )
            moved(source.sales(), ["date"]).to_sql(
                "history", self.db, if_exists="append", index=False
            )
            for name in ("open_orders", "deliveries", "competitor_prices"):
                moved(getattr(source, name)(), _DATES[name]).to_sql(
                    name, self.db, if_exists="append", index=False
                )
            live_start = source.today() + shift + timedelta(days=1)
            self.db.execute("INSERT INTO meta VALUES ('live_start', ?)", (_iso(live_start),))

    def _frame(self, sql: str, params: tuple = (), dates: list[str] = ()) -> pd.DataFrame:
        with self.lock:
            frame = pd.read_sql_query(sql, self.db, params=params)
        for column in dates:
            frame[column] = pd.to_datetime(frame[column]).dt.date
        return frame

    # ---- DataSource --------------------------------------------------------------------------

    def today(self) -> date:
        return self.now()

    def products(self) -> pd.DataFrame:
        return self._frame(
            "SELECT product_id, name, category, unit, case_size, supplier_id, cost_price, "
            "selling_price FROM products ORDER BY product_id"
        )

    def suppliers(self) -> pd.DataFrame:
        return self._frame("SELECT * FROM suppliers ORDER BY supplier_id")

    def sales(self, start: date | None = None, end: date | None = None) -> pd.DataFrame:
        """One row per product per finished day. Today is still going, so it isn't included:
        the till's takings so far are in `takings()`."""
        last = self.today() - timedelta(days=1)
        end = min(end, last) if end else last
        history = self._frame(
            "SELECT * FROM history WHERE date >= ? AND date <= ?",
            (_iso(start or date.min), _iso(end)),
            ["date"],
        )
        history["sold_out"] = history.sold_out.astype(bool)
        live_start = date.fromisoformat(self._meta("live_start") or _iso(self.today()))
        first = max(live_start, start) if start else live_start
        if first > end:
            return history.sort_values(["date", "product_id"]).reset_index(drop=True)

        products = self._frame(
            "SELECT product_id, selling_price, created FROM products", (), ["created"]
        )
        sold = self._frame(
            "SELECT r.day AS date, l.product_id, SUM(l.quantity) AS units_sold, "
            "SUM(l.quantity * l.unit_price) / SUM(l.quantity) AS unit_price "
            "FROM receipt_lines l JOIN receipts r ON r.id = l.receipt_id "
            "WHERE r.day >= ? AND r.day <= ? GROUP BY r.day, l.product_id",
            (_iso(first), _iso(end)),
            ["date"],
        ).set_index(["date", "product_id"])
        empty = {
            (row.day, row.product_id)
            for row in self._frame("SELECT day, product_id FROM sellouts", (), ["day"]).itertuples()
        }
        rows = []
        day = first
        while day <= end:
            for p in products.itertuples():
                if p.created > day:
                    continue
                key = (day, p.product_id)
                units, price = (
                    (sold.loc[key].units_sold, sold.loc[key].unit_price)
                    if key in sold.index
                    else (0, p.selling_price)
                )
                rows.append((day, p.product_id, int(units), float(price), key in empty))
            day += timedelta(days=1)
        live = pd.DataFrame(
            rows, columns=["date", "product_id", "units_sold", "unit_price", "sold_out"]
        )
        frames = [f for f in (history, live) if len(f)]
        out = pd.concat(frames) if frames else history
        return out.sort_values(["date", "product_id"]).reset_index(drop=True)

    def stock(self) -> pd.DataFrame:
        frame = self._frame("SELECT product_id, on_hand FROM stock ORDER BY product_id")
        return frame.assign(as_of=self.today())

    def open_orders(self) -> pd.DataFrame:
        return self._frame(
            "SELECT order_date, expected_date, product_id, supplier_id, quantity, unit_cost, "
            "order_ref FROM open_orders",
            (),
            _DATES["open_orders"],
        )

    def deliveries(self) -> pd.DataFrame:
        return self._frame(
            "SELECT order_date, expected_date, product_id, supplier_id, quantity, unit_cost, "
            "delivered_date FROM deliveries",
            (),
            _DATES["deliveries"],
        )

    def competitor_prices(self) -> pd.DataFrame:
        return self._frame("SELECT * FROM competitor_prices", (), ["date"])

    # ---- products ----------------------------------------------------------------------------

    def next_product_id(self, category: str) -> str:
        prefix = (category.strip()[:1] or "P").upper()
        ids = [r["product_id"] for r in self.db.execute("SELECT product_id FROM products")]
        numbers = [int(i[1:]) for i in ids if i[:1] == prefix and i[1:].isdigit()]
        return f"{prefix}{max(numbers, default=0) + 1:02d}"

    def add_product(self, fields: dict, on_hand: int = 0) -> str:
        with self.lock, self.db:
            product_id = self.next_product_id(fields["category"])
            self.db.execute(
                "INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    product_id,
                    fields["name"],
                    fields["category"],
                    fields["unit"],
                    fields["case_size"],
                    fields["supplier_id"],
                    fields["cost_price"],
                    fields["selling_price"],
                    _iso(self.today()),
                ),
            )
            self.db.execute("INSERT INTO stock VALUES (?, ?)", (product_id, on_hand))
        return product_id

    def update_product(self, product_id: str, fields: dict) -> None:
        allowed = (
            "name",
            "category",
            "unit",
            "case_size",
            "supplier_id",
            "cost_price",
            "selling_price",
        )
        changes = {k: v for k, v in fields.items() if k in allowed}
        if not changes:
            return
        sets = ", ".join(f"{k} = ?" for k in changes)
        with self.lock, self.db:
            done = self.db.execute(
                f"UPDATE products SET {sets} WHERE product_id = ?", (*changes.values(), product_id)
            )
            if done.rowcount == 0:
                raise KeyError(product_id)

    def set_stock(self, product_id: str, on_hand: int) -> None:
        """A stock count: what is really on the shelf."""
        with self.lock, self.db:
            done = self.db.execute(
                "UPDATE stock SET on_hand = ? WHERE product_id = ?", (on_hand, product_id)
            )
            if done.rowcount == 0:
                raise KeyError(product_id)

    # ---- the till ----------------------------------------------------------------------------

    def sell(self, lines: list[dict], cashier: str, payment: str) -> dict:
        """Record a sale at today's prices and take it off the shelf. All or nothing."""
        if payment not in PAYMENTS:
            raise SaleError(f"Payment must be one of {', '.join(PAYMENTS)}.")
        wanted: dict[str, int] = {}
        for line in lines:
            if line["quantity"] <= 0:
                raise SaleError("Quantities must be at least 1.")
            wanted[line["product_id"]] = wanted.get(line["product_id"], 0) + line["quantity"]
        if not wanted:
            raise SaleError("The sale is empty.")

        with self.lock, self.db:
            rows = []
            for product_id, quantity in wanted.items():
                row = self.db.execute(
                    "SELECT p.name, p.selling_price, s.on_hand FROM products p "
                    "JOIN stock s USING (product_id) WHERE product_id = ?",
                    (product_id,),
                ).fetchone()
                if row is None:
                    raise SaleError(f"No product {product_id}.")
                if quantity > row["on_hand"]:
                    raise SaleError(f"Only {row['on_hand']} {row['name']} left.")
                rows.append(
                    (product_id, row["name"], quantity, row["selling_price"], row["on_hand"])
                )

            at = datetime.now()
            day = self.today()
            receipt = {
                "id": f"R{day:%y%m%d}-{uuid.uuid4().hex[:5].upper()}",
                "at": at.isoformat(timespec="seconds"),
                "day": _iso(day),
                "cashier": cashier.strip() or "Till",
                "payment": payment,
                "total": round(sum(q * p for _, _, q, p, _ in rows), 2),
            }
            self.db.execute(
                "INSERT INTO receipts VALUES (:id, :at, :day, :cashier, :payment, :total)", receipt
            )
            for product_id, name, quantity, price, on_hand in rows:
                self.db.execute(
                    "INSERT INTO receipt_lines VALUES (?, ?, ?, ?, ?)",
                    (receipt["id"], product_id, name, quantity, price),
                )
                self.db.execute(
                    "UPDATE stock SET on_hand = on_hand - ? WHERE product_id = ?",
                    (quantity, product_id),
                )
                if on_hand - quantity == 0:
                    self.db.execute(
                        "INSERT OR IGNORE INTO sellouts VALUES (?, ?)", (_iso(day), product_id)
                    )
        return self.receipt(receipt["id"])

    def receipt(self, receipt_id: str) -> dict:
        with self.lock:
            row = self.db.execute("SELECT * FROM receipts WHERE id = ?", (receipt_id,)).fetchone()
            if row is None:
                raise KeyError(receipt_id)
            lines = self.db.execute(
                "SELECT product_id, name, quantity, unit_price FROM receipt_lines "
                "WHERE receipt_id = ?",
                (receipt_id,),
            ).fetchall()
        return {**dict(row), "lines": [dict(line) for line in lines]}

    def receipts(self, day: date) -> list[dict]:
        with self.lock:
            ids = [
                r["id"]
                for r in self.db.execute(
                    "SELECT id FROM receipts WHERE day = ? ORDER BY at DESC", (_iso(day),)
                )
            ]
        return [self.receipt(i) for i in ids]

    def takings(self, day: date) -> dict:
        """Totals for one day at the till."""
        receipts = self.receipts(day)
        by_payment = {p: 0.0 for p in PAYMENTS}
        by_cashier: dict[str, float] = {}
        items = 0
        products: dict[str, dict] = {}
        for r in receipts:
            by_payment[r["payment"]] += r["total"]
            by_cashier[r["cashier"]] = by_cashier.get(r["cashier"], 0) + r["total"]
            for line in r["lines"]:
                items += line["quantity"]
                p = products.setdefault(
                    line["name"], {"name": line["name"], "quantity": 0, "amount": 0.0}
                )
                p["quantity"] += line["quantity"]
                p["amount"] += line["quantity"] * line["unit_price"]
        return {
            "day": _iso(day),
            "total": round(sum(by_payment.values()), 2),
            "sales": len(receipts),
            "items": items,
            "by_payment": by_payment,
            "by_cashier": by_cashier,
            "products": sorted(products.values(), key=lambda p: -p["amount"]),
            "receipts": receipts,
        }

    # ---- deliveries --------------------------------------------------------------------------

    def order_sent(
        self, order_ref: str, day: date, expected: date, supplier_id: str, lines: list[dict]
    ) -> None:
        """A purchase order went to the supplier: its goods are now on the way."""
        with self.lock, self.db:
            for line in lines:
                self.db.execute(
                    "INSERT INTO open_orders VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        order_ref,
                        _iso(day),
                        _iso(expected),
                        line["product_id"],
                        supplier_id,
                        line["units"],
                        line["unit_cost"],
                    ),
                )

    def receive(self, order_ref: str, received: dict[str, int] | None = None) -> list[dict]:
        """The goods arrived: put them on the shelf and record the delivery. `received` gives
        the units that actually came per product, if not everything ordered."""
        today = _iso(self.today())
        with self.lock, self.db:
            rows = self.db.execute(
                "SELECT rowid, * FROM open_orders WHERE order_ref = ?", (order_ref,)
            ).fetchall()
            if not rows:
                raise KeyError(order_ref)
            done = []
            for row in rows:
                units = (received or {}).get(row["product_id"], row["quantity"])
                self.db.execute(
                    "INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        order_ref,
                        row["order_date"],
                        row["expected_date"],
                        row["product_id"],
                        row["supplier_id"],
                        units,
                        row["unit_cost"],
                        today,
                    ),
                )
                self.db.execute(
                    "UPDATE stock SET on_hand = on_hand + ? WHERE product_id = ?",
                    (units, row["product_id"]),
                )
                self.db.execute("DELETE FROM open_orders WHERE rowid = ?", (row["rowid"],))
                done.append({"product_id": row["product_id"], "units": units})
        return done
