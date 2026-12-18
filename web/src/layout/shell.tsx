import { NavLink, Outlet } from "react-router";

import { fmt } from "../lib/format";
import { useToday } from "../lib/queries";
import { Icon } from "./icons";

const NAV = [
  { to: "/", label: "Today", icon: "today", end: true },
  { to: "/orders", label: "Orders", icon: "orders", count: "orders" },
  { to: "/stock", label: "Stock", icon: "stock" },
  { to: "/suppliers", label: "Suppliers", icon: "suppliers" },
  { to: "/prices", label: "Prices", icon: "prices" },
  { to: "/ask", label: "Ask the agent", icon: "ask" },
  { to: "/agent", label: "Agent", icon: "agent" },
  { to: "/performance", label: "Performance", icon: "performance" },
] as const;

export const Shell = () => {
  const today = useToday();
  const toApprove = today.data?.orders_to_approve ?? 0;
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">
          <span className="shop">{today.data?.shop ?? "Oja Stores"}</span>
          {today.data && <span className="day">{fmt(today.data.day, { weekday: "long", day: "numeric", month: "long" })}</span>}
        </div>
        <nav aria-label="Main">
          {NAV.map((item) => (
            <NavLink key={item.to} to={item.to} end={"end" in item}>
              <Icon name={item.icon} />
              <span>{item.label}</span>
              {"count" in item && toApprove > 0 && <span className="count" aria-label={`${toApprove} to approve`}>{toApprove}</span>}
            </NavLink>
          ))}
        </nav>
        <p className="side-foot">Simulated shop: sample data.</p>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
};
