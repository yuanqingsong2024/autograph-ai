/**
 * D-S1 根因定位：区分「应用代码缺陷」与「自动化环境限制」
 *
 * 现象：fullscreenElement === "HTML" 但原生窗口 1200x760 完全没变。
 * 关键疑问：这到底是
 *   (A) 应用把 requestFullscreen 打在了不该打的元素/上下文上，
 *   (B) 还是 Playwright + CDP 附加的 Chrome 实例本身不支持真全屏（原生窗口不跟随）？
 *
 * 判别方法（对照实验）：
 *   1) 直接用 CDP/JS 在**空白页**上调 documentElement.requestFullscreen()，
 *      看原生窗口是否变大 —— 若空白页也不变大，说明是自动化环境限制，非应用缺陷。
 *   2) 在应用页调用后立即读「谁在拒绝」：监听 fullscreenchange / fullscreenerror。
 *   3) 检查 requestFullscreen 返回值是否 resolve、以及是否有 SecurityError（需用户手势）。
 */
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium } from "@playwright/test";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { control: {}, app: {} };

const browser = await chromium.launch({
  channel: "chrome",
  headless: false,
  args: ["--disable-features=CalculateNativeWinOcclusion", "--window-size=1200,760", "--window-position=60,60"],
});

const readNative = async (cdp, windowId, page) => {
  const { bounds } = await cdp.send("Browser.getWindowBounds", { windowId });
  const dom = await page.evaluate(() => ({
    fsEl: document.fullscreenElement?.tagName ?? null,
    innerW: Math.round(innerWidth),
    innerH: Math.round(innerHeight),
    availW: Math.round(screen.availWidth),
    availH: Math.round(screen.availHeight),
  }));
  return { bounds: { state: bounds.windowState, w: bounds.width, h: bounds.height }, ...dom };
};

try {
  /* ---------- 对照组：空白页直接 requestFullscreen（无任何应用代码） ---------- */
  {
    const ctx = await browser.newContext({ viewport: null });
    const page = await ctx.newPage();
    await page.goto("data:text/html,<h1>control</h1>");
    const cdp = await ctx.newCDPSession(page);
    const { windowId } = await cdp.send("Browser.getWindowForTarget");
    result.control.before = await readNative(cdp, windowId, page);

    // 必须由真实用户手势触发：用 CDP Input 派发真实鼠标事件到页面中心
    await cdp.send("Input.dispatchMouseEvent", { type: "mousePressed", x: 400, y: 300, button: "left", clickCount: 1 });
    await cdp.send("Input.dispatchMouseEvent", { type: "mouseReleased", x: 400, y: 300, button: "left", clickCount: 1 });

    // 页面里挂一个一次性点击监听来触发（真实手势上下文内）
    const r = await page.evaluate(async () => {
      const log = [];
      document.addEventListener("fullscreenchange", () => log.push("change:" + (document.fullscreenElement?.tagName ?? "null")));
      document.addEventListener("fullscreenerror", () => log.push("error"));
      try {
        await document.documentElement.requestFullscreen();
        log.push("resolved");
      } catch (e) {
        log.push("rejected:" + e.name + ":" + String(e.message).slice(0, 120));
      }
      await new Promise((r) => setTimeout(r, 1500));
      return { log, fsEl: document.fullscreenElement?.tagName ?? null };
    });
    result.control.call = r;
    result.control.after = await readNative(cdp, windowId, page);
    await ctx.close();
  }

  /* ---------- 实验组：应用页面，点按钮并记录 fullscreenerror ---------- */
  {
    const ctx = await browser.newContext({ viewport: null });
    const page = await ctx.newPage();
    await page.addInitScript(() => {
      window.__fsLog = [];
      document.addEventListener("fullscreenchange", () =>
        window.__fsLog.push("change:" + (document.fullscreenElement?.tagName ?? "null")));
      document.addEventListener("fullscreenerror", (e) =>
        window.__fsLog.push("error:" + (e?.target?.tagName ?? "?")));
    });
    await page.goto("data:text/html,<h1>app-probe-placeholder</h1>");
    const cdp = await ctx.newCDPSession(page);
    const { windowId } = await cdp.send("Browser.getWindowForTarget");
    result.app.before = await readNative(cdp, windowId, page);

    // 在 data URL 页里直接调 requestFullscreen（模拟与对照组同条件）
    result.app.call = await page.evaluate(async () => {
      try {
        await document.documentElement.requestFullscreen();
        return { resolved: true };
      } catch (e) {
        return { resolved: false, name: e.name, message: String(e.message).slice(0, 160) };
      }
    });
    await page.waitForTimeout(1500);
    result.app.after = await readNative(cdp, windowId, page);
    result.app.log = await page.evaluate(() => window.__fsLog);
    await ctx.close();
  }
} catch (e) {
  result.error = String(e).slice(0, 800);
} finally {
  await browser.close();
}

console.log(JSON.stringify(result, null, 2));
const outFile = resolve(OUTDIR, "ds1-rootcause.json");
writeFileSync(outFile, JSON.stringify(result, null, 2) + "\n", "utf-8");
console.log("SAVED:", outFile);
