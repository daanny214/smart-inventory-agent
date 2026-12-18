import { Link } from "react-router";

import { Loaded, PageHead } from "../components/ui";
import { naira } from "../lib/format";
import { usePrices } from "../lib/queries";

export const PricesPage = () => {
  const prices = usePrices();
  return (
    <div className="page">
      <PageHead title="Prices" lead="Products more than 8% away from the competitors' latest prices. Dearer loses customers; much cheaper leaves money on the table." />
      <Loaded query={prices} what="prices">
        {(alerts) =>
          alerts.length ? (
            <div className="panel prices">
              {alerts.map((p) => {
                const width = Math.min(1, Math.abs(p.gap) / 0.3) * 50;
                return (
                  <div className="price" key={p.product_id}>
                    <div>
                      <Link to={`/stock/${p.product_id}`}><b>{p.name}</b></Link>
                      <span className="nums">{naira(p.our_price)} here · {naira(p.competitor_avg)} at competitors</span>
                    </div>
                    <div className="gap" aria-hidden="true">
                      <i className={p.alert} style={{ left: `${p.gap > 0 ? 50 : 50 - width}%`, width: `${width}%` }} />
                    </div>
                    <div className="verdict">{Math.round(Math.abs(p.gap) * 100)}% {p.alert}</div>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="empty">Every price is within 8% of the competition.</p>
          )
        }
      </Loaded>
    </div>
  );
};
