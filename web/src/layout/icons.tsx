/** Small line icons for the sidebar, drawn on a 20px grid. */
const paths: Record<string, string> = {
  today: "M4 5h12v11H4zM4 8h12M8 3v3M12 3v3",
  orders: "M5 3h10v14l-2-1.5L11 17l-2-1.5L7 17l-2-1.5zM8 7h4M8 10h4",
  stock: "M3 7l7-4 7 4-7 4zM3 7v7l7 4 7-4V7M10 11v7",
  suppliers: "M2 6h10v8H2zM12 9h3l3 3v2h-6M5 16a1.5 1.5 0 1 0 0-.1M14 16a1.5 1.5 0 1 0 0-.1",
  prices: "M3 10l7-7h6v6l-7 7zM13 7a.5.5 0 1 0 0-.1",
  agent: "M10 3v2M5 7h10v8H5zM8 10v1M12 10v1M3 10v3M17 10v3M8 13h4",
  ask: "M4 4h12v9H9l-4 3v-3H4z",
  performance: "M3 16h14M5 13v-3M9 13V6M13 13V9",
  sun: "M10 13.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM10 2v2M10 16v2M2 10h2M16 10h2M4.3 4.3l1.4 1.4M14.3 14.3l1.4 1.4M4.3 15.7l1.4-1.4M14.3 5.7l1.4-1.4",
  moon: "M16 12.5A6.5 6.5 0 0 1 7.5 4a6.5 6.5 0 1 0 8.5 8.5z",
  sell: "M3 4h14v4H3zM5 8v8h10V8M8 11h4",
  sales: "M4 3h12v14H4zM7 7h6M7 10h6M7 13h3",
  search: "M9 15a6 6 0 1 0 0-12 6 6 0 0 0 0 12zM13.5 13.5L17 17",
};

export const Icon = ({ name }: { name: keyof typeof paths | string }) => (
  <svg className="icon" viewBox="0 0 20 20" aria-hidden="true">
    <path d={paths[name]} />
  </svg>
);
