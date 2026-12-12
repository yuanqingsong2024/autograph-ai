/**
 * N19 / N21 / D-M4 真实浏览器取证
 *
 * N19 消息卡片：读 .message-item.type-* 的**计算后背景色**，断言不是饱和全底色。
 *   判据：卡片底色亮度足够高（浅底），且左侧 border-left 颜色与类型同色。
 *   同时记录旧实现的饱和色（--el-color-success / danger 实色）作为对照基准。
 * N21 Toast 合并：在极短间隔内连续删除 3 条消息，统计页面上「消息已删除」
 *   Toast 的元素个数，必须是 1。
 * D-M4 归档气泡：真实 hover + 点击打开 popconfirm，测量气泡宽度与文本行数，
 *   并检查文本节点是否被拆断（用 Range 逐行取 rect，看是否在「注入」「确定」
 *   中间断行）。
 */
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { launch, installAuth, mockApi, BASE } from "./lib.mjs";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { base: BASE };

const seedMessages = () => {
  const now = Date.now();
  const mk = (i, type, title, content, src) => ({
    id: now + i,
    type,
    title,
    content,
    source: src,
    isRead: false,
    createdAt: new Date(now - i * 60_000).toISOString(),
  });
  localStorage.setItem(
    "dashboard_messages",
    JSON.stringify([
      mk(1, "system", "系统启动成功", "所有服务运行正常。", "系统监控"),
      mk(2, "success", "数据采集任务完成", "结果可在采集历史中查看。", "数据采集"),
      mk(3, "task", "AI内容生成中", "正在生成3篇文章。", "AI生成"),
      mk(4, "error", "配置检查提醒", "部分平台尚未完成配置。", "系统设置"),
      mk(5, "success", "内容处理完成", "可在工作台查看结果。", "内容处理"),
    ]),
  );
};

