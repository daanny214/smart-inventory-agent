from datetime import date

import pytest

from llm.gemini import GeminiError
from orders.drafts import OrderLine, PurchaseOrder
from orders.messages import check_message, template_message, write_message


@pytest.fixture(autouse=True)
def shop(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SHOP_NAME", "Mama Tolu Stores")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def po() -> PurchaseOrder:
    lines = [
        OrderLine("D01", "Coca-Cola 50cl", 30, 12, 360, 495.0, 178200.0, True, False, "why"),
        OrderLine("D03", "Malta Guinness 33cl", 6, 24, 144, 912.0, 131328.0, False, False, "x"),
    ]
    return PurchaseOrder(
        "PO-20261217-S3", date(2026, 12, 17), "S3", "Ikeja Drinks", date(2026, 12, 18), lines
    )


def test_template_lists_every_item_and_the_total():
    text = template_message(po())
    assert "30 cases of Coca-Cola 50cl (12 per case)" in text
    assert "6 cases of Malta Guinness 33cl" in text
    assert "₦309,528" in text
    assert "Friday 18 December" in text
    assert "Mama Tolu Stores" in text


def test_without_a_key_it_uses_the_template():
    text, source = write_message(po())
    assert source == "template (no Gemini key)"
    assert text == template_message(po())


GOOD = (
    "Good morning Ikeja Drinks, this is Mama Tolu Stores. Please send 30 cases of Coca-Cola "
    "50cl (12 per case) and 6 cases of Malta Guinness 33cl (24 per case), order "
    "PO-20261217-S3, total ₦309,528, by Friday 18 December. Thank you!"
)


def test_uses_gemini_when_its_numbers_match():
    text, source = write_message(po(), generate=lambda prompt, system: GOOD)
    assert (text, source) == (GOOD, "gemini")


def test_rejects_a_changed_quantity():
    bad = GOOD.replace("30 cases", "40 cases")
    assert "40" in check_message(bad, po())
    text, source = write_message(po(), generate=lambda prompt, system: bad)
    assert text == template_message(po())
    assert "rejected" in source


def test_rejects_a_missing_item():
    bad = GOOD.replace(" and 6 cases of Malta Guinness 33cl (24 per case)", "")
    assert "Malta Guinness" in check_message(bad, po())


def test_falls_back_when_gemini_fails():
    def fail(prompt, system):
        raise GeminiError("Gemini returned HTTP 429")

    text, source = write_message(po(), generate=fail)
    assert source == "template (Gemini returned HTTP 429)"
