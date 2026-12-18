import math

from fastapi import APIRouter, HTTPException

from ..shop import Shop
from .orders import order_json

RECENT = 20


def router(shop: Shop) -> APIRouter:
    r = APIRouter(prefix="/api/suppliers", tags=["suppliers"])

    def summary(supplier_id: str) -> dict:
        s = shop.snapshot.suppliers.loc[supplier_id]
        open_orders = shop.source.open_orders()
        mine = open_orders[open_orders.supplier_id == supplier_id]
        products = shop.snapshot.products
        rate = s.on_time_rate
        return {
            "supplier_id": supplier_id,
            "name": s["name"],
            "area": s.area,
            "promised_days": int(s.promised_days),
            "typical_days": int(s.typical_days),
            "safe_days": int(s.safe_days),
            "on_time_rate": None if rate is None or math.isnan(rate) else float(rate),
            "deliveries": int(s.deliveries),
            "min_order_naira": float(s.min_order_naira),
            "products": int((products.supplier_id == supplier_id).sum()),
            "on_the_way_naira": round(float((mine.quantity * mine.unit_cost).sum()), 2),
        }

    @r.get("")
    def suppliers() -> list[dict]:
        return [summary(sid) for sid in shop.snapshot.suppliers.index]

    @r.get("/{supplier_id}")
    def supplier(supplier_id: str) -> dict:
        if supplier_id not in shop.snapshot.suppliers.index:
            raise HTTPException(404, f"No supplier {supplier_id}")
        products = shop.snapshot.products
        deliveries = shop.source.deliveries()
        mine = deliveries[deliveries.supplier_id == supplier_id].sort_values(
            "delivered_date", ascending=False
        )
        recent = [
            {
                "order_date": d.order_date,
                "expected_date": d.expected_date,
                "delivered_date": d.delivered_date,
                "product": products.loc[d.product_id, "name"],
                "quantity": int(d.quantity),
                "days_late": max(0, (d.delivered_date - d.expected_date).days),
            }
            for d in mine.head(RECENT).itertuples()
        ]
        stock = [
            row
            for row in shop.snapshot.stock
            if products.loc[row["product_id"], "supplier_id"] == supplier_id
        ]
        orders = sorted(
            (po for po in shop.book.all() if po.supplier_id == supplier_id),
            key=lambda po: po.day,
            reverse=True,
        )
        return {
            **summary(supplier_id),
            "stock": stock,
            "recent_deliveries": recent,
            "orders": [order_json(po) for po in orders],
        }

    return r
