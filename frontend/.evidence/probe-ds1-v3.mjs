/**
 * D-S1 全屏「真实窗口尺寸」补充取证
 *
 * 为什么需要这一轮：
 *   probe-ds1-v2.mjs 用 `newContext({ viewport })` 模拟视口，
 *   Playwright 的视口模拟会把 innerWidth/Height **锁死**在给定值上，
 *   即便浏览器真的进入了全屏，innerWidth 也不会跟随屏幕变化 ⇒
 *   上一版证据里 reference.viewportGrew 恒为 false，
 *   无法证明「视觉上真的全屏了」，只能证明 fullscreenElement 挂上了。
 *
 * 本轮改用 viewport: null + --window-size 的真实窗口：
 *   进入全屏后 innerWidth/Height 必须变为屏幕尺寸，
 *   退出后必须回落到窗口尺寸。这才是「真的进了全屏」的可观测证据。
 */
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium } from "@playwright/test";
import { installAuth, mockApi, BASE } from "./lib.mjs";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { base: BASE, method: "real-window(viewport:null, --window-size)" };

const browser = await chromium.launch({
  channel: "chrome",
  headless: false,
  args: [
    "--disable-features=CalculateNativeWinOcclusion",
    "--window-size=1200,760",
    "--window-position=0,0",
  ],
});

try {
  // viewport: null ⇒ 不模拟视口，innerWidth/Height 跟随真实窗口
  const ctx = await browser.newContext({ viewport: null, screen: { width: 1920, height: 1080 } });
  const page = await ctx.newPage();
  await installAuth(page);
  await mockApi(page);
  await page.goto(`${BASE}/dashboard`, { waitUntil: "networkidle" });
  await page.bringToFront();
  await page.evaluate(() => window.focus());
  await page.waitForTimeout(1200);

  const btn = page.locator('[aria-label="进入全屏"]').first();
  await btn.waitFor({ state: "attached", timeout: 30000 });
  result.buttonFound = (await btn.count()) > 0;

  const read = () =>
    page.evaluate(() => ({
      fsEl: document.fullscreenElement?.tagName ?? null,
      innerW: Math.round(innerWidth),
      innerH: Math.round(innerHeight),
      outerW: Math.round(outerWidth),
      outerH: Math.round(outerHeight),
      screenW: Math.round(screen.width),
      screenH: Math.round(screen.height),
      exitBtn: !!document.querySelector('[aria-label="退出全屏"]'),
      enterBtn: !!document.querySelector('[aria-label="进入全屏"]'),
      errorBoundary: /应用加载失败|重新加载/.test(document.body.innerText),
      fsToasts: Array.from(document.querySelectorAll(".el-message"))
        .map((n) => n.textContent.trim())
        .filter((t) => /全屏/.test(t)),
    }));

  result.before = await read();

  await btn.click();
  // 真实全屏有动画过渡，等足
  await page.waitForTimeout(1800);
  result.afterEnter = await read();
  await page.screenshot({ path: `${OUTDIR}/ds1-realwin-enter.png` });

  if (result.afterEnter.exitBtn) {
    await page.locator('[aria-label="退出全屏"]').first().click();
    await page.waitForTimeout(1800);
    result.afterExit = await read();
    await page.screenshot({ path: `${OUTDIR}/ds1-realwin-exit.png` });
  }

  const b = result.before;
  const en = result.afterEnter;
  const ex = result.afterExit || {};

  result.verdict = {
    // 真进入：fullscreenElement 挂上 + 视口真的变成屏幕尺寸
    enteredFullscreen: en.fsEl !== null,
    viewportGrew: en.innerW > b.innerW || en.innerH > b.innerH,
    viewportBecameScreen:
      Math.abs(en.innerW - en.screenW) <= 2 && Math.abs(en.innerH - en.screenH) <= 2,
    iconFlipped: en.exitBtn === true && en.enterBtn === false,
    // 真退出：fullscreenElement 清空 + 视口回落到原窗口尺寸
    exitedFullscreen: ex.fsEl === null,
    viewportRestored: Math.abs(ex.innerW - b.innerW) <= 2 && Math.abs(ex.innerH - b.innerH) <= 2,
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
const outFile = resolve(OUTDIR, "ds1-fullscreen-realwindow.json");
writeFileSync(outFile, JSON.stringify(result, null, 2) + "\n", "utf-8");
console.log("SAVED:", outFile);
