from data_center.catalogue import PRODUCTS
from data_center.suppliers import SUPPLIERS


def test_product_ids_are_unique():
    ids = [p.id for p in PRODUCTS]
    assert len(ids) == len(set(ids))


def test_every_product_has_a_known_supplier():
    supplier_ids = {s.id for s in SUPPLIERS}
    assert all(p.supplier_id in supplier_ids for p in PRODUCTS)


def test_products_sell_above_cost():
    assert all(p.markup > 1 and p.unit_cost > 0 and p.case_size > 0 for p in PRODUCTS)
