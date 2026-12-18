"""The WhatsApp message to the supplier for a purchase order.

Gemini writes it when a key is set; a template otherwise. Gemini's text is only used if every
item and quantity is in it and it has no number that isn't in the order. Otherwise the template
is used and the reason is kept.
"""

import json
import os
from collections.abc import Callable

from llm import gemini
from llm.checks import numbers_in, unexpected_numbers

from .drafts import PurchaseOrder

Generate = Callable[..., str]

SYSTEM = (
    "You write short WhatsApp messages from a small Lagos shop owner to a wholesale supplier. "
    "Warm, polite, plain Nigerian business English. No emojis. Under 90 words. "
    "List every item with its exact number of cases. Copy every number exactly as given, "
    "with no rounding, and add no numbers, prices or dates that aren't in the order."
)


def shop_name() -> str:
    gemini.load_env()
    return os.environ.get("SHOP_NAME", "Oja Stores")


def template_message(po: PurchaseOrder) -> str:
    items = "\n".join(
        f"- {line.cases} cases of {line.name} ({line.case_size} per case)" for line in po.lines
    )
    return (
        f"Good morning {po.supplier}. Please supply the following for {shop_name()} "
        f"(order {po.number}):\n{items}\n"
        f"Total: ₦{po.total:,.0f}. Kindly deliver by {po.expected_date:%A %d %B}. Thank you."
    )


def _facts(po: PurchaseOrder) -> dict:
    return {
        "shop": shop_name(),
        "supplier": po.supplier,
        "order_number": po.number,
        "deliver_by": f"{po.expected_date:%A %d %B}",
        "items": [
            {"product": line.name, "cases": line.cases, "per_case": line.case_size}
            for line in po.lines
        ],
        "total_naira": f"{po.total:,.0f}",
    }


def check_message(text: str, po: PurchaseOrder) -> str | None:
    """Why the AI message can't be used, or None if it's fine."""
    facts = _facts(po)
    extra = unexpected_numbers(text, [json.dumps(facts)])
    if extra:
        return f"numbers not in the order: {', '.join(sorted(extra))}"
    written = numbers_in(text)
    for line in po.lines:
        if line.name.lower() not in text.lower():
            return f"missing {line.name}"
        if str(line.cases) not in written:
            return f"missing the quantity for {line.name}"
    return None


def write_message(po: PurchaseOrder, generate: Generate | None = None) -> tuple[str, str]:
    """(message, source). Source is "gemini", or "template" with the reason if it fell back."""
    if generate is None:
        if not gemini.available():
            return template_message(po), "template (no Gemini key)"
        generate = gemini.generate
    try:
        text = generate(
            "Write the order message for these facts:\n" + json.dumps(_facts(po), indent=2),
            system=SYSTEM,
        )
    except gemini.GeminiError as error:
        return template_message(po), f"template ({error})"
    if problem := check_message(text, po):
        return template_message(po), f"template (Gemini's message rejected: {problem})"
    return text, "gemini"
