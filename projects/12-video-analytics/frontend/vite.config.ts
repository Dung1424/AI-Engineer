import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

const apiUrl = process.env.VISION_API_URL || "http://127.0.0.1:8022";

export default defineConfig({
  plugins: [vue()],
  server: {
    host: "127.0.0.1",
    port: 5186,
    strictPort: true,
    proxy: {
      "/api": {
        target: apiUrl,
        changeOrigin: true,
        ws: true,
      },
    },
  },
  test: {
    environment: "happy-dom",
  },
});
