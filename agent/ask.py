"""Chat with the owner about the shop: grounded in today's facts, free to give general advice,
and with every number about the shop checked against the facts."""

import re
from datetime import date, timedelta

from forecasting.features import FLAGS, calendar_features
from llm.checks import numbers_in, unexpected_numbers

EVENTS = {
    "payday": "salary week",
    "december_rush": "Christmas rush",
    "december_build": "December build-up",
    "holiday_closed": "public holiday",
    "new_year_eve": "New Year build-up",
    "school_prep": "back-to-school shopping",
    "school_rush": "schools just resumed",
    "ramadan": "Ramadan",
    "eid": "Eid",
    "easter": "Easter",
    "holy_week": "Holy Week",
}
# Pack sizes in general advice ("1.5L bottles", "500g") aren't claims about the shop.
SIZES = re.compile(r"\d[\d.,]*\s?(?:ml|cl|l|g|kg)\b", re.IGNORECASE)
LOOK_AHEAD = 14
SALES_DAYS = 28
RECEIPTS_SHOWN = 40
ORDER_STEPS = {
    "draft": "drafted by the agent, waiting for the owner's approval",
    "approved": "approved by the owner, not yet sent to the supplier",
    "sent": "sent to the supplier, goods on the way",
    "received": "goods received and put on the shelf",
    "rejected": "rejected by the owner",
    "expired": "an old draft, replaced by a later day's plan",
}

SYSTEM = """You are the shop assistant inside the stock app of {shop}, a provisions shop in Lagos, \
Nigeria. You talk with the owner like a smart, friendly business advisor who knows this shop \
well, the way ChatGPT would, but focused on running this shop.

How to answer:
- For anything about this shop (stock, sales, orders, suppliers, prices, margins), use the facts \
below. Every number about the shop must come from the facts, written the same way. Don't invent \
shop numbers; if you need one that isn't there, say you don't have it.
- You may also use your general knowledge of Nigerian retail, customers, brands, seasons and \
running a shop: for example which products are worth adding, how to handle the festive rush, or \
how to talk to a late supplier. When you do, say it's general advice and don't give made-up \
prices or quantities for it.
- Explain your reasoning briefly. If the owner asks "are you sure?" or pushes back, check the \
facts again and say how you know, or correct yourself; don't just repeat the answer.
- Be clear and practical. Short paragraphs or a short list; **bold** the key point. Use Naira \
(₦). No headings, no greeting at the start of every reply.

Facts about the shop, as of today:
{facts}"""


def say_day(d: date) -> str:
    return f"{d:%a} {d.day} {d:%b}"


def upcoming(today: date) -> list[str]:
    days = [today + timedelta(days=i) for i in range(1, LOOK_AHEAD + 1)]
    flags = calendar_features(days)
    out = []
    for name in FLAGS:
        if name in EVENTS and flags[name].any():
            on = [d for d in days if flags.loc[d, name]]
            out.append(f"{EVENTS[name]}: {say_day(on[0])} to {say_day(on[-1])}")
    return out


