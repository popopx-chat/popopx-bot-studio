import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Unit tests run against jsdom: no network, no server. The same-origin API
// contract is enforced by stubbing global.fetch and asserting on the calls.
export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"],
    setupFiles: ["src/test/setup.ts"],
    restoreMocks: true,
  },
});
