/**
 * FE-R1b 残留回归用例：顶栏 / 布局组（A-G4 / B-G6 / A-M3 / A-G7 / C-M3）
 *
 * 每条用例都标注「变异防线」：把对应修复点改坏 ⇒ 用例必须转红；还原后转绿。
 * 变异后仍绿 = 用例无鉴别力 = 不通过。
 *
 * 为什么用源码级断言而不是 jsdom 渲染：
 *   jsdom 不做布局计算（getBoundingClientRect 恒为 0），无法判定「10px 溢出」「纵向裁切」。
 *   所以这里锁死的是**产生正确几何的样式契约**，真实几何由 .probe/probe-r1b*.mjs
 *   在真实 Chrome 中实测（结果见报告）。
 *
 * 用例与残留编号对照：
 * - A-G4① 顶栏标题完整显示：容器高度必须与 Navbar 实际高度同源（单一来源），
 *          且 Navbar 不得再写死 60px（历史根因：容器 50px vs Navbar 60px ⇒ 差 10px，标题行盒被父容器裁掉）。
 *          变异：把 .navbar-container 的 height 改回 50px，或把 Navbar 的 height:100% 改回 60px ⇒ 红。
 * - A-G4② 「采集历史 0」下方空白收敛：.step-content 不得有 min-height: 420px。
 *          变异：改回 min-height: 420px ⇒ 红。
 * - A-G4③ 生成表单纵向排布、输入不截断：.compact-form .form-row 必须 flex-direction: column，
 *          且输入类控件 width:100% / min-width:0。
 *          变异：flex-direction 改回 row，或把 title-input 的 min-width 改回 220px ⇒ 红。
 * - B-G6 / A-M3 sticky 顶栏不遮挡：.app-main 的 min-height 基准必须与顶栏高度同源（不再写死 50px）。
 *          变异：min-height 改回 calc(100vh - 50px) ⇒ 红。
 * - A-G7 品牌下拉「已启用」徽标不裁切：.brand-option 右侧留白 + tag 不收缩不换行。
 *          变异：删掉 .brand-option .el-tag { flex-shrink: 0 } 或删掉 padding-right ⇒ 红。
 * - C-M3 JSON-LD 结果区加高/可展开：默认取消 max-height 上限，且提供「展开/收起」开关。
 *          变异：jsonExpanded 默认改回 false，或去掉 .code-block--expanded 的 max-height:none ⇒ 红。
 * - C-M3 「问题地图」不留孤立术语：Schema 页必须有常驻可见解释文案。
 *          变异：删掉 .entry-hint 段落 ⇒ 红。
 */
import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SRC = path.join(ROOT, "src");

function read(rel: string): string {
  return fs.readFileSync(path.join(SRC, rel), "utf8");
}

/** 从 .vue 文件里抽出 <style> 块（含 scoped）。 */
function styleOf(vue: string): string {
  const m = vue.match(/<style[^>]*>([\s\S]*?)<\/style>/);
  return m ? m[1] : "";
}

