import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";

import { Loaded, PageHead } from "../components/ui";
import { short } from "../lib/format";
import { useAgent, useRunAgent, useRuns, useSaveSettings } from "../lib/queries";
import type { Settings } from "../lib/types";

const stamp = (iso: string) => new Date(iso).toLocaleString("en-GB", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

const SettingsForm = ({ saved, defaults }: { saved: Settings; defaults: Settings }) => {
  const save = useSaveSettings();
  const [form, setForm] = useState(saved);
  useEffect(() => setForm(saved), [saved]);
  const changed = JSON.stringify(form) !== JSON.stringify(saved);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate(form);
  };
  return (
    <form className="panel settings" onSubmit={submit}>
      <h2 className="panel-title">How the agent orders</h2>
      <label htmlFor="service_level">
        <span>Keep shelves stocked <b>{Math.round(form.service_level * 100)}%</b> of the time</span>
        <input id="service_level" type="range" min={0.8} max={0.99} step={0.01} value={form.service_level} onChange={(e) => setForm({ ...form, service_level: +e.target.value })} />
        <small>Higher means fewer empty shelves but more money tied up in stock.</small>
      </label>
      <label htmlFor="extra_cover_days">
        <span>Buy <b>{form.extra_cover_days}</b> extra days of stock per order</span>
        <input id="extra_cover_days" type="range" min={0} max={21} step={1} value={form.extra_cover_days} onChange={(e) => setForm({ ...form, extra_cover_days: +e.target.value })} />
        <small>More days means fewer trips to suppliers and bigger orders.</small>
      </label>
      <label htmlFor="urgent_chance">
        <span>Call an item urgent at a <b>{Math.round(form.urgent_chance * 100)}%</b> chance of running out</span>
        <input id="urgent_chance" type="range" min={0.05} max={0.5} step={0.05} value={form.urgent_chance} onChange={(e) => setForm({ ...form, urgent_chance: +e.target.value })} />
        <small>Urgent items are ordered even below a supplier's minimum.</small>
      </label>
      <label htmlFor="run_at" className="inline">
        <span>Plan every morning at</span>
        <input id="run_at" type="time" value={form.run_at} onChange={(e) => setForm({ ...form, run_at: e.target.value })} />
      </label>
      {save.isError && <p className="error" role="alert">{save.error.message}</p>}
      {save.isSuccess && !changed && <p className="muted" role="status">Saved. The next plan uses these settings.</p>}
      <div className="actions">
        <button className="button" type="submit" disabled={!changed || save.isPending}>Save settings</button>
        <button className="button ghost" type="button" onClick={() => setForm(defaults)}>Back to defaults</button>
      </div>
    </form>
  );
};

export const AgentPage = () => {
  const agent = useAgent();
  const runs = useRuns();
  const run = useRunAgent();
  return (
    <div className="page">
      <PageHead
        title="Agent"
        lead="Every morning the agent forecasts sales, checks stock and deliveries, and drafts orders for you to approve."
        actions={
          <button className="button pink" disabled={run.isPending} onClick={() => run.mutate()}>
            {run.isPending ? "Planning…" : "Run the agent now"}
          </button>
        }
      />
      {run.isError && <p className="error" role="alert">The agent couldn't plan: {run.error.message}</p>}
      {run.isSuccess && (
        <p className="notice" role="status">
          Planned in {run.data.seconds}s: {run.data.summary.orders} orders, {short(run.data.summary.total)}. <Link to="/orders">Review orders →</Link>
        </p>
      )}
      <Loaded query={agent} what="the agent">
        {(a) => (
          <div className="split">
            <div>
              <dl className="facts panel">
                <div><dt>Last plan</dt><dd>{a.last_run ? stamp(a.last_run.ran_at) : "Not yet"}</dd></div>
                <div><dt>Next plan</dt><dd>{a.next_run ? stamp(a.next_run) : "Not scheduled"}</dd></div>
                <div><dt>Writing</dt><dd>{a.gemini.available ? "Gemini" : "Templates"}</dd></div>
                <div><dt>Model</dt><dd className="small">{a.gemini.available ? a.gemini.model : "Add a key in .env"}</dd></div>
              </dl>
              <section className="section">
                <div className="section-head"><h2>Past plans</h2></div>
                <Loaded query={runs} what="past plans">
                  {(list) => (
                    <ul className="runs">
                      {list.map((r) => (
                        <li key={r.id}>
                          <Link to={`/agent/runs/${r.id}`}>
                            <span><b>{stamp(r.ran_at)}</b><small>{r.trigger}</small></span>
                            <span>{r.summary.orders} orders · {short(r.summary.total)}{r.summary.urgent > 0 && ` · ${r.summary.urgent} urgent`}</span>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  )}
                </Loaded>
              </section>
            </div>
            <SettingsForm saved={a.settings} defaults={a.defaults} />
          </div>
        )}
      </Loaded>
    </div>
  );
};
