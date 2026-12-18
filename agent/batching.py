"""Group the day's orders by supplier, and respect each supplier's minimum order.

Below the minimum, the agent first tops the order up with products that would need ordering
in the next few days anyway. If it's still short and nothing is urgent, it waits a day.
If something is urgent, it orders anyway and says it's below the minimum.
"""

from dataclasses import dataclass, field

from .policy import Reorder

ORDER = "order"
BELOW_MINIMUM = "order_below_minimum"
WAIT = "wait"


@dataclass
class SupplierOrder:
    supplier_id: str
    min_order: float
    lines: list[Reorder] = field(default_factory=list)
    top_ups: list[Reorder] = field(default_factory=list)
    status: str = ORDER

    @property
    def total(self) -> float:
        return sum(line.value for line in self.lines + self.top_ups)

    @property
    def urgent(self) -> bool:
        return any(line.urgent for line in self.lines)


def batch_by_supplier(
    needed: list[Reorder], soon: list[Reorder], min_orders: dict[str, float]
) -> list[SupplierOrder]:
    """`needed`: orders due today. `soon`: orders that would be due in the next few days, used
    as top-ups. Returns one SupplierOrder per supplier with something due today."""
    orders = []
    due_ids = {line.product_id for line in needed}
    for supplier_id in sorted({line.supplier_id for line in needed}):
        order = SupplierOrder(
            supplier_id,
            min_orders.get(supplier_id, 0.0),
            [line for line in needed if line.supplier_id == supplier_id],
        )
        if order.total < order.min_order:
            extras = [
                line
                for line in soon
                if line.supplier_id == supplier_id and line.product_id not in due_ids
            ]
            # Biggest top-ups first: fewest extra products to reach the minimum.
            for line in sorted(extras, key=lambda line: line.value, reverse=True):
                if order.total >= order.min_order:
                    break
                order.top_ups.append(line)
        if order.total < order.min_order:
            order.status = BELOW_MINIMUM if order.urgent else WAIT
        orders.append(order)
    return orders
