import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, RouterProvider } from "react-router";

import { TooltipProvider } from "./components/tooltip";
import { Shell } from "./layout/shell";
import { AgentPage } from "./pages/agent";
import { AskPage } from "./pages/ask";
import { NotFoundPage } from "./pages/not-found";
import { OrderPage } from "./pages/order";
import { OrdersPage } from "./pages/orders";
import { PerformancePage } from "./pages/performance";
import { PricesPage } from "./pages/prices";
import { ProductPage } from "./pages/product";
import { EditProductPage, NewProductPage } from "./pages/product-form";
import { RunPage } from "./pages/run";
import { SalesPage } from "./pages/sales";
import { SellPage } from "./pages/sell";
import { StockPage } from "./pages/stock";
import { SupplierPage } from "./pages/supplier";
import { SuppliersPage } from "./pages/suppliers";
import { TodayPage } from "./pages/today";
import { labelStackedTables } from "./lib/stack-labels";
import "./styles.css";

const client = new QueryClient({ defaultOptions: { queries: { staleTime: 60_000, retry: 1 } } });

const router = createBrowserRouter([
  {
    element: <Shell />,
    children: [
      { path: "/", element: <TodayPage /> },
      { path: "/sell", element: <SellPage /> },
      { path: "/sales", element: <SalesPage /> },
      { path: "/orders", element: <OrdersPage /> },
      { path: "/orders/:number", element: <OrderPage /> },
      { path: "/stock", element: <StockPage /> },
      { path: "/stock/new", element: <NewProductPage /> },
      { path: "/stock/:id", element: <ProductPage /> },
      { path: "/stock/:id/edit", element: <EditProductPage /> },
      { path: "/suppliers", element: <SuppliersPage /> },
      { path: "/suppliers/:id", element: <SupplierPage /> },
      { path: "/prices", element: <PricesPage /> },
      { path: "/ask/:chatId?", element: <AskPage /> },
      { path: "/agent", element: <AgentPage /> },
      { path: "/agent/runs/:id", element: <RunPage /> },
      { path: "/performance", element: <PerformancePage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
]);

labelStackedTables();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <TooltipProvider>
        <RouterProvider router={router} />
      </TooltipProvider>
    </QueryClientProvider>
  </StrictMode>,
);
