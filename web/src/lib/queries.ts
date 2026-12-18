import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { post, put, request } from "./api";
import type {
  AgentStatus,
  Chat,
  ChatSummary,
  Order,
  PriceAlert,
  Product,
  Results,
  Run,
  RunSummary,
  Settings,
  StockRow,
  Supplier,
  SupplierDetail,
  Today,
} from "./types";

export const keys = {
  today: ["today"] as const,
  orders: (status?: string) => ["orders", "list", status ?? "all"] as const,
  allOrders: ["orders"] as const,
  order: (n: string) => ["orders", "one", n] as const,
  stock: ["stock"] as const,
  product: (id: string) => ["products", id] as const,
  allProducts: ["products"] as const,
  suppliers: ["suppliers"] as const,
  supplier: (id: string) => ["suppliers", id] as const,
  prices: ["prices"] as const,
  agent: ["agent"] as const,
  runs: ["runs"] as const,
  run: (id: string) => ["runs", id] as const,
  results: ["results"] as const,
  chats: ["chats"] as const,
  chat: (id: string) => ["chats", id] as const,
};

const get = <T,>(path: string) => () => request<T>(path);
const enc = encodeURIComponent;

export const useToday = () => useQuery({ queryKey: keys.today, queryFn: get<Today>("/api/today") });
export const useOrders = (status?: string) =>
  useQuery({
    queryKey: keys.orders(status),
    queryFn: get<Order[]>(`/api/orders${status ? `?status=${enc(status)}` : ""}`),
  });
export const useOrder = (n: string) => useQuery({ queryKey: keys.order(n), queryFn: get<Order>(`/api/orders/${enc(n)}`) });
export const useStock = () => useQuery({ queryKey: keys.stock, queryFn: get<StockRow[]>("/api/stock") });
export const useProduct = (id: string) =>
  useQuery({ queryKey: keys.product(id), queryFn: get<Product>(`/api/products/${enc(id)}`) });
export const useSuppliers = () => useQuery({ queryKey: keys.suppliers, queryFn: get<Supplier[]>("/api/suppliers") });
export const useSupplier = (id: string) =>
  useQuery({ queryKey: keys.supplier(id), queryFn: get<SupplierDetail>(`/api/suppliers/${enc(id)}`) });
export const usePrices = () => useQuery({ queryKey: keys.prices, queryFn: get<PriceAlert[]>("/api/prices") });
export const useAgent = () => useQuery({ queryKey: keys.agent, queryFn: get<AgentStatus>("/api/agent") });
export const useRuns = () => useQuery({ queryKey: keys.runs, queryFn: get<RunSummary[]>("/api/runs") });
export const useRun = (id: string) => useQuery({ queryKey: keys.run(id), queryFn: get<Run>(`/api/runs/${enc(id)}`) });
export const useResults = () =>
  useQuery({ queryKey: keys.results, queryFn: get<Results>("/api/results"), staleTime: Infinity });

export type OrderAction = "approve" | "reject" | "send";

export const useOrderAction = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ number, act, reason }: { number: string; act: OrderAction; reason?: string }) =>
      post<Order>(`/api/orders/${enc(number)}/${act}`, act === "reject" ? { reason: reason ?? null } : undefined),
    onSuccess: (order) => {
      client.setQueryData(keys.order(order.number), order);
      client.invalidateQueries({ queryKey: keys.allOrders });
      client.invalidateQueries({ queryKey: keys.today });
      client.invalidateQueries({ queryKey: keys.suppliers });
    },
  });
};

/** After the agent plans again, everything it decides may have changed. */
const refreshAll = (client: ReturnType<typeof useQueryClient>) =>
  client.invalidateQueries({ predicate: (q) => q.queryKey[0] !== "results" });

export const useRunAgent = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => post<RunSummary>("/api/agent/run"),
    onSuccess: () => refreshAll(client),
  });
};

export const useSaveSettings = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (settings: Settings) => put<AgentStatus>("/api/agent/settings", settings),
    onSuccess: (status) => client.setQueryData(keys.agent, status),
  });
};

export const useChats = () => useQuery({ queryKey: keys.chats, queryFn: get<ChatSummary[]>("/api/chats") });
export const useChat = (id?: string) =>
  useQuery({ queryKey: keys.chat(id ?? ""), queryFn: get<Chat>(`/api/chats/${enc(id ?? "")}`), enabled: !!id });

export const useCreateChat = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => post<Chat>("/api/chats"),
    onSuccess: (chat) => {
      client.setQueryData(keys.chat(chat.id), chat);
      client.invalidateQueries({ queryKey: keys.chats, exact: true });
    },
  });
};

export const useDeleteChat = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => request(`/api/chats/${enc(id)}`, { method: "DELETE" }),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.chats, exact: true }),
  });
};
