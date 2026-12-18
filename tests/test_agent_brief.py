from datetime import date

import pandas as pd
import pytest

from agent.batching import ORDER, WAIT, SupplierOrder
from agent.brief import facts, template_brief, write_brief
from agent.plan import DailyPlan
from agent.policy import Reorder


@pytest.fixture(autouse=True)
def no_key(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def plan() -> DailyPlan:
    coke = Reorder("D01", "S3", 30, 360, 500.0, 120.0, 95, 1.6, True)
    bleach = Reorder("H01", "S4", 1, 12, 1100.0, 5.0, 3, 1.0, False)
    return DailyPlan(
        day=date(2026, 12, 17),
        orders=[
            SupplierOrder("S3", 40_000, [coke], status=ORDER),
            SupplierOrder("S4", 60_000, [bleach], status=WAIT),
        ],
        price_alerts=pd.DataFrame(
            {
                "product_id": ["H02"],
                "our_price": [5100],
                "competitor_avg": [4325.0],
                "gap": [0.179],
                "alert": ["dearer"],
            }
        ),
        names={"D01": "Coca-Cola 50cl", "H01": "Hypo Bleach 1L", "H02": "Ariel Detergent 900g"},
        suppliers={"S3": "Ikeja Drinks", "S4": "Ola Household"},
    )


def test_facts_cover_orders_urgency_waits_and_prices():
    f = facts(plan())
    assert f["orders_to_approve"] == 1
    assert f["total_naira"] == "180,000"
    assert f["orders"][0]["urgent_items"] == ["Coca-Cola 50cl"]
    assert f["waiting_suppliers"] == ["Ola Household"]
    assert f["busiest_items"][0]["product"] == "Coca-Cola 50cl"
    assert f["price_alerts"][0]["percent_gap"] == "18%"


def test_template_brief():
    assert template_brief(plan()) == (
        "Good morning. 1 order to approve today, ₦180,000 in all. Urgent: Coca-Cola 50cl. "
        "Ariel Detergent 900g is 18% dearer than competitors."
    )


def test_gemini_note_with_invented_numbers_is_rejected():
    note, source = write_brief(plan(), generate=lambda p, system: "Order 500 Coca-Cola today.")
    assert note == template_brief(plan())
    assert "500" in source


def test_gemini_note_with_only_given_numbers_is_used():
    good = "Good morning. Approve the Ikeja Drinks order (₦180,000) today: Coca-Cola is urgent."
    assert write_brief(plan(), generate=lambda p, system: good) == (good, "gemini")
