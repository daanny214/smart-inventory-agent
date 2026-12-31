import { Link } from "react-router";

import { Legend, SalesChart } from "../components/sales-chart";
import { StockBar } from "../components/stock-bar";
import { Card, Loaded, PageHead } from "../components/ui";
import { fmt, naira, plural } from "../lib/format";
import { useOrderAction, useOrders, usePrices, useProduct, useRunAgent, useStock, useToday } from "../lib/queries";
import type { Order, StockRow, Today } from "../lib/types";

/** The busiest product that is about to run out. */
const pickHero = (stock: StockRow[]) =>
  [...stock].filter((r) => r.status === "critical").sort((a, b) => b.daily_forecast - a.daily_forecast)[0] ?? stock[0];

/** "Good morning" before noon, "Good afternoon" until 5pm, then "Good evening". */
const greeting = (now = new Date()) => {
  const h = now.getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
};

const time = (iso: string) => new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });

const Kpis = ({ t }: { t: Today }) => {
  const items = [
    { label: "To approve", value: naira(t.pending_total), note: plural(t.orders_to_approve, "order"), to: "/orders" },
    { label: "Urgent items", value: t.urgent_items, note: "in today's orders", to: "/orders", hot: t.urgent_items > 0 },
    { label: "Empty within 3 days", value: t.running_out_soon, note: `${t.running_out_this_week} this week`, to: "/stock?status=critical", hot: t.running_out_soon > 0 },
    { label: "Prices to look at", value: t.price_alerts, note: "more than 8% off nearby shops", to: "/prices", warn: t.price_alerts > 0 },
  ];
  return (
    <div className="kpis">
      {items.map((k) => (
        <Link className="kpi" key={k.label} to={k.to}>
          <span className="kpi-label">{k.label}</span>
          <span className={`kpi-value${"hot" in k && k.hot ? " hot" : ""}${"warn" in k && k.warn ? " amber" : ""}`}>{k.value}</span>
          <span className="kpi-note">{k.note}</span>
        </Link>
      ))}
    </div>
  );
};

const ApproveRow = ({ o }: { o: Order }) => {
  const action = useOrderAction();
  const urgent = o.lines.filter((l) => l.urgent).length;
  return (
    <tr>
      <td>
        <Link to={`/orders/${o.number}`}>{o.supplier}</Link>
        <span className="sub-cell">{o.number} · {plural(o.lines.length, "product")}</span>
      </td>
      <td className="nowrap">{fmt(o.expected_date)}</td>
      <td>{urgent > 0 ? <span className="pill red">{urgent} urgent</span> : <span className="muted-cell">On time</span>}</td>
      <td className="num strong">{naira(o.total)}</td>
      <td className="num">
        <div className="row-actions">
          <Link className="button ghost sm" to={`/orders/${o.number}`}>Review</Link>
          <button className="button primary sm" disabled={action.isPending} onClick={() => action.mutate({ number: o.number, act: "approve" })}>
            Approve
          </button>
        </div>
      </td>
    </tr>
  );
};

const HeroChart = ({ id }: { id: string }) => {
  const product = useProduct(id);
  if (!product.data) return <p className="empty">Loading…</p>;
  const p = product.data;
  return (
    <>
      <p className="chart-note">
        <Link to={`/stock/${p.product_id}`}>{p.name}</Link>: about {Math.round(p.daily_forecast)} a day, {p.on_hand} on the shelf.
      </p>
      <SalesChart product={p} className="detail-plot" />
      <Legend />
    </>
  );
};

