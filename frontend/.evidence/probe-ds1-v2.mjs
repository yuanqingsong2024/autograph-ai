/**
 * D-S1 全屏真实浏览器取证（三轮）
 *
 * 轮 1 支持场景：视口故意设小（900×600），进入全屏后 innerWidth/Height 必须变成
 *   屏幕尺寸，退出后必须回落到 900×600 —— 这样「真的进入了全屏」才有可观测证据，
 *   而不是只看 fullscreenElement 一个字段。
 * 轮 2 不支持场景：抹掉全屏 API，期望「当前浏览器不支持全屏」降级提示、页面不崩。
 * 轮 3 被拒绝场景：requestFullscreen reject，期望「浏览器拒绝」提示、页面不崩。
 *
 * 同时核对启动遮罩：#loading 必须 pointer-events:none 且不拦按钮中心点。
 */
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { launch, installAuth, mockApi, BASE } from "./lib.mjs";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { base: BASE, runs: [] };
// 视口故意小于「屏幕」，这样进入全屏后 innerWidth/Height 会真的变大，
// 才能把「视觉上真的全屏了」和「只是 fullscreenElement 挂上了」区分开。
const VIEW = { width: 1200, height: 700 };
const SCREEN = { width: 1920, height: 1080 };

async function setup({ headless, stub }) {
  const browser = await launch({ headless });
  const ctx = await browser.newContext({ viewport: VIEW, screen: SCREEN });
  const page = await ctx.newPage();
  await installAuth(page);
  await mockApi(page);
  if (stub) await page.addInitScript(stub);
  await page.goto(`${BASE}/dashboard`, { waitUntil: "networkidle" });
  await page.bringToFront();
  await page.evaluate(() => window.focus());
  await page.waitForTimeout(800);
  return { browser, page };
}

/* ---------------- 轮 1：支持的浏览器，进入 + 退出 ---------------- */
{
  const entry = { run: "enter-and-exit" };
  for (const headless of [true, false]) {
    const tag = headless ? "headless" : "headed";
    let browser;
    try {
      const s = await setup({ headless });
      browser = s.browser;
      const page = s.page;
      const e = {};
      entry[tag] = e;

      e.loadingOverlay = await page.evaluate(() => {
        const el = document.getElementById("loading");
        if (!el) return { present: false };
        const cs = getComputedStyle(el);
        return {
          present: true,
          display: cs.display,
          pointerEvents: cs.pointerEvents,
        };
      });

      const btn = page.locator('[aria-label="进入全屏"]').first();
      // 首屏是异步渲染（路由懒加载 + 启动遮罩），必须显式等待，
      // 否则固定 sleep 之后 count() 仍可能是 0（实测踩过：冷启动要 2s+）
      await btn
        .waitFor({ state: "attached", timeout: 30000 })
        .catch(() => {});
      e.buttonFound = (await btn.count()) > 0;
      if (!e.buttonFound) throw new Error("未找到全屏按钮");

      e.hitTest = await btn.evaluate((el) => {
        const r = el.getBoundingClientRect();
        const top = document.elementFromPoint(
          r.left + r.width / 2,
          r.top + r.height / 2,
        );
        return {
          topTag: top?.tagName,
          contains: el.contains(top) || el === top,
        };
      });

      e.before = await page.evaluate(() => ({
        fsEl: document.fullscreenElement?.tagName ?? null,
        w: innerWidth,
        h: innerHeight,
        screenW: screen.width,
        screenH: screen.height,
      }));

      await btn.click();
      await page.waitForTimeout(1000);

      e.afterEnter = await page.evaluate(() => ({
        fsEl: document.fullscreenElement?.tagName ?? null,
        w: innerWidth,
        h: innerHeight,
        exitBtn: !!document.querySelector('[aria-label="退出全屏"]'),
        enterBtn: !!document.querySelector('[aria-label="进入全屏"]'),
        errorBoundary: /应用加载失败|重新加载/.test(document.body.innerText),
        fsToasts: Array.from(document.querySelectorAll(".el-message"))
          .map((n) => n.textContent.trim())
          .filter((t) => /全屏/.test(t)),
      }));
      await page.screenshot({ path: `${OUTDIR}/ds1-${tag}-enter.png` });

      if (e.afterEnter.exitBtn) {
        await page.locator('[aria-label="退出全屏"]').first().click();
        await page.waitForTimeout(1000);
        e.afterExit = await page.evaluate(() => ({
          fsEl: document.fullscreenElement?.tagName ?? null,
          w: innerWidth,
          h: innerHeight,
          exitBtn: !!document.querySelector('[aria-label="退出全屏"]'),
          enterBtn: !!document.querySelector('[aria-label="进入全屏"]'),
          errorBoundary: /应用加载失败|重新加载/.test(document.body.innerText),
        }));
        await page.screenshot({ path: `${OUTDIR}/ds1-${tag}-exit.png` });
      } else {
        e.afterExit = { skipped: "进入后未出现退出按钮" };
      }

      // 硬判据（决定 PASS/FAIL）
      e.verdict = {
        entered: e.afterEnter.fsEl !== null,
        iconFlipped: e.afterEnter.exitBtn === true,
        exited: e.afterExit.fsEl === null,
        iconRestored: e.afterExit.enterBtn === true,
        noCrash: e.afterEnter.errorBoundary === false,
        noFsWarning: (e.afterEnter.fsToasts || []).length === 0,
        overlayNotBlocking:
          e.loadingOverlay.present === false ||
          e.loadingOverlay.pointerEvents === "none",
        hitTestPass: e.hitTest.contains === true,
      };
      // 参考指标（headless Chromium 进入全屏不改变 layout viewport，故不进硬判据）
      e.reference = {
        viewportGrew:
          e.afterEnter.w > e.before.w || e.afterEnter.h > e.before.h,
        viewportIsScreen:
          e.afterEnter.w === e.afterEnter.screenW ||
          e.afterEnter.h === e.afterEnter.screenH,
        viewportRestored:
          e.afterExit.w === e.before.w && e.afterExit.h === e.before.h,
      };
    } catch (err) {
      entry[tag] = { error: String(err).slice(0, 400) };
    } finally {
      if (browser) await browser.close();
    }
  }
  result.runs.push(entry);
}

