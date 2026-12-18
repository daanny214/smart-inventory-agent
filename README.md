# Smart Inventory Agent

An agent for small Nigerian shops. Every morning it forecasts what will run out, decides what to
order from which supplier and why, and drafts purchase orders and supplier messages for the
owner to approve.

## Results

The last 120 days replayed twice, with the same customers and the same supplier delays:

| | Owner's rule of thumb | Agent |
|---|---|---|
| Product-days sold out | 5.6% | **0.5%** |
| Sales lost to empty shelves | ₦2.89M | **₦0.20M** |
| Average stock held | ₦2.49M | ₦3.92M |
| Supplier trips | 277 | **268** |

The extra stock, mostly ahead of the December rush, costs far less than the ~₦500k of profit
saved.

Forecast error over thirteen two-week forecasts (WAPE, lower is better): moving average 30.7%,
**this model 26.9%**, best possible 24.2%.

## How it works

- **Data center:** a simulated Lagos shop (42 products, 4 suppliers, one year) with salary week,
  December, school resumption, Ramadan, Eid, Easter, inflation, competitor prices and late
  suppliers built in. It stands in for a real shop behind one interface (`sources/`). The
  hidden answers live in `truth/` and are used only for scoring.
- **Forecasting:** a Poisson regression per product learns those calendar and price effects.
  Sold-out days are left out of training, because they show stock, not demand.
- **Agent:** learns each supplier's real delivery time, orders when stock plus orders on the way
  won't cover customers until a new order arrives (95% chance), groups orders to meet supplier
  minimums, flags prices out of line with competitors, and explains every line.
- **Orders:** one draft purchase order per supplier. The owner approves or rejects it, then
  sends the WhatsApp message. Nothing goes out on its own.
- **Gemini** writes the supplier messages and the owner's morning note. Every number in its text
  is checked against the order; if it adds or changes one, a plain template is used instead.
- **The app:** Today (what needs the owner), Sell (the till), Sales, Orders, Stock and each
  product (add, edit, count), Suppliers, Prices, Ask the agent (a chat that knows the shop;
  numbers checked), Agent (run it now, past plans, settings) and Performance. The server plans
  every morning on a schedule.
- **The shop's records** live in `state/shop.db` (SQLite). On first run it is filled with the
  sample history; from then on every sale, new product and delivery is real, and the agent
  learns from each finished day.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest

cd web && pnpm install && pnpm build && cd ..
python -m api                    # the app at http://127.0.0.1:8000, plans daily at 07:00
python -m agent                  # morning note and today's plan
python -m orders draft           # draft orders; then: list, show, approve, reject, send
python -m agent.replay           # owner vs agent
python -m forecasting            # what runs out in the next 14 days
python -m forecasting.backtest   # forecast accuracy
python -m data_center.generate   # rebuild the shop data
```

For Gemini, copy `.env.example` to `.env` and add a free key from
[Google AI Studio](https://aistudio.google.com). Without one, templates are used.

To work on the app, run `python -m api` and `pnpm dev` in `web/` (http://localhost:5173).

## Layout

```
data_center/   simulated shop and its data
sources/       the data interface
forecasting/   forecasts, stockout outlook, backtest
agent/         reorder decisions, daily plan, settings, run log, morning note, Ask, replay
orders/        purchase orders, approval, supplier messages
llm/           Gemini client and number checks
api/           the server: API, daily schedule
web/           the app (React, Vite, TypeScript, React Query)
tests/
```

## Next

- A real shop

Python · pandas · statsmodels · APScheduler · Gemini · FastAPI · React
