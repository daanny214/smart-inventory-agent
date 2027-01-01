import { Link, useSearchParams } from "react-router";

import { Loaded, OrderPill, PageHead } from "../components/ui";
import { fmt, naira, plural } from "../lib/format";
import { useOrders } from "../lib/queries";

const TABS = [
  { status: "draft", label: "To approve" },
  { status: "approved", label: "To send" },
  { status: "sent", label: "Sent" },
  { status: "received", label: "Received" },
  { status: "rejected", label: "Rejected" },
  { status: "expired", label: "Expired" },
  { status: "", label: "All" },
];

export const OrdersPage = () => {
  const [params, setParams] = useSearchParams();
  const status = params.get("status") ?? "draft";
  const orders = useOrders(status || undefined);
  return (
    <div className="page">
      <PageHead title="Orders" lead="The agent drafts orders each morning. Nothing reaches a supplier until you approve it and send it." />
      <div className="tabs scroll" role="tablist">
        {TABS.map((t) => (
          <button key={t.label} role="tab" aria-selected={t.status === status} onClick={() => setParams(t.status ? { status: t.status } : { status: "" })}>
            {t.label}
          </button>
        ))}
      </div>
      <Loaded query={orders} what="orders">
        {(list) =>
          list.length ? (
            <div className="table-wrap">
              <table className="table stack">
                <thead>
                  <tr><th>Order</th><th>Supplier</th><th>Products</th><th>Deliver by</th><th className="num">Total</th><th>Status</th></tr>
                </thead>
                <tbody>
                  {list.map((o) => {
                    const urgent = o.lines.filter((l) => l.urgent).length;
                    return (
                      <tr key={o.number}>
                        <td><Link to={`/orders/${o.number}`}>{o.number}</Link></td>
                        <td><Link to={`/suppliers/${o.supplier_id}`}>{o.supplier}</Link></td>
                        <td>{plural(o.lines.length, "product")}{urgent > 0 && <span className="tag urgent">{urgent} urgent</span>}</td>
                        <td>{fmt(o.expected_date)}</td>
                        <td className="num">{naira(o.total)}</td>
                        <td><OrderPill status={o.status} /></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="empty">No orders here.</p>
          )
        }
      </Loaded>
    </div>
  );
};