const browser = await launch({ headless: true });
try {
  /* ================= N19 ================= */
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    await installAuth(page);
    await mockApi(page);
    await page.addInitScript(seedMessages);
    await page.goto(`${BASE}/messages`, { waitUntil: "networkidle" });
    await page
      .locator(".message-item")
      .first()
      .waitFor({ state: "attached", timeout: 30000 })
      .catch(() => {});
    await page.waitForTimeout(800);

    result.n19 = await page.evaluate(() => {
      const items = Array.from(document.querySelectorAll(".message-item"));
      const parse = (c) => {
        const m = c.match(/rgba?\(([^)]+)\)/);
        if (!m) return null;
        const p = m[1].split(",").map((x) => parseFloat(x));
        return { r: p[0], g: p[1], b: p[2], a: p[3] ?? 1 };
      };
      // 相对亮度（0..1），越大越亮；饱和实底（如 success #67c23a）约 0.45 以下
      const lum = ({ r, g, b }) => {
        const f = (v) => {
          const s = v / 255;
          return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
        };
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
      };
      return items.map((el) => {
        const cs = getComputedStyle(el);
        const bg = parse(cs.backgroundColor);
        const borderLeft = parse(cs.borderLeftColor);
        return {
          classes: el.className,
          bgColor: cs.backgroundColor,
          bgLuminance: bg ? +lum(bg).toFixed(3) : null,
          borderLeftWidth: cs.borderLeftWidth,
          borderLeftColor: cs.borderLeftColor,
          borderLeftLuminance: borderLeft ? +lum(borderLeft).toFixed(3) : null,
        };
      });
    });
    await page.screenshot({ path: `${OUTDIR}/n19-messages.png` });

    // 判据：每张卡片都是浅底（亮度 >= 0.75），且左边框有 4px 且颜色比底色深
    result.n19Verdict = {
      count: result.n19.length,
      allLightBg: result.n19.every((x) => x.bgLuminance >= 0.75),
      allHaveColoredLeftBorder: result.n19.every(
        (x) =>
          parseFloat(x.borderLeftWidth) >= 3 &&
          x.borderLeftLuminance !== null &&
          x.borderLeftLuminance < x.bgLuminance - 0.2,
      ),
      // 旧实现的特征：整卡饱和实底（亮度很低）
      noSaturatedBg: result.n19.every((x) => x.bgLuminance >= 0.75),
      samples: result.n19.map((x) => ({
        bg: x.bgColor,
        lum: x.bgLuminance,
        border: x.borderLeftColor,
        bw: x.borderLeftWidth,
      })),
    };

    /* ================= N21 ================= */
    const del = async () => {
      const btn = page.locator(".message-item .delete-btn, .message-item button").filter({ hasText: /删除/ }).first();
      const target = (await btn.count()) > 0
        ? btn
        : page.locator('.message-item button:has-text("删除")').first();
      await target.click({ timeout: 10000 });
      const ok = page.locator('.el-message-box__btns button').filter({ hasText: /确定/ }).first();
      await ok.waitFor({ state: "visible", timeout: 10000 });
      await ok.click();
      // 不等待，立刻进入下一次删除，制造「快速连续」
    };

    for (let i = 0; i < 3; i++) {
      try {
        await del();
        await page.waitForTimeout(120);
      } catch (e) {
        result.n21Error = String(e).slice(0, 300);
        break;
      }
    }
    await page.waitForTimeout(600);

    result.n21 = await page.evaluate(() => {
      const all = Array.from(document.querySelectorAll(".el-message"));
      const deleted = all.filter((n) => /消息已删除/.test(n.textContent));
      return {
        toastTotal: all.length,
        deletedToastCount: deleted.length,
        deletedToastTexts: deleted.map((n) => n.textContent.trim()),
        remainingMessages: document.querySelectorAll(".message-item").length,
      };
    });
    await page.screenshot({ path: `${OUTDIR}/n21-toasts.png` });
    result.n21Verdict = {
      // 连续删除 3 条，同类 Toast 只允许 1 个实例（EP grouping 会在同一条上累计次数）
      mergedToOne: result.n21.deletedToastCount === 1,
      count: result.n21.deletedToastCount,
      texts: result.n21.deletedToastTexts,
    };
    await ctx.close();
  }

  /* ================= D-M4 ================= */
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    await installAuth(page);
    await mockApi(page, {
      "/brand-profiles": (route) => {
        const url = route.request().url();
        if (/\/brand-profiles\/\d+\/versions/.test(url)) {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({ success: true, data: [] }),
          });
        }
        if (/\/brand-profiles\/\d+$/.test(url)) {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({
              success: true,
              data: {
                id: 1,
                name: "QA复验-品牌",
                status: "active",
                created_at: "2026-01-01T00:00:00",
                updated_at: "2026-01-01T00:00:00",
                content: {
                  version_no: 1,
                  positioning: "",
                  target_audience: "",
                  tone: "",
                  keywords: [],
                  proof_points: [],
                  goals: {},
                  change_note: "",
                },
              },
            }),
          });
        }
        return route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            success: true,
            data: [
              {
                id: 1,
                name: "QA复验-品牌",
                status: "active",
                version_no: 1,
                updated_at: "2026-01-01T00:00:00",
              },
            ],
          }),
        });
      },
    });
    await page.goto(`${BASE}/brand-profile`, { waitUntil: "networkidle" });
    await page.waitForTimeout(2000);

    // 「归档」按钮只在选中某个档案后才出现（v-if="selectedProfile"）：
    // 先点表格首行选中，再点「归档」打开确认气泡。
    let opened = false;
    try {
      await page.locator(".el-table__row").first().click({ timeout: 15000 });
      await page.waitForTimeout(1200);
      const arch = page.locator('button:has-text("归档")').first();
      await arch.waitFor({ state: "visible", timeout: 15000 });
      await arch.click();
      await page.waitForTimeout(800);
      opened = (await page.locator(".el-popconfirm").count()) > 0;
    } catch (e) {
      result.dm4OpenError = String(e).slice(0, 400);
    }

    result.dm4 = await page.evaluate(() => {
      const pop = document.querySelector(".el-popconfirm");
      if (!pop) return { found: false, url: location.href };
      const main = pop.querySelector(".el-popconfirm__main");
      const rect = pop.getBoundingClientRect();
      const mainRect = main?.getBoundingClientRect();
      // 用 Range 逐字取 rect，统计文本被折成几行、以及在哪些字符间断行
      let lines = [];
      if (main) {
        const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
        const rects = [];
        let n;
        while ((n = walker.nextNode())) {
          for (let i = 0; i < n.textContent.length; i++) {
            const r = document.createRange();
            r.setStart(n, i);
            r.setEnd(n, i + 1);
            const b = r.getBoundingClientRect();
            if (b.width === 0 && b.height === 0) continue;
            rects.push({ ch: n.textContent[i], top: Math.round(b.top), left: Math.round(b.left) });
          }
        }
        // 按 top 分行
        const byTop = new Map();
        for (const r of rects) {
          if (!byTop.has(r.top)) byTop.set(r.top, []);
          byTop.get(r.top).push(r.ch);
        }
        lines = Array.from(byTop.entries())
          .sort((a, b) => a[0] - b[0])
          .map(([top, chars]) => ({ top, text: chars.join("") }));
      }
      return {
        found: true,
        text: main?.textContent.trim(),
        popWidth: Math.round(rect.width),
        mainWidth: mainRect ? Math.round(mainRect.width) : null,
        lineCount: lines.length,
        lines,
        cssWordBreak: main ? getComputedStyle(main).wordBreak : null,
        cssOverflowWrap: main ? getComputedStyle(main).overflowWrap : null,
      };
    });
    await page.screenshot({ path: `${OUTDIR}/dm4-popconfirm.png` });

    const fullText = "归档后将不再注入营销生成，确定归档？";
    const lines = result.dm4.lines || [];
    // 强判据：只允许在标点后换行。CJK 默认 word-break 会在任意两字之间断开，
    // 那正是 D-M4 的「注/入」「确/定」现象；只断言那两个词太弱（变异后
    // 断在「营/销」处会漏判），因此改为「所有换行点都必须是标点」。
    const PUNCT = "，。？！、；：,.";
    const lineBreaksOnlyAtPunctuation = lines
      .slice(0, -1)
      .every((l) => PUNCT.includes(l.text.trim().slice(-1)));

    result.dm4Verdict = {
      found: result.dm4.found === true,
      lineBreaksOnlyAtPunctuation,
      singleLineOrPunctOnly: lines.length === 1 || lineBreaksOnlyAtPunctuation,
      // 不断字：不得出现「注」在行尾、「入」在下一行开头的拆分
      noSplitInjection: !result.dm4.lines?.some(
        (l, i, arr) => l.text.endsWith("注") && arr[i + 1]?.text.startsWith("入"),
      ),
      noSplitConfirm: !result.dm4.lines?.some(
        (l, i, arr) => l.text.endsWith("确") && arr[i + 1]?.text.startsWith("定"),
      ),
      // 文本完整（不被截断）
      textIntact: (result.dm4.text || "").includes("归档后将不再注入营销生成，确定归档？"),
      widthAtLeast: (result.dm4.popWidth || 0) >= 280,
      fullText,
    };
    await ctx.close();
  }
} catch (e) {
  result.error = String(e).slice(0, 800);
} finally {
  await browser.close();
}

console.log(JSON.stringify(result, null, 2));
const outFile = resolve(
  OUTDIR,
  process.env.MUTATE === "1" ? "ui-mutated.json" : "ui-n19-n21-dm4.json",
);
writeFileSync(outFile, JSON.stringify(result, null, 2) + "\n", "utf-8");
console.log("SAVED:", outFile);
