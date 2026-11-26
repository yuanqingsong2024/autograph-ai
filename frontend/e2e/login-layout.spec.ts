/**
 * 登录页新版布局回归 —— 真实浏览器几何测量（t_784a9202）
 *
 * jsdom 没有布局引擎，`scrollWidth` / `getBoundingClientRect` 全返回 0，
 * 所以「无横向滚动条 / 卡片顶边 y ≥ 0 / 徽章不折行」必须在真实浏览器里量。
 * 本套件在 Chromium 中按四档验收宽度（1440 / 1024 / 768 / 390）逐档断言，
 * 另加 756×413 短视口这一 P0 事故场景（旧版此视口卡片 y=-249、logo 出屏）。
 *
 * 全部断言基于运行时 computed style 与 DOM 几何，无快照、无目测。
 */
import { test, expect, type Page } from "@playwright/test";

type Viewport = { width: number; height: number };

/** 四档验收视口
 *  chipRows：设计基线行数。1440/768/390 三档一行放下；1024 档品牌栏收窄到
 *  412px（内宽 332px < 三枚实测 127+109+94 + 间距 16 = 346），设计规范 §8.1
 *  明确「窗口更窄时整枚下移换行，枚内文案永不折断」——原型在同一视口实测
 *  同样是 2 行（见交接文档「原型对照实测」）。因此 1024 档锁 2 行：
 *  既锁住「文案不折行」的硬约束，也防止后续改动把 1440/768/390 也能放下的
 *  行数改坏（3 行或多行会立刻失败）。
 */
const ACCEPTANCE_VIEWPORTS: (Viewport & { chipRows: number })[] = [
  { width: 1440, height: 900, chipRows: 1 },
  { width: 1024, height: 768, chipRows: 2 },
  { width: 768, height: 1024, chipRows: 1 },
  { width: 390, height: 844, chipRows: 1 },
];

type Metrics = {
  vw: number;
  vh: number;
  docScrollW: number;
  docClientW: number;
  rootScrollW: number;
  rootClientW: number;
  rootScrollH: number;
  rootClientH: number;
  rootOverflowY: string;
  rootOverflowX: string;
  shell: { x: number; y: number; w: number; h: number; bottom: number };
  shellTop: number;
  chipRowCount: number;
  chipLines: { text: string; w: number; h: number; lines: number }[];
  backdropCount: number;
  legacyCount: number;
  h2Color: string | null;
  h2FontSize: string | null;
  cta: { w: number; h: number; bottom: number };
  ctaTop: number;
  foot: { bottom: number };
  brandLock: { w: number; h: number };
  col: { w: number };
  inputHeight: number;
};

async function openLogin(page: Page, viewport: Viewport) {
  await page.setViewportSize(viewport);
  // 关掉入场动画，避免 280ms 内的 transform 干扰几何测量
  await page.emulateMedia({ reducedMotion: "reduce" });
  // API 全量打桩：布局与接口无关，只为消掉真实请求噪音
  await page.route("**/api/v1/**", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ status: "success", data: {} }),
    }),
  );
  await page.goto("/login");
  await page.waitForSelector(".auth-shell", { state: "visible" });
  await page.waitForFunction(() => {
    const el = document.querySelector(".auth-shell");
    return !!el && el.getBoundingClientRect().height > 100;
  });
}

