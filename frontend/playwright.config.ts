import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  // CI 环境使用 HTML 报告，便于在 CI artifacts 中查看
  reporter: process.env.CI ? [["html", { open: "never" }]] : "list",
  use: {
    // 与 webServer 实际监听端口保持一致（见下方 webServer.url）
    baseURL: "http://127.0.0.1:6655",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "on-first-retry",
    // 全局超时配置
    actionTimeout: 10_000,
    navigationTimeout: 30_000,
  },
  webServer: {
    // Use the production preview in CI so E2E tests exercise the built app.
    // 显式覆盖 .env.production 中的 VITE_API_BASE_URL：E2E 依赖相对 /api/v1
    // 让 route mock 拦截（否则产物指向 localhost:8888 绝对地址，mock 匹配不到）。
    // E2E 的 API route mock 建立在相对 /api/v1 前缀上，baseURL/url 改端口不影响 mock。
    // --strictPort：vite preview 端口被占用时默认自动 +1 漂移，会让 webServer.url
    // 永远等不到；显式 strictPort 让端口冲突直接失败，避免静默漂移成超时。
    command:
      "cross-env VITE_API_BASE_URL=/api/v1 npm run build && npm run preview -- --host 127.0.0.1 --port 6655 --strictPort",
    url: "http://127.0.0.1:6655",
    reuseExistingServer: !process.env.CI,
    timeout: 300_000,
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  // 全局 teardown
  globalTeardown: undefined,
});
