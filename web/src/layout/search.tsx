import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";

import { useStock } from "../lib/queries";
import { Icon } from "./icons";

/** Find any product by name and jump to it. */
export const ProductSearch = () => {
  const stock = useStock();
  const navigate = useNavigate();
  const [q, setQ] = useState("");
  const [active, setActive] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  // ⌘K (Ctrl+K elsewhere) jumps to the search from anywhere in the app.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        input.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  const query = q.trim().toLowerCase();
  const hits = query ? (stock.data ?? []).filter((r) => r.name.toLowerCase().includes(query)).slice(0, 6) : [];
  const go = (id: string) => {
    setQ("");
    navigate(`/stock/${id}`);
  };
  return (
    <div className="top-search" role="search">
      <Icon name="search" />
      <label className="sr" htmlFor="product-search">Search products</label>
      <input
        ref={input}
        id="product-search"
        type="search"
        placeholder="Search products"
        aria-keyshortcuts="Meta+K Control+K"
        autoComplete="off"
        value={q}
        onChange={(e) => { setQ(e.target.value); setActive(0); }}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") setActive((a) => Math.min(a + 1, hits.length - 1));
          if (e.key === "ArrowUp") setActive((a) => Math.max(a - 1, 0));
          if (e.key === "Enter" && hits[active]) go(hits[active].product_id);
          if (e.key === "Escape") setQ("");
        }}
        role="combobox"
        aria-expanded={hits.length > 0}
        aria-controls="search-results"
      />
      <kbd className="shortcut" aria-hidden="true">⌘K</kbd>
      {hits.length > 0 && (
        <ul id="search-results" className="search-results" role="listbox">
          {hits.map((r, i) => (
            <li key={r.product_id} role="option" aria-selected={i === active}>
              <button onMouseDown={(e) => { e.preventDefault(); go(r.product_id); }}>
                <span>{r.name}</span>
                <small>{r.on_hand} on shelf</small>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
