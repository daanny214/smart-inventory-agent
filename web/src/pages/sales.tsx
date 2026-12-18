import { Fragment, useState } from "react";
import { Link } from "react-router";

import { Card, Empty, Loaded, PageHead } from "../components/ui";
import { naira, plural } from "../lib/format";
import { useSales } from "../lib/queries";
import type { Payment } from "../lib/types";

const PAYMENT_LABEL: Record<Payment, string> = { cash: "Cash", transfer: "Transfer", card: "Card (POS)" };
const time = (at: string) => new Date(at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });

/** What the till took on one day, sale by sale. */
export const SalesPage = () => {
  const [day, setDay] = useState<string>("");
  const [open, setOpen] = useState<string | null>(null);
  const sales = useSales(day || undefined);
  return (
    <div className="page">
      <PageHead
        title="Sales"
        lead="Everything sold at the till. The agent learns from each finished day."
        actions={
          <>
            <input type="date" aria-label="Day" value={day || sales.data?.takings.day || ""} onChange={(e) => setDay(e.target.value)} />
            <Link className="button pink" to="/sell">Open the till</Link>
          </>
        }
      />
      <Loaded query={sales} what="sales">
        {({ takings: t, receipts }) => (
          <>
            <div className="kpis">
              <div className="kpi"><span className="kpi-label">Takings</span><span className="kpi-value">{naira(t.total)}</span><span className="kpi-note">{plural(t.sales, "sale")} · {plural(t.items, "item")}</span></div>
              {(Object.keys(PAYMENT_LABEL) as Payment[]).map((p) => (
                <div key={p} className="kpi"><span className="kpi-label">{PAYMENT_LABEL[p]}</span><span className="kpi-value">{naira(t.by_payment[p])}</span><span className="kpi-note">{t.total ? Math.round((t.by_payment[p] / t.total) * 100) : 0}% of takings</span></div>
              ))}
            </div>
            <div className="dash">
              <div className="dash-main">
                <Card title="Sales" flush>
                  {receipts.length ? (
                    <table className="table">
                      <thead><tr><th>Time</th><th>Sale</th><th>Served by</th><th>Paid by</th><th className="num">Items</th><th className="num">Total</th></tr></thead>
                      <tbody>
                        {receipts.map((r) => (
                          <Fragment key={r.id}>
                            <tr className="clickable" onClick={() => setOpen(open === r.id ? null : r.id)} aria-expanded={open === r.id}>
                              <td>{time(r.at)}</td>
                              <td>{r.id}</td>
                              <td>{r.cashier}</td>
                              <td>{PAYMENT_LABEL[r.payment]}</td>
                              <td className="num">{r.lines.reduce((s, l) => s + l.quantity, 0)}</td>
                              <td className="num"><b>{naira(r.total)}</b></td>
                            </tr>
                            {open === r.id && (
                              <tr className="detail-row">
                                <td colSpan={6}>
                                  <ul className="receipt-lines">
                                    {r.lines.map((l) => (
                                      <li key={l.product_id}><span>{l.quantity} × <Link to={`/stock/${l.product_id}`}>{l.name}</Link> at {naira(l.unit_price)}</span><b>{naira(l.quantity * l.unit_price)}</b></li>
                                    ))}
                                  </ul>
                                </td>
                              </tr>
                            )}
                          </Fragment>
                        ))}
                      </tbody>
                    </table>
                  ) : (
                    <Empty>No sales on this day yet.</Empty>
                  )}
                </Card>
              </div>
              <div className="dash-side">
                <Card title="By staff">
                  {Object.keys(t.by_cashier).length ? (
                    <ul className="mini-list">
                      {Object.entries(t.by_cashier).sort((a, b) => b[1] - a[1]).map(([name, amount]) => <li key={name}><span>{name}</span><b>{naira(amount)}</b></li>)}
                    </ul>
                  ) : (
                    <p className="muted">Nobody has sold anything yet.</p>
                  )}
                </Card>
              </div>
            </div>
          </>
        )}
      </Loaded>
    </div>
  );
};
