import contextlib

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from orders.drafts import PurchaseOrder
from orders.store import APPROVED, RECEIVED, REJECTED, SENT

from ..shop import Shop


class Rejection(BaseModel):
    reason: str | None = None


def order_json(po: PurchaseOrder) -> dict:
    return {
        "number": po.number,
        "day": po.day,
        "supplier_id": po.supplier_id,
        "supplier": po.supplier,
        "status": po.status,
        "total": po.total,
        "expected_date": po.expected_date,
        "below_minimum": po.below_minimum,
        "message": po.message,
        "message_source": po.message_source,
        "lines": [vars(line) for line in po.lines],
        "history": po.history,
    }


def router(shop: Shop) -> APIRouter:
    r = APIRouter(prefix="/api/orders", tags=["orders"])

    @r.get("")
    def orders(status: str | None = None, supplier: str | None = None) -> list[dict]:
        """Every order, newest first. Today's are drafted first if the agent hasn't run."""
        shop.todays_orders()
        found = [
            po
            for po in shop.book.all()
            if (not status or po.status == status) and (not supplier or po.supplier_id == supplier)
        ]
        found.sort(key=lambda po: po.number)
        found.sort(key=lambda po: po.day, reverse=True)  # newest day first, then by supplier
        return [order_json(po) for po in found]

    @r.get("/{number}")
    def order(number: str) -> dict:
        try:
            return order_json(shop.book.get(number))
        except KeyError:
            raise HTTPException(404, f"No order {number}") from None

    def move(number: str, status: str, note: str | None = None) -> dict:
        try:
            return order_json(shop.book.move(number, status, note))
        except KeyError:
            raise HTTPException(404, f"No order {number}") from None
        except ValueError as error:
            raise HTTPException(409, str(error)) from None

    @r.post("/{number}/approve")
    def approve(number: str) -> dict:
        return move(number, APPROVED)

    @r.post("/{number}/reject")
    def reject(number: str, body: Rejection | None = None) -> dict:
        return move(number, REJECTED, body.reason if body else None)

    @r.post("/{number}/send")
    def send(number: str) -> dict:
        sent = move(number, SENT)
        lines = [
            {"product_id": x["product_id"], "units": x["units"], "unit_cost": x["unit_cost"]}
            for x in sent["lines"]
        ]
        shop.source.order_sent(
            number, shop.source.today(), sent["expected_date"], sent["supplier_id"], lines
        )
        shop.changed("stock")
        return sent

    @r.post("/{number}/receive")
    def receive(number: str) -> dict:
        """The goods came: they go on the shelf."""
        received = move(number, RECEIVED)
        with contextlib.suppress(KeyError):  # sent before the till: nothing on the way
            shop.source.receive(number)
        shop.changed("stock")
        return received

    return r
