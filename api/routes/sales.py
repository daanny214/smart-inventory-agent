from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from sources.shop_db import SaleError

from ..shop import Shop


class Line(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)


class Sale(BaseModel):
    lines: list[Line]
    payment: str = "cash"
    cashier: str = ""


def router(shop: Shop) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["till"])
    db = shop.source

    @r.get("/till")
    def till() -> dict:
        """What the till needs, fast: every product with its price and what's on the shelf."""
        products = db.products().merge(db.stock()[["product_id", "on_hand"]], on="product_id")
        return {
            "day": db.today(),
            "products": [
                {
                    "product_id": p.product_id,
                    "name": p.name,
                    "category": p.category,
                    "unit": p.unit,
                    "price": float(p.selling_price),
                    "on_hand": int(p.on_hand),
                }
                for p in products.itertuples()
            ],
            "takings": db.takings(db.today()),
        }

    @r.post("/sales")
    def sell(sale: Sale) -> dict:
        try:
            receipt = db.sell([vars(line) for line in sale.lines], sale.cashier, sale.payment)
        except SaleError as error:
            raise HTTPException(422, str(error)) from None
        shop.changed("stock")
        return receipt

    @r.get("/sales")
    def sales(day: date | None = None) -> dict:
        day = day or db.today()
        return {"takings": db.takings(day), "receipts": db.receipts(day)}

    @r.get("/sales/{receipt_id}")
    def receipt(receipt_id: str) -> dict:
        try:
            return db.receipt(receipt_id)
        except KeyError:
            raise HTTPException(404, f"No sale {receipt_id}") from None

    return r
