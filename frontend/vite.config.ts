import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Vite application configuration for local development, production builds, and tests.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
  preview: {
    port: 4173,
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/vitest.setup.ts",
  },
});
