/**
 * A-G1 回归：卡片头部渐变 × 白色标题的对比度必须 ≥ 4.5:1。
 *
 * 为什么用「解析真实样式表 + 现算 WCAG 对比度」而不是断言某个十六进制字面量：
 *   - 断言字面量只能证明「我改成了某个值」，证明不了「这个值达标」；
 *   - 从 CSS 里把每个变体的停靠点抓出来现算对比度，才真正锁住
 *     「白字可读」这个需求本身，以后任何人把颜色调浅都会打红。
 *
 * ⚠️ 解析器的坑（本文件第一版就栽在这里）：
 *   - 样式表里大量规则是**多选择器组**（`.dark .x.gradient-info,\nhtml.dark .x...{`），
 *     选择器与 `{` 之间隔着换行和兄弟选择器 ⇒ 用「选择器 + \s*{」直接匹配会全部落空；
 *   - 同一个选择器可能在文件里出现**多次**（基础规则里 `background: var(--x, fallback)`
 *     就带一份渐变）⇒ 必须收集全部命中规则，不能只取第一处。
 *   因此这里先把 CSS 拍平成「规则 = 选择器列表 + 声明体」，再按语义挑规则。
 *
 * 判定口径（故意比浏览器级联更严，宁可多算不可漏算）：
 *   对某个变体，凡是「选择器语义上可能作用于它」的规则里出现的每一个渐变停靠点，
 *   都必须与白字 ≥ 4.5:1。这样任何一条可能生效的渐变只要偏浅就会打红，
 *   不需要（也不依赖）模拟 CSS 层叠优先级。
 *
 * 装饰层折算：`.unified-card-header::before` 是一层白色径向渐变，
 *   亮色 0.1 alpha × hover 0.8 opacity ≈ 0.08 实际峰值，这里按 0.1 保守计；
 *   暗色为 0.06。只算纯色会高估对比度。
 *
 * 变异打红：把 `gradient-info` 的停靠点改回 #4facfe→#00f2fe（原实现），
 * 本文件「亮色」用例立刻失败（实测 1.39:1）。
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const CSS_PATH = resolve(__dirname, "../components/card-header-unified.css");
const css = readFileSync(CSS_PATH, "utf8");

/** 一条 CSS 规则：选择器列表 + 声明体 */
interface CssRule {
  selectors: string[];
  body: string;
}