async function measure(page: Page): Promise<Metrics> {
  return page.evaluate(() => {
    const round = (n: number) => Math.round(n);
    const rect = (el: Element | null) => {
      const r = el!.getBoundingClientRect();
      return {
        x: round(r.x),
        y: round(r.y),
        w: round(r.width),
        h: round(r.height),
        bottom: round(r.bottom),
      };
    };

    const root = document.querySelector(".future-login-root") as HTMLElement;
    const chips = Array.from(document.querySelectorAll(".chip"));
    const chipTexts = Array.from(
      document.querySelectorAll(".chip-t"),
    ) as HTMLElement[];
    const rowTops = new Set(
      chips.map((c) => Math.round(c.getBoundingClientRect().top)),
    );

    const all = Array.from(
      document.querySelectorAll(".future-login-root *"),
    ) as HTMLElement[];
    const backdropCount = all.filter((el) => {
      const cs = getComputedStyle(el);
      const v =
        cs.backdropFilter ||
        (cs as unknown as { webkitBackdropFilter: string })
          .webkitBackdropFilter;
      return !!v && v !== "none";
    }).length;

    const legacyCount = document.querySelectorAll(
      [
        ".logo-mask",
        ".logo-ring",
        ".floating-orb",
        ".system-status",
        ".future-bg",
        ".tech-grid",
        ".tech-glow",
        ".visual-decor",
        ".window-controls",
      ].join(","),
    ).length;

    const h2 = document.querySelector(".auth-head h2");
    const inputWrapper = document.querySelector(
      ".auth-form .el-input__wrapper",
    );

    return {
      vw: window.innerWidth,
      vh: window.innerHeight,
      docScrollW: document.documentElement.scrollWidth,
      docClientW: document.documentElement.clientWidth,
      rootScrollW: root.scrollWidth,
      rootClientW: root.clientWidth,
      rootScrollH: root.scrollHeight,
      rootClientH: root.clientHeight,
      // overflow-y 必须是 auto/scroll：`overflow:hidden` 仍可被程序化 scrollTop
      // 「假滚动」，只查 scrollHeight 会漏判（见交接文档 mutation 验证）
      rootOverflowY: getComputedStyle(root).overflowY,
      rootOverflowX: getComputedStyle(root).overflowX,
      shell: rect(document.querySelector(".auth-shell")),
      shellTop: round(
        document.querySelector(".auth-shell")!.getBoundingClientRect().top,
      ),
      chipRowCount: rowTops.size,
      chipLines: chipTexts.map((el) => {
        const r = el.getBoundingClientRect();
        const lh = parseFloat(getComputedStyle(el).lineHeight) || 0;
        return {
          text: (el.textContent || "").trim(),
          w: round(r.width),
          h: round(r.height),
          lines: lh ? Math.max(1, Math.round(r.height / lh)) : 1,
        };
      }),
      backdropCount,
      legacyCount,
      h2Color: h2 ? getComputedStyle(h2).color : null,
      h2FontSize: h2 ? getComputedStyle(h2).fontSize : null,
      cta: {
        w: round(
          document.querySelector("button.btn-cta")!.getBoundingClientRect()
            .width,
        ),
        h: round(
          document.querySelector("button.btn-cta")!.getBoundingClientRect()
            .height,
        ),
        bottom: round(
          document.querySelector("button.btn-cta")!.getBoundingClientRect()
            .bottom,
        ),
      },
      ctaTop: round(
        document.querySelector("button.btn-cta")!.getBoundingClientRect().top,
      ),
      foot: {
        bottom: round(
          document.querySelector(".auth-foot")!.getBoundingClientRect().bottom,
        ),
      },
      brandLock: rect(document.querySelector(".brand-lock")),
      col: {
        w: round(
          document.querySelector(".auth-col")!.getBoundingClientRect().width,
        ),
      },
      inputHeight: inputWrapper
        ? round(inputWrapper.getBoundingClientRect().height)
        : 0,
    };
  });
}

