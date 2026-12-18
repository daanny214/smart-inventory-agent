import { between, when } from "../lib/format";
import type { StockRow } from "../lib/types";

const daysLeft = (r: StockRow, today: string) => (r.likely_out ? Math.max(0, between(today, r.likely_out)) : 15);

/** How long the shelf lasts, on a two-week scale, with the date written beside it. */
export const StockBar = ({ row, today }: { row: StockRow; today: string }) => (
  <span className="runway">
    <span className="track">
      <span className="week" />
      <span className={`fill ${row.status}`} style={{ width: `${Math.min(100, (daysLeft(row, today) / 14) * 100)}%` }} />
    </span>
    <span className={`when ${row.status}`}>{when(row.likely_out, today)}</span>
  </span>
);