/** 把 CSS 拍平成规则列表（@media 会被拍平，其内部规则照常收进来） */
function parseRules(source: string): CssRule[] {
  // 注释里也有 `{`（示例代码块），必须先剥掉，否则会被当成规则体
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

const RULES = parseRules(css);

/** 从声明体里取出所有 linear-gradient 的十六进制停靠点（含 var() 内的兜底值） */
function gradientStops(body: string): string[] {
  const stops: string[] = [];
  const gradientRe = /linear-gradient\(([^()]*)\)/g;
  let match: RegExpExecArray | null;
  while ((match = gradientRe.exec(body)) !== null) {
    const hexes = match[1].match(/#[0-9a-fA-F]{6}/g) ?? [];
    for (const hex of hexes) stops.push(hex.toLowerCase());
  }
  return stops;
}

/** WCAG 2.1 相对亮度 */
function relativeLuminance(hex: string): number {
  const h = hex.replace("#", "");
  const channel = (i: number) => {
    const c = parseInt(h.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * channel(0) + 0.7152 * channel(2) + 0.0722 * channel(4);
}

/** WCAG 2.1 对比度 */
function contrastRatio(a: string, b: string): number {
  const la = relativeLuminance(a);
  const lb = relativeLuminance(b);
  const [hi, lo] = la > lb ? [la, lb] : [lb, la];
  return (hi + 0.05) / (lo + 0.05);
}

/** 把 alpha 的白色叠加到底色上（模拟 ::before 装饰层把底色提亮） */
function overWhite(hex: string, alpha: number): string {
  const h = hex.replace("#", "");
  const mix = (i: number) => {
    const c = parseInt(h.slice(i, i + 2), 16);
    return Math.round(c * (1 - alpha) + 255 * alpha);
  };
  return (
    "#" + [0, 2, 4].map((i) => mix(i).toString(16).padStart(2, "0")).join("")
  );
}

const BASE = ".unified-card-header";

/** 亮色下可能作用于该变体的规则：基础规则本身 + 该变体自身的修饰类规则 */
function lightRulesFor(variant: string): CssRule[] {
  return RULES.filter((rule) =>
    rule.selectors.some((s) => s === BASE || s === variant),
  );
}

/**
 * 暗色下可能作用于该变体的规则：
 * 把暗色前缀剥掉后，选择器等于基础规则或该变体即可。
 */
function darkRulesFor(variant: string): CssRule[] {
  const stripDark = (s: string) =>
    s
      .replace(/^html\.dark\s+/, "")
      .replace(/^\.dark\s+/, "")
      .replace(/^\[data-theme="dark"\]\s+/, "")
      .trim();
  return RULES.filter((rule) =>
    rule.selectors.some((s) => {
      const bare = stripDark(s);
      return bare === BASE || bare === variant;
    }),
  );
}

/** 断言一组规则里所有渐变停点对白字都 ≥ 4.5:1 */
function assertReadable(rules: CssRule[], alpha: number, label: string): void {
  const stops: { stop: string; ratio: number }[] = [];
  for (const rule of rules) {
    for (const stop of gradientStops(rule.body)) {
      stops.push({
        stop,
        ratio: contrastRatio(overWhite(stop, alpha), "#ffffff"),
      });
    }
  }
  expect(
    stops.length,
    `${label}：未解析到任何渐变停靠点（解析器或 CSS 结构异常，不能空跑通过）`,
  ).toBeGreaterThan(0);

  const failures = stops
    .filter((s) => s.ratio < 4.5)
    .map((s) => `${label} 停靠点 ${s.stop} 对白字仅 ${s.ratio.toFixed(2)}:1`);
  expect(
    failures,
    `以下渐变对白色标题文字的对比度不足 4.5:1：\n${failures.join("\n")}`,
  ).toEqual([]);
}

const VARIANTS = [
  "gradient-primary",
  "gradient-success",
  "gradient-info",
  "gradient-warning",
  "gradient-danger",
  "gradient-dark",
  "gradient-cyan",
  "gradient-purple",
];

describe("A-G1 · 卡片头部白字对比度 ≥ 4.5:1", () => {
  it("亮色主题：每个渐变变体的每个停靠点都 ≥ 4.5:1（含 10% 白装饰层）", () => {
    // 基础规则（无修饰类）也必须达标
    assertReadable(
      lightRulesFor(`${BASE}.gradient-primary`).filter((r) =>
        r.selectors.includes(BASE),
      ),
      0.1,
      "基础 .unified-card-header",
    );

    for (const variant of VARIANTS) {
      assertReadable(
        lightRulesFor(`${BASE}.${variant}`),
        0.1,
        `亮色 ${variant}`,
      );
    }
  });

  it("暗色主题：每个渐变变体的每个停靠点都 ≥ 4.5:1（含 6% 白装饰层）", () => {
    for (const variant of VARIANTS) {
      assertReadable(
        darkRulesFor(`${BASE}.${variant}`),
        0.06,
        `暗色 ${variant}`,
      );
    }
  });

  it("标题文字确实是白色（否则上面的对比度结论不成立）", () => {
    const titleRule = css.match(
      /\.unified-card-header \.header-title\s*\{([\s\S]*?)\}/,
    );
    expect(
      titleRule,
      "未找到 .unified-card-header .header-title 规则",
    ).not.toBeNull();
    expect(titleRule![1]).toMatch(/color:\s*#ffffff\s*!important/i);
  });

  it("渐变收敛为单一变量：基础规则与各变体都引用 --card-header-gradient", () => {
    // 防止有人又把渐变硬编码回基础规则，造成「改一处漏一处」
    const baseRule = RULES.find(
      (r) => r.selectors.length === 1 && r.selectors[0] === BASE,
    );
    expect(baseRule, "未找到基础 .unified-card-header 规则").toBeDefined();
    expect(baseRule!.body).toMatch(/var\(--card-header-gradient/);

    const stripDark = (s: string) =>
      s
        .replace(/^html\.dark\s+/, "")
        .replace(/^\.dark\s+/, "")
        .replace(/^\[data-theme="dark"\]\s+/, "")
        .trim();

    for (const variant of VARIANTS) {
      const rules = RULES.filter((r) =>
        r.selectors.includes(`${BASE}.${variant}`),
      );
      expect(rules.length, `亮色 ${variant} 规则缺失`).toBeGreaterThan(0);
      // 至少有一条亮色（未被 dark 前缀修饰）规则通过令牌给色
      // ⚠️ 判据必须是「选择器带 dark 前缀」，不能是「选择器含 dark 子串」——
      //    `.gradient-dark` 这个变体名本身就含 dark。
      const viaToken = rules.some(
        (r) =>
          r.body.includes("--card-header-gradient:") &&
          r.selectors.some((s) => stripDark(s) === s),
      );
      expect(viaToken, `亮色 ${variant} 未走 --card-header-gradient 令牌`).toBe(
        true,
      );
    }
  });
});

/**
 * A-G1 的复现点本身：「建议下一步」卡片（NextActionsPanel.vue）曾在自己的
 * scoped 样式里给 `.gradient-info` 再叠一层浅蓝/浅绿半透明渐变，
 * 把共享样式的深色底盖成近白 ⇒ 白字压近白底，实测 2.10–2.55:1。
 * 这条断言锁住「组件不得重新引入覆盖底色」，否则共享令牌改得再好也会被盖掉。
 */
describe("A-G1 · 「建议下一步」卡片不得自带浅色底色覆盖", () => {
  const PANEL_PATH = resolve(
    __dirname,
    "../../components/NextActionsPanel.vue",
  );
  const panelSfc = readFileSync(PANEL_PATH, "utf8");

  /** 取出 SFC 里所有 <style> 块的 CSS 文本 */
  function styleBlocks(sfc: string): string {
    const blocks: string[] = [];
    const re = /<style[^>]*>([\s\S]*?)<\/style>/g;
    let m: RegExpExecArray | null;
    while ((m = re.exec(sfc)) !== null) blocks.push(m[1]);
    return blocks.join("\n");
  }

  it(".gradient-info 不得声明 background / linear-gradient 覆盖共享令牌", () => {
    const panelRules = parseRules(styleBlocks(panelSfc));
    const infoRules = panelRules.filter((r) =>
      r.selectors.some((s) => /\.gradient-info\b/.test(s)),
    );
    expect(
      infoRules.length,
      "NextActionsPanel 里应仍保留 .gradient-info 规则",
    ).toBeGreaterThan(0);

    const offenders = infoRules.filter(
      (r) => /\bbackground\s*:/.test(r.body) || /linear-gradient/.test(r.body),
    );
    expect(
      offenders.map((r) => r.selectors.join(", ")),
      "NextActionsPanel 的 .gradient-info 又写了底色覆盖 —— 会把共享令牌的深色底盖成浅色，白字立刻不可读",
    ).toEqual([]);
  });
});
