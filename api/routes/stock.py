from fastapi import APIRouter, HTTPException

from ..shop import Shop


def router(shop: Shop) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["stock"])

    @r.get("/today")
    def today() -> dict:
        run = shop.ensure_planned()
        orders = shop.todays_orders()
        pending = [po for po in orders if po.status in ("draft", "approved")]
        stock = shop.snapshot.stock
        return {
            "day": shop.snapshot.today,
            "shop": shop_name(),
            "brief": run["brief"],
            "last_run": {k: run[k] for k in ("id", "ran_at", "trigger")},
            "orders_to_approve": sum(po.status == "draft" for po in orders),
            "orders_to_send": sum(po.status == "approved" for po in orders),
            "pending_total": round(sum(po.total for po in pending), 2),
            "urgent_items": sum(line.urgent for po in pending for line in po.lines),
            "running_out_soon": sum(r["status"] == "critical" for r in stock),
            "running_out_this_week": sum(r["status"] != "ok" for r in stock),
            "price_alerts": len(shop.snapshot.prices),
            "products": len(stock),
        }

    @r.get("/stock")
    def stock() -> list[dict]:
        names = shop.snapshot.suppliers["name"]
        products = shop.snapshot.products
        return [
            {**row, "supplier": names[products.loc[row["product_id"], "supplier_id"]]}
            for row in shop.snapshot.stock
        ]

    @r.get("/products/{product_id}")
    def product(product_id: str) -> dict:
        try:
            return shop.snapshot.product(product_id)
        except KeyError:
            raise HTTPException(404, f"No product {product_id}") from None

    @r.get("/prices")
    def prices() -> list[dict]:
        return shop.snapshot.prices

    return r


def shop_name() -> str:
    from orders.messages import shop_name as name

    return name()
