/**
 * A5 探针：Dashboard 顶部三个计数 / 最近活动 / 首屏结构指纹。
 *
 * 用途有三：
 * 1. **数据口径**：新账号应「计数 0 + 最近活动空态」；老账号有真实记录时两者同口径。
 * 2. **结构不变**：输出首屏结构指纹（区块顺序、卡片数量、各区块几何），
 *    供「改前 vs 改后」逐项对比 —— 本卡只改数据来源，结构不得变化。
 * 3. **可复用**：同一脚本可跑本地 dev 与线上，label 只影响输出文件名。
 *
 * 用法：node scripts/probe-a5.mjs <baseURL> <username> <password> <label> [outDir]
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";

const BASE = process.argv[2];
const USER = process.argv[3];
const PASS = process.argv[4];
const LABEL = process.argv[5] || "run";
const OUT_DIR = process.argv[6] || "../workspace/t_7a202a16";

if (!BASE || !USER || !PASS) {
  console.error("用法: node scripts/probe-a5.mjs <baseURL> <username> <password> <label> [outDir]");
  process.exit(2);
}
fs.mkdirSync(OUT_DIR, { recursive: true });

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();

const apiErrors = [];
page.on("response", (r) => {
  if (r.url().includes("/api/") && r.status() >= 400) {
    apiErrors.push({ url: r.url().replace(BASE, ""), status: r.status() });
  }
});

// ── 登录 ──
await page.goto(`${BASE}/login`, { waitUntil: "domcontentloaded" });
await page.waitForSelector("input[placeholder='请输入用户名或邮箱']", { timeout: 30000 });
await page.getByPlaceholder("请输入用户名或邮箱").fill(USER);
await page.getByPlaceholder("请输入密码").fill(PASS);
await page.getByRole("button", { name: "立即登录" }).click();

let landed = "";
for (let i = 0; i < 80; i++) {
  await page.waitForTimeout(250);
  landed = new URL(page.url()).pathname;
  if (landed === "/dashboard") break;
}
if (landed !== "/dashboard") {
  console.error(`登录未到达 /dashboard，当前=${landed}`);
  await page.screenshot({ path: `${OUT_DIR}/a5-${LABEL}-login-failed.png` });
  await browser.close();
  process.exit(1);
}

// 等首屏数据稳定（stats 卡片从骨架屏切到真实值 + 最近活动渲染）
await page.waitForSelector("[data-testid=stats-grid] .stats-card", { timeout: 30000 });
await page.waitForTimeout(4000);

const snapshot = await page.evaluate(() => {
  const text = (el) => (el ? el.textContent.replace(/\s+/g, " ").trim() : null);

  // 顶部四张统计卡片：标题 / 主数值 / 单位 / 详情
  const statsCards = [...document.querySelectorAll("[data-testid=stats-grid] .stats-card")].map(
    (card) => ({
      title: text(card.querySelector(".card-title")),
      value: text(card.querySelector(".stats-value .number")),
      unit: text(card.querySelector(".stats-value .unit")),
      detail: text(card.querySelector(".stats-detail")),
      badge: text(card.querySelector(".trend-badge, .status-badge")),
    }),
  );

  // 最近活动
  const activityCard = document.querySelector(".activity-card");
  const activityItems = [...(activityCard?.querySelectorAll(".activity-item") || [])].map((item) => ({
    title: text(item.querySelector(".activity-title")),
    desc: text(item.querySelector(".activity-desc")),
    time: text(item.querySelector(".activity-time")),
    status: text(item.querySelector(".activity-status")),
  }));
  const emptyState = text(activityCard?.querySelector(".empty-state"));

  // 系统状态卡
  const statusCard = document.querySelector(".status-card");
  const statusItems = [...(statusCard?.querySelectorAll(".status-item") || [])].map((item) =>
    text(item.querySelector(".status-info")),
  );

  // ── 结构指纹：区块顺序 + 卡片数量 + 几何 ──
  const sectionBoxes = (selector) =>
    [...document.querySelectorAll(selector)].map((el) => {
      const r = el.getBoundingClientRect();
      return {
        cls: el.className.split(" ").slice(0, 2).join(" "),
        top: Math.round(r.top + window.scrollY),
        height: Math.round(r.height),
        width: Math.round(r.width),
      };
    });

  const structure = {
    // 首屏区块顺序（dashboard 直接子级 + 各主要区块类名）
    dashboardChildren: [...(document.querySelector(".dashboard")?.children || [])].map((el) =>
      (el.className || el.tagName).toString().split(" ").slice(0, 2).join(" "),
    ),
    statsCardCount: document.querySelectorAll("[data-testid=stats-grid] .stats-card").length,
    elCardCount: document.querySelectorAll(".el-card").length,
    // 主要区块顶部偏移（顺序与布局是否变动的硬证据）
    sections: sectionBoxes(
      ".next-actions, .stats-overview, .charts-section, .content-section, .cost-monitor",
    ),
    activityItemCount: activityItems.length,
    quickActionsCount: document.querySelectorAll("[data-testid=quick-actions] .quick-action").length,
    toolbarText: text(document.querySelector(".dashboard-toolbar-copy")),
  };

  return { statsCards, activityItems, emptyState, statusItems, structure };
});

const out = {
  label: LABEL,
  base: BASE,
  user: USER,
  capturedAt: new Date().toISOString(),
  ...snapshot,
  apiErrors,
};
const file = `${OUT_DIR}/probe-a5-${LABEL}-${Date.now()}.json`;
fs.writeFileSync(file, JSON.stringify(out, null, 2), "utf8");
fs.writeFileSync(`${OUT_DIR}/probe-a5-${LABEL}-latest.json`, JSON.stringify(out, null, 2), "utf8");
await page.screenshot({ path: `${OUT_DIR}/a5-${LABEL}-dashboard.png`, fullPage: true });

console.log(
  JSON.stringify(
    {
      file,
      label: LABEL,
      statsCards: out.statsCards,
      activityCount: out.activityItems.length,
      activities: out.activityItems,
      emptyState: out.emptyState,
      structure: out.structure,
      apiErrors,
    },
    null,
    2,
  ),
);
await browser.close();
