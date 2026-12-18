import { useLayoutEffect, useRef, useState } from "react";

import { fmt } from "../lib/format";
import type { Product } from "../lib/types";
import { useTooltip } from "./tooltip";

type Bar = { date: string; v: number; kind: "hist" | "hist out" | "fc" };

const M = { l: 34, r: 6, t: 26, b: 24 };

const niceTick = (max: number) => {
  const mag = 10 ** Math.floor(Math.log10(max / 3));
  return [1, 2, 2.5, 5, 10].map((k) => k * mag).find((k) => max / k <= 4) ?? mag * 10;
};

/** The last 8 weeks of sales, then the 14-day forecast, drawn at the box's real width. */
export const SalesChart = ({ product, className = "" }: { product: Product; className?: string }) => {
  const box = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const setTip = useTooltip();

  useLayoutEffect(() => {
    const el = box.current;
    if (!el) return;
    const measure = () => setSize({ w: el.clientWidth, h: el.clientHeight });
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const bars: Bar[] = [
    ...product.history.map((d) => ({ date: d.date, v: d.sold, kind: d.sold_out ? "hist out" : "hist" }) as Bar),
    ...product.forecast.map((d) => ({ date: d.date, v: d.value, kind: "fc" }) as Bar),
  ];
  const { w, h } = size;
  const pw = w - M.l - M.r;
  const ph = h - M.t - M.b;
  const step = pw / bars.length;
  const gap = step > 6 ? 2 : 1;
  const max = Math.max(1, ...bars.map((d) => d.v)) * 1.12;
  const tick = niceTick(max);
  const y = (v: number) => M.t + ph - (v / max) * ph;
  const x = (i: number) => M.l + i * step;
  const tx = x(product.history.length);
  const outIndex = product.likely_out
    ? bars.findIndex((d) => d.kind === "fc" && d.date === product.likely_out)
    : -1;
  const ox = x(outIndex) + step / 2;
  const outRight = ox > w - 150;

  const describe = (d: Bar) =>
    d.kind === "fc"
      ? `${fmt(d.date)}: forecast about ${d.v.toFixed(0)}`
      : `${fmt(d.date)}: ${d.v} sold${d.kind === "hist out" ? ", then sold out" : ""}`;

  return (
    <div className={`chart ${className}`} ref={box} onPointerLeave={() => setTip(null)}>
      {w > 0 && h > 0 && (
        <svg
          viewBox={`0 0 ${w} ${h}`}
          role="img"
          aria-label={`${product.name}: daily sales for 8 weeks and a 14-day forecast`}
        >
          {Array.from({ length: Math.floor(max / tick) + 1 }, (_, k) => k * tick).map((v) => (
            <g key={v}>
              <line className="grid" x1={M.l} x2={w - M.r} y1={y(v)} y2={y(v)} />
              <text className="axis" x={M.l - 8} y={y(v) + 4} textAnchor="end">
                {Math.round(v)}
              </text>
            </g>
          ))}
          {bars.map((d, i) => {
            const bh = Math.max(d.v > 0 ? 2 : 0, (d.v / max) * ph);
            const bw = Math.max(1, step - gap);
            return (
              <rect
                key={d.date}
                className={d.kind}
                x={x(i) + gap / 2}
                y={M.t + ph - bh}
                width={bw}
                height={bh}
                rx={Math.min(3, bw / 2)}
              />
            );
          })}
          <line className="today" x1={tx} x2={tx} y1={M.t - 6} y2={M.t + ph} />
          {outIndex > 0 && (
            <>
              <line className="empty-line" x1={ox} x2={ox} y1={M.t - 6} y2={M.t + ph} />
              <text className="label" x={ox + (outRight ? -6 : 6)} y={M.t - 10} textAnchor={outRight ? "end" : "start"}>
                Shelf empty ~{fmt(product.likely_out!)}
              </text>
            </>
          )}
          <text className="axis" x={M.l} y={h - 4}>
            {fmt(bars[0].date, { day: "numeric", month: "short" })}
          </text>
          {tx - M.l > 70 && w - M.r - tx > 70 && (
            <text className="axis" x={tx} y={h - 4} textAnchor="middle">
              Today
            </text>
          )}
          <text className="axis" x={w - M.r} y={h - 4} textAnchor="end">
            {fmt(bars[bars.length - 1].date, { day: "numeric", month: "short" })}
          </text>
          {bars.map((d, i) => (
            <rect
              key={`hit-${d.date}`}
              className="hit"
              x={x(i)}
              y={M.t}
              width={step}
              height={ph}
              onPointerMove={(e) => setTip({ text: describe(d), x: e.clientX, y: e.clientY })}
              onPointerDown={(e) => setTip({ text: describe(d), x: e.clientX, y: e.clientY })}
            />
          ))}
        </svg>
      )}
    </div>
  );
};

export const Legend = () => (
  <div className="legend">
    <span><i />Sold</span>
    <span><i className="out" />Sold out that day</span>
    <span><i className="fc" />Forecast</span>
  </div>
);
