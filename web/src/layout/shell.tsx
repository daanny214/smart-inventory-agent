import { NavLink, Outlet } from "react-router";

import { fmt } from "../lib/format";
import { useToday } from "../lib/queries";
import { Icon } from "./icons";
import { ProductSearch } from "./search";
import { ThemeToggle } from "./theme-toggle";

const NAV = [
  { to: "/", label: "Today", icon: "today", end: true },
  { to: "/sell", label: "Sell", icon: "sell" },
  { to: "/sales", label: "Sales", icon: "sales" },
  { to: "/orders", label: "Orders", icon: "orders", count: true },
  { to: "/stock", label: "Stock", icon: "stock" },
  { to: "/suppliers", label: "Suppliers", icon: "suppliers" },
  { to: "/prices", label: "Prices", icon: "prices" },
] as const;

const AGENT = [
  { to: "/ask", label: "Ask the agent", icon: "ask" },
  { to: "/agent", label: "Agent", icon: "agent" },
  { to: "/performance", label: "Performance", icon: "performance" },
] as const;

const initials = (name: string) => name.split(" ").map((w) => w[0]).join("").slice(0, 2).toUpperCase();

export const Shell = () => {
  const today = useToday();
  const shop = today.data?.shop ?? "Oja Stores";
  const toApprove = today.data?.orders_to_approve ?? 0;
  const link = (item: { to: string; label: string; icon: string; end?: boolean; count?: boolean }) => (
    <NavLink key={item.to} to={item.to} end={item.end}>
      <Icon name={item.icon} />
      <span>{item.label}</span>
      {item.count && toApprove > 0 && <span className="count" aria-label={`${toApprove} to approve`}>{toApprove}</span>}
    </NavLink>
  );
  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <span className="logo" aria-hidden="true">{initials(shop)}</span>
          <span className="shop">{shop}</span>
        </div>
        <ProductSearch />
        <div className="top-meta">
          {today.data && <span>{fmt(today.data.day, { weekday: "short", day: "numeric", month: "short" })}</span>}
          <ThemeToggle />
        </div>
      </header>
      <aside className="side">
        <nav aria-label="Main">
          {NAV.map(link)}
          <p className="nav-group">Agent</p>
          {AGENT.map(link)}
        </nav>
        <p className="side-foot">Sales before the till opened are sample data.</p>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
};
