import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  reporter: process.env.CI ? "line" : "list",
  use: {
    baseURL: "http://127.0.0.1:6655",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
  },
  webServer: {
    // Use the production preview in CI so E2E tests exercise the built app.
    command: "npm run build && npm run preview -- --host 127.0.0.1 --port 6655",
    url: "http://127.0.0.1:6655",
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
