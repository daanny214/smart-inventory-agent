import { useMemo, useRef, useState, type KeyboardEvent } from "react";
import { Link } from "react-router";

import { Loaded } from "../components/ui";
import { naira, plural, title } from "../lib/format";
import { useSell, useTill } from "../lib/queries";
import type { Payment, Receipt, TillProduct } from "../lib/types";

const PAYMENTS: { id: Payment; label: string }[] = [
  { id: "cash", label: "Cash" },
  { id: "transfer", label: "Transfer" },
  { id: "card", label: "Card (POS)" },
];
const CASHIER_KEY = "cashier";
const LOW = 5;

type Cart = Record<string, number>;

const matches = (p: TillProduct, words: string[]) => words.every((w) => `${p.name} ${p.category}`.toLowerCase().includes(w));

/** The till: find products, build the sale, take payment. Built for quick use at the counter. */
export const SellPage = () => {
  const till = useTill();
  const sell = useSell();
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [cart, setCart] = useState<Cart>({});
  const [payment, setPayment] = useState<Payment>("cash");
  const [given, setGiven] = useState("");
  const [cashier, setCashier] = useState(() => localStorage.getItem(CASHIER_KEY) ?? "");
  const [done, setDone] = useState<Receipt | null>(null);
  const search = useRef<HTMLInputElement>(null);

  const products = till.data?.products ?? [];
  const byId = useMemo(() => new Map(products.map((p) => [p.product_id, p])), [products]);
  const categories = useMemo(() => [...new Set(products.map((p) => p.category))].sort(), [products]);
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const shown = products.filter((p) => (!category || p.category === category) && matches(p, words));

  const lines = Object.entries(cart).flatMap(([id, quantity]) => {
    const product = byId.get(id);
    return product ? [{ product, quantity }] : [];
  });
  const total = lines.reduce((sum, l) => sum + l.quantity * l.product.price, 0);
  const items = lines.reduce((sum, l) => sum + l.quantity, 0);
  const cash = Number(given) || 0;
  const change = payment === "cash" && cash > 0 ? cash - total : null;

  const setQty = (p: TillProduct, quantity: number) =>
    setCart((c) => {
      const next = { ...c };
      const q = Math.max(0, Math.min(quantity, p.on_hand));
      if (q === 0) delete next[p.product_id];
      else next[p.product_id] = q;
      return next;
    });
  const add = (p: TillProduct) => {
    setDone(null);
    setQty(p, (cart[p.product_id] ?? 0) + 1);
  };

  const onSearchKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      const first = shown.find((p) => p.on_hand > (cart[p.product_id] ?? 0));
      if (first) {
        add(first);
        setQuery("");
      }
    }
    if (e.key === "Escape") setQuery("");
  };

  const complete = () => {
    localStorage.setItem(CASHIER_KEY, cashier.trim());
    sell.mutate(
      { lines: lines.map((l) => ({ product_id: l.product.product_id, quantity: l.quantity })), payment, cashier },
      {
        onSuccess: (receipt) => {
          setDone(receipt);
          setCart({});
          setGiven("");
          search.current?.focus();
        },
      },
    );
  };

  const newSale = () => {
    setDone(null);
    sell.reset();
    search.current?.focus();
  };

  return (
    <div className="till">
      <section className="till-products" aria-label="Products">
        <div className="till-bar">
          <input
            ref={search}
            type="search"
            className="till-search"
            placeholder="Search products, then Enter to add the first"
            value={query}
            autoFocus
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={onSearchKey}
            aria-label="Search products"
          />
          {till.data && (
            <Link to="/sales" className="till-takings">
              Today <b>{naira(till.data.takings.total)}</b> · {plural(till.data.takings.sales, "sale")}
            </Link>
          )}
        </div>
        <div className="chips" role="tablist" aria-label="Categories">
          <button role="tab" aria-selected={!category} onClick={() => setCategory("")}>All</button>
          {categories.map((c) => (
            <button key={c} role="tab" aria-selected={category === c} onClick={() => setCategory(c)}>{title(c)}</button>
          ))}
        </div>
        <Loaded query={till} what="products">
          {() =>
            shown.length ? (
              <div className="tiles">
                {shown.map((p) => {
                  const inCart = cart[p.product_id] ?? 0;
                  const left = p.on_hand - inCart;
                  return (
                    <button
                      key={p.product_id}
                      className={`tile${inCart ? " in-cart" : ""}`}
                      disabled={left <= 0}
                      onClick={() => add(p)}
                    >
                      {inCart > 0 && <span className="tile-count">{inCart}</span>}
                      <span className="tile-name">{p.name}</span>
                      <span className="tile-price">{naira(p.price)}</span>
                      <span className={`tile-stock${p.on_hand === 0 ? " out" : p.on_hand <= LOW ? " low" : ""}`}>
                        {p.on_hand === 0 ? "Out of stock" : `${p.on_hand} left`}
                      </span>
                    </button>
                  );
                })}
              </div>
            ) : (
              <p className="empty">
                No product matches “{query}”. <Link to="/stock/new">Add a product</Link>
              </p>
            )
          }
        </Loaded>
      </section>

      <aside className="cart" aria-label="Current sale">
        {done ? (
          <div className="sold">
            <p className="sold-tick" aria-hidden="true">✓</p>
            <h2>Sale complete</h2>
            <p className="muted">{done.id} · {PAYMENTS.find((p) => p.id === done.payment)?.label} · served by {done.cashier}</p>
            <ul className="receipt-lines">
              {done.lines.map((l) => (
                <li key={l.product_id}><span>{l.quantity} × {l.name}</span><b>{naira(l.quantity * l.unit_price)}</b></li>
              ))}
            </ul>
            <p className="sold-total"><span>Total</span><b>{naira(done.total)}</b></p>
            <div className="actions">
              <button className="button pink" onClick={newSale}>New sale</button>
              <button className="button ghost" onClick={() => window.print()}>Print receipt</button>
            </div>
          </div>
        ) : (
          <>
            <div className="cart-head">
              <h2>Current sale</h2>
              {lines.length > 0 && <button className="link-button" onClick={() => setCart({})}>Clear</button>}
            </div>
            {lines.length ? (
              <ul className="cart-lines">
                {lines.map(({ product: p, quantity }) => (
                  <li key={p.product_id}>
                    <div className="cart-name">
                      <span>{p.name}</span>
                      <span className="fine-inline">{naira(p.price)} each</span>
                    </div>
                    <div className="stepper">
                      <button aria-label={`One less ${p.name}`} onClick={() => setQty(p, quantity - 1)}>−</button>
                      <input
                        aria-label={`Quantity of ${p.name}`}
                        inputMode="numeric"
                        value={quantity}
                        onChange={(e) => setQty(p, Number(e.target.value.replace(/\D/g, "")) || 0)}
                      />
                      <button aria-label={`One more ${p.name}`} disabled={quantity >= p.on_hand} onClick={() => setQty(p, quantity + 1)}>+</button>
                    </div>
                    <b className="cart-amount">{naira(quantity * p.price)}</b>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="cart-empty">Tap a product to add it, or search and press Enter.</p>
            )}

            <div className="cart-foot">
              <p className="cart-total"><span>Total{items ? ` · ${plural(items, "item")}` : ""}</span><b>{naira(total)}</b></p>
              <div className="segmented" role="radiogroup" aria-label="Payment">
                {PAYMENTS.map((p) => (
                  <button key={p.id} role="radio" aria-checked={payment === p.id} onClick={() => setPayment(p.id)}>{p.label}</button>
                ))}
              </div>
              {payment === "cash" && (
                <label className="field-row">
                  <span>Cash given</span>
                  <input inputMode="numeric" placeholder="0" value={given} onChange={(e) => setGiven(e.target.value.replace(/[^\d]/g, ""))} />
                </label>
              )}
              {change !== null && (
                <p className={`change${change < 0 ? " short" : ""}`}>
                  {change < 0 ? `${naira(-change)} short` : `Change ${naira(change)}`}
                </p>
              )}
              <label className="field-row">
                <span>Served by</span>
                <input placeholder="Your name" value={cashier} onChange={(e) => setCashier(e.target.value)} />
              </label>
              {sell.isError && <p className="error" role="alert">Couldn't complete the sale: {sell.error.message}</p>}
              <button
                className="button pink pay"
                disabled={!lines.length || sell.isPending || (change !== null && change < 0)}
                onClick={complete}
              >
                {sell.isPending ? "Saving…" : `Charge ${naira(total)}`}
              </button>
            </div>
          </>
        )}
      </aside>
    </div>
  );
};
