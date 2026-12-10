import { defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";
import { codeRunnerPlugin } from "./server/runner";

export default defineConfig({
  plugins: [
    vue(),
    codeRunnerPlugin(),
    {
      name: "ai-path-local-health",
      configureServer(server) {
        server.middlewares.use("/_ai-path/health", (_request, response) => {
          response.setHeader("Content-Type", "application/json");
          response.setHeader("Cache-Control", "no-store");
          response.end(JSON.stringify({ app: "ai-path", pid: process.pid }));
        });
      },
    },
  ],
  server: {
    fs: {
      strict: true,
      deny: [".env", ".env.*", "**/*.{crt,pem}", "**/.git/**", "**/runtime/**"],
    },
    watch: { ignored: ["**/runtime/**", "**/public/content/**"] },
  },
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
    include: ["src/**/*.test.ts", "server/**/*.test.ts"],
    clearMocks: true,
  },
});
