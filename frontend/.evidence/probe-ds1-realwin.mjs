/**
 * D-S1 决定性取证：真实原生窗口是否真的铺满屏幕（进入 + 退出）。
 *
 * 为什么需要这一份：
 *   probe-ds1-v2 锁死了 layout viewport（newContext({viewport: VIEW})），
 *   Chrome 会把 layout viewport 固定住 ⇒ 即使 fullscreenElement 挂上了，
 *   innerWidth 也不会变，无法区分「真全屏」与「只是 API 返回成功」。
 *
 * 本探针：viewport: null（不锁），并用 CDP Browser.getWindowBounds 的
 * windowState + outerWidth/outerHeight 与 screen 尺寸交叉判定。
 */
import { writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";
import { installAuth, mockApi, BASE } from "./lib.mjs";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { base: BASE, method: "real-window + CDP windowState + outer/inner size" };

const browser = await chromium.launch({
  channel: "chrome",
  headless: false,
  args: ["--window-position=60,60", "--window-size=1200,760"],
});

try {
  const ctx = await browser.newContext({ viewport: null });
  const page = await ctx.newPage();
  await installAuth(page);
  await mockApi(page);
  await page.goto(`${BASE}/dashboard`, { waitUntil: "networkidle" });
  await page.bringToFront();
  await page.waitForTimeout(1500);

  const cdp = await ctx.newCDPSession(page);
  const { windowId } = await cdp.send("Browser.getWindowForTarget");

  const read = async () => {
    const { bounds } = await cdp.send("Browser.getWindowBounds", { windowId });
    const m = await cdp.send("Page.getLayoutMetrics");
    const dom = await page.evaluate(() => ({
      fsEl: document.fullscreenElement?.tagName ?? null,
      innerW: Math.round(innerWidth),
      innerH: Math.round(innerHeight),
      outerW: Math.round(outerWidth),
      outerH: Math.round(outerHeight),
      screenW: Math.round(screen.width),
      screenH: Math.round(screen.height),
      availW: Math.round(screen.availWidth),
      availH: Math.round(screen.availHeight),
      exitBtn: !!document.querySelector('[aria-label="退出全屏"]'),
      enterBtn: !!document.querySelector('[aria-label="进入全屏"]'),
      errorBoundary: /应用加载失败/.test(document.body.innerText),
    }));
    return {
      windowState: bounds.windowState,
      bounds: { l: bounds.left, t: bounds.top, w: bounds.width, h: bounds.height },
      layoutW: Math.round(m.cssLayoutViewport.clientWidth),
      layoutH: Math.round(m.cssLayoutViewport.clientHeight),
      ...dom,
    };
  };

  const poll = async (pred, maxMs = 9000) => {
    const t0 = Date.now();
    let s = await read();
    while (!pred(s) && Date.now() - t0 < maxMs) {
      await page.waitForTimeout(120);
      s = await read();
    }
    return { satisfied: pred(s), waitedMs: Date.now() - t0, state: s };
  };

  result.before = await read();

  await page.click('[aria-label="进入全屏"]');
  // 判定「真的全屏」：windowState 变 fullscreen，或 窗口尺寸铺满可用屏幕
  result.enterPoll = await poll(
    (s) =>
      s.windowState === "fullscreen" ||
      (s.bounds.w >= s.availW - 4 && s.bounds.h >= s.availH - 4),
  );
  await page.screenshot({ path: `${OUTDIR}/ds1-real-fullscreen-enter.png` });

  if (result.enterPoll.state.fsEl) {
    await page.click('[aria-label="退出全屏"]');
  } else {
    await page.keyboard.press("Escape");
  }
  result.exitPoll = await poll(
    (s) => s.windowState !== "fullscreen" && s.fsEl === null,
  );
  await page.screenshot({ path: `${OUTDIR}/ds1-real-fullscreen-exit.png` });

  const e = result.enterPoll.state;
  const x = result.exitPoll.state;
  result.verdict = {
    fsElementAttached: e.fsEl === "HTML",
    nativeWindowFullscreen: e.windowState === "fullscreen",
    windowFilledAvailableScreen:
      e.bounds.w >= e.availW - 4 && e.bounds.h >= e.availH - 4,
    iconFlippedToExit: e.exitBtn === true,
    exited: x.fsEl === null,
    iconRestoredToEnter: x.enterBtn === true,
    noCrash: e.errorBoundary === false,
    ENTERED_TRULY:
      e.fsEl === "HTML" &&
      (e.windowState === "fullscreen" ||
        (e.bounds.w >= e.availW - 4 && e.bounds.h >= e.availH - 4)),
    EXITED: x.fsEl === null,
  };
} finally {
  await browser.close();
}

writeFileSync(`${OUTDIR}/ds1-real-fullscreen.json`, JSON.stringify(result, null, 2));
console.log(JSON.stringify(result, null, 2));
console.log("SAVED:", `${OUTDIR}/ds1-real-fullscreen.json`);
