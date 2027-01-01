import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router";

import { StockBar } from "../components/stock-bar";
import { Loaded, PageHead } from "../components/ui";
import { fmt, title } from "../lib/format";
import { useStock, useToday } from "../lib/queries";
import type { StockRow } from "../lib/types";

const STATUS = [
  { value: "", label: "All" },
  { value: "critical", label: "Within 3 days" },
  { value: "warning", label: "This week" },
  { value: "on-order", label: "On order" },
  { value: "new", label: "New" },
];

const matches = (r: StockRow, status: string) => (status === "on-order" ? r.on_order > 0 : !status || r.status === status);

/** Stock health at a glance; each card filters the table to its products. */
const Health = ({ rows, onPick }: { rows: StockRow[]; onPick: (status: string) => void }) => {
  const count = (status: string) => rows.filter((r) => r.status === status).length;
  const cards = [
    { status: "critical", label: "Empty within 3 days", value: count("critical"), tone: "hot" },
    { status: "warning", label: "Empty this week", value: count("warning"), tone: "amber" },
    { status: "on-order", label: "On order", value: rows.filter((r) => r.on_order > 0).length, tone: "" },
    { status: "ok", label: "Fine for now", value: count("ok"), tone: "" },
  ];
  return (
    <div className="kpis">
      {cards.map((c) => (
        <button key={c.label} className="kpi" onClick={() => onPick(c.status)}>
          <span className="kpi-label">{c.label}</span>
          <span className={`kpi-value${c.value && c.tone ? ` ${c.tone}` : ""}`}>{c.value}</span>
        </button>
      ))}
    </div>
  );
};

/** What to do about a product, as a coloured label: act by a date, on order, fine or new. */
const StatusLabel = ({ r }: { r: StockRow }) => {
  if (r.status === "new") return <span className="pill">New · learning</span>;
  if (r.status === "ok") return <span className="pill green">Fine</span>;
  if (r.on_order > 0) return <span className="pill blue">On order</span>;
  const tone = r.status === "critical" ? "red" : "amber";
  return <span className={`pill ${tone}`}>{r.early_warning ? `Act by ${fmt(r.early_warning)}` : "Act soon"}</span>;
};

const Table = ({ rows, day }: { rows: StockRow[]; day: string }) => (
  <div className="table-wrap">
    <table className="table stack stock-table">
      <thead>
        <tr><th>Product</th><th>Supplier</th><th className="num">On shelf</th><th className="num">On the way</th><th className="num">A day</th><th>Runs out</th><th>Status</th></tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.product_id}>
            <td><Link to={`/stock/${r.product_id}`}>{r.name}</Link><span className="sub-cell">{title(r.category)}</span></td>
            <td>{r.supplier}</td>
            <td className="num">{r.on_hand}</td>
            <td className={r.on_order ? "num" : "num muted-cell"}>{r.on_order || "–"}</td>
            <td className="num">{r.daily_forecast.toFixed(1)}</td>
            <td><StockBar row={r} today={day} /></td>
            <td><StatusLabel r={r} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

export const StockPage = () => {
  const stock = useStock();
  const today = useToday();
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState("");
  const status = params.get("status") ?? "";
  const category = params.get("category") ?? "";
  const set = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
  };
  const categories = useMemo(() => [...new Set((stock.data ?? []).map((r) => r.category))], [stock.data]);

  return (
    <div className="page">
      <PageHead
        title="Stock"
        lead="Every product, soonest empty first. Runs out assumes no new orders beyond those already on the way."
        actions={<Link className="button pink" to="/stock/new">Add product</Link>}
      />
      {stock.data && <Health rows={stock.data} onPick={(value) => set("status", value)} />}
      <Loaded query={stock} what="stock">
        {(rows) => {
          const q = query.trim().toLowerCase();
          const shown = rows.filter((r) => matches(r, status) && (!category || r.category === category) && r.name.toLowerCase().includes(q));
          const tabs = STATUS.map((t) => ({ ...t, count: rows.filter((r) => matches(r, t.value)).length })).filter((t) => t.count || !t.value || t.value === status);
          return (
            <section className="card-box">
              <div className="toolbar">
                <div className="seg-tabs" role="tablist" aria-label="Filter by status">
                  {tabs.map((t) => (
                    <button key={t.value} role="tab" aria-selected={t.value === status} onClick={() => set("status", t.value)}>
                      {t.label} <span className="seg-count">{t.count}</span>
                    </button>
                  ))}
                </div>
                <label className="search">
                  <span className="sr">Search products</span>
                  <input id="search" type="search" placeholder="Search products" autoComplete="off" value={query} onChange={(e) => setQuery(e.target.value)} />
                </label>
                <label className="select">
                  <span className="sr">Category</span>
                  <select id="category" value={category} onChange={(e) => set("category", e.target.value)}>
                    <option value="">All categories</option>
                    {categories.map((c) => <option key={c} value={c}>{title(c)}</option>)}
                  </select>
                </label>
              </div>
              <div className="card-body flush">
                {shown.length && today.data ? (
                  <Table rows={shown} day={today.data.day} />
                ) : (
                  <p className="empty pad">{today.data ? "No products match." : "Loading…"}</p>
                )}
              </div>
              <p className="table-foot">{shown.length} of {rows.length} products</p>
            </section>
          );
        }}
      </Loaded>
    </div>
  );
};
