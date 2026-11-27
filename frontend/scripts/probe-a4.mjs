/**
 * A4 复现探针：**无登录态** / **有过期 token** 两种情形下，登录页出现的提示。
 *
 * 采集事实（不做判断）：
 * - 页面上出现过的所有 .el-message 文案（含时间点与存活时长）
 * - 页面内常驻横幅 [data-testid=login-error]
 * - 所有 /api 请求的 method / url / status（用于定位 401 来源）
 * - URL 最终落点
 *
 * 用法：node scripts/probe-a4.mjs <baseURL> <label> [outDir]
 *   label: no-token | stale-token | ...
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";

const BASE = process.argv[2] || "http://127.0.0.1:8455";
const LABEL = process.argv[3] || "no-token";
const OUT_DIR = process.argv[4] || "../workspace/t_7a202a16";

fs.mkdirSync(OUT_DIR, { recursive: true });

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });

if (LABEL.startsWith("stale-token")) {
  // 预置一个「签名有效但已过期」的 token，模拟"上次登录过、token 已失效"。
  // 令牌由 scripts/mint-expired-token.py 用后端 JWT_SECRET_KEY 签发（exp 已过 1 小时），
  // 因此是**真·有效签名 + 真·过期**，与线上真实过期场景一致（不是随便一串字符）。
  const tokenPath = process.env.EXPIRED_TOKEN_FILE || "/tmp/expired_token.txt";
  const tokenValue =
    process.env.EXPIRED_TOKEN ||
    (fs.existsSync(tokenPath) ? fs.readFileSync(tokenPath, "utf8").trim() : "stale-token");
  await ctx.addCookies([
    {
      name: "token",
      value: tokenValue,
      domain: new URL(BASE).hostname,
      path: "/",
    },
  ]);
}

const page = await ctx.newPage();

/** 所有出现过的提示（按文案聚合首次出现/最后消失） */
const seen = new Map();
const apiCalls = [];
const consoleErrors = [];

page.on("response", (r) => {
  const u = r.url();
  if (u.includes("/api/")) {
    apiCalls.push({ method: r.request().method(), url: u.replace(BASE, ""), status: r.status() });
  }
});
page.on("console", (m) => {
  if (m.type() === "error") consoleErrors.push(m.text().slice(0, 300));
});

await page.goto(`${BASE}/login?redirect=/dashboard`, { waitUntil: "domcontentloaded" });

const t0 = Date.now();
const samples = [];
for (let i = 0; i < 120; i++) {
  const snap = await page.evaluate(() => ({
    toasts: [...document.querySelectorAll(".el-message")].map((el) =>
      el.textContent.trim(),
    ),
    banner: document.querySelector("[data-testid=login-error]")?.textContent.trim() || null,
    url: location.pathname + location.search,
  }));
  const t = Date.now() - t0;
  for (const text of snap.toasts) {
    const rec = seen.get(text) || { text, firstSeenMs: t, lastSeenMs: t, maxCount: 0 };
    rec.lastSeenMs = t;
    rec.maxCount = Math.max(rec.maxCount, snap.toasts.filter((x) => x === text).length);
    seen.set(text, rec);
  }
  if (i % 10 === 0 || snap.toasts.length) samples.push({ t, ...snap });
  await page.waitForTimeout(150);
}

const finalSnap = await page.evaluate(() => ({
  toasts: [...document.querySelectorAll(".el-message")].map((el) => el.textContent.trim()),
  banner: document.querySelector("[data-testid=login-error]")?.textContent.trim() || null,
  url: location.pathname + location.search,
  hasTokenCookie: document.cookie.includes("token="),
  formVisible: !!document.querySelector("input[placeholder='请输入用户名或邮箱']"),
}));

const out = {
  label: LABEL,
  base: BASE,
  url: `${BASE}/login?redirect=/dashboard`,
  observedToasts: [...seen.values()],
  final: finalSnap,
  apiCalls,
  consoleErrors: [...new Set(consoleErrors)].slice(0, 10),
  samples,
};

const file = `${OUT_DIR}/probe-a4-${LABEL}-${Date.now()}.json`;
fs.writeFileSync(file, JSON.stringify(out, null, 2), "utf8");
fs.writeFileSync(
  `${OUT_DIR}/probe-a4-${LABEL}-latest.json`,
  JSON.stringify(out, null, 2),
  "utf8",
);
await page.screenshot({ path: `${OUT_DIR}/a4-${LABEL}.png` });
console.log(
  JSON.stringify(
    { file, label: LABEL, observedToasts: out.observedToasts, final: out.final, apiCalls: out.apiCalls },
    null,
    2,
  ),
);
await browser.close();
