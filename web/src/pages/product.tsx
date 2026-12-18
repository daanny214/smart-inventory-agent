import { useState } from "react";
import { Link, useParams } from "react-router";

import { Legend, SalesChart } from "../components/sales-chart";
import { Loaded, PageHead, StockPill } from "../components/ui";
import { fmt, naira, plural, title, when } from "../lib/format";
import { useCountStock, useProduct, useToday } from "../lib/queries";

/** Set what is really on the shelf after counting it. */
const CountStock = ({ id, onHand, unit, close }: { id: string; onHand: number; unit: string; close: () => void }) => {
  const count = useCountStock();
  const [value, setValue] = useState(String(onHand));
  return (
    <form
      className="panel count"
      onSubmit={(e) => {
        e.preventDefault();
        count.mutate({ id, onHand: Number(value) }, { onSuccess: close });
      }}
    >
      <label className="field-row">
        <span>Counted on the shelf ({unit}s)</span>
        <input type="number" min={0} required autoFocus value={value} onChange={(e) => setValue(e.target.value)} />
      </label>
      <button className="button pink" disabled={count.isPending}>Save count</button>
      <button type="button" className="button ghost" onClick={close}>Cancel</button>
      {count.isError && <p className="error" role="alert">{count.error.message}</p>}
    </form>
  );
};

export const ProductPage = () => {
  const [counting, setCounting] = useState(false);
  const { id = "" } = useParams();
  const product = useProduct(id);
  const today = useToday();
  return (
    <div className="page">
      <Loaded query={product} what="the product">
        {(p) => {
          const avg = p.competitors.length ? p.competitors.reduce((s, c) => s + c.price, 0) / p.competitors.length : null;
          const margin = (p.selling_price - p.cost_price) / p.selling_price;
          return (
            <>
              <PageHead
                back={{ to: "/stock", label: "Stock" }}
                title={p.name}
                lead={<>{title(p.category)} · from <Link to={`/suppliers/${p.supplier_id}`}>{p.supplier}</Link> · {today.data ? when(p.likely_out, today.data.day) : ""}</>}
                actions={
                  <>
                    <StockPill status={p.status} />
                    <button className="button ghost" onClick={() => setCounting(true)}>Count stock</button>
                    <Link className="button ghost" to={`/stock/${p.product_id}/edit`}>Edit</Link>
                  </>
                }
              />
              {counting && <CountStock id={p.product_id} onHand={p.on_hand} unit={p.unit} close={() => setCounting(false)} />}
              {p.history.length ? (
                <div className="panel">
                  <SalesChart product={p} className="detail-plot tall" />
                  <Legend />
                </div>
              ) : (
                <p className="panel muted">New product: no finished days of sales yet. The agent starts forecasting it after two weeks of sales at the till.</p>
              )}
              <dl className="facts wide">
                <div><dt>On the shelf</dt><dd>{p.on_hand}</dd></div>
                <div><dt>On the way</dt><dd>{p.on_order}</dd></div>
                <div><dt>Forecast a day</dt><dd>{p.daily_forecast.toFixed(1)}</dd></div>
                <div><dt>Act by</dt><dd>{p.early_warning ? fmt(p.early_warning) : "No rush"}</dd></div>
              </dl>
              <div className="split">
                <section className="panel">
                  <h2 className="panel-title">What the agent decided today</h2>
                  {p.decision ? (
                    <>
                      <p className="big-line">
                        {plural(p.decision.cases, "case")} ({p.decision.units} {p.unit}s), {naira(p.decision.value)}
                        {p.decision.urgent && <span className="tag urgent">Urgent</span>}
                      </p>
                      <p className="muted">{title(p.decision.reason)}.</p>
                      <p className="muted">
                        {p.decision.order_status === "wait" ? "Waiting until the order to " : "In today's order to "}
                        <Link to={`/suppliers/${p.supplier_id}`}>{p.decision.supplier}</Link>.{" "}
                        <Link to="/orders">See orders →</Link>
                      </p>
                    </>
                  ) : (
                    <p className="muted">No order needed: stock and deliveries on the way cover the next {p.days_of_cover ? Math.round(p.days_of_cover) : "few"} days at the forecast pace.</p>
                  )}
                  {p.arrivals.length > 0 && (
                    <ul className="mini-list">
                      {p.arrivals.map((a) => <li key={a.date}><span>Arriving {fmt(a.date)}</span><b>{a.units}</b></li>)}
                    </ul>
                  )}
                </section>
                <section className="panel">
                  <h2 className="panel-title">Price</h2>
                  <ul className="mini-list">
                    <li><span>Our price</span><b>{naira(p.selling_price)}</b></li>
                    {p.competitors.map((c) => <li key={c.name}><span>{c.name === "iya_bisi" ? "Iya Bisi's shop" : title(c.name)}</span><b>{naira(c.price)}</b></li>)}
                    <li><span>Cost from supplier</span><b>{naira(p.cost_price)}</b></li>
                    <li><span>Margin</span><b>{Math.round(margin * 100)}%</b></li>
                  </ul>
                  {avg && <p className="muted">{Math.abs(p.selling_price / avg - 1) < 0.08 ? "In line with competitors." : p.selling_price > avg ? "Dearer than competitors." : "Cheaper than competitors."} Sold in cases of {p.case_size}.</p>}
                </section>
              </div>
            </>
          );
        }}
      </Loaded>
    </div>
  );
};
