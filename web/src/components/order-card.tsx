import { useEffect, useState } from "react";
import { Link } from "react-router";

import { fmt, naira, plural, title } from "../lib/format";
import { useOrderAction } from "../lib/queries";
import type { Order, OrderStatus } from "../lib/types";
import { OrderPill } from "./ui";

const sourceNote = (src: string) =>
  src === "gemini"
    ? "Written by Gemini. Every item and number was checked against the order."
    : `Standard message${src.includes("(") ? " " + src.slice(src.indexOf("(")) : ""}.`;

const timeOf = (o: Order, status: OrderStatus) => {
  const step = [...o.history].reverse().find((s) => s.status === status);
  return step ? new Date(step.at).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "";
};

const STEPS: { status: OrderStatus; label: string }[] = [
  { status: "draft", label: "Drafted by the agent" },
  { status: "approved", label: "Approved" },
  { status: "sent", label: "Sent to supplier" },
  { status: "received", label: "Goods received" },
  { status: "rejected", label: "Rejected" },
  { status: "expired", label: "Expired, replaced by a newer plan" },
];

const SETTLE_MS = 1200;

export const OrderCard = ({ order: o }: { order: Order }) => {
  const action = useOrderAction();
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [copied, setCopied] = useState(false);
  const [receiving, setReceiving] = useState(false);
  // Each step's button appears where the last one was: pause briefly so a double click can't
  // push an order through two steps.
  const [settling, setSettling] = useState(false);
  useEffect(() => {
    setSettling(true);
    setReceiving(false);
    const t = setTimeout(() => setSettling(false), SETTLE_MS);
    return () => clearTimeout(t);
  }, [o.status]);
  const busy = action.isPending || settling;
  const act = (act: "approve" | "reject" | "send" | "receive", why?: string) => action.mutate({ number: o.number, act, reason: why });

  const copy = async () => {
    await navigator.clipboard?.writeText(o.message);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  const rejectedWhy = [...o.history].reverse().find((s) => s.status === "rejected")?.note;
  const expiredWhy = o.history.find((s) => s.status === "expired")?.note;

  return (
    <article className="order">
      <header>
        <div>
          <h3>
            <Link to={`/suppliers/${o.supplier_id}`}>{o.supplier}</Link>
          </h3>
          <p className="meta">
            Deliver by {fmt(o.expected_date)} · {plural(o.lines.length, "product")} · {o.number}
            {o.below_minimum && " · below their minimum, sent because it's urgent"}
          </p>
        </div>
        <div className="order-total">
          <span className="total">{naira(o.total)}</span>
          <OrderPill status={o.status} />
        </div>
      </header>
      <ul className="lines">
        {o.lines.map((l) => (
          <li key={l.product_id}>
            <span className="qty">{plural(l.cases, "case")}</span>
            <span className="what">
              <Link to={`/stock/${l.product_id}`}><b>{l.name}</b></Link>
              {l.urgent && <span className="tag urgent">Urgent</span>}
              {l.top_up && <span className="tag topup">Top-up</span>}
              <span className="why">{title(l.reason)}</span>
            </span>
            <span className="value">{naira(l.value)}</span>
          </li>
        ))}
      </ul>
      <details className="message">
        <summary>Message to {o.supplier}</summary>
        <p>{o.message}</p>
        <small>{sourceNote(o.message_source)}</small>
      </details>
      {action.isError && <p className="error" role="alert">Couldn't update the order: {action.error.message}</p>}
      <div className="actions">
        {o.status === "draft" && (
          <>
            <button className="button" disabled={busy} onClick={() => act("approve")}>Approve</button>
            {!rejecting ? (
              <button className="button ghost" onClick={() => setRejecting(true)}>Reject</button>
            ) : (
              <>
                <label className="sr" htmlFor={`why-${o.number}`}>Why reject?</label>
                <input id={`why-${o.number}`} autoFocus placeholder="Why? e.g. enough in the store room" value={reason} onChange={(e) => setReason(e.target.value)} />
                <button className="button ghost" disabled={busy} onClick={() => act("reject", reason || undefined)}>Reject order</button>
              </>
            )}
          </>
        )}
        {o.status === "approved" && (
          <>
            <button className="button pink" disabled={busy} onClick={() => { navigator.clipboard?.writeText(o.message).catch(() => {}); act("send"); }}>
              I've sent it
            </button>
            <button className="button ghost" onClick={copy}>{copied ? "Copied" : "Copy message"}</button>
          </>
        )}
        {o.status === "sent" && !receiving && (
          <>
            <button className="button ghost" disabled={busy} onClick={() => setReceiving(true)}>Goods arrived…</button>
            <button className="button ghost" onClick={copy}>{copied ? "Copied" : "Copy message"}</button>
          </>
        )}
        {o.status === "sent" && receiving && (
          <div className="confirm-box" role="group" aria-label="Confirm delivery">
            <p><b>Did all of this arrive?</b> It goes on the shelf and the stock goes up.</p>
            <ul className="receipt-lines">
              {o.lines.map((l) => <li key={l.product_id}><span>{l.name}</span><b>{l.cases} cases ({l.units})</b></li>)}
            </ul>
            <div className="actions">
              <button className="button pink" disabled={busy} onClick={() => act("receive")}>Yes, put it on the shelf</button>
              <button className="button ghost" onClick={() => setReceiving(false)}>Not yet</button>
            </div>
          </div>
        )}
      </div>
      <ol className="timeline" aria-label="History">
        {STEPS.filter((s) => o.history.some((h) => h.status === s.status)).map((s) => (
          <li key={s.status}>
            <span>{s.label}</span>
            <time>{timeOf(o, s.status)}</time>
            {s.status === "rejected" && rejectedWhy && <em>{rejectedWhy}</em>}
            {s.status === "expired" && expiredWhy && <em>{expiredWhy}</em>}
          </li>
        ))}
      </ol>
    </article>
  );
};
