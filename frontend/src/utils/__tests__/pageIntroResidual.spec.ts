/**
 * A-G1 回归：全页淡入只在「首次加载」播一次，之后路由切换不再有任何整页淡入。
 *
 * 走查复验点：每次进入/切换页面，整页文字都淡入发白约 1 秒。
 * 叠加来源（4 处）：
 *   1) Layout 的路由过渡 `fade-transform` 0.3s（out-in）
 *   2) 页眉 `.header-title` 的 `titleSlideIn` 0.5s + 0.1s 延迟，`both` 填充
 *      ⇒ 延迟期间一直 opacity:0（首帧就是"白"的）
 *   3) 页眉图标 `iconBounceIn` 0.5s + 0.1s 延迟
 *   4) 概览/深入分析的卡片入场 `slideInFade` 0.6s（+ 交错延迟）
 *
 * 修法：一次性开关（utils/page-intro.ts）+ CSS 用 `html:not(.page-intro-played)`
 * 前缀承载入场动画。首次加载照播，之后一律不播。
 *
 * 本文件覆盖三层：
 *   A) 状态机语义（首帧 true → 播完 false；consume 只放行一次；reset 可复位）
 *   B) CSS 契约：入场动画**只**出现在带 `html:not(.page-intro-played)` 前缀的规则里，
 *      并且这些被动画化的类在无前缀时不会有 opacity:0 之类的隐藏基线
 *      （否则动画被关掉后元素会永久不可见）
 *   C) 接线契约：Layout.vue 真的调用开关并把过渡名置空
 *
 * 变异打红：
 *   - 把 page-header.css 里 `html:not(.page-intro-played) .header-title` 的
 *     前缀去掉（退回无条件动画）⇒ B 组失败；
 *   - 把 isFirstPageLoad 改成恒 true ⇒ A 组失败；
 *   - 把 Layout 里的 `pageTransitionName.value = ""` 删掉 ⇒ C 组失败。
 */
import { describe, expect, it, beforeEach } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import {
  isFirstPageLoad,
  markPageIntroPlayed,
  consumeFirstPageLoad,
  resetPageIntroState,
} from "@/utils/page-intro";

const read = (p: string) => readFileSync(resolve(__dirname, p), "utf8");

/** 与对比度用例同款：把 CSS 拍平成「选择器列表 + 声明体」 */
interface CssRule {
  selectors: string[];
  body: string;
}

function parseRules(source: string): CssRule[] {
  const clean = source.replace(/\/\*[\s\S]*?\*\//g, "");
  const rules: CssRule[] = [];
  const blockRe = /([^{}]+)\{([^{}]*)\}/g;
  let match: RegExpExecArray | null;
  while ((match = blockRe.exec(clean)) !== null) {
    const selectorText = match[1].trim();
    if (!selectorText || selectorText.startsWith("@")) continue;
    rules.push({
      selectors: selectorText
        .split(",")
        .map((s) => s.trim().replace(/\s+/g, " "))
        .filter(Boolean),
      body: match[2],
    });
  }
  return rules;
}

/** 取 SFC 里 <style> 块拼起来（scoped 也一样） */
function styleBlocks(sfc: string): string {
  const blocks: string[] = [];
  const re = /<style[^>]*>([\s\S]*?)<\/style>/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(sfc)) !== null) blocks.push(m[1]);
  return blocks.join("\n");
}

const GATE = "html:not(.page-intro-played)";

