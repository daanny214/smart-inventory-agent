"""Answer the owner's questions about the shop from today's facts, with every number checked."""

from datetime import date, timedelta

from forecasting.features import FLAGS, calendar_features
from llm import gemini
from llm.checks import unexpected_numbers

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
LOOK_AHEAD = 14

SYSTEM = (
    "You are the stock assistant for {shop}, a provisions shop in Lagos. Answer the owner's "
    "question using only the facts given. Every number you write must appear in the facts, "
    "written the same way; don't work out new totals or percentages. Write dates the way the "
    "facts do. If the facts don't answer the question, say what you can't tell and what would "
    "help. Be brief and practical: at most 6 short sentences or a short list. Use Naira (₦). "
    "No greetings, no markdown headings."
)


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
) -> str:
    lines = [f"Shop: {shop}. Today is {say_day(today)}.", "", "Coming up in the next two weeks:"]
    lines += [f"- {e}" for e in upcoming(today)] or ["- nothing special"]
    lines += ["", "Stock (on hand, on the way, expected sales a day, when the shelf runs out):"]
    for r in stock:
        out = say_day(r["likely_out"]) if r["likely_out"] else "not within two weeks"
        lines.append(
            f"- {r['name']} ({r['category']}, from {r['supplier']}): {r['on_hand']} on hand, "
            f"{r['on_order']} on the way, about {round(r['daily_forecast'])} a day, runs out {out}"
        )
    lines += ["", "Today's purchase orders:"]
    for o in orders:
        items = ", ".join(f"{line['cases']} cases of {line['name']}" for line in o["lines"])
        lines.append(f"- {o['supplier']}: ₦{o['total']:,.0f}, {o['status']}: {items}")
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


def ask(question: str, history: list[dict], facts_text: str, shop: str, generate=None) -> dict:
    """{"answer", "source", "unchecked"}. Raises gemini.GeminiError if Gemini can't answer."""
    generate = generate or gemini.generate
    talk = "\n".join(f"{m['role'].title()}: {m['text']}" for m in history[-6:])
    prompt = f"Facts:\n{facts_text}\n\n{talk}\nOwner: {question}\nAssistant:"
    system = SYSTEM.format(shop=shop)
    allowed = [facts_text, question, talk]
    answer = generate(prompt, system=system)
    extra = unexpected_numbers(answer, allowed)
    if extra:
        retry = (
            f"{prompt}\n\n(Your last answer used numbers that are not in the facts: "
            f"{', '.join(sorted(extra))}. Answer again using only numbers from the facts.)"
        )
        answer = generate(retry, system=system)
        extra = unexpected_numbers(answer, allowed)
    return {"answer": answer, "source": "gemini", "unchecked": sorted(extra)}
