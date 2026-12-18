import { Link } from "react-router";

import { OrderCard } from "../components/order-card";
import { Legend, SalesChart } from "../components/sales-chart";
import { StockBar } from "../components/stock-bar";
import { Figures, Loaded, Section } from "../components/ui";
import { naira, plural, short } from "../lib/format";
import { useOrders, usePrices, useProduct, useStock, useToday } from "../lib/queries";
import type { StockRow, Today as TodayData } from "../lib/types";

const headline = (t: TodayData) =>
  t.orders_to_approve
    ? `${plural(t.orders_to_approve, "order")} to approve, ${short(t.pending_total)} in all`
    : t.orders_to_send
      ? `${plural(t.orders_to_send, "order")} approved and waiting to be sent`
      : "Nothing needs you right now";

/** The busiest product that is about to run out: the header's story. */
const pickHero = (stock: StockRow[]) =>
  [...stock].filter((r) => r.status === "critical").sort((a, b) => b.daily_forecast - a.daily_forecast)[0] ?? stock[0];

const Hero = ({ id }: { id: string }) => {
  const product = useProduct(id);
  if (!product.data) return <div className="hero-chart placeholder" />;
  const p = product.data;
  return (
    <figure className="hero-chart">
      <figcaption>
        <Link to={`/stock/${p.product_id}`}><b>{p.name}</b></Link>: about {Math.round(p.daily_forecast)} a day over the next
        two weeks, {p.on_hand} on the shelf.
      </figcaption>
      <SalesChart product={p} className="hero-plot" />
      <Legend />
    </figure>
  );
};

export const TodayPage = () => {
  const today = useToday();
  const stock = useStock();
  const drafts = useOrders("draft");
  const prices = usePrices();
  const hero = stock.data && pickHero(stock.data);

  return (
    <>
      <div className="top">
        <div className="hero">
          {hero ? <Hero id={hero.product_id} /> : <div className="hero-chart placeholder" />}
          <div className="finding">
            <Loaded query={today} what="today's plan">
              {(t) => (
                <>
                  <h1>{headline(t)}</h1>
                  <p className="brief">{t.brief.text}</p>
                  <p className="source">
                    {t.brief.source === "gemini"
                      ? "Written by Gemini from the agent's plan. Every number was checked against it."
                      : "Standard summary. Add a Gemini key for a written note."}{" "}
                    Planned at {new Date(t.last_run.ran_at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })} ({t.last_run.trigger}).
                  </p>
                </>
              )}
            </Loaded>
          </div>
        </div>
        {today.data && (
          <Figures
            items={[
              { label: "Urgent items", value: today.data.urgent_items, hot: today.data.urgent_items > 0, to: "/orders?status=draft" },
              { label: "Empty within 3 days", value: today.data.running_out_soon, hot: today.data.running_out_soon > 0, to: "/stock?status=critical" },
              { label: "Empty this week", value: today.data.running_out_this_week, to: "/stock?status=warning" },
              { label: "Prices to look at", value: today.data.price_alerts, to: "/prices" },
            ]}
          />
        )}
      </div>

      <div className="page">
        <Section title="Approve today's orders" more={{ to: "/orders", label: "All orders" }}>
          <Loaded query={drafts} what="orders">
            {(orders) =>
              orders.length ? (
                <div className="orders">{orders.map((o) => <OrderCard key={o.number} order={o} />)}</div>
              ) : (
                <p className="empty">Every order is dealt with. The agent plans again tomorrow morning.</p>
              )
            }
          </Loaded>
        </Section>

        <div className="split">
          <Section title="Running out first" more={{ to: "/stock", label: "All stock" }}>
            <Loaded query={stock} what="stock">
              {(rows) => (
                <ol className="stock-list compact">
                  {rows.slice(0, 8).map((r) => (
                    <li key={r.product_id}>
                      <Link to={`/stock/${r.product_id}`}>
                        <span className="name">{r.name}</span>
                        {today.data && <StockBar row={r} today={today.data.day} />}
                      </Link>
                    </li>
                  ))}
                </ol>
              )}
            </Loaded>
          </Section>
          <Section title="Prices to look at" more={{ to: "/prices", label: "All prices" }}>
            <Loaded query={prices} what="prices">
              {(alerts) =>
                alerts.length ? (
                  <ul className="mini-list">
                    {alerts.slice(0, 5).map((p) => (
                      <li key={p.product_id}>
                        <Link to={`/stock/${p.product_id}`}>{p.name}</Link>
                        <span>{naira(p.our_price)} vs {naira(p.competitor_avg)}</span>
                        <b>{Math.round(Math.abs(p.gap) * 100)}% {p.alert}</b>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="empty">Every price is within 8% of the competition.</p>
                )
              }
            </Loaded>
          </Section>
        </div>
      </div>
    </>
  );
};
