import { Loaded, PageHead } from "../components/ui";
import { pct, short } from "../lib/format";
import { useResults } from "../lib/queries";

type Row = { label: string; value: number; kind: "owner" | "agent" | "best" };

const Metric = ({ name, says, rows, show }: { name: string; says: string; rows: Row[]; show: (v: number) => string }) => {
  const max = Math.max(...rows.map((r) => r.value)) || 1;
  return (
    <div className="metric panel">
      <h2 className="panel-title">{name}</h2>
      <p className="muted">{says}</p>
      <div className="pair">
        {rows.map((r) => (
          <div className={`row ${r.kind}`} key={r.label}>
            <span>{r.label}</span>
            <span className="bar-v" style={{ width: `${(r.value / max) * 100}%` }} />
            <b>{show(r.value)}</b>
          </div>
        ))}
      </div>
    </div>
  );
};

export const PerformancePage = () => {
  const results = useResults();
  return (
    <div className="page">
      <PageHead title="Is the agent worth it?" lead="The last 120 days replayed twice with the same customers and the same supplier delays: once ordered by the owner's rule of thumb, once by the agent." />
      <Loaded query={results} what="the replay (about 15 seconds the first time)">
        {(res) => {
          const owner = res.replay.find((r) => r.policy === "owner")!;
          const agent = res.replay.find((r) => r.policy === "agent")!;
          const pair = (key: "sold_out_days" | "lost_naira" | "avg_stock_naira"): Row[] => [
            { label: "Rule of thumb", value: owner[key], kind: "owner" },
            { label: "Agent", value: agent[key], kind: "agent" },
          ];
          const err = res.forecast_error;
          return (
            <div className="results">
              <Metric name="Shelves left empty" says="Share of product-days that ended with nothing on the shelf." rows={pair("sold_out_days")} show={pct} />
              <Metric name="Sales lost to empty shelves" says="Customers who wanted something the shop didn't have." rows={pair("lost_naira")} show={short} />
              <Metric name="Money held in stock" says="The agent stocks up ahead of busy weeks. This is what it costs." rows={pair("avg_stock_naira")} show={short} />
              <Metric
                name="Forecast error"
                says="Two-week forecasts against what customers really wanted. Lower is better; some day-to-day chance is unavoidable."
                rows={[
                  { label: "Rule of thumb", value: err.moving_average, kind: "owner" },
                  { label: "Agent", value: err.calendar_poisson, kind: "agent" },
                  { label: "Best possible", value: err.best_possible, kind: "best" },
                ]}
                show={pct}
              />
            </div>
          );
        }}
      </Loaded>
    </div>
  );
};
