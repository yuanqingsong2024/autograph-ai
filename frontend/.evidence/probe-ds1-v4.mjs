/**
 * D-S1 全屏「真实原生窗口尺寸」取证 v4
 *
 * v3 的问题：读 innerWidth 判断视口是否变大，但 macOS 上 Chrome 的 HTML5 全屏
 * 是「换一个全屏空间/窗口」，固定等 1800ms 可能不够（空间切换动画），
 * 且 innerWidth 是渲染层指标、不等于原生窗口是否真的铺满屏幕。
 *
 * v4 改用 CDP 权威指标：
 *   1) Browser.getWindowForTarget + Browser.getWindowBounds
 *      ⇒ 原生窗口 left/top/width/height（windowState: fullscreen 也会出现）
 *   2) 轮询而非固定 sleep：进入/退出后最多等 8s，一旦状态到位立刻记录
 *   3) Page.getLayoutMetrics ⇒ 渲染层 CSS 视口，与原生窗口交叉验证
 */
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium } from "@playwright/test";
import { installAuth, mockApi, BASE } from "./lib.mjs";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { base: BASE, method: "cdp-native-window-bounds + poll" };

const browser = await chromium.launch({
  channel: "chrome",
  headless: false,
  args: [
    "--disable-features=CalculateNativeWinOcclusion",
    "--window-size=1200,760",
    "--window-position=60,60",
  ],
});

try {
  const ctx = await browser.newContext({
    viewport: null,
    screen: { width: 1920, height: 1080 },
  });
  const page = await ctx.newPage();
  await installAuth(page);
  await mockApi(page);
  await page.goto(`${BASE}/dashboard`, { waitUntil: "networkidle" });
  await page.bringToFront();
  await page.evaluate(() => window.focus());
  await page.waitForTimeout(1500);

  const cdp = await ctx.newCDPSession(page);
  const windowId = (await cdp.send("Browser.getWindowForTarget")).windowId;

  /** 一次性采集：原生窗口边界 + 渲染视口 + 全屏 DOM 状态 */
  const read = async () => {
    const { bounds } = await cdp.send("Browser.getWindowBounds", { windowId });
    const metrics = await cdp.send("Page.getLayoutMetrics");
    const dom = await page.evaluate(() => ({
      fsEl: document.fullscreenElement?.tagName ?? null,
      innerW: Math.round(innerWidth),
      innerH: Math.round(innerHeight),
      screenW: Math.round(screen.width),
      screenH: Math.round(screen.height),
      screenAvailW: Math.round(screen.availWidth),
      screenAvailH: Math.round(screen.availHeight),
      exitBtn: !!document.querySelector('[aria-label="退出全屏"]'),
      enterBtn: !!document.querySelector('[aria-label="进入全屏"]'),
      errorBoundary: /应用加载失败|重新加载/.test(document.body.innerText),
      fsToasts: Array.from(document.querySelectorAll(".el-message"))
        .map((n) => n.textContent.trim())
        .filter((t) => /全屏/.test(t)),
    }));
    return {
      nativeWindow: {
        windowState: bounds.windowState,
        left: bounds.left,
        top: bounds.top,
        width: bounds.width,
        height: bounds.height,
      },
      layoutViewport: {
        width: Math.round(metrics.cssLayoutViewport.clientWidth),
        height: Math.round(metrics.cssLayoutViewport.clientHeight),
      },
      ...dom,
    };
  };

  /** 轮询到条件满足或超时 */
  const poll = async (predicate, timeout = 8000, step = 250) => {
    const t0 = Date.now();
    let last;
    while (Date.now() - t0 < timeout) {
      last = await read();
      if (predicate(last)) return { satisfied: true, waitedMs: Date.now() - t0, state: last };
      await page.waitForTimeout(step);
    }
    return { satisfied: false, waitedMs: Date.now() - t0, state: last };
  };

  result.buttonFound = (await page.locator('[aria-label="进入全屏"]').count()) > 0;
  result.before = await read();

  await page.locator('[aria-label="进入全屏"]').first().click();
  // 进入：等到「窗口真的铺满屏幕」或 fullscreenElement 出现且原生窗口变大
  const enterPoll = await poll(
    (s) =>
      s.fsEl !== null &&
      (s.nativeWindow.width >= s.screenAvailW - 4 ||
        s.nativeWindow.windowState === "fullscreen"),
    8000,
  );
  result.enterPoll = enterPoll;
  await page.screenshot({ path: `${OUTDIR}/ds1-nativewin-enter.png` });

  let exitPoll = null;
  if (enterPoll.state?.exitBtn) {
    await page.locator('[aria-label="退出全屏"]').first().click();
    exitPoll = await poll(
      (s) =>
        s.fsEl === null &&
        Math.abs(s.nativeWindow.width - result.before.nativeWindow.width) <= 4 &&
        Math.abs(s.nativeWindow.height - result.before.nativeWindow.height) <= 4,
      8000,
    );
    result.exitPoll = exitPoll;
    await page.screenshot({ path: `${OUTDIR}/ds1-nativewin-exit.png` });
  }

  const b = result.before;
  const en = enterPoll.state || {};
  const ex = exitPoll?.state || {};

  result.verdict = {
    enteredFullscreen: en.fsEl !== null,
    // 真全屏的可观测证据：原生窗口宽度铺满屏幕可用宽度，或 windowState=fullscreen
    nativeWindowBecameFullscreen:
      (en.nativeWindow?.width ?? 0) >= (en.screenAvailW ?? 0) - 4 ||
      en.nativeWindow?.windowState === "fullscreen",
    // 渲染层视口同步变大（macOS 空间切换后 innerWidth 才更新）
    viewportGrew: (en.innerW ?? 0) > (b.innerW ?? 0) || (en.innerH ?? 0) > (b.innerH ?? 0),
    iconFlipped: en.exitBtn === true && en.enterBtn === false,
    exitedFullscreen: ex.fsEl === null,
    nativeWindowRestored:
      Math.abs((ex.nativeWindow?.width ?? 0) - (b.nativeWindow?.width ?? 0)) <= 4 &&
      Math.abs((ex.nativeWindow?.height ?? 0) - (b.nativeWindow?.height ?? 0)) <= 4,
    iconRestored: ex.enterBtn === true && ex.exitBtn === false,
    noCrash: en.errorBoundary === false && ex.errorBoundary === false,
    noFsWarning: (en.fsToasts || []).length === 0,
  };
  result.allPass = Object.values(result.verdict).every((v) => v === true);
} catch (e) {
  result.error = String(e).slice(0, 800);
} finally {
  await browser.close();
}

console.log(JSON.stringify(result, null, 2));
const outFile = resolve(OUTDIR, "ds1-fullscreen-nativewindow.json");
writeFileSync(outFile, JSON.stringify(result, null, 2) + "\n", "utf-8");
console.log("SAVED:", outFile);