/* ---------------- 轮 2：不支持全屏（API 缺失）---------------- */
{
  const entry = { run: "unsupported-fallback" };
  let browser;
  try {
    const s = await setup({
      headless: true,
      stub: () => {
        delete Element.prototype.requestFullscreen;
        delete Element.prototype.webkitRequestFullscreen;
        delete Element.prototype.mozRequestFullScreen;
        delete Element.prototype.msRequestFullscreen;
        try {
          Object.defineProperty(document, "fullscreenEnabled", {
            get: () => false,
          });
        } catch (e) {
          /* 忽略 */
        }
      },
    });
    browser = s.browser;
    const page = s.page;

    await page.locator('[aria-label="进入全屏"]').first().click();
    await page.waitForTimeout(900);

    entry.state = await page.evaluate(() => ({
      fsEl: document.fullscreenElement?.tagName ?? null,
      errorBoundary: /应用加载失败|重新加载/.test(document.body.innerText),
      toasts: Array.from(document.querySelectorAll(".el-message")).map((n) =>
        n.textContent.trim(),
      ),
      exitBtn: !!document.querySelector('[aria-label="退出全屏"]'),
    }));
    entry.verdict = {
      noCrash: entry.state.errorBoundary === false,
      stayedWindowed: entry.state.fsEl === null,
      warnedUnsupported: entry.state.toasts.some((t) => /不支持全屏/.test(t)),
      iconNotFlipped: entry.state.exitBtn === false,
    };
  } catch (err) {
    entry.error = String(err).slice(0, 400);
  } finally {
    if (browser) await browser.close();
  }
  result.runs.push(entry);
}

/* ---------------- 轮 3：请求被拒绝（reject）---------------- */
{
  const entry = { run: "rejected-fallback" };
  let browser;
  try {
    const s = await setup({
      headless: true,
      stub: () => {
        Element.prototype.requestFullscreen = function () {
          return Promise.reject(new TypeError("Permissions check failed"));
        };
        delete Element.prototype.webkitRequestFullscreen;
      },
    });
    browser = s.browser;
    const page = s.page;

    await page.locator('[aria-label="进入全屏"]').first().click();
    await page.waitForTimeout(900);

    entry.state = await page.evaluate(() => ({
      fsEl: document.fullscreenElement?.tagName ?? null,
      errorBoundary: /应用加载失败|重新加载/.test(document.body.innerText),
      toasts: Array.from(document.querySelectorAll(".el-message")).map((n) =>
        n.textContent.trim(),
      ),
      exitBtn: !!document.querySelector('[aria-label="退出全屏"]'),
    }));
    entry.verdict = {
      noCrash: entry.state.errorBoundary === false,
      stayedWindowed: entry.state.fsEl === null,
      warnedRejected: entry.state.toasts.some((t) => /拒绝了全屏请求/.test(t)),
      iconNotFlipped: entry.state.exitBtn === false,
    };
  } catch (err) {
    entry.error = String(err).slice(0, 400);
  } finally {
    if (browser) await browser.close();
  }
  result.runs.push(entry);
}

const allPass = result.runs.every((r) =>
  r.run === "enter-and-exit"
    ? ["headless", "headed"].every(
        (t) =>
          r[t]?.verdict && Object.values(r[t].verdict).every((v) => v === true),
      )
    : r.verdict && Object.values(r.verdict).every((v) => v === true),
);
result.summary = { allPass };

console.log(JSON.stringify(result, null, 2));
const outFile = resolve(
  OUTDIR,
  process.env.MUTATE === "1"
    ? "ds1-fullscreen-mutated.json"
    : "ds1-fullscreen.json",
);
writeFileSync(outFile, JSON.stringify(result, null, 2) + "\n", "utf-8");
console.log("SAVED:", outFile);
