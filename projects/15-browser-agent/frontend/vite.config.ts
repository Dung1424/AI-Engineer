import { defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  server: {
    host: "127.0.0.1",
    port: 5190,
    strictPort: true,
    proxy: {
      "/api": "http://127.0.0.1:8025",
      "/sandbox": "http://127.0.0.1:8025",
    },
  },
  test: {
    environment: "happy-dom",
  },
});