/** 去掉 CSS 注释（注释里的文字会被断言误命中，例如「原来写死 min-height: 420px」）。 */
function stripComments(css: string): string {
  return css.replace(/\/\*[\s\S]*?\*\//g, "");
}

/**
 * 遍历 SCSS/CSS 文本里的所有块，返回 { selector, body }。
 *
 * 为什么要自写扫描而不是正则：
 * - 选择器可能是多行列表（`.title-input,\n.summary-input,\n... {`）
 * - 同名选择器可能多份（.form-divider 在全局块与 .compact-form 嵌套块各一份）
 * - 注释里可能出现 `{` / `}`，必须先跳过注释再配对花括号
 * - SCSS 嵌套：`.compact-form { .form-row { ... } }` —— 嵌套块的选择器是相对父级的，
 *   这里把父选择器拼成 `.compact-form .form-row` 并递归展开，否则嵌套规则永远匹配不到。
 */
function blocks(css: string, parent = ""): Array<{ selector: string; body: string }> {
  const out: Array<{ selector: string; body: string }> = [];
  let i = 0;
  let selStart = 0;
  while (i < css.length) {
    const c = css[i];
    // 跳过注释：注意要同时推进 selStart，否则选择器里会带上注释残渣
    if (c === "/" && css[i + 1] === "*") {
      const end = css.indexOf("*/", i + 2);
      i = end < 0 ? css.length : end + 2;
      selStart = i;
      continue;
    }
    // 跳过字符串
    if (c === '"' || c === "'") {
      const q = c;
      i++;
      while (i < css.length && css[i] !== q) i += css[i] === "\\" ? 2 : 1;
      i++;
      continue;
    }
    if (c === "{") {
      const rawSel = css.slice(selStart, i).trim();
      // 找到配对 }
      let depth = 0;
      let j = i;
      for (; j < css.length; j++) {
        if (css[j] === "/" && css[j + 1] === "*") {
          const e = css.indexOf("*/", j + 2);
          j = e < 0 ? css.length : e + 1;
          continue;
        }
        if (css[j] === "{") depth++;
        else if (css[j] === "}") {
          depth--;
          if (depth === 0) break;
        }
      }
      const inner = css.slice(i + 1, j);
      const joined = joinSelector(parent, rawSel);
      // 递归展开嵌套块（SCSS 允许一层块里既有声明又有子块）
      const nested = blocks(inner, joined);
      if (nested.length) {
        out.push(...nested);
        // 同一块里的直接声明也要保留（例如 .compact-form 既有声明又有嵌套）
        const ownDecls = stripComments(inner).replace(/\{[^{}]*(\{[^{}]*\}[^{}]*)*\}/g, "").trim();
        if (ownDecls) out.push({ selector: joined, body: ownDecls });
      } else {
        out.push({ selector: joined, body: stripComments(inner) });
      }
      i = j + 1;
      selStart = i;
      continue;
    }
    if (c === "}" || c === ";") {
      i++;
      selStart = i;
      continue;
    }
    i++;
  }
  return out;
}

/** 把嵌套选择器拼成完整选择器（处理 & 占位）。 */
function joinSelector(parent: string, sel: string): string {
  if (!parent) return sel;
  if (!sel) return parent;
  // 多行选择器列表：每一段都要拼父级
  return sel
    .split(",")
    .map((s) => {
      const t = s.trim();
      if (!t) return "";
      if (t.includes("&")) return t.replace(/&/g, parent);
      // @media / @supports 等 at-rule 不作为父级拼前缀
      if (/^@/.test(parent)) return t;
      return `${parent} ${t}`;
    })
    .filter(Boolean)
    .join(", ");
}

/** 选择器是否「包含」目标（用于多行列表 / 复合选择器）。 */
function selectorHas(selector: string, target: string): boolean {
  const t = target.trim();
  return selector.split(",").some((s) => {
    const part = s.trim();
    if (!part) return false;
    if (part === t) return true;
    // 复合选择器：.brand-option .el-tag 命中 target ".brand-option .el-tag"
    if (part.includes(t)) return true;
    // 单类名命中列表中的一项：target ".form-divider" 命中 ".a, .form-divider"
    return part.split(/\s+/).includes(t);
  });
}

/**
 * 找出所有「选择器包含 target」的块，返回规则体数组。
 *
 * 两个坑（都踩过，写在这里避免再犯）：
 * 1) 不能简单用 indexOf(selector) —— 同名选择器可能有多份
 *    （例如 .form-divider 在全局块与 .compact-form 嵌套块里各有一份），
 *    所以返回全部候选，由调用方用 `pick` 谓词挑。
 * 2) 不能先整体 stripComments 再匹配 —— 剥离后 `{` 的位置会前移，
 *    导致按原索引切片错位（曾把 `.navbar {` 一起切掉）。
 *    正确顺序：先在原文上定位并切片，只对切出来的规则体去注释。
 */
function ruleBodyAll(css: string, selector: string): string[] {
  return blocks(css).filter((b) => selectorHas(b.selector, selector)).map((b) => b.body);
}

function ruleBody(css: string, selector: string, pick?: (body: string) => boolean): string | null {
  const all = ruleBodyAll(css, selector);
  if (!all.length) return null;
  if (pick) {
    const hit = all.find(pick);
    return hit ?? null;
  }
  return all[0];
}

/** 断言 CSS 文本里某个选择器块包含给定声明（宽松空白匹配）。 */
function expectDecl(css: string, selector: string, decl: string, label: string) {
  const body = ruleBody(css, selector);
  expect(body, `${label}：找不到选择器 ${selector}`).not.toBeNull();
  const norm = body!.replace(/\s+/g, " ");
  expect(
    norm.includes(decl.replace(/\s+/g, " ")),
    `${label}：${selector} 缺少声明「${decl}」，实际规则体：${norm.trim().slice(0, 200)}`,
  ).toBe(true);
}

// ============================================================================
// A-G4① + B-G6 + A-M3：顶栏高度单一来源
// ============================================================================
describe("A-G4① / B-G6 / A-M3 · 顶栏高度单一来源（消除 10px 溢出）", () => {
  const layout = read("layout/Layout.vue");
  const layoutStyle = styleOf(layout);
  const navbar = read("layout/components/Navbar.vue");
  const navbarStyle = styleOf(navbar);

  it("Layout.vue 必须定义 --app-navbar-height 作为顶栏高度单一来源", () => {
    // 变异防线：删掉 .app-layout 里的 --app-navbar-height 定义 ⇒ 红
    expect(layoutStyle).toMatch(/--app-navbar-height\s*:\s*\d+px/);
  });

  it(".navbar-container 高度必须引用 --app-navbar-height，不得写死 50px", () => {
    // 变异防线：把 height 改回 50px ⇒ 红（历史缺陷正是容器 50px vs Navbar 60px）
    const body = ruleBody(layoutStyle, ".navbar-container");
    expect(body, "找不到 .navbar-container 规则").not.toBeNull();
    const norm = body!.replace(/\s+/g, " ");
    expect(norm, "容器高度必须走 --app-navbar-height 变量").toContain("height: var(--app-navbar-height");
    expect(norm, "容器高度不得再写死 50px（会造成 10px 溢出）").not.toMatch(/height:\s*50px/);
  });

  it(".app-main 的 min-height 基准必须与顶栏高度同源，不得写死 100vh - 50px", () => {
    // 变异防线：min-height 改回 calc(100vh - 50px) ⇒ 红
    // .app-main 有多个候选块（自身 + 嵌套的 &::-webkit-scrollbar），必须挑含 min-height 的那一份。
    const all = ruleBodyAll(layoutStyle, ".app-main");
    expect(all.length, "找不到 .app-main 规则").toBeGreaterThan(0);
    const body = all.find((b) => /min-height/.test(b));
    expect(body, "找不到 .app-main 的 min-height 声明").toBeTruthy();
    const norm = body!.replace(/\s+/g, " ");
    expect(norm, "min-height 必须与顶栏高度同源").toContain("var(--app-navbar-height");
    expect(norm, "min-height 不得再写死 100vh - 50px").not.toMatch(/100vh\s*-\s*50px/);
  });

  it("Navbar.vue 的 .navbar 不得再写死高度，必须填满父容器（height:100%）", () => {
    // 变异防线：把 .navbar 的 height 改回 60px ⇒ 红（会与容器高度脱钩）
    const all = ruleBodyAll(navbarStyle, ".navbar");
    expect(all.length, "找不到 .navbar 规则").toBeGreaterThan(0);
    const body = all.find((b) => /height\s*:\s*100%/.test(b));
    expect(body, ".navbar 必须 height:100% 填满容器").toBeTruthy();
    expect(body!.replace(/\s+/g, " "), ".navbar 不得再写死 60px").not.toMatch(/height:\s*60px/);
  });

  it("响应式断点下顶栏高度也只改变量，不在 Navbar 内各自写死", () => {
    // 变异防线：在 @media 里给 .navbar 写回 height: 56px ⇒ 红
    const media = navbarStyle.slice(navbarStyle.indexOf("@media"));
    expect(media, "Navbar 的响应式段不得再给 .navbar 写死高度").not.toMatch(
      /\.navbar\s*\{[^}]*height:\s*\d+px/,
    );
  });
});

// ============================================================================
// A-G4②：「采集历史 0」下方空白收敛
// ============================================================================
describe("A-G4② · 「采集历史 0」下方空白区收敛", () => {
  const cc = read("views/CreationCenter/index.vue");
  const ccStyle = styleOf(cc);

  it(".step-content 不得用 min-height: 420px 撑出死空白", () => {
    // 变异防线：改回 min-height: 420px ⇒ 红（实测：卡片 171px 被撑到 420px，下方留 232px 空白）
    const body = ruleBody(ccStyle, ".step-content");
    expect(body, "找不到 .step-content 规则").not.toBeNull();
    const norm = body!.replace(/\s+/g, " ");
    expect(norm, "不得再用 420px 撑高").not.toMatch(/min-height:\s*420px/);
    expect(norm, "高度应由内容决定（min-height: 0）").toMatch(/min-height:\s*0/);
  });

  it("移动端 .step-content 不得用 60vh 撑高", () => {
    // 变异防线：改回 min-height: 60vh ⇒ 红
    expect(ccStyle.replace(/\s+/g, " ")).not.toMatch(/min-height:\s*60vh/);
  });
});

// ============================================================================
// A-G4③：生成表单纵向排布、输入不截断
// ============================================================================
describe("A-G4③ · 生成表单纵向排布、输入不被截断", () => {
  const tab = read("views/CreationCenter/components/AIGenerationTab.vue");
  const tabStyle = styleOf(tab);

  it(".compact-form .form-row 必须是纵向单列（flex-direction: column）", () => {
    // 变异防线：改回 row + wrap ⇒ 红（实测：改回 row 时 9 个控件挤 6 行、单行最多 4 个，标题被压到 208px）
    const body = ruleBody(tabStyle, ".form-row");
    expect(body, "找不到 .form-row 规则").not.toBeNull();
    const norm = body!.replace(/\s+/g, " ");
    expect(norm, "表单必须纵向排布").toContain("flex-direction: column");
    expect(norm, "不得回到单行横排").not.toContain("flex-direction: row");
  });

  it("输入类控件必须占满整行宽度，且 min-width:0 允许真正撑满", () => {
    // 变异防线：给 .title-input 写回 min-width: 220px ⇒ 红
    // 选择器是多行列表（.title-input, .summary-input, ... {），这里按「含 .title-input 且紧跟其他控件的规则体」挑。
    const all = ruleBodyAll(tabStyle, ".title-input");
    expect(all.length, "找不到 .title-input 所在规则").toBeGreaterThan(0);
    const body = all.find((b) => /width\s*:\s*100%/.test(b));
    expect(body, "找不到「输入控件占满整行」的规则体（width: 100%）").toBeTruthy();
    const norm = body!.replace(/\s+/g, " ");
    expect(norm, "控件必须 width:100%").toContain("width: 100%");
    expect(norm, "必须 min-width:0 允许撑满不溢出").toContain("min-width: 0");
    expect(norm, "不得再给固定 min-width: 220px 挤压").not.toMatch(/min-width:\s*220px/);
  });

  it("纵向排布下竖分隔线必须隐藏（否则一条竖线悬在堆叠控件之间）", () => {
    // 变异防线：把 .compact-form 里 .form-divider 的 display:none 去掉 ⇒ 红
    // 注意：.form-divider 在文件里有两份规则（全局块 + .compact-form 嵌套块），
    // 必须挑 .compact-form 嵌套的那一份，否则断言打在全局规则上毫无意义。
    const body = ruleBody(tabStyle, ".form-divider", (b) => /display\s*:\s*none/.test(b));
    expect(body, "找不到 .compact-form 内隐藏 .form-divider 的规则（display: none）").not.toBeNull();
    expect(body!.replace(/\s+/g, " "), "竖分隔线在纵向布局下应隐藏").toContain("display: none");
  });
});

// ============================================================================
// A-G7：品牌下拉「已启用」徽标不裁切
// ============================================================================
describe("A-G7 · 品牌下拉「已启用」徽标完整显示在框内", () => {
  const bs = read("views/Workspace/components/BrandSelector.vue");
  const bsStyle = styleOf(bs);

  it(".brand-option 必须给足右侧留白（避免 el-select 面板 overflow 裁掉徽标）", () => {
    // 变异防线：删掉 padding-right: 12px ⇒ 红
    expectDecl(bsStyle, ".brand-option", "padding-right: 12px", "A-G7 徽标右缘留白");
  });

  it(".brand-option .el-tag 必须不收缩、不换行（徽标不被挤出可视区）", () => {
    // 变异防线：删掉 flex-shrink: 0 ⇒ 红（名称过长时徽标会被压缩/挤出）
    expectDecl(bsStyle, ".brand-option .el-tag", "flex-shrink: 0", "A-G7 徽标不收缩");
    expectDecl(bsStyle, ".brand-option .el-tag", "white-space: nowrap", "A-G7 徽标不换行");
  });

  it(".brand-info 必须 min-width:0 + flex:1，把剩余空间让给徽标", () => {
    // 变异防线：删掉 min-width: 0 ⇒ 红（flex 子项默认 min-width:auto，长名称会挤走徽标）
    expectDecl(bsStyle, ".brand-info", "min-width: 0", "A-G7 名称区可收缩");
  });
});

// ============================================================================
// C-M3：JSON-LD 结果区加高 / 可展开
// ============================================================================
describe("C-M3 · JSON-LD 结果区加高或可展开", () => {
  const form = read("components/SchemaGeneratorForm.vue");
  const formStyle = styleOf(form);

  it("JSON-LD 结果区默认必须完整展示（jsonExpanded 初值为 true）", () => {
    // 变异防线：把 ref(true) 改回 ref(false) ⇒ 红（历史缺陷：默认 400px 小滚动框只露开头）
    expect(form, "jsonExpanded 默认必须为 true").toMatch(/jsonExpanded\s*=\s*ref\(\s*true\s*\)/);
  });

  it("展开态必须取消 max-height 上限", () => {
    // 变异防线：删掉 .code-block--expanded 的 max-height:none ⇒ 红
    const body = ruleBody(formStyle, ".code-block--expanded");
    expect(body, "找不到 .code-block--expanded 规则").not.toBeNull();
    expect(body!.replace(/\s+/g, " "), "展开态必须 max-height:none").toContain("max-height: none");
  });

  it("必须提供可见的「展开全部 / 收起」开关", () => {
    // 变异防线：删掉切换按钮 ⇒ 红
    expect(form, "缺少展开/收起切换按钮").toMatch(/jsonExpanded\s*=\s*!jsonExpanded/);
    expect(form, "缺少展开/收起文案").toMatch(/展开全部|收起/);
  });
});

// ============================================================================
// C-M3：「问题地图」不留孤立术语
// ============================================================================
describe("C-M3 · 「问题地图」不留孤立术语", () => {
  const schema = read("views/GEO/SchemaGenerator.vue");

  it("必须有一段常驻可见的解释文案（不依赖 tooltip 悬停）", () => {
    // 变异防线：删掉 <p class="entry-hint"> 段落 ⇒ 红
    expect(schema, "缺少 .entry-hint 常驻解释段落").toContain('class="entry-hint"');
  });

  it("解释文案必须真的解释了「问题地图」是什么", () => {
    const m = schema.match(/<p class="entry-hint">([\s\S]*?)<\/p>/);
    expect(m, "找不到 .entry-hint 段落正文").toBeTruthy();
    const text = m![1].replace(/\s+/g, " ").trim();
    expect(text.length, "解释文案过短，等于没解释").toBeGreaterThan(20);
    expect(text, "解释文案必须点明术语本身").toContain("问题地图");
    expect(text, "解释文案应说明去哪里/做什么").toMatch(/关键词|提问|问题/);
  });

  it("不得只靠 el-tooltip 解释该术语", () => {
    // 变异防线：把解释退回 tooltip ⇒ 红
    const mapIdx = schema.indexOf("问题地图");
    expect(mapIdx, "页面必须提到「问题地图」").toBeGreaterThan(-1);
    // tooltip 里出现「问题地图（GEO 问题地图）」这种长解释是历史缺陷特征
    expect(schema, "不得把长解释塞进 tooltip").not.toMatch(/content="[^"]*问题地图[^"]*问题意图[^"]*"/);
  });
});