// ---------------------------------------------------------------------------
// A) 状态机
// ---------------------------------------------------------------------------
describe("A-G1 · 首次加载开关（page-intro）", () => {
  beforeEach(() => resetPageIntroState());

  it("初始状态是「首次加载」", () => {
    expect(isFirstPageLoad()).toBe(true);
  });

  it("播完入场后不再是首次加载（刷新页面会重新算首次 —— 模块级变量而非 sessionStorage）", () => {
    markPageIntroPlayed();
    expect(isFirstPageLoad()).toBe(false);
    expect(isFirstPageLoad()).toBe(false); // 幂等，不会自己复位
  });

  it("consumeFirstPageLoad 只放行一次", () => {
    expect(consumeFirstPageLoad()).toBe(true);
    expect(consumeFirstPageLoad()).toBe(false);
  });

  it("resetPageIntroState 可复位（供测试/热更新）", () => {
    markPageIntroPlayed();
    resetPageIntroState();
    expect(isFirstPageLoad()).toBe(true);
  });

  it("不使用 sessionStorage / localStorage 记忆（跨刷新记住会掩盖问题）", () => {
    const src = readFileSync(resolve(__dirname, "../page-intro.ts"), "utf8");
    // ⚠️ 必须先剥注释：该文件的文档注释里正是在解释「为什么不用 sessionStorage」，
    //    直接对全文 grep 会被注释命中（本用例第一版就是这么假红的）。
    const code = src
      .replace(/\/\*[\s\S]*?\*\//g, "")
      .replace(/^\s*\/\/.*$/gm, "");
    expect(code).not.toMatch(/sessionStorage|localStorage/);
  });
});

// ---------------------------------------------------------------------------
// B) CSS 契约
// ---------------------------------------------------------------------------
describe("A-G1 · 入场动画只在首次加载生效（CSS 契约）", () => {
  const pageHeaderCss = read("../../styles/components/page-header.css");
  const pageHeaderRules = parseRules(pageHeaderCss);

  /** 被动画化的类 → 该动画名（来自原实现的入场动画，共 6 组） */
  const ANIMATED: { selector: string; animation: string }[] = [
    { selector: ".header-content", animation: "headerFadeIn" },
    { selector: ".header-title", animation: "titleSlideIn" },
    { selector: ".title-icon", animation: "iconBounceIn" },
    { selector: ".header-icon", animation: "iconBounceIn" },
    // ⚠️ 后两组是第一版用例漏掉的：`PageHeader.vue` 同时渲染副标题与统计区，
    //    它们的 `both` 填充动画会在 0.15s/0.2s 延迟内保持 opacity:0 ⇒ 每次进页面
    //    「副标题/统计卡先空白再淡入」，属于 A-G1「整页发白」的真实来源之一。
    { selector: ".header-subtitle", animation: "subtitleFadeIn" },
    { selector: ".header-stats", animation: "statsSlideIn" },
  ];

  it.each(ANIMATED)(
    "page-header.css：$selector 的 $animation 只挂在首次加载条件下",
    ({ selector, animation }) => {
      // 收集所有声明了该动画的规则
      const declaring = pageHeaderRules.filter((r) =>
        new RegExp(`animation:\\s*${animation}\\b`).test(r.body),
      );
      expect(
        declaring.length,
        `${selector} 的 ${animation} 应至少有一处声明`,
      ).toBeGreaterThan(0);

      // 每一处都必须带首次加载前缀，否则每次进页面都会淡入
      const unconditional = declaring.filter((r) =>
        r.selectors.some((s) => !s.includes(GATE)),
      );
      expect(
        unconditional.map((r) => r.selectors.join(", ")),
        `${selector} 存在无 ${GATE} 前缀的 ${animation} 声明 ⇒ 每次进页面都会淡入发白`,
      ).toEqual([]);
    },
  );

  it("page-header.css：被动画化的类在无动画时不会隐藏（opacity:0 基线不得残留）", () => {
    const targets = [
      ".header-content",
      ".header-title",
      ".title-icon",
      ".header-icon",
      ".header-content-compact",
      ".header-title-compact",
    ];
    const offenders: string[] = [];
    for (const rule of pageHeaderRules) {
      const gated = rule.selectors.every((s) => s.includes(GATE));
      if (gated) continue; // 首次加载专用规则里写 opacity 是允许的
      for (const sel of rule.selectors) {
        if (
          !targets.some((t) =>
            new RegExp(`${t.replace(".", "\\.")}\\b`).test(sel),
          )
        )
          continue;
        if (/(^|;)\s*opacity\s*:\s*0(\.0*)?\s*(;|$)/.test(rule.body)) {
          offenders.push(`${sel} { opacity: 0 }`);
        }
      }
    }
    expect(offenders, "动画关掉后这些元素会永久透明").toEqual([]);
  });

  it("page-header.css：任何入场动画声明都必须带首次加载前缀（通用守卫，防止再漏）", () => {
    // 为什么需要这条：上面 it.each 只覆盖「已知的 6 个类」，第一版用例就是这样
    // 漏掉了 .header-subtitle / .header-stats —— 用例全绿，页面每次进仍然发白。
    //
    // ⚠️ 判据边界（本用例第一版把这里写错，假红）：
    //   「无条件 animation」里有一类是**环境装饰动画**，不是入场动画 ——
    //   `.header-background .header-gradient { animation: gradientShift 15s ease infinite }`
    //   和 `.header-pattern { animation: patternFloat 8s ease-in-out infinite }`，
    //   它们 15s/8s 无限循环地缓慢移动背景，与「文字淡入发白」无关，
    //   也不能挂首次加载前缀（挂了背景在首次加载后就冻结，是新的视觉回归）。
    //   区分标准：**带 `infinite` 的是 ambient 装饰（豁免）；不带的是 one-shot 入场（必须挂前缀）**。
    const offenders: string[] = [];
    for (const rule of pageHeaderRules) {
      if (!/\banimation\s*:/.test(rule.body)) continue;
      if (/animation\s*:\s*none\b/.test(rule.body)) continue; // 关动画，不是入场
      const animations = rule.body.match(/animation\s*:\s*([^;]+)/g) ?? [];
      // 只要有一条 animation 声明是「非 infinite」的 one-shot，就必须挂首次加载前缀
      const hasOneShot = animations.some((decl) => !/\binfinite\b/.test(decl));
      if (!hasOneShot) continue;
      const ungated = rule.selectors.filter((s) => !s.includes(GATE));
      if (ungated.length > 0) offenders.push(ungated.join(", "));
    }
    expect(
      offenders,
      `page-header.css 里仍有【无条件】的一次性入场动画声明 ⇒ 每次进页面都会重播（整页发白复发）：\n${offenders.join("\n")}`,
    ).toEqual([]);
  });

  it("page-header.css：背景装饰动画仍是 infinite ambient（不得被误挂首次加载前缀而冻结）", () => {
    // 反向锁住上一条的豁免边界：装饰动画一旦被人顺手改成「只播一次」，
    // 背景会在首次加载后静止，视觉上同样是回归。这里必须显式确认它们仍是 infinite。
    const ambient = [
      ".header-background .header-gradient",
      ".header-background .header-pattern",
    ];
    for (const selector of ambient) {
      const rules = pageHeaderRules.filter((r) =>
        r.selectors.includes(selector),
      );
      expect(rules.length, `${selector} 规则缺失`).toBeGreaterThan(0);
      const declared = rules
        .filter((r) => /animation\s*:/.test(r.body))
        // @media (prefers-reduced-motion) 里的 `animation: none !important` 是关动画，不算声明
        .filter((r) => !/animation\s*:\s*none\b/.test(r.body));
      expect(
        declared.length,
        `${selector} 没有 animation 声明`,
      ).toBeGreaterThan(0);
      const allInfinite = declared.every((r) =>
        (r.body.match(/animation\s*:\s*([^;]+)/g) ?? []).every((d) =>
          /\binfinite\b/.test(d),
        ),
      );
      expect(
        allInfinite,
        `${selector} 的背景动画被改成了 one-shot（会冻结）`,
      ).toBe(true);
      // 且不得被误挂首次加载前缀（reduced-motion 的 none 规则不在此列）
      const gated = declared.filter((r) =>
        r.selectors.some((s) => s.includes(GATE)),
      );
      expect(
        gated.map((r) => r.selectors.join(", ")),
        `${selector} 不应挂首次加载前缀`,
      ).toEqual([]);
    }
  });

  const dashboardComponents = [
    "../../views/Dashboard/components/OverviewTab.vue",
    "../../views/Dashboard/components/AnalyticsTab.vue",
  ];

  it.each(dashboardComponents)(
    "%s：卡片入场动画只挂在首次加载条件下",
    (relPath) => {
      const rules = parseRules(styleBlocks(read(relPath)));
      const declaring = rules.filter((r) =>
        /animation:\s*slideInFade\b/.test(r.body),
      );
      expect(declaring.length, "slideInFade 应至少有一处声明").toBeGreaterThan(
        0,
      );

      const unconditional = declaring.filter((r) =>
        r.selectors.some((s) => !s.includes(GATE)),
      );
      expect(
        unconditional.map((r) => r.selectors.join(", ")),
        "存在无首次加载前缀的 slideInFade 声明 ⇒ 每次进页面都淡入发白",
      ).toEqual([]);
    },
  );

  it("OverviewTab：交错入场在无动画时 opacity 必须为 1（否则动画关掉后卡片永久透明）", () => {
    const rules = parseRules(
      styleBlocks(read("../../views/Dashboard/components/OverviewTab.vue")),
    );
    const staggerRules = rules.filter((r) =>
      r.selectors.some((s) => /\.stagger-enter\b/.test(s)),
    );
    expect(staggerRules.length).toBeGreaterThan(0);

    const ungated = staggerRules.filter((r) =>
      r.selectors.every((s) => !s.includes(GATE)),
    );
    expect(
      ungated.length,
      ".stagger-enter 应有无前缀的基础规则给出静态可见态",
    ).toBeGreaterThan(0);
    const hasVisibleBase = ungated.some((r) =>
      /opacity\s*:\s*1\b/.test(r.body),
    );
    expect(hasVisibleBase, ".stagger-enter 无动画时缺少 opacity:1 基线").toBe(
      true,
    );
  });
});

// ---------------------------------------------------------------------------
// C) 接线契约
// ---------------------------------------------------------------------------
describe("A-G1 · Layout 接线（过渡名在首次入场后置空）", () => {
  const layoutSfc = read("../../layout/Layout.vue");
  const script = layoutSfc.match(/<script[\s\S]*?<\/script>/)?.[0] ?? "";

  it("Layout 使用首次加载开关", () => {
    expect(script).toMatch(/isFirstPageLoad/);
    expect(script).toMatch(/markPageIntroPlayed/);
  });

  it("首次入场结束后把路由过渡名置空（后续切页不再整页淡入）", () => {
    expect(script).toMatch(/pageTransitionName\.value\s*=\s*""/);
  });

  it("过渡名绑定在 router-view 的 transition 上，而不是写死 fade-transform", () => {
    expect(layoutSfc).toMatch(/<transition\s+:name="pageTransitionName"/);
    expect(layoutSfc).not.toMatch(/<transition\s+name="fade-transform"/);
  });

  it("Layout 的 fade-transform 样式也带首次加载前缀（双保险）", () => {
    const rules = parseRules(styleBlocks(layoutSfc));
    const declaring = rules.filter((r) =>
      /fade-transform-/.test(r.selectors.join(",")),
    );
    expect(declaring.length).toBeGreaterThan(0);
    const unconditional = declaring.filter((r) =>
      r.selectors.some((s) => !s.includes(GATE)),
    );
    expect(unconditional.map((r) => r.selectors.join(", "))).toEqual([]);
  });

  it("index.html：首屏 #loading 淡出必须停掉循环动画且不再模糊放大", () => {
    const html = read("../../../index.html");
    const fadeOutRule = html.match(/#loading\.fade-out\s*\{([\s\S]*?)\}/);
    expect(fadeOutRule, "未找到 #loading.fade-out 规则").not.toBeNull();
    const body = fadeOutRule![1];

    // 根因：`#loading` 上挂着 15s 无限循环的 gradient-animation 会动 opacity，
    // CSS 动画优先级高于 transition ⇒ 只写 opacity:0 压不住，必须先停动画。
    expect(body, "淡出规则必须 animation: none 停掉循环动画").toMatch(
      /animation:\s*none/,
    );
    expect(
      body,
      "首屏淡出不应再 blur（原来 blur(10px) 让整页糊约 1 秒）",
    ).not.toMatch(/filter:\s*blur/);
    expect(
      body,
      "首屏淡出不应再 scale(1.05)（放大叠加过渡放大了发白感）",
    ).not.toMatch(/transform:\s*scale/);
  });
});
