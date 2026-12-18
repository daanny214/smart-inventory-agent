"""A short good-morning note for the owner: what to approve today and why.

Gemini writes it when a key is set, from the plan's facts only. If it uses a number that isn't
in the facts, the template note is used instead.
"""

import json

from llm import gemini
from llm.checks import unexpected_numbers

from .plan import DailyPlan

SYSTEM = (
    "You are the stock assistant of a small Lagos shop. Write a good-morning note to the owner: "
    "3 to 5 short sentences, plain English, no emojis, no lists. Say what to approve today, "
    "what is urgent and why, and any price worth a look. Use only the facts given and copy "
    "every number exactly; never add, round or work out a number yourself."
)


def facts(plan: DailyPlan) -> dict:
    data = plan.to_dict()
    send = [o for o in data["orders"] if o["status"] != "wait"]
    return {
        "day": f"{plan.day:%A %d %B}",
        "orders_to_approve": len(send),
        "total_naira": f"{sum(o['total'] for o in send):,.0f}",
        "orders": [
            {
                "supplier": o["supplier"],
                "total_naira": f"{o['total']:,.0f}",
                "urgent_items": [line["name"] for line in o["lines"] if line["urgent"]],
                "below_minimum": o["status"] == "order_below_minimum",
            }
            for o in send
        ],
        "waiting_suppliers": [o["supplier"] for o in data["orders"] if o["status"] == "wait"],
        "busiest_items": [
            {"product": line["name"], "reason": line["reason"]}
            for o in send
            for line in o["lines"]
            if "busier than usual" in line["reason"]
        ][:3],
        "price_alerts": [
            {"product": a["name"], "percent_gap": f"{abs(a['gap']):.0%}", "we_are": a["alert"]}
            for a in data["price_alerts"]
        ],
    }


def template_brief(plan: DailyPlan) -> str:
    f = facts(plan)
    if not f["orders_to_approve"]:
        note = f"Good morning. No orders to approve on {f['day']}."
    else:
        count = f["orders_to_approve"]
        orders = "1 order" if count == 1 else f"{count} orders"
        note = f"Good morning. {orders} to approve today, ₦{f['total_naira']} in all."
    urgent = [item for o in f["orders"] for item in o["urgent_items"]]
    if urgent:
        note += f" Urgent: {', '.join(urgent)}."
    if f["price_alerts"]:
        top = f["price_alerts"][0]
        note += f" {top['product']} is {top['percent_gap']} {top['we_are']} than competitors."
    return note


def write_brief(plan: DailyPlan, generate=None) -> tuple[str, str]:
    """(note, source): "gemini", or "template" with the reason."""
    if generate is None:
        if not gemini.available():
            return template_brief(plan), "template (no Gemini key)"
        generate = gemini.generate
    data = json.dumps(facts(plan), indent=2)
    try:
        text = generate("Today's facts:\n" + data, system=SYSTEM)
    except gemini.GeminiError as error:
        return template_brief(plan), f"template ({error})"
    if extra := unexpected_numbers(text, [data]):
        return template_brief(plan), f"template (rejected numbers: {', '.join(sorted(extra))})"
    return text, "gemini"
