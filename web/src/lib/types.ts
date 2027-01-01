export type Status = "critical" | "warning" | "ok" | "new";
export type OrderStatus = "draft" | "approved" | "sent" | "received" | "rejected" | "expired";

export type Brief = { text: string; source: string };

export type Today = {
  day: string;
  shop: string;
  brief: Brief;
  last_run: { id: string; ran_at: string; trigger: string };
  orders_to_approve: number;
  orders_to_send: number;
  pending_total: number;
  urgent_items: number;
  running_out_soon: number;
  running_out_this_week: number;
  price_alerts: number;
  products: number;
};

export type OrderLine = {
  product_id: string;
  name: string;
  cases: number;
  units: number;
  value: number;
  urgent: boolean;
  top_up: boolean;
  reason: string;
};

export type Step = { status: OrderStatus; at: string; note?: string };

export type Order = {
  number: string;
  day: string;
  supplier_id: string;
  supplier: string;
  status: OrderStatus;
  total: number;
  expected_date: string;
  below_minimum: boolean;
  message: string;
  message_source: string;
  lines: OrderLine[];
  history: Step[];
};

export type StockRow = {
  product_id: string;
  name: string;
  category: string;
  on_hand: number;
  on_order: number;
  daily_forecast: number;
  days_of_cover: number | null;
  early_warning: string | null;
  likely_out: string | null;
  status: Status;
  supplier?: string;
};

export type Decision = OrderLine & { supplier: string; order_status: string };

export type Product = StockRow & {
  unit: string;
  case_size: number;
  cost_price: number;
  selling_price: number;
  supplier_id: string;
  supplier: string;
  competitors: { name: string; price: number }[];
  decision: Decision | null;
  history: { date: string; sold: number; sold_out: boolean }[];
  forecast: { date: string; value: number }[];
  arrivals: { date: string; units: number }[];
};

export type PriceAlert = {
  product_id: string;
  name: string;
  our_price: number;
  competitor_avg: number;
  gap: number;
  alert: "dearer" | "cheaper";
};

export type Results = {
  replay: { policy: "owner" | "agent"; sold_out_days: number; lost_naira: number; avg_stock_naira: number }[];
  replay_days: number;
  forecast_error: { moving_average: number; calendar_poisson: number; best_possible: number };
};

export type Supplier = {
  supplier_id: string;
  name: string;
  area: string;
  promised_days: number;
  typical_days: number;
  safe_days: number;
  on_time_rate: number | null;
  deliveries: number;
  min_order_naira: number;
  products: number;
  on_the_way_naira: number;
};

export type SupplierDetail = Supplier & {
  stock: StockRow[];
  recent_deliveries: {
    order_date: string;
    expected_date: string;
    delivered_date: string;
    product: string;
    quantity: number;
    days_late: number;
  }[];
  orders: Order[];
};

export type Settings = {
  service_level: number;
  extra_cover_days: number;
  urgent_chance: number;
  run_at: string;
};

export type RunSummary = {
  id: string;
  ran_at: string;
  seconds: number;
  trigger: string;
  day: string;
  settings: Settings;
  brief: Brief;
  summary: { orders: number; waiting: number; total: number; lines: number; urgent: number; price_alerts: number };
};

export type PlanOrder = {
  supplier_id: string;
  supplier: string;
  status: "order" | "order_below_minimum" | "wait";
  total: number;
  min_order: number;
  lines: OrderLine[];
};

export type Run = RunSummary & {
  plan: { day: string; orders: PlanOrder[]; price_alerts: PriceAlert[] };
};

export type AgentStatus = {
  settings: Settings;
  defaults: Settings;
  next_run: string | null;
  last_run: RunSummary | null;
  gemini: { available: boolean; model: string };
};


export type ChatSummary = { id: string; title: string; created: string; updated: string };
export type ChatMessage = { role: "owner" | "assistant"; text: string; at?: string; unchecked?: string[] };
export type Chat = ChatSummary & { messages: ChatMessage[] };

export type Payment = "cash" | "transfer" | "card";
export type TillProduct = { product_id: string; name: string; category: string; unit: string; price: number; on_hand: number };
export type Takings = { day: string; total: number; sales: number; items: number; by_payment: Record<Payment, number>; by_cashier: Record<string, number> };
export type Till = { day: string; products: TillProduct[]; takings: Takings };
export type ReceiptLine = { product_id: string; name: string; quantity: number; unit_price: number };
export type Receipt = { id: string; at: string; day: string; cashier: string; payment: Payment; total: number; lines: ReceiptLine[] };
export type DaySales = { takings: Takings; receipts: Receipt[] };
export type ProductFields = { name: string; category: string; unit: string; case_size: number; supplier_id: string; cost_price: number; selling_price: number };
