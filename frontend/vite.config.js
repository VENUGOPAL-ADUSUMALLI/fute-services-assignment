import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// base "/static/" lets Django + WhiteNoise serve the production build from the same origin as the API.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: "/static/",
  server: {
    port: 5173,
    proxy: { "/api": { target: process.env.VITE_PROXY_TARGET || "http://localhost:8000", changeOrigin: true } },
  },
});