test.describe("登录页布局回归（四档验收视口）", () => {
  for (const vp of ACCEPTANCE_VIEWPORTS) {
    test(`${vp.width}×${vp.height}：无横向滚动 / 卡片顶边 ≥ 0 / 徽章不折行`, async ({
      page,
    }) => {
      await openLogin(page, vp);
      const m = await measure(page);

      // 打印实测值，便于交接文档留证
      // eslint-disable-next-line no-console
      console.log(`[login-layout ${vp.width}x${vp.height}]`, JSON.stringify(m));

      // 1) 无横向滚动条：文档与根容器都不溢出
      expect(m.docScrollW, "文档出现横向滚动").toBeLessThanOrEqual(
        m.docClientW,
      );
      expect(m.rootScrollW, "登录根容器出现横向滚动").toBeLessThanOrEqual(
        m.rootClientW,
      );

      // 2) 卡片顶边 y ≥ 0（P0：旧版在短视口被推成负值）
      expect(m.shellTop, "卡片顶边被裁到屏幕外").toBeGreaterThanOrEqual(0);

      // 2b) 根容器必须真正可滚动（overflow:hidden 也能被程序化滚动，故查 computed）
      expect(["auto", "scroll"], "根容器不可滚动（内容会被裁切）").toContain(
        m.rootOverflowY,
      );
      expect(m.rootOverflowX).not.toBe("hidden");

      // 3) 徽章不折行：文案只有一行；整枚行数锁定在设计基线（spec §8.1）
      expect(m.chipLines).toHaveLength(3);
      expect(m.chipRowCount, "徽章行数与设计基线不符").toBe(vp.chipRows);
      for (const chip of m.chipLines) {
        expect(chip.lines, `徽章「${chip.text}」文案折行`).toBe(1);
      }
      expect(m.chipLines.map((c) => c.text)).toEqual([
        "GEO/SEO 优化",
        "AI 内容生成",
        "网站审计",
      ]);

      // 4) 硬约束：零 backdrop-filter、零旧装饰元素、标题为品牌紫 #4c63d2
      expect(m.backdropCount, "仍在使用 backdrop-filter").toBe(0);
      expect(m.legacyCount, "旧装饰元素未清除").toBe(0);
      expect(m.h2Color).toBe("rgb(76, 99, 210)");

      // 5) 组件尺寸符合设计稿
      expect(m.cta.h).toBe(48);
      expect(m.inputHeight).toBe(44);

      // 6) 首屏完整（≤480 三档移动端设计目标；桌面/平板同样不得把提交键挤出首屏）
      expect(m.cta.bottom, "提交按钮被挤出首屏").toBeLessThanOrEqual(m.vh);
    });
  }
});

test.describe("移动端首屏完整（390 × 844）", () => {
  test("整张表单（含页脚「注册新账户」）在首屏内可见，无纵向滚动", async ({
    page,
  }) => {
    await openLogin(page, { width: 390, height: 844 });
    const m = await measure(page);
    expect(m.foot.bottom, "页脚超出首屏").toBeLessThanOrEqual(m.vh);
    expect(m.rootScrollH, "首屏出现纵向滚动").toBeLessThanOrEqual(
      m.rootClientH + 1,
    );
    expect(m.shell.w).toBe(390);
  });
});

test.describe("P0 回归：756×413 短视口不得裁切", () => {
  test("卡片顶边 ≥ 0，内容纵向滚动可达提交按钮（旧版此处 y=-249）", async ({
    page,
  }) => {
    await openLogin(page, { width: 756, height: 413 });
    const m = await measure(page);
    // eslint-disable-next-line no-console
    console.log("[login-layout 756x413]", JSON.stringify(m));

    expect(
      m.shellTop,
      "短视口下卡片顶边为负（裁切复现）",
    ).toBeGreaterThanOrEqual(0);
    expect(m.rootScrollW).toBeLessThanOrEqual(m.rootClientW);
    expect(["auto", "scroll"], "根容器不可滚动（裁切复现）").toContain(
      m.rootOverflowY,
    );

    // 内容高于视口 → 允许纵向滚动，且滚到底能完整看到提交按钮
    expect(m.rootScrollH, "未提供纵向滚动").toBeGreaterThan(m.rootClientH);
    await page.evaluate(() => {
      const root = document.querySelector(".future-login-root") as HTMLElement;
      root.scrollTop = root.scrollHeight;
    });
    await expect(page.getByRole("button", { name: "立即登录" })).toBeVisible();
    const ctaBox = await page
      .getByRole("button", { name: "立即登录" })
      .boundingBox();
    expect(ctaBox).not.toBeNull();
    // 滚动到底后提交按钮完整落在视口内（bottom ≤ 视口高）
    expect(Math.round((ctaBox!.y + ctaBox!.height) / 1)).toBeLessThanOrEqual(
      m.vh,
    );
  });
});
