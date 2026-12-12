/**
 * D-G7 真实浏览器取证：未连接时点「刷新」必须有加载态 + 结果反馈，
 * 且指引文案不再用「上方/下方」描述按钮位置。
 *
 * 判据：
 *   1) 点击刷新后按钮进入 loading 态（.is-loading），即用户能看到「正在刷新」
 *   2) 请求结束后页面内出现可见的结果反馈（role=status 的 refresh-summary）
 *   3) 同时弹出一条 Toast（不只有页面内文字）
 *   4) 指引文案不含「上方/下方」，且含「连接 Google Search Console」
 *   5) 指引里的动作按钮能把焦点落到真实连接按钮上
 *
 * 为了让 loading 可观测，mock 故意延迟 700ms 返回。
 */
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { launch, installAuth, mockApi, BASE } from "./lib.mjs";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { base: BASE };

const delay = (ms) => new Promise((r) => setTimeout(r, ms));

const browser = await launch({ headless: true });
try {
  const ctx = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const page = await ctx.newPage();
  await installAuth(page);
  await mockApi(page, {
    // 未连接：connected=false，sites 为空
    "/gsc/status": async (route) => {
      await delay(700);
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        // 同上：字段平铺，不包 data。
        body: JSON.stringify({ connected: false, email: null, sites: [] }),
      });
    },
    // 平台配置已就绪（三项 true），这样走「未连接但配置就绪」分支
    "/gsc/config": async (route) => {
      await delay(700);
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        // 关键：client.ts 的响应拦截器 return response.data（整个响应体），
        // gsc.config() 拿到的就是这段 JSON 本身 ⇒ 字段必须平铺，
        // 再包一层 data 会让 credentials_configured 全部 undefined，
        // 于是永远走「配置未就绪」分支，指引里的跳转按钮根本不渲染。
        body: JSON.stringify({
          credentials_configured: true,
          state_hmac_configured: true,
          api_base_configured: true,
        }),
      });
    },
  });

  await page.goto(`${BASE}/settings`, { waitUntil: "networkidle" });
  // 设置页是懒加载 + 双套菜单，首屏可能 2~5s 才出现菜单项：
  // 固定 sleep 不够稳（实测偶发 count=0），改为轮询等待。
  for (let i = 0; i < 40; i++) {
    const c = await page.locator('.el-menu-item').count();
    if (c > 0) break;
    await page.waitForTimeout(500);
  }
  await page.waitForTimeout(600);

  // 切到 GSC 菜单。
  // 实测：Element Plus 的 el-menu-item 不把 index 写到 DOM 属性上
  // （querySelectorAll('.el-menu-item[index="gsc"]') 数量为 0），
  // 且桌面/移动两套菜单都会渲染 ⇒ 只能按文字定位并挑「可见」的那个。
  const menuItems = page.locator('.el-menu-item:has-text("GSC 集成")');
  const n = await menuItems.count();
  let clicked = false;
  for (let i = 0; i < n; i++) {
    const it = menuItems.nth(i);
    if (await it.isVisible()) {
      await it.click();
      clicked = true;
      break;
    }
  }
  result.menuClicked = { total: n, clicked };
  if (!clicked) throw new Error("没有可见的 GSC 菜单项");
  await page.waitForTimeout(1500);

  const refresh = page.locator('[data-testid="gsc-refresh-button"]');
  await refresh.waitFor({ state: "visible", timeout: 20000 });

  result.beforeClick = await page.evaluate(() => {
    const btn = document.querySelector('[data-testid="gsc-refresh-button"]');
    const summary = document.querySelector('[data-testid="gsc-refresh-summary"]');
    const section = document.querySelector(".gsc-config-section");
    return {
      summaryExists: !!summary,
      summaryText: summary?.textContent?.trim() || "",
      guideText: section?.innerText?.slice(0, 600) || "",
      hasUpDownWording: /点击上方|点击下方/.test(section?.innerText || ""),
      buttonText: btn?.textContent?.trim(),
    };
  });

  // 点刷新，并在 150ms 后采样 loading 态（mock 延迟 700ms，足够观测）
  await refresh.click();
  await page.waitForTimeout(150);
  result.loadingSample = await page.evaluate(() => {
    const btn = document.querySelector('[data-testid="gsc-refresh-button"]');
    return {
      hasIsLoading: !!btn?.classList.contains("is-loading"),
      disabled: btn?.disabled === true,
      classList: btn?.className,
    };
  });
  await page.screenshot({ path: `${OUTDIR}/dg7-refreshing.png` });

  // 等请求结束 + Toast 出现
  await page
    .locator('[data-testid="gsc-refresh-summary"]')
    .waitFor({ state: "visible", timeout: 15000 });
  await page.waitForTimeout(400);

  result.afterRefresh = await page.evaluate(() => {
    const summary = document.querySelector('[data-testid="gsc-refresh-summary"]');
    const btn = document.querySelector('[data-testid="gsc-refresh-button"]');
    return {
      summaryText: summary?.textContent?.trim() || "",
      summaryRole: summary?.getAttribute("role"),
      summaryAriaLive: summary?.getAttribute("aria-live"),
      toasts: Array.from(document.querySelectorAll(".el-message")).map((n) =>
        n.textContent.trim(),
      ),
      stillLoading: !!btn?.classList.contains("is-loading"),
    };
  });
  await page.screenshot({ path: `${OUTDIR}/dg7-after-refresh.png` });

  // 指引里的动作按钮：点了要把焦点落到真实连接按钮
  result.guideAction = await page.evaluate(() => {
    const jump = document.querySelector('[data-testid="gsc-jump-to-connect"]');
    const connect = document.querySelector('[data-testid="gsc-connect-button"]');
    return {
      jumpExists: !!jump,
      connectExists: !!connect,
      jumpText: jump?.textContent?.trim() || "",
    };
  });
  const jump = page.locator('[data-testid="gsc-jump-to-connect"]').first();
  if (await jump.count()) {
    await jump.click();
    await page.waitForTimeout(600);
    result.afterJump = await page.evaluate(() => {
      const active = document.activeElement;
      const connect = document.querySelector('[data-testid="gsc-connect-button"]');
      return {
        activeTestId: active?.getAttribute?.("data-testid") || null,
        activeTag: active?.tagName || null,
        focusLandedOnConnect: active === connect,
      };
    });
  }

  result.verdict = {
    loadingVisible: result.loadingSample.hasIsLoading === true,
    summaryAppeared: (result.afterRefresh.summaryText || "").length > 0,
    summaryIsLiveRegion:
      result.afterRefresh.summaryRole === "status" &&
      result.afterRefresh.summaryAriaLive === "polite",
    toastAppeared: (result.afterRefresh.toasts || []).length > 0,
    // 文案与实际位置一致：不再出现「上方/下方」这类会失真的方位描述
    noPositionWording: result.beforeClick.hasUpDownWording === false,
    guideMentionsButton:
      (result.beforeClick.guideText || "").includes(
        "连接 Google Search Console",
      ),
    jumpLandsOnConnect:
      result.guideAction.jumpExists === true &&
      (result.afterJump?.focusLandedOnConnect ?? false) === true,
    loadingEnded: result.afterRefresh.stillLoading === false,
  };
} catch (e) {
  result.error = String(e).slice(0, 800);
} finally {
  await browser.close();
}

console.log(JSON.stringify(result, null, 2));
const outFile = resolve(
  OUTDIR,
  process.env.MUTATE === "1" ? "dg7-mutated.json" : "dg7-refresh.json",
);
writeFileSync(outFile, JSON.stringify(result, null, 2) + "\n", "utf-8");
console.log("SAVED:", outFile);
