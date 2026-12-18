# Smart Inventory Agent

An AI agent that watches a small shop's sales and stock every day, predicts what will run out, and drafts the purchase order for the owner to approve.

Built for small Nigerian shops: provision stores, pharmacies and supermarkets.

## How it works

```
Forecast models  →  what runs out, and when (numbers)
       ↓
Agent (Gemini)   →  uses the forecasts as tools, decides what to order, explains why
       ↓
Shop owner       →  approves the order; nothing is sent without approval
```

- **Forecasting** uses statistical models trained on the shop's sales, not an LLM guessing numbers.
- **The agent** runs on a schedule, weighs forecasts, stock, supplier delivery times and prices, and drafts orders and supplier messages.
- **Data** comes from the *data center*: realistic generated shop data (salary week, December, school resumption, Ramadan, inflation) behind one interface, so a real shop's data can replace it later without changing the agent.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## The data center

No real shop uses this yet, so the agent runs on a simulated one: a Lagos provision store with
42 products (Indomie, Peak Milk, Semovita, Coca-Cola…) and 4 suppliers, traded day by day for a
year.

```bash
python -m data_center.generate          # a year up to 2026-12-17 → data_center/data/
```

What the simulation builds in, for the forecaster to find:

- **Salary week** (25th to 3rd) busy, mid-month quiet; Saturdays busy, Sunday mornings quiet
- **December** rush for drinks, rice and oil; quiet Christmas and New Year's Day
- **School resumption** (January, April/May, September) for exercise books, biros and noodles
- **Ramadan** (dates, sugar, beverages), **Eid** and **Easter** shopping
- **Inflation** about 2% a month, with jumps after fuel price increases
- **Competitors** (a shop on the next street and an online store) whose prices pull customers away
- **Rain** keeps people home; now and then someone buys in bulk for a party
- **Suppliers** sometimes deliver late

The simulated owner reorders by rule of thumb and ignores the calendar, so the shop runs out on
about 6% of product-days. That's the problem the agent has to fix.

| File | What the agent sees |
|---|---|
| `products.csv` | product, category, case size, supplier, cost and selling price |
| `suppliers.csv` | promised delivery time, minimum order |
| `sales.csv` | units sold per product per day, price, whether it sold out |
| `stock.csv` | what's on the shelf today |
| `open_orders.csv` | ordered but not delivered yet |
| `deliveries.csv` | past orders: when they were expected and when they came |
| `competitor_prices.csv` | competitors' prices, weekly |

`truth/` holds the hidden answers: real demand, including customers turned away when the shelf was
empty, and how reliable each supplier really is. The agent never reads it; it's only used to score
forecasts and decisions.

## Forecasting

For each product, a Poisson regression learns from a year of sales how much the weekday, salary
week, December, school resumption, Ramadan, Eid, Easter and our price against competitors move
demand. Days the product sold out are left out of training: those sales show what was on the
shelf, not what customers wanted.

```bash
python -m forecasting            # what runs out in the next 14 days, and when
python -m forecasting.backtest   # how accurate the forecasts are
```

The outlook gives each product a chance of running out each day, from stock, orders due in and
the forecast: an **early warning** (20% chance) and a **likely** date (50%).

### Accuracy

Thirteen two-week forecasts (June to December 2026), scored against what customers really
wanted, including those turned away from an empty shelf. WAPE is total error as a share of
total demand (lower is better).

| Model | WAPE |
|---|---|
| Moving average (the shopkeeper's rule of thumb) | 30.7% |
| **Calendar Poisson** | **26.9%** |
| Best possible (only day-to-day chance left) | 24.2% |

The model closes about 60% of the gap between the rule of thumb and the best any model could
do. The biggest gains are on stationery (school resumption), drinks and noodles. Slow sellers
such as diapers stay hard: selling one a day, chance dominates.

## Stack

Python · pandas · statsmodels · APScheduler · Supabase (Postgres) · Gemini · FastAPI

## Layout

```
data_center/   generator + generated shop data
sources/       one data interface: data center now, real shops later
forecasting/   daily sales and stockout-date predictions per product
agent/         daily loop: check → decide → draft order
orders/        purchase-order drafts and supplier messages
api/           FastAPI for the dashboard
tests/
```

## Roadmap

1. ~~Data center: realistic fake shop data~~ ✓
2. ~~Forecasting, with measured accuracy~~ ✓
3. Agent loop
4. Purchase orders, approved by the owner
5. Dashboard
6. A real shop
