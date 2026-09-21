/**
 * 主题契约可读性测试（Theme Contract Readability）
 *
 * 锁定 `src/styles/theme-contract.css` 这一稳定消费 API 的可读性契约：
 *
 * (a) 语义令牌（surface-* / text-* / border-* / action-* / status-*）在浅色与深色
 *     两个模式下都必须提供具体的 6 位十六进制值（不允许停留在 var() 间接引用，
 *     否则下层重复令牌层会污染最终取值）；
 * (b) 正文令牌（text-strong / text-primary / text-secondary）相对 surface-card
 *     的对比度 >= 4.5（WCAG AA 正文）；
 * (c) 弱化/大字号令牌（text-muted）与状态色（status-*）相对 surface-card 对比度 >= 3；
 * (d) 通过 html[data-theme] 状态切换，计算出的令牌值必须发生变化（证明单一状态源
 *     同时驱动两个模式）。
 *
 * 说明：
 * - 对比度计算为纯函数，基于 CSS 文件中的显式十六进制值，确定性强，无快照。
 * - 状态切换断言用独立的 JSDOM 实例注入主题契约 CSS，绕过 setup.ts 对
 *   getComputedStyle 的桩实现，避免干扰其它测试。
 * Given/When/Then：Given 读取契约文件 → When 解析出两套模式值 → Then 断言对比度。
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { JSDOM } from "jsdom";
import { describe, expect, it } from "vitest";

// 相对 frontend 目录定位契约文件（npm test 在 frontend 下运行，cwd 稳定）。
const CONTRACT_PATH = resolve(process.cwd(), "src/styles/theme-contract.css");

/** 主题契约文件内容（生产代码的单一真相源）。 */
function readContract(): string {
  return readFileSync(CONTRACT_PATH, "utf8");
}

/**
 * 从 CSS 顶层块中抽取 `--name: value` 映射。
 * 仅处理不含嵌套块的规则（theme-contract.css 结构满足）。
 */
