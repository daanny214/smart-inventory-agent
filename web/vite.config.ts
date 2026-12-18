import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the page runs on Vite (port 5173) and asks FastAPI (port 8000) for data.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
