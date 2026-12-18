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

1. Data center: realistic fake shop data
2. Forecasting, with measured accuracy
3. Agent loop
4. Purchase orders, approved by the owner
5. Dashboard
6. A real shop