def facts(
    shop: str,
    today: date,
    stock: list[dict],
    orders: list[dict],
    prices: list[dict],
    suppliers: list[dict],
    sales: list[dict] | None = None,
    till: dict | None = None,
) -> str:
    """Today's facts as plain lines the model can quote from."""
    lines = [f"Shop: {shop}. Today is {say_day(today)}.", "", "Coming up in the next two weeks:"]
    lines += [f"- {e}" for e in upcoming(today)] or ["- nothing special"]

    if till:
        paid = ", ".join(f"{k} ₦{v:,.0f}" for k, v in till["by_payment"].items() if v)
        lines += [
            "",
            f"At the till today so far: ₦{till['total']:,.0f} from {till['sales']} sales, "
            f"{till['items']} items" + (f" ({paid})" if paid else "") + ".",
        ]
        if till.get("products"):
            lines += ["Sold today so far, by product:"]
            lines += [
                f"- {p['name']}: {p['quantity']} sold, ₦{p['amount']:,.0f}"
                for p in till["products"]
            ]
        if till.get("receipts"):
            lines += ["Today's sales, newest first (time, served by, paid by, items, total):"]
            for r in till["receipts"][:RECEIPTS_SHOWN]:
                items = ", ".join(f"{x['quantity']} {x['name']}" for x in r["lines"])
                lines.append(
                    f"- {r['at'][11:16]}, {r['cashier']}, {r['payment']}: {items}; "
                    f"₦{r['total']:,.0f}"
                )
    if sales:
        lines += ["", f"Sales in the last {SALES_DAYS} days, best first (units, takings, margin):"]
        for s in sorted(sales, key=lambda s: -s["takings"]):
            lines.append(
                f"- {s['name']} ({s['category']}): {s['units']} sold, ₦{s['takings']:,.0f}, "
                f"margin {round(s['margin'] * 100)}%"
            )
        by_category: dict[str, float] = {}
        for s in sales:
            by_category[s["category"]] = by_category.get(s["category"], 0) + s["takings"]
        lines += ["", f"Takings by category in the last {SALES_DAYS} days:"]
        for category, takings in sorted(by_category.items(), key=lambda kv: -kv[1]):
            lines.append(f"- {category}: ₦{takings:,.0f}")

    lines += ["", "Stock (on hand, on the way, expected sales a day, when the shelf runs out):"]
    for r in stock:
        out = say_day(r["likely_out"]) if r["likely_out"] else "not within two weeks"
        lines.append(
            f"- {r['name']} ({r['category']}, from {r['supplier']}): {r['on_hand']} on hand, "
            f"{r['on_order']} on the way, about {round(r['daily_forecast'])} a day, runs out {out}"
        )
    lines += ["", "Today's purchase orders, with every step the owner took and when:"]
    for o in orders:
        items = ", ".join(f"{line['cases']} cases of {line['name']}" for line in o["lines"])
        steps = "; ".join(
            f"{ORDER_STEPS.get(step['status'], step['status'])} at {step['at'][11:16]}"
            for step in o.get("history", [])
        )
        lines.append(
            f"- {o['number']} to {o['supplier']}, ₦{o['total']:,.0f}: {items}. "
            f"Now: {ORDER_STEPS.get(o['status'], o['status'])}" + (f" ({steps})" if steps else "")
        )
    lines += ["", "Prices more than 8% away from competitors:"]
    for p in prices:
        lines.append(
            f"- {p['name']}: ₦{p['our_price']:,.0f} here, ₦{p['competitor_avg']:,.0f} at "
            f"competitors, {abs(round(p['gap'] * 100))}% {p['alert']}"
        )
    lines += ["", "Suppliers:"]
    for s in suppliers:
        lines.append(
            f"- {s['name']} ({s['area']}): promises {s['promised_days']} days, usually takes "
            f"{s['typical_days']}, minimum order ₦{s['min_order_naira']:,.0f}"
        )
    return "\n".join(lines)


def system_prompt(shop: str, facts_text: str) -> str:
    return SYSTEM.format(shop=shop, facts=facts_text)


def turns(history: list[dict], question: str) -> list[dict]:
    """The conversation in Gemini's shape: owner turns are "user", assistant turns "model"."""
    out = [
        {"role": "user" if m["role"] == "owner" else "model", "text": m["text"]}
        for m in history[-12:]
    ]
    return out + [{"role": "user", "text": question}]


def unchecked(answer: str, facts_text: str, question: str, history: list[dict]) -> list[str]:
    """Numbers in the answer found nowhere in the facts or the conversation."""
    said = [m["text"] for m in history]
    sizes = numbers_in(" ".join(SIZES.findall(answer)))
    return sorted(unexpected_numbers(answer, [facts_text, question, *said]) - sizes)
