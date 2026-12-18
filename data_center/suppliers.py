"""The shop's suppliers. Names are made up."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Supplier:
    id: str
    name: str
    area: str
    lead_time_days: int
    """What the supplier promises."""
    min_order_naira: int
    on_time_rate: float
    """How often they actually deliver on time. Hidden from the agent: it must learn this."""


SUPPLIERS: tuple[Supplier, ...] = (
    Supplier("S1", "Adaeze & Sons Wholesale", "Idumota", 2, 50_000, 0.85),
    Supplier("S2", "Bola Foodstuff Depot", "Mile 12", 3, 80_000, 0.80),
    Supplier("S3", "Ikeja Drinks Distributor", "Ikeja", 1, 40_000, 0.92),
    Supplier("S4", "Ola Household Supplies", "Trade Fair", 4, 60_000, 0.75),
)
