import { Link } from "react-router";

import { Loaded, PageHead } from "../components/ui";
import { naira, pct, short } from "../lib/format";
import { useSuppliers } from "../lib/queries";
import type { Supplier } from "../lib/types";

/** Promised, usual and safe delivery times on one scale. */
export const LeadTimes = ({ s, max }: { s: Supplier; max: number }) => (
  <div className="lts">
    {[
      { label: "Promised", days: s.promised_days, kind: "promised" },
      { label: "Usually", days: s.typical_days, kind: "typical" },
      { label: "Plan for", days: s.safe_days, kind: "safe" },
    ].map((row) => (
      <div className="lt" key={row.label}>
        <span>{row.label}</span>
        <span className="lead-track"><i className={row.kind} style={{ width: `${(row.days / max) * 100}%` }} /></span>
        <b>{row.days} {row.days === 1 ? "day" : "days"}</b>
      </div>
    ))}
  </div>
);

export const SuppliersPage = () => {
  const suppliers = useSuppliers();
  return (
    <div className="page">
      <PageHead title="Suppliers" lead="How long each one really takes, learned from past deliveries. The agent plans with the time 9 deliveries in 10 arrive within, not the promise." />
      <Loaded query={suppliers} what="suppliers">
        {(list) => {
          const max = Math.max(...list.map((s) => s.safe_days), 1);
          return (
            <div className="cards">
              {list.map((s) => (
                <Link className="card" key={s.supplier_id} to={`/suppliers/${s.supplier_id}`}>
                  <h2>{s.name}</h2>
                  <p className="muted">{s.area} · {s.products} products · minimum {naira(s.min_order_naira)}</p>
                  <LeadTimes s={s} max={max} />
                  <dl className="facts">
                    <div><dt>On time</dt><dd>{s.on_time_rate === null ? "–" : pct(s.on_time_rate)}</dd></div>
                    <div><dt>On the way now</dt><dd>{short(s.on_the_way_naira)}</dd></div>
                  </dl>
                </Link>
              ))}
            </div>
          );
        }}
      </Loaded>
    </div>
  );
};
