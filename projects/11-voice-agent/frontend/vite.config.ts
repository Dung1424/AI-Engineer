import { defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";
import { env } from "node:process";

const apiTarget = env.VOICE_API_URL ?? "http://127.0.0.1:8020";

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      "/api": {
        target: apiTarget,
        changeOrigin: true,
      },
      "/ws": {
        target: apiTarget.replace(/^http/, "ws"),
        ws: true,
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
