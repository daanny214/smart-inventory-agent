from datetime import date

from agent.ask import ask, facts, upcoming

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
)


def test_facts_name_the_season_and_the_stock():
    assert any("Christmas rush" in event for event in upcoming(date(2026, 12, 17)))
    assert "Coca-Cola 50cl" in FACTS and "95 on hand" in FACTS and "Sat 19 Dec" in FACTS


def test_answer_with_known_numbers_passes():
    reply = ask(
        "When does Coke run out?",
        [],
        FACTS,
        "Oja Stores",
        generate=lambda prompt, system: "Coca-Cola 50cl runs out Sat 19 Dec; 95 left.",
    )
    assert reply["unchecked"] == []


def test_made_up_numbers_are_retried_then_flagged():
    calls = []

    def generate(prompt, system):
        calls.append(prompt)
        return "Order 300 crates."

    reply = ask("How much Coke?", [], FACTS, "Oja Stores", generate=generate)
    assert len(calls) == 2 and "300" in calls[1]
    assert reply["unchecked"] == ["300"]