function extractVarMap(
  css: string,
  selectorMatches: (selector: string) => boolean,
): Record<string, string> {
  const noComments = css.replace(/\/\*[\s\S]*?\*\//g, "");
  const map: Record<string, string> = {};
  const blockRe = /([^{}]+)\{([^{}]*)\}/g;
  let block: RegExpExecArray | null;
  while ((block = blockRe.exec(noComments)) !== null) {
    const selector = block[1].trim();
    if (!selectorMatches(selector)) continue;
    const propRe = /(--[a-zA-Z0-9-]+)\s*:\s*([^;]+);/g;
    let prop: RegExpExecArray | null;
    while ((prop = propRe.exec(block[2])) !== null) {
      // 去掉 "--" 前缀，用裸名（如 "surface-card"）作为键，便于断言命名。
      map[prop[1].slice(2)] = prop[2].trim();
    }
  }
  return map;
}

/** 浅色（:root）与深色（[data-theme="dark"]）令牌映射。 */
function extractThemes(css: string): {
  light: Record<string, string>;
  dark: Record<string, string>;
} {
  const light = extractVarMap(css, (sel) => sel === ":root");
  const dark = extractVarMap(css, (sel) => sel.includes('[data-theme="dark"]'));
  return { light, dark };
}

function isHex(value: string | undefined): value is string {
  return !!value && /^#[0-9a-fA-F]{6}$/.test(value);
}

/** 将 #rrggbb 转为 RGB 三元组；非 6 位十六进制时抛错。 */
function hexToRgb(hex: string): [number, number, number] {
  if (!isHex(hex)) {
    throw new Error(`期望 6 位十六进制颜色，得到: ${JSON.stringify(hex)}`);
  }
  const h = hex.slice(1);
  return [
    parseInt(h.slice(0, 2), 16),
    parseInt(h.slice(2, 4), 16),
    parseInt(h.slice(4, 6), 16),
  ];
}

/** sRGB 通道归一化 + gamma 展开（WCAG 2.x 相对亮度分量）。 */
function channelLuminance(channel: number): number {
  const c = channel / 255;
  return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
}

/** 相对亮度。 */
function relativeLuminance(rgb: [number, number, number]): number {
  return (
    0.2126 * channelLuminance(rgb[0]) +
    0.7152 * channelLuminance(rgb[1]) +
    0.0722 * channelLuminance(rgb[2])
  );
}

/** WCAG 对比度 (1~21)。 */
function contrastRatio(a: string, b: string): number {
  const la = relativeLuminance(hexToRgb(a));
  const lb = relativeLuminance(hexToRgb(b));
  const [hi, lo] = la >= lb ? [la, lb] : [lb, la];
  return (hi + 0.05) / (lo + 0.05);
}

/** 断言某一模式的某组正文令牌相对 surface-card 的对比度下限。 */
function assertContrast(
  mode: Record<string, string>,
  tokenNames: string[],
  bgToken: string,
  minRatio: number,
  label: string,
): void {
  const bg = mode[bgToken];
  expect(isHex(bg), `${bgToken} 应为可计算对比度的十六进制值`).toBe(true);
  for (const name of tokenNames) {
    const fg = mode[name];
    expect(isHex(fg), `${name} 应为显式十六进制值`).toBe(true);
    const ratio = contrastRatio(fg as string, bg as string);
    expect(
      ratio,
      `${name} 相对 ${bgToken} 对比度 ${ratio.toFixed(2)}:1 应 >= ${minRatio}:1`,
    ).toBeGreaterThanOrEqual(minRatio);
  }
}

/** 语义契约必须覆盖且需为显式十六进制的令牌（用于对比度计算）。 */
const REQUIRED_HEX_TOKENS = [
  "surface-page",
  "surface-card",
  "surface-elevated",
  "surface-sunken",
  "text-strong",
  "text-primary",
  "text-secondary",
  "text-muted",
  "text-placeholder",
  "text-disabled",
  "text-inverse",
  "border-strong",
  "border-default",
  "border-subtle",
  "action-primary",
  "action-primary-hover",
  "action-primary-active",
  "status-success",
  "status-warning",
  "status-danger",
  "status-info",
];

/** 语义契约必须覆盖但允许为半透明（如遮罩/焦点环）的令牌，两套模式均需出现。 */
const OPTIONAL_TRANSLUCENT_TOKENS = ["surface-overlay", "action-primary-focus"];

/** 正文令牌（相对 surface-card 需 >= 4.5:1）。 */
const BODY_TEXT_TOKENS = ["text-strong", "text-primary", "text-secondary"];
/** 弱化 / 大字号令牌（>= 3:1）。 */
const MUTED_TEXT_TOKENS = ["text-muted"];
/** 状态色（通常作大字号 / 装饰语义色，>= 3:1）。 */
const STATUS_TOKENS = [
  "status-success",
  "status-warning",
  "status-danger",
  "status-info",
];

describe("主题契约（theme-contract.css）", () => {
  it("暴露完整的 surface/text/border/action/status 语义令牌，且浅色与深色均为显式十六进制", () => {
    const { light, dark } = extractThemes(readContract());

    for (const token of REQUIRED_HEX_TOKENS) {
      expect(isHex(light[token]), `浅色 ${token} 应为显式十六进制`).toBe(true);
      expect(isHex(dark[token]), `深色 ${token} 应为显式十六进制`).toBe(true);
      // 两套模式取值必须不同，证明令牌确实随模式切换。
      expect(light[token], `${token} 浅/深取值应不同`).not.toBe(dark[token]);
    }

    // 半透明令牌（遮罩/焦点环）仅要求两套模式均出现且取值不同。
    for (const token of OPTIONAL_TRANSLUCENT_TOKENS) {
      expect(light[token], `浅色 ${token} 应出现`).toBeTruthy();
      expect(dark[token], `深色 ${token} 应出现`).toBeTruthy();
      expect(light[token], `${token} 浅/深取值应不同`).not.toBe(dark[token]);
    }
  });

  it.each(["light", "dark"] as const)(
    "%s 模式：正文令牌相对 surface-card 对比度 >= 4.5:1",
    (modeName) => {
      const { light, dark } = extractThemes(readContract());
      const mode = modeName === "light" ? light : dark;
      assertContrast(mode, BODY_TEXT_TOKENS, "surface-card", 4.5, modeName);
    },
  );

  it.each(["light", "dark"] as const)(
    "%s 模式：弱化/大字号令牌相对 surface-card 对比度 >= 3:1",
    (modeName) => {
      const { light, dark } = extractThemes(readContract());
      const mode = modeName === "light" ? light : dark;
      assertContrast(mode, MUTED_TEXT_TOKENS, "surface-card", 3, modeName);
    },
  );

  it.each(["light", "dark"] as const)(
    "%s 模式：状态令牌相对 surface-card 对比度 >= 3:1",
    (modeName) => {
      const { light, dark } = extractThemes(readContract());
      const mode = modeName === "light" ? light : dark;
      assertContrast(mode, STATUS_TOKENS, "surface-card", 3, modeName);
    },
  );

  it("html[data-theme] 状态切换会改变计算出的令牌值", () => {
    const dom = new JSDOM("<!doctype html><html></html>");
    const { window } = dom;
    const style = window.document.createElement("style");
    style.textContent = readContract();
    window.document.head.appendChild(style);
    const html = window.document.documentElement;

    const readToken = (name: string): string =>
      window.getComputedStyle(html).getPropertyValue(name).trim();

    // Given：初始为浅色（无 data-theme 或 data-theme="light"）
    html.setAttribute("data-theme", "light");
    const lightPrimary = readToken("--text-primary");
    const lightSurface = readToken("--surface-card");

    // When：切换到深色
    html.setAttribute("data-theme", "dark");
    const darkPrimary = readToken("--text-primary");
    const darkSurface = readToken("--surface-card");

    // Then：两套模式下的计算值都存在、为十六进制、且彼此不同
    expect(isHex(lightPrimary)).toBe(true);
    expect(isHex(darkPrimary)).toBe(true);
    expect(isHex(lightSurface)).toBe(true);
    expect(isHex(darkSurface)).toBe(true);
    expect(darkPrimary).not.toBe(lightPrimary);
    expect(darkSurface).not.toBe(lightSurface);
  });
});
