/// <reference types="vitest/config" />
import type { ClientRequest } from "node:http";
import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, type ProxyOptions } from "vite";

const backendOrigin = "http://localhost:8000";

function apiProxy(): ProxyOptions {
  return {
    target: backendOrigin,
    configure(proxy) {
      proxy.on("proxyReq", (proxyReq: ClientRequest) => {
        const apiKey = process.env.NEPHROAI_API_KEY?.trim();
        if (apiKey) {
          proxyReq.setHeader("X-API-Key", apiKey);
        }
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": apiProxy(),
    },
  },
  preview: {
    port: 4173,
    proxy: {
      "/api": apiProxy(),
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    globals: true,
    css: true,
    exclude: ["e2e/**", "node_modules/**", "dist/**"],
  },
});
