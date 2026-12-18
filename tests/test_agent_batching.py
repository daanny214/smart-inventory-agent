from agent.batching import BELOW_MINIMUM, ORDER, WAIT, batch_by_supplier
from agent.policy import Reorder


def line(product: str, supplier: str, value: float, urgent: bool = False) -> Reorder:
    return Reorder(product, supplier, 1, 1, value, 10.0, 5, 1.0, urgent)


MIN = {"S1": 50_000, "S2": 80_000}


def test_one_order_per_supplier():
    orders = batch_by_supplier(
        [line("A", "S1", 60_000), line("B", "S2", 90_000), line("C", "S1", 1_000)], [], MIN
    )
    assert [(o.supplier_id, len(o.lines), o.status) for o in orders] == [
        ("S1", 2, ORDER),
        ("S2", 1, ORDER),
    ]


def test_tops_up_to_the_minimum_with_products_due_soon():
    order = batch_by_supplier(
        [line("A", "S1", 30_000)],
        [line("B", "S1", 25_000), line("C", "S1", 5_000), line("D", "S2", 99_000)],
        MIN,
    )[0]
    assert [t.product_id for t in order.top_ups] == ["B"]
    assert order.total == 55_000
    assert order.status == ORDER


def test_waits_when_short_and_nothing_is_urgent():
    assert batch_by_supplier([line("A", "S1", 10_000)], [], MIN)[0].status == WAIT


def test_orders_anyway_when_urgent():
    order = batch_by_supplier([line("A", "S1", 10_000, urgent=True)], [], MIN)[0]
    assert order.status == BELOW_MINIMUM


def test_a_product_due_today_is_not_also_a_top_up():
    order = batch_by_supplier([line("A", "S1", 10_000)], [line("A", "S1", 20_000)], MIN)[0]
    assert order.top_ups == []
