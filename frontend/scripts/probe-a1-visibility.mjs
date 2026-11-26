/**
 * A1 证据补充：字段级红字是否真的"可见"（未被弹窗 overflow 裁剪 / 未落在视口外）。
 * 用法：node scripts/probe-a1-visibility.mjs <baseURL> <label>
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";

const BASE = process.argv[2] || "http://127.0.0.1:8455";
const LABEL = process.argv[3] || "run";
const VP = (process.argv[4] || "1440x900").split("x").map(Number);
const OUT_DIR = "../workspace/t_042001a0";

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: VP[0], height: VP[1] } });
const page = await ctx.newPage();
await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
await page.waitForTimeout(800);
await page.locator("text=注册新账户").first().click();
await page.locator(".el-dialog").first().waitFor({ state: "visible" });
await page.waitForTimeout(300);
await page.locator(".el-dialog button", { hasText: "立即注册" }).first().click();
await page.waitForTimeout(1200);

const probe = await page.evaluate(() => {
  const out = {
    viewport: { w: innerWidth, h: innerHeight },
    errors: [],
    dialog: null,
  };
  const dlg = document.querySelector(".el-dialog");
  if (dlg) {
    const r = dlg.getBoundingClientRect();
    const cs = getComputedStyle(dlg);
    out.dialog = {
      rect: { x: r.x, y: r.y, w: r.width, h: r.height, bottom: r.bottom },
      scrollH: dlg.scrollHeight,
      clientH: dlg.clientHeight,
      overflowY: cs.overflowY,
    };
  }
  document.querySelectorAll(".el-form-item__error").forEach((el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    let clippedBy = null;
    let p = el.parentElement;
    while (p && p !== document.body) {
      const s = getComputedStyle(p);
      if (s.overflow !== "visible" || s.overflowY !== "visible") {
        const pr = p.getBoundingClientRect();
        if (
          r.bottom > pr.bottom - 0.5 ||
          r.top < pr.top - 0.5 ||
          r.right > pr.right + 0.5
        ) {
          clippedBy = {
            tag: p.tagName,
            cls: typeof p.className === "string" ? p.className : "",
            rect: { y: pr.y, h: pr.height, bottom: pr.bottom },
            overflow: `${s.overflow}/${s.overflowY}`,
          };
          break;
        }
      }
      p = p.parentElement;
    }
    out.errors.push({
      text: el.textContent.trim(),
      rect: { x: r.x, y: r.y, w: r.width, h: r.height, bottom: r.bottom },
      inViewport:
        r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth,
      display: cs.display,
      visibility: cs.visibility,
      color: cs.color,
      fontSize: cs.fontSize,
      clippedBy,
    });
  });
  return out;
});

fs.mkdirSync(OUT_DIR, { recursive: true });
const outFile = `${OUT_DIR}/probe-a1-visibility-${LABEL}.json`;
fs.writeFileSync(outFile, JSON.stringify(probe, null, 2), "utf8");
await page.screenshot({ path: `${OUT_DIR}/evidence-${LABEL}-A1.png` });
console.log(JSON.stringify(probe, null, 2));
await browser.close();
