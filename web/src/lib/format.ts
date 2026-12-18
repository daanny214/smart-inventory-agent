export const naira = (n: number) => "₦" + Math.round(n).toLocaleString("en-NG");

export const short = (n: number) =>
  n >= 1e6 ? `₦${(n / 1e6).toFixed(2)}M` : n >= 1e3 ? `₦${Math.round(n / 1e3)}k` : naira(n);

export const pct = (v: number) => `${(v * 100).toFixed(1)}%`;

/** A date-only string as a local date (new Date("2026-12-17") would be UTC). */
export const day = (s: string) => {
  const [y, m, d] = s.slice(0, 10).split("-").map(Number);
  return new Date(y, m - 1, d);
};

export const fmt = (
  s: string,
  opts: Intl.DateTimeFormatOptions = { weekday: "short", day: "numeric", month: "short" },
) => day(s).toLocaleDateString("en-GB", opts);

export const between = (a: string, b: string) => Math.round((+day(b) - +day(a)) / 864e5);

export const plural = (n: number, one: string, many = one + "s") => `${n} ${n === 1 ? one : many}`;

export const title = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export const when = (likelyOut: string | null, today: string) => {
  if (!likelyOut) return "Lasts 2+ weeks";
  const d = between(today, likelyOut);
  return d <= 0 ? "Out today" : d === 1 ? "Out tomorrow" : `Out ${fmt(likelyOut)}`;
};
