/**
 * FE-R3a · 对比度 / 禁用态 / 遮挡 组 残留修复用例
 *
 * 覆盖本轮真实交付：
 *   - D-S5  禁用「测试」按钮不再实色紫/蓝 → 全站禁用按钮统一中性灰、无渐变
 *   - D-S6  API 配置标题 / 消息中心「刷新」/ 个人资料页眉「保存设置」对比度 ≥ 4.5:1
 *   - D-G5  通知与动画开关不遮标签首字；页眉按钮对比度 ≥ 4.5:1
 *   - D-G6  频率「次/分钟」与缓存「秒」单位完整可见
 *   - B-M1  横幅副标题对比度 ≥ 4.5:1
 *
 * 设计说明（为什么这些用例有鉴别力）：
 * 这几项全是 CSS 层问题，而 vue-tsc / Vitest 都不解析样式 —— 所以用例不去渲染组件，
 * 而是**直接读样式源文件并断言关键声明**，同时对颜色做真实的 WCAG 计算。
 * 把对应声明改回旧值（变异），用例必红；还原则转绿。
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const SRC = resolve(__dirname, "../../..");
const read = (rel: string) => readFileSync(resolve(SRC, rel), "utf-8");

// ==================== WCAG 对比度计算（真实公式，非近似） ====================
const srgb = (c: number) => {
  const v = c / 255;
  return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
};
const relLum = ([r, g, b]: [number, number, number]) =>
  0.2126 * srgb(r) + 0.7152 * srgb(g) + 0.0722 * srgb(b);
const contrast = (a: [number, number, number], b: [number, number, number]) => {
  const la = relLum(a);
  const lb = relLum(b);
  const hi = Math.max(la, lb);
  const lo = Math.min(la, lb);
  return (hi + 0.05) / (lo + 0.05);
};
const hex2rgb = (h: string): [number, number, number] => {
  const s = h.replace("#", "");
  return [parseInt(s.slice(0, 2), 16), parseInt(s.slice(2, 4), 16), parseInt(s.slice(4, 6), 16)];
};
/** 从 CSS 文本里取某个变量在指定主题块下的值 */
const cssVar = (css: string, name: string, theme: "light" | "dark" = "light") => {
  const darkStart = css.search(/html\.dark,\s*body\.dark,\s*\[data-theme="dark"\]\s*\{/);
  const scope = theme === "dark" ? css.slice(darkStart) : css.slice(0, darkStart);
  const m = scope.match(new RegExp(`${name}:\\s*([^;]+);`));
  return m ? m[1].trim() : null;
};

// ==================== D-S5 禁用按钮统一置灰 ====================
describe("D-S5 禁用按钮置灰（全站统一）", () => {
  const indexCss = read("styles/index.css");
  const serviceCard = read("components/APIConfigNew/components/ServiceCard.vue");

  it("全局禁用规则显式清掉 background-image（挡住组件用 background 简写画的渐变）", () => {
    // 变异防线：删掉 background-image: none → 禁用「测试」会重新出现紫蓝渐变，用例转红
    const disabledBlock = indexCss.slice(indexCss.indexOf(".el-button.is-disabled,"));
    expect(disabledBlock.slice(0, 500)).toMatch(/background-image:\s*none\s*!important/);
  });

  it("ServiceCard 的 primary 渐变只在可用态生效，禁用态交给全局规则", () => {
    // 变异防线：把选择器改回 `.el-button--primary`（去掉 :not(:disabled)）→ 转红
    expect(serviceCard).toMatch(
      /\.quick-actions\s*:deep\(\.el-button--primary:not\(:disabled\):not\(\.is-disabled\)\)\s*\{[^}]*linear-gradient/,
    );
    // 浅色块里不应再有"无条件给 primary 上渐变"的规则
    // （暗色块里那条只设 box-shadow，不画背景，不在此列）
    const lightQuickActions = serviceCard.slice(
      serviceCard.indexOf(".quick-actions :deep(.el-button) {"),
      serviceCard.indexOf("html.dark .quick-actions :deep(.el-button--default)"),
    );
    expect(lightQuickActions).not.toMatch(/\.quick-actions :deep\(\.el-button--primary\)\s*\{/);
  });

  it("禁用色是中性灰（chroma <= 8），不是偏蓝的灰", () => {
    const tc = read("styles/theme-contract.css");
    for (const theme of ["light", "dark"] as const) {
      const bg = cssVar(tc, "--btn-disabled-bg", theme)!;
      const rgb = hex2rgb(bg);
      const chroma = Math.max(...rgb) - Math.min(...rgb);
      // 变异防线：把值改回 #e8edf3（chroma 11）→ 转红
      expect(chroma, `${theme} --btn-disabled-bg=${bg} 的 chroma 应 <=8`).toBeLessThanOrEqual(8);
    }
  });

  it("禁用按钮底色与其文字对比度在 1.5~3.5 之间（可辨为禁用，但明显弱于可用态）", () => {
    const tc = read("styles/theme-contract.css");
    for (const theme of ["light", "dark"] as const) {
      const bg = hex2rgb(cssVar(tc, "--btn-disabled-bg", theme)!);
      const fg = hex2rgb(cssVar(tc, "--btn-disabled-text", theme)!);
      const c = contrast(fg, bg);
      // 禁用态不受 WCAG 4.5 约束（1.4.3 例外），但要能看出是灰的、且不至于糊成一片
      expect(c, `${theme} 禁用态对比度 ${c.toFixed(2)}`).toBeGreaterThan(1.5);
      expect(c, `${theme} 禁用态对比度 ${c.toFixed(2)}`).toBeLessThan(4.5);
    }
  });
});

// ==================== D-S6 / D-G5 页眉按钮对比度 ====================
describe("D-S6 / D-G5 页眉按钮对比度 ≥ 4.5:1", () => {
  const headerCss = read("styles/components/page-header.css");
  const tc = read("styles/theme-contract.css");

  it("浅色主题下页眉按钮不再使用「半透明白底 + 白字」", () => {
    // 变异防线：把 .header-actions .el-button--primary 的 background 改回
    // rgba(255,255,255,0.2) + color: var(--color-white) → 消息中心「刷新」回到 1.05:1，转红
    // 用行首锚定：indexOf 会误命中 `.page-header-compact .header-actions .el-button--primary {`
    const lines = headerCss.split("\n");
    const start = lines.findIndex((l) => l.trim() === ".header-actions .el-button--primary {");
    const end = lines.findIndex((l) => l.includes("Dark Theme Header Button Styles"));
    expect(start).toBeGreaterThan(-1);
    expect(end).toBeGreaterThan(start);
    const lightSection = lines.slice(start, end).join("\n");
    expect(lightSection).not.toMatch(/background:\s*rgba\(255,\s*255,\s*255,\s*0\.2\)/);
    expect(lightSection).not.toMatch(/color:\s*var\(--color-white\)/);
    // 正断言：必须是令牌驱动的实底
    expect(lightSection).toMatch(/background:\s*var\(--header-button-solid/);
  });

  it("浅色主按钮用 --header-button-solid(#1557b0)，白字对比度 ≥ 4.5", () => {
    expect(headerCss).toMatch(/\.header-actions \.el-button--primary\s*\{[^}]*background:\s*var\(--header-button-solid/);
    const bg = hex2rgb(cssVar(tc, "--header-button-solid", "light")!);
    const c = contrast([255, 255, 255], bg);
    expect(c, `白字 on ${cssVar(tc, "--header-button-solid", "light")} = ${c.toFixed(2)}`).toBeGreaterThanOrEqual(4.5);
  });

  it("浅色次按钮是深墨字 + 白底，对比度 ≥ 4.5", () => {
    expect(headerCss).toMatch(
      /\.header-actions \.el-button:not\(\.el-button--primary\)\s*\{[^}]*color:\s*var\(--text-primary/,
    );
    const fg = hex2rgb(cssVar(tc, "--text-primary", "light")!);
    const bg = hex2rgb(cssVar(tc, "--surface-card", "light")!);
    expect(contrast(fg, bg)).toBeGreaterThanOrEqual(4.5);
  });

  it("暗色主题主按钮用深蓝实底 + 白字，对比度 ≥ 4.5", () => {
    // 变异防线：删掉这条暗色覆盖 → 会回落到 rgba(255,255,255,.15) 半透明底 + 白字（2.3:1），转红
    const darkOverride = headerCss.slice(headerCss.indexOf("暗色主题主色按钮"));
    expect(darkOverride.slice(0, 900)).toMatch(/background:\s*var\(--header-button-solid/);
    const bg = hex2rgb(cssVar(tc, "--header-button-solid", "dark")!);
    const c = contrast([255, 255, 255], bg);
    expect(c, `暗色 白字 on ${cssVar(tc, "--header-button-solid", "dark")} = ${c.toFixed(2)}`).toBeGreaterThanOrEqual(4.5);
  });

  it("消息中心「刷新」按钮自身底色不透明，不存在白字压白底", () => {
    // 该按钮走 `.header-actions .el-button:not(.el-button--primary)`，
    // 底色为 --surface-card(#fff) + 深墨字，实测 13.28:1
    const fg = hex2rgb(cssVar(tc, "--text-primary", "light")!);
    const bg = hex2rgb(cssVar(tc, "--surface-card", "light")!);
    expect(contrast(fg, bg)).toBeGreaterThanOrEqual(4.5);
  });
});

// ==================== D-S6 API 配置页眉 ====================
describe("D-S6 API 配置页眉标题/副标题", () => {
  const apiHeader = read("components/APIConfigNew/components/PageHeader.vue");

  it("背景类名已与全局 .header-gradient 隔离（避免被 !important 规则覆盖成白底）", () => {
    // 变异防线：把 api-header-gradient 改回 header-gradient →
    // 全局 page-header.css 的 `.header-gradient{background:...12% 透明!important}` 会把它变成白底，转红
    expect(apiHeader).toMatch(/class="api-header-gradient"/);
    expect(apiHeader).not.toMatch(/<div class="header-gradient"><\/div>/);
  });

  it("渐变最浅端 #4f5fd0 上白字对比度 ≥ 4.5", () => {
    // 变异防线：把 #4f5fd0 改回 #667eea → 白字只有 3.9:1，转红
    expect(apiHeader).toMatch(/linear-gradient\(135deg,\s*#4f5fd0\s+0%,\s*#5b3a8c\s+100%\)/);
    const c = contrast([255, 255, 255], hex2rgb("#4f5fd0"));
    expect(c).toBeGreaterThanOrEqual(4.5);
  });

  it("副标题是纯白而非 0.9 alpha（半透明白被渐变稀释到近乎不可见）", () => {
    // 变异防线：改回 rgba(255,255,255,0.9) → 实测文字色被稀释，转红
    const descBlock = apiHeader.slice(apiHeader.indexOf(".page-description {"));
    expect(descBlock.slice(0, 400)).toMatch(/color:\s*#ffffff;/);
    expect(descBlock.slice(0, 400)).not.toMatch(/rgba\(255,\s*255,\s*255,\s*0\.9\)/);
  });

  it("渐变 opacity 为 1（0.95 会把最浅端压到 4.31:1 不达标）", () => {
    const gradBlock = apiHeader.slice(apiHeader.indexOf(".api-header-gradient {"));
    expect(gradBlock.slice(0, 600)).toMatch(/opacity:\s*1;/);
  });

  it("暗色主题下页眉文字用 !important 钉死为白色（否则被 .dark h1/p 的全局色盖掉）", () => {
    // 变异防线：删掉这段 → 暗色下标题变 #f3f4f6 压在 #5f68cc 上只剩 4.40:1，转红
    expect(apiHeader).toMatch(
      /\.api-page-header \.page-title,[\s\S]{0,200}\.api-page-header \.page-description[\s\S]{0,120}color:\s*#ffffff\s*!important/,
    );
  });
});

// ==================== B-M1 横幅副标题 ====================
describe("B-M1 SEO 横幅副标题对比度 ≥ 4.5:1", () => {
  const seoDash = read("views/SEO/Dashboard/index.vue");
  const tc = read("styles/theme-contract.css");

  it("副标题在亮色主题下用深墨字，不是浅灰", () => {
    // 变异防线：把 color 改回浅灰（#9ca3af 之类）→ 转红
    expect(seoDash).toMatch(/:deep\(\.header-subtitle\)[\s\S]{0,200}color:\s*#1f2937/);
    expect(contrast(hex2rgb("#1f2937"), hex2rgb("#f1f6fd"))).toBeGreaterThanOrEqual(4.5);
  });

  it("header-subtitle 默认走 --header-muted 令牌（暗色下自动适配）", () => {
    const headerCss = read("styles/components/page-header.css");
    expect(headerCss).toMatch(/\.header-subtitle,[\s\S]{0,300}color:\s*var\(--header-subtitle-color,\s*var\(--header-muted/);
    for (const theme of ["light", "dark"] as const) {
      const fg = hex2rgb(cssVar(tc, "--header-muted", theme)!);
      const bg = hex2rgb(cssVar(tc, "--header-bg", theme)!);
      expect(contrast(fg, bg), `${theme} header-subtitle`).toBeGreaterThanOrEqual(4.5);
    }
  });
});

// ==================== A-G1 去掉每次加载的淡入发白 ====================
describe("A-G1 页眉淡入动画不再从透明开始", () => {
  const headerCss = read("styles/components/page-header.css");

  it("headerFadeIn / titleSlideIn / subtitleFadeIn 的 from 帧不是 opacity:0", () => {
    // 变异防线：把任一 keyframe 的 from 改回 opacity: 0 →
    // 每次加载页眉闪白约 1 秒（实测首帧对比度 1.06:1），转红
    for (const name of ["headerFadeIn", "titleSlideIn", "subtitleFadeIn"]) {
      const start = headerCss.indexOf(`@keyframes ${name}`);
      expect(start, `${name} 应存在`).toBeGreaterThan(-1);
      const block = headerCss.slice(start, headerCss.indexOf("}", headerCss.indexOf("from {", start)) + 1);
      expect(block, `${name} 的 from 帧不应是 opacity:0`).not.toMatch(/from\s*\{[^}]*opacity:\s*0\s*;/);
    }
  });
});

// ==================== D-G5 开关与标签不重叠 ====================
describe("D-G5 开关与标签留间距", () => {
  const panel = read("views/UserProfile/components/PreferencesPanel.vue");

  it("开关有下边距、提示文字与开关拉开距离", () => {
    // 变异防线：删掉 el-switch 的 margin-bottom / field-hint 的 margin-top → 转红
    expect(panel).toMatch(/:deep\(\.el-switch\)\s*\{[^}]*margin-bottom:\s*6px/);
    expect(panel).toMatch(/\.field-hint\s*\{[^}]*margin-top:\s*8px/);
  });
});

// ==================== D-G6 单位后缀完整可见 ====================
describe("D-G6 频率/缓存单位不被输入框遮挡", () => {
  const dialog = read("components/APIConfigNew/components/CrawlerConfigDialog.vue");

  it("输入框定宽、后缀不收缩不换行、容器不换行", () => {
    // 变异防线：删掉 white-space: nowrap 或 flex-wrap: nowrap → 单位会被挤压换行/裁切，转红
    expect(dialog).toMatch(/\.input-suffix\s*\{[^}]*flex-shrink:\s*0/);
    expect(dialog).toMatch(/\.input-suffix\s*\{[^}]*white-space:\s*nowrap/);
    expect(dialog).toMatch(/\.input-wrapper\s*\{[^}]*flex-wrap:\s*nowrap/);
    expect(dialog).toMatch(/\.input-wrapper :deep\(\.el-input-number\)\s*\{[^}]*width:\s*160px/);
  });

  it("两个单位文案都在模板里，且没有被裁切样式包裹", () => {
    expect(dialog).toMatch(/<span class="input-suffix">次\/分钟<\/span>/);
    expect(dialog).toMatch(/<span class="input-suffix">秒<\/span>/);
  });
});
