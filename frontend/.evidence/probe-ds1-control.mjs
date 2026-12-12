/**
 * D-S1 对照组：纯 HTML5 全屏（无任何应用代码），在同一个 Playwright headed Chrome
 * 里点击 requestFullscreen，测量 outerWidth / windowState / screen 尺寸。
 *
 * 目的：把「我们的应用没真全屏」与「Playwright/macOS 下 headed Chrome 本来就不能
 *       真正铺满屏幕」区分开。若对照组也不铺满，则 outerW 不是可用判据。
 */
import { writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { method: "pure-html5-fullscreen-control" };

const browser = await chromium.launch({
  channel: "chrome",
  headless: false,
  args: ["--window-position=60,60", "--window-size=1200,760"],
});

try {
  const ctx = await browser.newContext({ viewport: null });
  const page = await ctx.newPage();
  await page.setContent(`
    <!doctype html><html><head><meta charset="utf-8"></head>
    <body style="margin:0;background:#123">
      <button id="go" style="width:200px;height:60px">GO FULLSCREEN</button>
      <script>
        document.getElementById('go').addEventListener('click', async () => {
          try { await document.documentElement.requestFullscreen(); }
          catch (e) { window.__err = String(e); }
        });
      </script>
    </body></html>`);
  await page.bringToFront();
  await page.waitForTimeout(800);

  const cdp = await ctx.newCDPSession(page);
  const { windowId } = await cdp.send("Browser.getWindowForTarget");

  const read = async () => {
    const { bounds } = await cdp.send("Browser.getWindowBounds", { windowId });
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
      err: window.__err ?? null,
      docW: Math.round(document.documentElement.clientWidth),
      docH: Math.round(document.documentElement.clientHeight),
    }));
    return {
      windowState: bounds.windowState,
      bounds: { w: bounds.width, h: bounds.height },
      ...dom,
    };
  };

  result.before = await read();
  await page.click("#go");
  await page.waitForTimeout(2500);
  result.afterEnter = await read();
  await page.screenshot({ path: `${OUTDIR}/ds1-control-fullscreen.png` });

  const e = result.afterEnter;
  result.verdict = {
    fsElementAttached: e.fsEl === "HTML",
    docFilledScreen: e.docW >= e.screenW - 4 && e.docH >= e.screenH - 40,
    outerWIsScreen: Math.abs(e.outerW - e.screenW) <= 4,
    windowStateFullscreen: e.windowState === "fullscreen",
    error: e.err,
  };
  result.verdict.BROWSER_CAN_REALLY_FULLSCREEN =
    result.verdict.docFilledScreen ||
    result.verdict.windowStateFullscreen ||
    result.verdict.outerWIsScreen;
} finally {
  await browser.close();
}

writeFileSync(`${OUTDIR}/ds1-control-fullscreen.json`, JSON.stringify(result, null, 2));
console.log(JSON.stringify(result, null, 2));
console.log("SAVED:", `${OUTDIR}/ds1-control-fullscreen.json`);
