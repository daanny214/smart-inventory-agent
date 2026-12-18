import { useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router";

import { Card, Loaded, PageHead } from "../components/ui";
import { naira } from "../lib/format";
import { useProduct, useSaveProduct, useStock, useSuppliers } from "../lib/queries";
import type { ProductFields } from "../lib/types";

const UNITS = ["pack", "bottle", "can", "bag", "sachet", "tin", "carton", "piece", "tube", "roll"];
const BLANK: ProductFields = { name: "", category: "", unit: "pack", case_size: 12, supplier_id: "", cost_price: 0, selling_price: 0 };

const Form = ({ start, id }: { start: ProductFields; id?: string }) => {
  const navigate = useNavigate();
  const save = useSaveProduct();
  const suppliers = useSuppliers();
  const stock = useStock();
  const [f, setF] = useState<ProductFields>(start);
  const [onHand, setOnHand] = useState("0");
  const set = <K extends keyof ProductFields>(key: K, value: ProductFields[K]) => setF((old) => ({ ...old, [key]: value }));
  const categories = [...new Set(stock.data?.map((r) => r.category) ?? [])].sort();
  const margin = f.selling_price > 0 ? (f.selling_price - f.cost_price) / f.selling_price : null;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate(
      { id, fields: f, onHand: Number(onHand) || 0 },
      { onSuccess: ({ product_id }) => navigate(`/stock/${product_id}`) },
    );
  };

  return (
    <form className="form" onSubmit={submit}>
      <Card title="Product">
        <div className="form-grid">
          <label className="wide"><span>Name</span><input required minLength={2} value={f.name} onChange={(e) => set("name", e.target.value)} placeholder="e.g. Golden Morn 500g" /></label>
          <label><span>Category</span><input required list="categories" value={f.category} onChange={(e) => set("category", e.target.value)} placeholder="e.g. cereal" /></label>
          <datalist id="categories">{categories.map((c) => <option key={c} value={c} />)}</datalist>
          <label><span>Sold as one</span><input required list="units" value={f.unit} onChange={(e) => set("unit", e.target.value)} /></label>
          <datalist id="units">{UNITS.map((u) => <option key={u} value={u} />)}</datalist>
          <label><span>Supplier</span>
            <select required value={f.supplier_id} onChange={(e) => set("supplier_id", e.target.value)}>
              <option value="" disabled>Pick a supplier</option>
              {suppliers.data?.map((s) => <option key={s.supplier_id} value={s.supplier_id}>{s.name}</option>)}
            </select>
          </label>
          <label><span>Units in a case</span><input required type="number" min={1} value={f.case_size || ""} onChange={(e) => set("case_size", Number(e.target.value))} /></label>
        </div>
      </Card>
      <Card title="Price">
        <div className="form-grid">
          <label><span>Cost from supplier (₦ each)</span><input required type="number" min={1} step="any" value={f.cost_price || ""} onChange={(e) => set("cost_price", Number(e.target.value))} /></label>
          <label><span>Selling price (₦ each)</span><input required type="number" min={1} step="any" value={f.selling_price || ""} onChange={(e) => set("selling_price", Number(e.target.value))} /></label>
          {!id && <label><span>On the shelf now</span><input type="number" min={0} value={onHand} onChange={(e) => setOnHand(e.target.value)} /></label>}
        </div>
        {margin !== null && f.cost_price > 0 && (
          <p className={margin <= 0 ? "error" : "muted"}>
            {margin <= 0 ? "This sells below cost." : `Margin ${Math.round(margin * 100)}%: ${naira(f.selling_price - f.cost_price)} on each ${f.unit || "unit"}.`}
          </p>
        )}
      </Card>
      {save.isError && <p className="error" role="alert">Couldn't save: {save.error.message}</p>}
      <div className="actions">
        <button className="button pink" disabled={save.isPending}>{save.isPending ? "Saving…" : id ? "Save changes" : "Add product"}</button>
        <button type="button" className="button ghost" onClick={() => navigate(-1)}>Cancel</button>
      </div>
      {!id && <p className="fine">The agent starts forecasting a new product after two weeks of sales. Until then, keep an eye on it yourself.</p>}
    </form>
  );
};

export const NewProductPage = () => (
  <div className="page narrow">
    <PageHead back={{ to: "/stock", label: "Stock" }} title="Add a product" lead="It can be sold at the till straight away." />
    <Form start={BLANK} />
  </div>
);

export const EditProductPage = () => {
  const { id = "" } = useParams();
  const product = useProduct(id);
  return (
    <div className="page narrow">
      <Loaded query={product} what="the product">
        {(p) => (
          <>
            <PageHead back={{ to: `/stock/${id}`, label: p.name }} title={`Edit ${p.name}`} />
            <Form
              id={id}
              start={{ name: p.name, category: p.category, unit: p.unit, case_size: p.case_size, supplier_id: p.supplier_id, cost_price: p.cost_price, selling_price: p.selling_price }}
            />
          </>
        )}
      </Loaded>
    </div>
  );
};
