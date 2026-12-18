import { Link, useParams } from "react-router";

import { StockBar } from "../components/stock-bar";
import { Loaded, OrderPill, PageHead } from "../components/ui";
import { fmt, naira, pct, short } from "../lib/format";
import { useSupplier, useToday } from "../lib/queries";
import { LeadTimes } from "./suppliers";

export const SupplierPage = () => {
  const { id = "" } = useParams();
  const supplier = useSupplier(id);
  const today = useToday();
  return (
    <div className="page">
      <Loaded query={supplier} what="the supplier">
        {(s) => {
          const late = s.recent_deliveries.filter((d) => d.days_late > 0).length;
          return (
            <>
              <PageHead back={{ to: "/suppliers", label: "Suppliers" }} title={s.name} lead={`${s.area} · minimum order ${naira(s.min_order_naira)} · based on ${s.deliveries} deliveries`} />
              <div className="split">
                <section className="panel">
                  <h2 className="panel-title">Delivery time</h2>
                  <LeadTimes s={s} max={Math.max(s.safe_days, 1)} />
                  <p className="muted">
                    On time {s.on_time_rate === null ? "–" : pct(s.on_time_rate)} of the time. {late} of the last {s.recent_deliveries.length} deliveries came late.
                  </p>
                </section>
                <section className="panel">
                  <h2 className="panel-title">Orders</h2>
                  {s.orders.length ? (
                    <ul className="mini-list">
                      {s.orders.map((o) => (
                        <li key={o.number}>
                          <Link to={`/orders/${o.number}`}>{o.number}</Link>
                          <span>{naira(o.total)}</span>
                          <OrderPill status={o.status} />
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="muted">No orders drafted yet.</p>
                  )}
                  <p className="muted">{short(s.on_the_way_naira)} of stock on the way now.</p>
                </section>
              </div>
              <section className="section">
                <div className="section-head"><h2>Products from {s.name}</h2></div>
                <div className="table-wrap">
                  <table className="table stack">
                    <thead><tr><th>Product</th><th className="num">On shelf</th><th className="num">A day</th><th>Runs out</th></tr></thead>
                    <tbody>
                      {s.stock.map((r) => (
                        <tr key={r.product_id}>
                          <td><Link to={`/stock/${r.product_id}`}>{r.name}</Link></td>
                          <td className="num">{r.on_hand}</td>
                          <td className="num">{r.daily_forecast.toFixed(1)}</td>
                          <td>{today.data && <StockBar row={r} today={today.data.day} />}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
              <section className="section">
                <div className="section-head"><h2>Recent deliveries</h2></div>
                <div className="table-wrap">
                  <table className="table stack">
                    <thead><tr><th>Product</th><th className="num">Quantity</th><th>Ordered</th><th>Expected</th><th>Arrived</th></tr></thead>
                    <tbody>
                      {s.recent_deliveries.map((d, i) => (
                        <tr key={i}>
                          <td>{d.product}</td>
                          <td className="num">{d.quantity}</td>
                          <td>{fmt(d.order_date)}</td>
                          <td>{fmt(d.expected_date)}</td>
                          <td>{fmt(d.delivered_date)}{d.days_late > 0 && <span className="tag urgent">{d.days_late} {d.days_late === 1 ? "day" : "days"} late</span>}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          );
        }}
      </Loaded>
    </div>
  );
};
