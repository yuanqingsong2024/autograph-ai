/**
 * A4 全链路探针：登录（带 redirect 回跳）+ 主动登出提示。
 *
 * 断言（做判断，失败会打印 FAIL）：
 * 1. /login?redirect=/dashboard 登录成功后 URL 回到 /dashboard（redirect 未被本卡改动破坏）
 * 2. 整个登录过程中**不出现**「登录状态已过期」「已退出登录」两条提示
 * 3. 主动点「退出登录」→ 立即出现「已退出登录」toast，且在 3s 时仍可见
 *
 * 用法：node scripts/probe-a4-flow.mjs <baseURL> <username> <password> [outDir]
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";

const BASE = process.argv[2] || "http://127.0.0.1:8455";
const USER = process.argv[3];
const PASS = process.argv[4];
const OUT_DIR = process.argv[5] || "../workspace/t_7a202a16";

fs.mkdirSync(OUT_DIR, { recursive: true });

const results = [];
const ok = (id, pass, detail) => {
  results.push({ id, ok: pass, detail });
  console.log(`${pass ? "PASS" : "FAIL"} ${id} :: ${detail}`);
};

const toastTexts = (page) =>
  page.evaluate(() =>
    [...document.querySelectorAll(".el-message")].map((el) => el.textContent.trim()),
  );
const bannerText = (page) =>
  page.evaluate(
    () => document.querySelector("[data-testid=login-error]")?.textContent.trim() || null,
  );

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();

const apiCalls = [];
page.on("response", (r) => {
  if (r.url().includes("/api/")) apiCalls.push({ url: r.url().replace(BASE, ""), status: r.status() });
});

// ───── 1. 带 redirect 的登录（无登录态起点） ─────
await page.goto(`${BASE}/login?redirect=/dashboard`, { waitUntil: "domcontentloaded" });
await page.waitForSelector("input[placeholder='请输入用户名或邮箱']", { timeout: 20000 });

const seenDuringLogin = new Set();
const collect = async () => {
  for (const t of await toastTexts(page)) seenDuringLogin.add(t);
};
for (let i = 0; i < 12; i++) {
  await collect();
  await page.waitForTimeout(250);
}

await page.getByPlaceholder("请输入用户名或邮箱").fill(USER);
await page.getByPlaceholder("请输入密码").fill(PASS);
await page.getByRole("button", { name: "立即登录" }).click();

let landed = "";
for (let i = 0; i < 60; i++) {
  await page.waitForTimeout(250);
  await collect();
  landed = new URL(page.url()).pathname;
  if (landed === "/dashboard") break;
}

ok("A4-redirect 登录成功后回跳 /dashboard", landed === "/dashboard", `url=${landed}`);
ok(
  "A4-redirect 登录过程不出现过期/退出提示",
  ![...seenDuringLogin].some((t) => t.includes("登录状态已过期") || t.includes("已退出登录")) &&
    !(await bannerText(page)),
  `toasts=[${[...seenDuringLogin].join(" | ")}] banner=${await bannerText(page)}`,
);

await page.screenshot({ path: `${OUT_DIR}/a4-after-login-dashboard.png` });

// ───── 2. 主动登出 ─────
await page.waitForSelector(".user-container", { timeout: 20000 });
// el-dropdown trigger="click"：点触发器打开；偶发需要再点一次（上一次点击可能被
// 导航后的遮罩吞掉），这里轮询重试直到菜单项可见。
const logoutItem = page.locator(".user-dropdown-menu .el-dropdown-menu__item").last();
let menuOpen = false;
for (let attempt = 0; attempt < 4 && !menuOpen; attempt++) {
  await page.locator(".user-container").click({ force: true });
  try {
    await logoutItem.waitFor({ state: "visible", timeout: 2500 });
    menuOpen = true;
  } catch {
    await page.waitForTimeout(300);
  }
}
await logoutItem.click();

// 确认弹窗
const confirmBtn = page.getByRole("button", { name: "确定" });
await confirmBtn.waitFor({ timeout: 10000 });
await confirmBtn.click();

let logoutToastAt = -1;
let toastAt3s = [];
const t0 = Date.now();
for (let i = 0; i < 24; i++) {
  const texts = await toastTexts(page);
  if (logoutToastAt < 0 && texts.some((t) => t.includes("已退出登录"))) {
    logoutToastAt = Date.now() - t0;
  }
  if (Date.now() - t0 >= 3000) toastAt3s = texts;
  await page.waitForTimeout(250);
  if (Date.now() - t0 >= 3200) break;
}

const afterLogoutUrl = new URL(page.url()).pathname;
ok("A4-logout 主动登出后到登录页", afterLogoutUrl === "/login", `url=${afterLogoutUrl}`);
ok(
  "A4-logout 主动登出出现「已退出登录」且 3s 时仍可见",
  logoutToastAt >= 0 && toastAt3s.some((t) => t.includes("已退出登录")),
  `firstSeenMs=${logoutToastAt} at3s=[${toastAt3s.join(" | ")}]`,
);

await page.screenshot({ path: `${OUT_DIR}/a4-after-active-logout.png` });

const out = { base: BASE, user: USER, results, apiCalls401: apiCalls.filter((c) => c.status === 401) };
const file = `${OUT_DIR}/probe-a4-flow-${Date.now()}.json`;
fs.writeFileSync(file, JSON.stringify(out, null, 2), "utf8");
console.log(JSON.stringify(out, null, 2));

await browser.close();
process.exit(results.every((r) => r.ok) ? 0 : 1);
