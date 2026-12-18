from datetime import date

from agent.ask import facts, system_prompt, turns, unchecked, upcoming
from agent.chats import ChatStore

FACTS = facts(
    "Oja Stores",
    date(2026, 12, 17),
    [
        {
            "name": "Coca-Cola 50cl",
            "category": "drinks",
            "supplier": "Ikeja Drinks",
            "on_hand": 95,
            "on_order": 0,
            "daily_forecast": 48.0,
            "likely_out": date(2026, 12, 19),
        }
    ],
    [],
    [],
    [],
    [
        {
            "name": "Coca-Cola 50cl",
            "category": "drinks",
            "units": 1200,
            "takings": 780000.0,
            "margin": 0.24,
        }
    ],
)


def test_facts_name_the_season_stock_and_sales():
    assert any("Christmas rush" in event for event in upcoming(date(2026, 12, 17)))
    assert "95 on hand" in FACTS and "Sat 19 Dec" in FACTS
    assert "1200 sold, ₦780,000, margin 24%" in FACTS and "- drinks: ₦780,000" in FACTS
    assert FACTS in system_prompt("Oja Stores", FACTS)


def test_turns_map_roles_for_gemini():
    history = [{"role": "owner", "text": "hi"}, {"role": "assistant", "text": "hello"}]
    assert turns(history, "and milk?") == [
        {"role": "user", "text": "hi"},
        {"role": "model", "text": "hello"},
        {"role": "user", "text": "and milk?"},
    ]


def test_numbers_not_in_the_facts_are_flagged():
    assert unchecked("Coca-Cola runs out Sat 19 Dec; 95 left.", FACTS, "when?", []) == []
    assert unchecked("Order 300 crates.", FACTS, "how much?", []) == ["300"]
    assert unchecked("Try 1.5L bottles and 500g packs.", FACTS, "ideas?", []) == []
    assert unchecked("You said 300.", FACTS, "ok", [{"role": "owner", "text": "300?"}]) == []


def test_chats_are_kept_and_titled(tmp_path):
    store = ChatStore(tmp_path / "chats.json")
    chat = store.create()
    store.add(chat["id"], "owner", "What should I stock up on before Christmas this year please?")
    store.add(chat["id"], "assistant", "Drinks.", unchecked=[])
    saved = store.get(chat["id"])
    assert saved["title"].startswith("What should I stock up on") and len(saved["messages"]) == 2
    assert store.all()[0]["id"] == chat["id"] and "messages" not in store.all()[0]
    store.delete(chat["id"])
    assert store.all() == []


def test_facts_list_what_was_sold_today():
    till = {
        "total": 7100.0,
        "sales": 1,
        "items": 3,
        "by_payment": {"cash": 7100.0},
        "products": [
            {"name": "Milo Refill 400g", "quantity": 1, "amount": 5000.0},
            {"name": "Coca-Cola 50cl", "quantity": 2, "amount": 1300.0},
        ],
        "receipts": [
            {
                "at": "2026-12-18T13:28:47",
                "cashier": "Bisi",
                "payment": "cash",
                "total": 7100.0,
                "lines": [{"quantity": 2, "name": "Coca-Cola 50cl"}],
            }
        ],
    }
    text = facts("Oja Stores", date(2026, 12, 17), [], [], [], [], None, till)
    assert "- Milo Refill 400g: 1 sold, ₦5,000" in text
    assert "- 13:28, Bisi, cash: 2 Coca-Cola 50cl; ₦7,100" in text


def test_facts_spell_out_each_order_step():
    order = {
        "number": "PO-1",
        "supplier": "Adaeze",
        "total": 1000.0,
        "status": "approved",
        "lines": [{"cases": 2, "name": "Milo"}],
        "history": [
            {"status": "draft", "at": "2026-12-18T13:31:00"},
            {"status": "approved", "at": "2026-12-18T13:49:00"},
        ],
    }
    text = facts("Oja Stores", date(2026, 12, 18), [], [order], [], [])
    assert "Now: approved by the owner, not yet sent to the supplier" in text
    assert "approved by the owner, not yet sent to the supplier at 13:49" in text
