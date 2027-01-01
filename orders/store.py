"""Keep purchase orders and their approval status in a JSON file.

draft → approved → sent → received, or draft → rejected. Only the owner moves an order
on; every step is recorded with its time. A draft nobody acted on expires when a later day's
plan replaces it, so the owner only ever sees today's drafts to approve.
"""

import json
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path

from .drafts import DRAFT, OrderLine, PurchaseOrder

APPROVED = "approved"
REJECTED = "rejected"
SENT = "sent"
RECEIVED = "received"
EXPIRED = "expired"

NEXT = {
    DRAFT: {APPROVED, REJECTED},
    APPROVED: {SENT, REJECTED},
    REJECTED: set(),
    SENT: {RECEIVED},
    RECEIVED: set(),
    EXPIRED: set(),
}
DEFAULT_PATH = Path("state/orders.json")


def _to_json(po: PurchaseOrder) -> dict:
    data = asdict(po)
    data["day"] = po.day.isoformat()
    data["expected_date"] = po.expected_date.isoformat()
    return data


def _from_json(data: dict) -> PurchaseOrder:
    data = dict(data)
    data["day"] = date.fromisoformat(data["day"])
    data["expected_date"] = date.fromisoformat(data["expected_date"])
    data["lines"] = [OrderLine(**line) for line in data["lines"]]
    return PurchaseOrder(**data)


class OrderBook:
    def __init__(self, path: Path = DEFAULT_PATH):
        self.path = Path(path)

    def all(self) -> list[PurchaseOrder]:
        if not self.path.exists():
            return []
        return [_from_json(item) for item in json.loads(self.path.read_text())]

    def get(self, number: str) -> PurchaseOrder:
        for po in self.all():
            if po.number == number:
                return po
        raise KeyError(f"No order {number}")

    def _save(self, orders: list[PurchaseOrder]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps([_to_json(po) for po in orders], indent=2))

    def add(self, drafts: list[PurchaseOrder]) -> list[PurchaseOrder]:
        """Save new drafts. A draft replaces an unapproved one with the same number (the plan
        was re-run); orders the owner already acted on are kept as they are."""
        orders = {po.number: po for po in self.all()}
        now = datetime.now().isoformat(timespec="seconds")
        # Drafts from an earlier day's plan are out of date once a newer plan exists.
        newest = max((po.day for po in drafts), default=None)
        for old in orders.values():
            if newest and old.status == DRAFT and old.day < newest:
                old.status = EXPIRED
                note = f"Replaced by the {newest.day} {newest:%b} plan"
                old.history.append({"status": EXPIRED, "at": now, "note": note})
        added = []
        for po in drafts:
            if po.number in orders and orders[po.number].status != DRAFT:
                continue
            po.history = [{"status": DRAFT, "at": datetime.now().isoformat(timespec="seconds")}]
            orders[po.number] = po
            added.append(po)
        self._save(list(orders.values()))
        return added

    def move(self, number: str, status: str, note: str | None = None) -> PurchaseOrder:
        orders = self.all()
        po = next((po for po in orders if po.number == number), None)
        if po is None:
            raise KeyError(f"No order {number}")
        if status not in NEXT[po.status]:
            raise ValueError(f"{number} is {po.status}; it can't become {status}")
        po.status = status
        step = {"status": status, "at": datetime.now().isoformat(timespec="seconds")}
        if note:
            step["note"] = note
        po.history.append(step)
        self._save(orders)
        return po
