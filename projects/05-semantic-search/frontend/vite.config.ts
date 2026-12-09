import { defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";
import { env } from "node:process";
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      "/api": {
        target: env.SEARCH_API_URL ?? "http://127.0.0.1:8014",
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: "happy-dom",
    include: ["src/**/*.test.ts"],
    clearMocks: true,
  },
});
