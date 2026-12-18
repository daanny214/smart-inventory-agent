# Smart Inventory Agent

An agent for small Nigerian shops. Every morning it forecasts what will run out, decides what to
order from which supplier and why, and leaves the plan for the owner to approve.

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

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest

python -m agent                  # today's plan
python -m agent.replay           # owner vs agent
python -m forecasting            # what runs out in the next 14 days
python -m forecasting.backtest   # forecast accuracy
python -m data_center.generate   # rebuild the shop data
```

## Layout

```
data_center/   simulated shop and its data
sources/       the data interface
forecasting/   forecasts, stockout outlook, backtest
agent/         reorder decisions, daily plan, replay
tests/
```

## Next

- Purchase orders and supplier messages, approved by the owner (with Gemini)
- Dashboard
- A real shop

Python · pandas · statsmodels · APScheduler
