from datetime import date

import pytest

from orders.drafts import OrderLine, PurchaseOrder
from orders.store import APPROVED, EXPIRED, REJECTED, SENT, OrderBook


def po(number: str = "PO-1", day: date = date(2026, 12, 17)) -> PurchaseOrder:
    line = OrderLine("D01", "Coca-Cola 50cl", 2, 12, 24, 400.0, 9600.0, False, False, "why")
    return PurchaseOrder(number, day, "S3", "Ikeja", date(2026, 12, 18), [line])


@pytest.fixture
def book(tmp_path):
    return OrderBook(tmp_path / "orders.json")


def test_saves_and_reloads_orders(book):
    book.add([po()])
    saved = book.get("PO-1")
    assert saved.lines[0].name == "Coca-Cola 50cl"
    assert saved.expected_date == date(2026, 12, 18)
    assert saved.history[0]["status"] == "draft"


def test_approve_then_send(book):
    book.add([po()])
    book.move("PO-1", APPROVED)
    sent = book.move("PO-1", SENT)
    assert sent.status == SENT
    assert [step["status"] for step in sent.history] == ["draft", APPROVED, SENT]


def test_cannot_send_without_approval(book):
    book.add([po()])
    with pytest.raises(ValueError, match="can't become sent"):
        book.move("PO-1", SENT)


def test_rejection_keeps_the_reason(book):
    book.add([po()])
    rejected = book.move("PO-1", REJECTED, "too much stock already")
    assert rejected.history[-1]["note"] == "too much stock already"


def test_rerunning_the_plan_keeps_orders_already_approved(book):
    book.add([po()])
    book.move("PO-1", APPROVED)
    assert book.add([po()]) == []
    assert book.get("PO-1").status == APPROVED


def test_a_newer_plan_expires_old_drafts_but_not_orders_acted_on(book):
    book.add([po("PO-OLD"), po("PO-OK")])
    book.move("PO-OK", APPROVED)
    book.add([po("PO-NEW", day=date(2026, 12, 18))])
    assert book.get("PO-OLD").status == EXPIRED
    assert book.get("PO-OLD").history[-1]["note"] == "Replaced by the 18 Dec plan"
    assert book.get("PO-OK").status == APPROVED
    assert book.get("PO-NEW").status == "draft"


def test_unknown_order(book):
    with pytest.raises(KeyError):
        book.get("PO-9")