export const TodayPage = () => {
  const today = useToday();
  const stock = useStock();
  const drafts = useOrders("draft");
  const prices = usePrices();
  const run = useRunAgent();
  const hero = stock.data && pickHero(stock.data);

  return (
    <div className="page">
      <PageHead
        title={greeting()}
        lead={
          today.data &&
          `The agent planned at ${time(today.data.last_run.ran_at)}. ${
            today.data.orders_to_approve
              ? `${plural(today.data.orders_to_approve, "order")} ${today.data.orders_to_approve === 1 ? "needs" : "need"} you.`
              : "Nothing needs you right now."
          }`
        }
        actions={
          <>
            <button className="button ghost" disabled={run.isPending} onClick={() => run.mutate()}>
              {run.isPending ? "Planning…" : "Plan again"}
            </button>
            {!!today.data?.orders_to_approve && (
              <Link className="button primary" to="/orders">Review orders →</Link>
            )}
          </>
        }
      />
      <Loaded query={today} what="today's plan">{(t) => <Kpis t={t} />}</Loaded>

      <div className="dash">
        <div className="dash-main">
          <Card title="Orders waiting for you" more={{ to: "/orders", label: "All orders" }} flush>
            <Loaded query={drafts} what="orders">
              {(orders) =>
                orders.length ? (
                  <div className="table-wrap">
                    <table className="table stack">
                      <thead><tr><th>Supplier</th><th>Arrives</th><th>Urgency</th><th className="num">Total</th><th className="num"><span className="sr">Actions</span></th></tr></thead>
                      <tbody>{orders.map((o) => <ApproveRow key={o.number} o={o} />)}</tbody>
                    </table>
                  </div>
                ) : (
                  <p className="empty pad">All orders are dealt with. The agent plans again tomorrow morning.</p>
                )
              }
            </Loaded>
          </Card>
          <Card title="Next to run out" more={hero ? { to: `/stock/${hero.product_id}`, label: "Open product" } : undefined}>
            {hero ? <HeroChart id={hero.product_id} /> : <p className="empty">Loading…</p>}
          </Card>
        </div>

        <div className="dash-side">
          <section className="agent-note" aria-labelledby="note-title">
            <header>
              <span className="agent-mark" aria-hidden="true">
                <svg viewBox="0 0 20 20"><path d="M10 2v3M10 15v3M2 10h3M15 10h3M4.5 4.5l2 2M13.5 13.5l2 2M4.5 15.5l2-2M13.5 6.5l2-2" /></svg>
              </span>
              <span>
                <h2 id="note-title">Morning note</h2>
                {today.data && <small>From the agent · {time(today.data.last_run.ran_at)}</small>}
              </span>
            </header>
            <Loaded query={today} what="the note">
              {(t) => (
                <>
                  <p className="note-text">{t.brief.text}</p>
                  <p className="note-check">
                    {t.brief.source === "gemini" ? "Written by Gemini · every number checked against the plan" : "Standard summary · add a Gemini key for a written note"}
                  </p>
                </>
              )}
            </Loaded>
            <Link className="note-ask" to="/ask">Ask a follow-up</Link>
          </section>
          <Card title="Running out first" more={{ to: "/stock", label: "View all" }} flush>
            <Loaded query={stock} what="stock">
              {(rows) => (
                <ul className="list runout">
                  {rows.slice(0, 6).map((r) => (
                    <li key={r.product_id}>
                      <Link to={`/stock/${r.product_id}`}>
                        <span className="name">{r.name}</span>
                        {today.data && <StockBar row={r} today={today.data.day} />}
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </Loaded>
          </Card>
          <Card title="Prices to look at" more={{ to: "/prices", label: "View all" }} flush>
            <Loaded query={prices} what="prices">
              {(alerts) =>
                alerts.length ? (
                  <ul className="list">
                    {alerts.slice(0, 4).map((p) => (
                      <li key={p.product_id}>
                        <Link to={`/stock/${p.product_id}`}>
                          <span className="name">{p.name}</span>
                          <span className="list-end"><b>{Math.round(Math.abs(p.gap) * 100)}% {p.alert}</b><small>{naira(p.our_price)} vs {naira(p.competitor_avg)}</small></span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="empty pad">Every price is within 8% of the competition.</p>
                )
              }
            </Loaded>
          </Card>
        </div>
      </div>
    </div>
  );
};
