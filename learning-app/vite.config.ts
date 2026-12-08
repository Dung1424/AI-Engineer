import { defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  server: { fs: { strict: true } },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          markdown: ["markdown-it", "highlight.js/lib/core", "katex"],
          icons: ["lucide-vue-next"],
        },
      },
    },
  },
  test: {
    environment: "happy-dom",
    include: ["src/**/*.test.ts"],
    clearMocks: true,
  },
});
