import type { UseQueryResult } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Link } from "react-router";

import type { OrderStatus, Status } from "../lib/types";

export const PageHead = ({ title, lead, back, actions }: { title: ReactNode; lead?: ReactNode; back?: { to: string; label: string }; actions?: ReactNode }) => (
  <header className="page-head">
    {back && (
      <Link className="back" to={back.to}>
        ← {back.label}
      </Link>
    )}
    <div className="page-title">
      <div>
        <h1>{title}</h1>
        {lead && <p className="lead">{lead}</p>}
      </div>
      {actions && <div className="head-actions">{actions}</div>}
    </div>
  </header>
);

/** Loading, error and data for one query, so every screen handles all three the same way. */
export const Loaded = <T,>({ query, what, children }: { query: UseQueryResult<T>; what: string; children: (data: T) => ReactNode }) => {
  if (query.isPending) return <p className="empty">Loading {what}…</p>;
  if (query.isError)
    return (
      <div className="empty error-box" role="alert">
        <p>Couldn't load {what}: {query.error.message}</p>
        <button className="button ghost" onClick={() => query.refetch()}>Try again</button>
      </div>
    );
  return <>{children(query.data)}</>;
};

export const Empty = ({ children }: { children: ReactNode }) => <p className="empty">{children}</p>;

const ORDER_LABEL: Record<OrderStatus, string> = { draft: "To approve", approved: "Approved", sent: "Sent", received: "Received", rejected: "Rejected", expired: "Expired" };
export const OrderPill = ({ status }: { status: OrderStatus }) => <span className={`state ${status}`}>{ORDER_LABEL[status]}</span>;

const STOCK_LABEL: Record<Status, string> = { critical: "Within 3 days", warning: "This week", ok: "Fine", new: "New" };
export const StockPill = ({ status }: { status: Status }) => <span className={`state stock-${status}`}>{STOCK_LABEL[status]}</span>;




/** A white bordered box with a small header, the building block of every admin screen. */
export const Card = ({ title: heading, more, actions, children, flush }: { title?: string; more?: { to: string; label: string }; actions?: ReactNode; children: ReactNode; flush?: boolean }) => (
  <section className="card-box">
    {(heading || more || actions) && (
      <header className="card-head">
        {heading && <h2>{heading}</h2>}
        {more && <Link to={more.to}>{more.label}</Link>}
        {actions}
      </header>
    )}
    <div className={flush ? "card-body flush" : "card-body"}>{children}</div>
  </section>
);
