/**
 * A3 专项复现：**带已保存登录（stale token cookie）** 时，第一次登录失败后
 * 屏幕上到底能读到什么 —— toast 条数、文案、纵向位置、存活时长。
 *
 * 背景：用户报告「用已保存登录提交时，第一次提交后当时未见报错横幅，
 * 干净重新提交后才显示」。token 存在 cookie 里（store setToken → Cookies.set("token")），
 * 页面加载时会用该 token 拉用户信息 → 401 → error-handler 弹「登录状态已过期」。
 *
 * 用法：node scripts/probe-a3-saved-login.mjs <baseURL> <label>
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";

const BASE = process.argv[2] || "http://127.0.0.1:8455";
const LABEL = process.argv[3] || "run";
const OUT_DIR = "../workspace/t_042001a0";

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
// 预置一个过期/无效 token，模拟「上次登录过、token 已失效」
await ctx.addCookies([
  { name: "token", value: "stale-token-for-repro", domain: new URL(BASE).hostname, path: "/" },
]);
const page = await ctx.newPage();
await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
await page.waitForTimeout(2000);

const snap = async (tag) => {
  const data = await page.evaluate(() => {
    const toasts = [...document.querySelectorAll(".el-message")].map((el) => {
      const r = el.getBoundingClientRect();
      return {
        text: el.textContent.trim(),
        top: Math.round(r.top),
        bottom: Math.round(r.bottom),
        inViewport: r.top >= 0 && r.bottom <= innerHeight,
      };
    });
    const banner = document.querySelector("[data-testid=login-error]");
    return {
      toasts,
      banner: banner ? banner.textContent.trim() : null,
    };
  });
  return { tag, ...data };
};

const out = { label: LABEL, base: BASE, steps: [] };
out.steps.push(await snap("页面加载后(已保存登录) 2s"));

await page.getByPlaceholder("请输入用户名或邮箱").fill("autograph-qa-20261125");
await page.getByPlaceholder("请输入密码").fill("wrong-pass-saved");
await page.getByRole("button", { name: "立即登录" }).click();

await page.waitForTimeout(400);
out.steps.push(await snap("第 1 次提交后 0.4s"));
await page.waitForTimeout(900);
out.steps.push(await snap("第 1 次提交后 1.3s"));
await page.waitForTimeout(4000);
out.steps.push(await snap("第 1 次提交后 5.3s"));
await page.waitForTimeout(3000);
out.steps.push(await snap("第 1 次提交后 8.3s"));
await page.screenshot({ path: `${OUT_DIR}/evidence-${LABEL}-A3-saved.png` });

fs.mkdirSync(OUT_DIR, { recursive: true });
const f = `${OUT_DIR}/probe-a3-saved-${LABEL}.json`;
fs.writeFileSync(f, JSON.stringify(out, null, 2), "utf8");
console.log(JSON.stringify(out, null, 2));
await browser.close();
