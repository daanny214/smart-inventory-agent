from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..shop import Shop


class Product(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    category: str = Field(min_length=2, max_length=40)
    unit: str = Field(min_length=1, max_length=20)
    case_size: int = Field(gt=0, le=1000)
    supplier_id: str
    cost_price: float = Field(gt=0)
    selling_price: float = Field(gt=0)


class NewProduct(Product):
    on_hand: int = Field(default=0, ge=0)


class Count(BaseModel):
    on_hand: int = Field(ge=0)


def router(shop: Shop) -> APIRouter:
    r = APIRouter(prefix="/api/products", tags=["products"])
    db = shop.source

    def check(product: Product) -> dict:
        fields = product.model_dump()
        fields["name"] = " ".join(fields["name"].split())
        fields["category"] = fields["category"].strip().lower()
        if fields["supplier_id"] not in set(db.suppliers().supplier_id):
            raise HTTPException(422, "Pick one of your suppliers.")
        return fields

    @r.post("")
    def add(product: NewProduct) -> dict:
        fields = check(product)
        names = set(db.products().name.str.lower())
        if fields["name"].lower() in names:
            raise HTTPException(409, f"{fields['name']} is already a product.")
        product_id = db.add_product(fields, on_hand=product.on_hand)
        shop.changed()
        return {"product_id": product_id}

    @r.put("/{product_id}")
    def edit(product_id: str, product: Product) -> dict:
        try:
            db.update_product(product_id, check(product))
        except KeyError:
            raise HTTPException(404, f"No product {product_id}") from None
        shop.changed("products", "stock", "prices")
        return {"product_id": product_id}

    @r.put("/{product_id}/stock")
    def count(product_id: str, body: Count) -> dict:
        """Set what is really on the shelf after a count."""
        try:
            db.set_stock(product_id, body.on_hand)
        except KeyError:
            raise HTTPException(404, f"No product {product_id}") from None
        shop.changed("stock")
        return {"product_id": product_id, "on_hand": body.on_hand}

    return r
