"""The shop's products: a small Lagos provision store / mini-supermarket."""

from dataclasses import dataclass

# Categories drive seasonal effects (see seasons.py).
NOODLES = "noodles"
STAPLES = "staples"
BEVERAGES = "beverages"
COOKING = "cooking"
DRINKS = "drinks"
SNACKS = "snacks"
TOILETRIES = "toiletries"
HOUSEHOLD = "household"
BABY = "baby"
STATIONERY = "stationery"

# Tags mark products with their own seasonal spikes.
FESTIVE = "festive"  # Christmas, Easter, Eid shopping
RAMADAN = "ramadan"  # breaking the fast
SCHOOL = "school"  # school resumption


@dataclass(frozen=True)
class Product:
    id: str
    name: str
    category: str
    unit: str
    case_size: int
    """Units per carton or bag from the supplier; orders are in whole cases."""
    unit_cost: float
    """Wholesale cost per unit in naira, January 2026 (approximate)."""
    markup: float
    base_daily: float
    """Average units sold on an ordinary day. Hidden from the agent: it must learn this."""
    supplier_id: str
    tags: tuple[str, ...] = ()
    elasticity: float = 1.5
    """How strongly demand drops when we're dearer than competitors. Hidden from the agent."""


PRODUCTS: tuple[Product, ...] = (
    Product("N01", "Indomie Chicken 70g", NOODLES, "pack", 40, 260, 1.2, 45, "S1"),
    Product("N02", "Indomie Onion Chicken 70g", NOODLES, "pack", 40, 260, 1.2, 20, "S1"),
    Product("N03", "Indomie Super Pack 120g", NOODLES, "pack", 40, 420, 1.2, 15, "S1"),
    Product("N04", "Golden Penny Noodles 70g", NOODLES, "pack", 40, 230, 1.2, 12, "S1"),
    Product("S01", "Golden Penny Semovita 1kg", STAPLES, "bag", 10, 1750, 1.15, 6, "S2"),
    Product("S02", "Honeywell Wheat Meal 1kg", STAPLES, "bag", 10, 1650, 1.15, 4, "S2"),
    Product("S03", "Mama Gold Rice 5kg", STAPLES, "bag", 4, 9800, 1.12, 2.5, "S2", (FESTIVE,)),
    Product("S04", "Dangote Spaghetti 500g", STAPLES, "pack", 20, 900, 1.18, 10, "S2"),
    Product("S05", "Golden Penny Spaghetti 500g", STAPLES, "pack", 20, 950, 1.18, 8, "S2"),
    Product("S06", "Ijebu Garri 1kg", STAPLES, "bag", 10, 1200, 1.2, 6, "S2"),
    Product("S07", "Honey Beans 1kg", STAPLES, "bag", 10, 2200, 1.18, 3, "S2"),
    Product("B01", "Milo Refill 400g", BEVERAGES, "pack", 12, 3200, 1.15, 4, "S1"),
    Product("B02", "Peak Milk Powder Refill 400g", BEVERAGES, "pack", 12, 3600, 1.15, 4, "S1"),
    Product("B03", "Peak Evaporated Milk 160g", BEVERAGES, "tin", 48, 650, 1.2, 14, "S1"),
    Product("B04", "Dano Milk Refill 400g", BEVERAGES, "pack", 12, 3300, 1.15, 3, "S1"),
    Product("B05", "Bournvita Refill 500g", BEVERAGES, "pack", 12, 3500, 1.15, 2, "S1"),
    Product("B06", "Lipton Yellow Label 50 bags", BEVERAGES, "box", 12, 1300, 1.2, 3, "S1"),
    Product("B07", "Nescafe Classic 50g", BEVERAGES, "jar", 12, 1900, 1.2, 2, "S1"),
    Product("C01", "Kings Veg Oil 1L", COOKING, "bottle", 12, 2600, 1.15, 5, "S2", (FESTIVE,)),
    Product("C02", "Power Oil 1L", COOKING, "bottle", 12, 2700, 1.15, 4, "S2", (FESTIVE,)),
    Product("C03", "Gino Tomato Paste 70g", COOKING, "sachet", 50, 160, 1.25, 30, "S2"),
    Product("C04", "Knorr Chicken Cubes (8)", COOKING, "strip", 50, 400, 1.25, 12, "S2"),
    Product("C05", "Dangote Sugar 500g", COOKING, "pack", 20, 900, 1.18, 6, "S2", (RAMADAN,)),
    Product("C06", "Dangote Refined Salt 500g", COOKING, "pack", 20, 300, 1.3, 5, "S2"),
    Product("D01", "Coca-Cola 50cl", DRINKS, "bottle", 12, 380, 1.3, 30, "S3", (FESTIVE,)),
    Product("D02", "Fanta Orange 50cl", DRINKS, "bottle", 12, 380, 1.3, 18, "S3", (FESTIVE,)),
    Product("D03", "Malta Guinness 33cl", DRINKS, "can", 24, 650, 1.25, 12, "S3", (FESTIVE,)),
    Product("D04", "Eva Water 75cl", DRINKS, "bottle", 12, 250, 1.4, 25, "S3"),
    Product("D05", "Hollandia Yoghurt 1L", DRINKS, "pack", 12, 2300, 1.18, 4, "S3", (FESTIVE,)),
    Product("D06", "Chi Exotic 1L", DRINKS, "pack", 12, 1900, 1.2, 3, "S3", (FESTIVE,)),
    Product("K01", "Gala Sausage Roll", SNACKS, "piece", 24, 230, 1.3, 25, "S1"),
    Product("K02", "Cabin Biscuit", SNACKS, "pack", 24, 330, 1.25, 10, "S1"),
    Product("K03", "Plantain Chips 100g", SNACKS, "pack", 24, 400, 1.3, 6, "S1"),
    Product("K04", "Dates 500g", SNACKS, "pack", 12, 2500, 1.25, 0.5, "S1", (RAMADAN,)),
    Product("T01", "Closeup Toothpaste 140g", TOILETRIES, "tube", 24, 1300, 1.2, 4, "S4"),
    Product("T02", "Dettol Soap 105g", TOILETRIES, "bar", 48, 800, 1.2, 5, "S4"),
    Product("H01", "Hypo Bleach 1L", HOUSEHOLD, "bottle", 12, 1100, 1.2, 3, "S4"),
    Product("H02", "Ariel Detergent 900g", HOUSEHOLD, "pack", 12, 3400, 1.15, 3, "S4"),
    Product("H03", "Morning Fresh 400ml", HOUSEHOLD, "bottle", 12, 1300, 1.2, 3, "S4"),
    Product("Y01", "Molfix Diapers Size 4 (40)", BABY, "pack", 4, 9500, 1.12, 1, "S4"),
    Product("P01", "Exercise Book 40 Leaves", STATIONERY, "book", 50, 180, 1.4, 8, "S1", (SCHOOL,)),
    Product("P02", "Bic Biro Blue", STATIONERY, "pen", 50, 120, 1.5, 6, "S1", (SCHOOL,)),
)
