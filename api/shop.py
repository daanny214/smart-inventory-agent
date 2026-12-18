"""The shop as the server sees it: data, today's snapshot, orders, settings and the run log."""

import threading
from datetime import date, datetime, timedelta
from pathlib import Path

from agent.ask import SALES_DAYS, facts
from agent.brief import write_brief
from agent.chats import ChatStore
from agent.runs import RunLog
from agent.settings import Settings, load_settings, save_settings
from orders.drafts import draft_orders
from orders.messages import shop_name, write_message
from orders.store import OrderBook
from sources import DataCenterSource
from sources.shop_db import ShopDB

from .snapshot import Snapshot


class Shop:
    def __init__(self, data: Path, state: Path, now=date.today):
        self.data = data
        self.sample = DataCenterSource(data)  # the simulated shop, for the Performance page
        self.source = ShopDB(state / "shop.db", seed=self.sample, now=now)
        self.book = OrderBook(state / "orders.json")
        self.runs = RunLog(state / "runs.jsonl")
        self.chats = ChatStore(state / "chats.json")
        self.settings_path = state / "settings.json"
        self.settings = load_settings(self.settings_path)
        self.snapshot = Snapshot(self.source, self.settings)
        self.lock = threading.Lock()
        self.on_settings: list = []  # called after the settings change (e.g. to reschedule)

    def run(self, trigger: str) -> dict:
        """Plan the day, draft orders and log what happened. Drafts replace earlier drafts;
        orders the owner already approved, sent or rejected stay as they are."""
        with self.lock:
            started = datetime.now()
            snapshot = Snapshot(self.source, self.settings)
            plan = snapshot.plan
            brief, brief_source = write_brief(plan)
            drafts = draft_orders(plan, self.source.suppliers())
            for po in drafts:
                po.message, po.message_source = write_message(po)
            self.book.add(drafts)
            self.snapshot = snapshot
            data = plan.to_dict()
            to_send = [o for o in data["orders"] if o["status"] != "wait"]
            run = {
                "id": started.strftime("%Y%m%d-%H%M%S"),
                "ran_at": started.isoformat(timespec="seconds"),
                "seconds": round((datetime.now() - started).total_seconds(), 1),
                "trigger": trigger,
                "day": str(plan.day),
                "settings": vars(self.settings).copy(),
                "brief": {"text": brief, "source": brief_source},
                "summary": {
                    "orders": len(to_send),
                    "waiting": len(data["orders"]) - len(to_send),
                    "total": round(sum(o["total"] for o in to_send), 2),
                    "lines": sum(len(o["lines"]) for o in to_send),
                    "urgent": sum(line["urgent"] for o in to_send for line in o["lines"]),
                    "price_alerts": len(data["price_alerts"]),
                },
                "plan": data,
            }
            return self.runs.add(run)

    def changed(self, *parts: str) -> None:
        """The shop's records changed: forget what depends on them. With no parts, start over
        (a new product needs new forecasts)."""
        if parts:
            self.snapshot.refresh(*parts)
        else:
            self.snapshot = Snapshot(self.source, self.settings)

    def ensure_planned(self) -> dict:
        """Today's latest run, planning first if the agent hasn't run for today yet."""
        if self.source.today() != self.snapshot.today:
            self.changed()  # a new day
        latest = self.runs.latest()
        if latest and latest["day"] == str(self.snapshot.today):
            return latest
        return self.run("first open of the day")

    def todays_orders(self):
        self.ensure_planned()
        return [po for po in self.book.all() if po.day == self.snapshot.today]

    def update_settings(self, settings: Settings) -> Settings:
        save_settings(settings, self.settings_path)
        self.settings = settings
        for listener in self.on_settings:
            listener(settings)
        return settings

    def sales(self) -> list[dict]:
        """Units, takings and margin per product over the last few weeks."""
        today = self.snapshot.today
        sold = self.source.sales(start=today - timedelta(days=SALES_DAYS - 1), end=today)
        sold = sold.assign(takings=sold.units_sold * sold.unit_price)
        totals = sold.groupby("product_id")[["units_sold", "takings"]].sum()
        products = self.snapshot.products
        return [
            {
                "name": products.loc[pid, "name"],
                "category": products.loc[pid, "category"],
                "units": int(row.units_sold),
                "takings": float(row.takings),
                "margin": 1 - products.loc[pid, "cost_price"] / products.loc[pid, "selling_price"],
            }
            for pid, row in totals.iterrows()
        ]

    def facts(self) -> str:
        """Everything the assistant may say about the shop today."""
        from api.routes.orders import order_json

        snap = self.snapshot
        names = snap.suppliers["name"]
        stock = [
            {**row, "supplier": names[snap.products.loc[row["product_id"], "supplier_id"]]}
            for row in snap.stock
        ]
        return facts(
            shop_name(),
            snap.today,
            stock,
            [order_json(po) for po in self.todays_orders()],
            snap.prices,
            snap.suppliers.reset_index().to_dict("records"),
            self.sales(),
            self.source.takings(snap.today),
        )
