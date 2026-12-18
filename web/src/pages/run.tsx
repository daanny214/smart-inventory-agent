import { Link, useParams } from "react-router";

import { Loaded, PageHead } from "../components/ui";
import { naira, short, title } from "../lib/format";
import { useRun } from "../lib/queries";

const DECISION = { order: "Order today", order_below_minimum: "Order today, below their minimum", wait: "Wait: below their minimum and nothing urgent" };

export const RunPage = () => {
  const { id = "" } = useParams();
  const run = useRun(id);
  return (
    <div className="page">
      <Loaded query={run} what="the plan">
        {(r) => (
          <>
            <PageHead
              back={{ to: "/agent", label: "Agent" }}
              title={`Plan of ${new Date(r.ran_at).toLocaleString("en-GB", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}`}
              lead={`${title(r.trigger)} · took ${r.seconds}s · stocked ${Math.round(r.settings.service_level * 100)}% of the time, ${r.settings.extra_cover_days} extra days, urgent at ${Math.round(r.settings.urgent_chance * 100)}%`}
            />
            <div className="panel">
              <p className="brief-dark">{r.brief.text}</p>
            </div>
            {r.plan.orders.map((o) => (
              <section className="section" key={o.supplier_id}>
                <div className="section-head">
                  <h2><Link to={`/suppliers/${o.supplier_id}`}>{o.supplier}</Link></h2>
                  <span className={`decision is-${o.status}`}>{DECISION[o.status]} · {short(o.total)}</span>
                </div>
                <div className="table-wrap">
                  <table className="table stack">
                    <thead><tr><th>Product</th><th className="num">Cases</th><th>Why</th><th className="num">Value</th></tr></thead>
                    <tbody>
                      {o.lines.map((l) => (
                        <tr key={l.product_id}>
                          <td><Link to={`/stock/${l.product_id}`}>{l.name}</Link>{l.urgent && <span className="tag urgent">Urgent</span>}{l.top_up && <span className="tag topup">Top-up</span>}</td>
                          <td className="num">{l.cases}</td>
                          <td className="why-cell">{title(l.reason)}</td>
                          <td className="num">{naira(l.value)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            ))}
            {!r.plan.orders.length && <p className="empty">No orders were needed.</p>}
          </>
        )}
      </Loaded>
    </div>
  );
};
