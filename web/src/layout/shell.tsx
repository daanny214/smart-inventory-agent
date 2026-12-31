import { NavLink, Outlet } from "react-router";

import { fmt } from "../lib/format";
import { useAgent, useToday } from "../lib/queries";
import { Icon } from "./icons";
import { ProductSearch } from "./search";
import { ThemeToggle } from "./theme-toggle";

// Grouped as the shop day goes: selling, keeping stock, and the agent that helps with both.
const GROUPS = [
  {
    label: "Shop",
    items: [
      { to: "/", label: "Today", icon: "today", end: true },
      { to: "/sell", label: "Sell", icon: "sell" },
      { to: "/sales", label: "Sales", icon: "sales" },
    ],
  },
  {
    label: "Stock",
    items: [
      { to: "/orders", label: "Orders", icon: "orders", count: true },
      { to: "/stock", label: "Stock", icon: "stock" },
      { to: "/suppliers", label: "Suppliers", icon: "suppliers" },
      { to: "/prices", label: "Prices", icon: "prices" },
    ],
  },
  {
    label: "Agent",
    items: [
      { to: "/ask", label: "Ask the agent", icon: "ask" },
      { to: "/agent", label: "Runs & settings", icon: "agent" },
      { to: "/performance", label: "Performance", icon: "performance" },
    ],
  },
] as const;

const initials = (name: string) => name.split(" ").map((w) => w[0]).join("").slice(0, 2).toUpperCase();

export const Shell = () => {
  const today = useToday();
  const agent = useAgent();
  const shop = today.data?.shop ?? "Oja Stores";
  const toApprove = today.data?.orders_to_approve ?? 0;
  const runAt = agent.data?.settings.run_at;
  const link = (item: { to: string; label: string; icon: string; end?: boolean; count?: boolean }) => (
    <NavLink key={item.to} to={item.to} end={item.end}>
      <Icon name={item.icon} />
      <span>{item.label}</span>
      {item.count && toApprove > 0 && <span className="count" aria-label={`${toApprove} to approve`}>{toApprove}</span>}
    </NavLink>
  );
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">
          <span className="logo" aria-hidden="true">{initials(shop)}</span>
          <span className="brand-text">
            <span className="shop">{shop}</span>
            {today.data && <span className="brand-sub">{today.data.products} products</span>}
          </span>
        </div>
        <nav aria-label="Main">
          {GROUPS.map((group) => (
            <div key={group.label} className="nav-section">
              <p className="nav-group">{group.label}</p>
              {group.items.map(link)}
            </div>
          ))}
        </nav>
        <div className="side-foot">
          <p className="agent-on">
            <span className="dot" aria-hidden="true" />
            Agent is on
          </p>
          {runAt && <p>Plans every morning at {runAt}</p>}
          <p>Sales before the till opened are sample data.</p>
        </div>
      </aside>
      <header className="topbar">
        <ProductSearch />
        <div className="top-meta">
          {today.data && <span>{fmt(today.data.day, { weekday: "short", day: "numeric", month: "short" })}</span>}
          <ThemeToggle />
        </div>
      </header>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
};
