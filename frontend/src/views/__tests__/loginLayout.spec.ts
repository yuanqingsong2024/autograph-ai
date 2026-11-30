/**
 * 登录页新版布局回归 —— 结构与 CSS 契约（t_784a9202）
 *
 * 分三层断言：
 * 1. 结构层：新版品牌栏 / 四步工作流 / 三枚徽章 / 顶部标签 + 旧元素彻底消失
 *    （`.logo-mask` `.logo-ring` `.floating-orb` `.system-status` `.future-bg`
 *    `.tech-grid` `.tech-glow` `.visual-decor` `.window-controls`）；
 * 2. 行为契约层：登录调用链、`resolveRedirectTarget` 回跳、userStore 调用方式
 *    在改版后保持逐字不变；
 * 3. CSS 契约层：直接解析 SFC 的 <style scoped> 源码，按四档视口宽度解析
 *    媒体查询后的真实声明值，断言「无横向溢出 / 卡片顶边可取 0 / 徽章不折行」
 *    的**结构性前提**成立（jsdom 无布局引擎，真实几何由 e2e/login-layout.spec.ts
 *    在 Chromium 里测量）。
 *
 * 无快照断言：全部基于渲染后 DOM、CSS 声明值与 mock 调用参数。
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { shallowMount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

// ---- 行为契约依赖的最小 seam：路由 / store / 消息 ----
const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
const { loginMock, registerMock } = vi.hoisted(() => ({
  loginMock: vi.fn().mockResolvedValue({}),
  registerMock: vi.fn().mockResolvedValue({}),
}));
const { messageMock } = vi.hoisted(() => ({
  messageMock: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
  },
}));

vi.mock("vue-router", () => ({
  useRoute: () => ({ query: { redirect: "/dashboard?tab=geo" } }),
  useRouter: () => ({ push: pushMock }),
}));

vi.mock("@/stores/user", () => ({
  useUserStore: () => ({ login: loginMock, register: registerMock }),
}));

// element-plus 需保留真实导出：unplugin-vue-components 的 resolver 会 import
// ElInput / ElForm 等组件，全量 mock 会让组件解析失败。只替换消息出口。
vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<Record<string, unknown>>();
  return { ...actual, ElMessage: messageMock };
});

import Login from "@/views/Login.vue";

/* ----------------------------------------------------------------------------
 * 最小 CSS 解析器（零依赖）：抽出 <style scoped> 后按 @media 展开为扁平的
 * {media, selector, decls} 列表，用于按视口宽度求解最终声明值。
 * -------------------------------------------------------------------------- */
type CssRule = {
  media: string | null;
  selector: string;
  decls: Record<string, string>;
};

function splitDecls(body: string): string[] {
  const out: string[] = [];
  let depth = 0;
  let buf = "";
  for (const ch of body) {
    if (ch === "(") depth++;
    if (ch === ")") depth--;
    if (ch === ";" && depth === 0) {
      out.push(buf);
      buf = "";
    } else {
      buf += ch;
    }
  }
  if (buf.trim()) out.push(buf);
  return out;
}

function parseRules(css: string, media: string | null = null): CssRule[] {
  const rules: CssRule[] = [];
  let i = 0;
  while (i < css.length) {
    const open = css.indexOf("{", i);
    if (open === -1) break;
    const prelude = css.slice(i, open).trim();
    let depth = 0;
    let j = open;
    for (; j < css.length; j++) {
      if (css[j] === "{") depth++;
      else if (css[j] === "}") {
        depth--;
        if (depth === 0) break;
      }
    }
    const body = css.slice(open + 1, j);
    if (/^@media/.test(prelude)) {
      rules.push(...parseRules(body, prelude));
    } else if (/^@(keyframes|supports|font-face)/.test(prelude)) {
      // 嵌套块与登录页布局无关，跳过
    } else {
      const decls: Record<string, string> = {};
      for (const part of splitDecls(body)) {
        const idx = part.indexOf(":");
        if (idx === -1) continue;
        decls[part.slice(0, idx).trim().toLowerCase()] = part
          .slice(idx + 1)
          .trim();
      }
      rules.push({ media, selector: prelude, decls });
    }
    i = j + 1;
  }
  return rules;
}

/** 媒体查询是否在给定视口宽度下生效（支持 max-width / min-width 组合） */
function mediaMatches(media: string | null, width: number): boolean {
  if (!media) return true;
  const conds = media.replace(/^@media\s*/, "").trim();
  const parts = conds.split(/\s+and\s+/);
  return parts.every((part) => {
    const max = part.match(/max-width:\s*(\d+(?:\.\d+)?)px/);
    if (max) return width <= parseFloat(max[1]);
    const min = part.match(/min-width:\s*(\d+(?:\.\d+)?)px/);
    if (min) return width >= parseFloat(min[1]);
    return true; // 非宽度条件（如 prefers-reduced-motion）不影响布局求解
  });
}

function selectorsOf(selector: string): string[] {
  return selector.split(",").map((s) => s.trim());
}

/** 取某选择器在某宽度下的最终声明值（后声明覆盖前声明，等同级联顺序） */
function declsFor(
  rules: CssRule[],
  selector: string,
  width: number,
): Record<string, string> {
  const merged: Record<string, string> = {};
  for (const rule of rules) {
    if (!mediaMatches(rule.media, width)) continue;
    if (!selectorsOf(rule.selector).includes(selector)) continue;
    Object.assign(merged, rule.decls);
  }
  return merged;
}

function px(value: string | undefined): number {
  if (!value) return NaN;
  const trimmed = value.trim();
  // `0` 与无单位数字（如 0、1.5）直接取数值
  if (/^-?\d+(?:\.\d+)?$/.test(trimmed)) return parseFloat(trimmed);
  const m = trimmed.match(/(-?\d+(?:\.\d+)?)px/);
  return m ? parseFloat(m[1]) : NaN;
}

const SFC_SOURCE = readFileSync(
  resolve(__dirname, "../Login.vue"),
  "utf8",
).replace(/\r\n/g, "\n");

const STYLE_BLOCK = (SFC_SOURCE.match(/<style scoped>([\s\S]*?)<\/style>/) || [
  "",
  "",
])[1]
  // 去注释，避免注释里的示例声明被当成真声明
  .replace(/\/\*[\s\S]*?\*\//g, "");

const CSS_RULES = parseRules(STYLE_BLOCK);

/** 四档验收视口宽度 */
const VIEWPORTS = [1440, 1024, 768, 390] as const;

/* ----------------------------------------------------------------------------
 * 1. 组件桩：让 Login.vue 在 jsdom 里可控渲染
 * -------------------------------------------------------------------------- */
const formStub = {
  name: "ElForm",
  props: { model: Object, rules: Object, labelPosition: String },
  setup(_props: unknown, { expose }: { expose: (_api: object) => void }) {
    expose({
      validate: (cb?: (_isValid: boolean) => void) => {
        if (cb) cb(true);
        return Promise.resolve(true);
      },
    });
  },
  template: "<form class='el-form-stub'><slot /></form>",
};

const formItemStub = {
  name: "ElFormItem",
  props: { label: String, prop: String },
  template:
    "<div class='el-form-item-stub'><label class='form-item-label'>{{ label }}</label><div class='form-item-content'><slot /></div></div>",
};

const inputStub = {
  name: "ElInput",
  props: { modelValue: String, placeholder: String, type: String },
  template: "<div class='el-input-stub'><slot name='prefix' /><input /></div>",
};

const dialogStub = {
  name: "ElDialog",
  props: { modelValue: Boolean, width: String },
  template: "<div class='el-dialog-stub'><slot /></div>",
};

const checkboxStub = {
  name: "ElCheckbox",
  props: { modelValue: Boolean },
  template: "<label class='el-checkbox-stub'><slot /></label>",
};

function mountLogin() {
  return shallowMount(Login, {
    global: {
      stubs: {
        "el-form": formStub,
        "el-form-item": formItemStub,
        "el-input": inputStub,
        "el-dialog": dialogStub,
        "el-checkbox": checkboxStub,
      },
    },
  });
}

/* ---------------------------------------------------------------------------- */
describe("Login.vue 新版结构（品牌栏 / 四步工作流 / 徽章）", () => {
  it("渲染品牌主张与四步工作流，文案与设计稿一致", () => {
    const wrapper = mountLogin();
    expect(wrapper.find(".brand-h1").text().replace(/\s+/g, " ")).toContain(
      "研究关键词，生产内容",
    );
    const steps = wrapper.findAll(".step");
    expect(steps).toHaveLength(4);
    expect(steps.map((s) => s.find(".step-n").text())).toEqual([
      "01",
      "02",
      "03",
      "04",
    ]);
    expect(steps[0].find(".step-t").text()).toBe("关键词研究与选题聚类");
  });

  it("三枚徽章文案逐字一致，且都带 nowrap 钩子（.chip-t）", () => {
    const wrapper = mountLogin();
    const chips = wrapper.findAll(".chip");
    expect(chips).toHaveLength(3);
    expect(chips.map((c) => c.find(".chip-t").text())).toEqual([
      "GEO/SEO 优化",
      "AI 内容生成",
      "网站审计",
    ]);
  });

  it("登录页使用双层铅字 SVG，保留品牌名和原始宽高比", () => {
    const wrapper = mountLogin();
    expect(wrapper.find(".brand-lock").exists()).toBe(true);
    const img = wrapper.find(".brand-lock-img");
    expect(img.exists()).toBe(true);
    expect(img.attributes("src")).toMatch(/login-logo-ag-stacked\.svg$/);
    expect(img.attributes("alt")).toBe("Autograph.ai");
    expect(img.attributes("width")).toBe("740");
    expect(img.attributes("height")).toBe("126");
  });

  it("旧版装饰元素全部移除（硬约束：零命中）", () => {
    const wrapper = mountLogin();
    const html = wrapper.html();
    for (const legacy of [
      "logo-mask",
      "logo-ring",
      "floating-orb",
      "system-status",
      "future-bg",
      "tech-grid",
      "tech-glow",
      "visual-decor",
      "window-controls",
      "logo-contain",
      "brand-display",
      "feature-tag",
    ]) {
      expect(html, `旧元素 ${legacy} 仍在模板中`).not.toContain(legacy);
    }
    // 假状态文案与等宽小字装饰必须消失
    expect(html).not.toContain("系统运行中");
  });

  it("表单标题走品牌紫令牌，不再引用 --action-primary", () => {
    const styleBlock = STYLE_BLOCK;
    const h2Rule = CSS_RULES.filter((r) =>
      selectorsOf(r.selector).includes(".auth-head h2"),
    );
    expect(h2Rule.length).toBeGreaterThan(0);
    const baseColor = h2Rule[0].decls.color;
    expect(baseColor).toContain("--auth-brand-700");
    expect(styleBlock).not.toContain("--action-primary");
  });

  it("登录表单字段标签可见（13/600），字段仍在 el-form 内", () => {
    const wrapper = mountLogin();
    const labels = wrapper.findAll(".form-item-label").map((l) => l.text());
    expect(labels).toContain("用户名或邮箱");
    expect(labels).toContain("密码");
    expect(wrapper.find("form.el-form-stub").exists()).toBe(true);
  });

  it("两个弹窗仍以 future-dialog 暴露（z-index override 依赖该 class）", () => {
    expect(STYLE_BLOCK).toContain(".el-overlay:has(.future-dialog)");
    const wrapper = mountLogin();
    const dialogs = wrapper.findAll(".el-dialog-stub");
    expect(dialogs.length).toBe(2);
  });
});

/* ---------------------------------------------------------------------------- */
describe("行为契约保持不变（改版只动视觉）", () => {
  beforeEach(() => {
    pushMock.mockClear();
    loginMock.mockClear();
    registerMock.mockClear();
    vi.useRealTimers();
  });

  it("登录成功后经 resolveRedirectTarget 回跳，且调用方式仍是 userStore.login(form)", async () => {
    vi.useFakeTimers();
    const wrapper = mountLogin();
    const cta = wrapper.find("button.btn-cta");
    await cta.trigger("click");
    // validate 回调是同步的，但要等一个 microtask 让 await 链推进
    await Promise.resolve();
    await Promise.resolve();
    expect(loginMock).toHaveBeenCalledTimes(1);
    expect(loginMock.mock.calls[0][0]).toMatchObject({
      username: "",
      password: "",
    });
    // 500ms 后才 push
    expect(pushMock).not.toHaveBeenCalled();
    vi.advanceTimersByTime(500);
    // redirect 为站内绝对路径 → 原样保留（防开放重定向逻辑未改）
    expect(pushMock).toHaveBeenCalledWith("/dashboard?tab=geo");
    vi.useRealTimers();
  });

  it("登录页仍预加载 logo（LCP），href 与模板一致", async () => {
    document.head.innerHTML = "";
    const wrapper = mountLogin();
    await wrapper.vm.$nextTick();
    const link = document.head.querySelector<HTMLLinkElement>(
      'link[rel="preload"]',
    );
    expect(link).not.toBeNull();
    const href = link?.getAttribute("href");
    // 预加载 URL 必须与模板里 <img> 用的是同一个构建产物（改版后是构建期引入的
    // SVG，路径由 Vite 生成，不能写死字面量；但必须确认它确实是新的 logo 资源）
    expect(href).toBe(wrapper.find(".brand-lock-img").attributes("src"));
    expect(href).toMatch(/login-logo-ag-stacked\.svg$/);
    expect(link?.getAttribute("type")).toBe("image/svg+xml");
    // jsdom 未实现 HTMLLinkElement.as 的 IDL→attribute 反射，故断言属性赋值
    expect(link?.as).toBe("image");
  });
});

/* ----------------------------------------------------------------------------
 * 3. CSS 契约：解析真实样式源码，按四档视口求解
 * -------------------------------------------------------------------------- */
describe("CSS 契约：P0 裁切根治与品牌紫体系", () => {
  it("根容器不再有 overflow:hidden + 固定 height:100vh 组合", () => {
    for (const width of VIEWPORTS) {
      const decls = declsFor(CSS_RULES, ".auth-page", width);
      const height = decls.height ?? "";
      const overflow = decls.overflow ?? "";
      expect(height).not.toContain("100vh");
      expect(overflow).not.toContain("hidden");
      // 不裁剪且纵向可滚动
      expect(decls["overflow-y"]).toBe("auto");
      expect(decls["min-height"]).toBe("100dvh");
      expect(decls.position).toBe("fixed");
    }
  });

  it("卡片用 margin:auto 居中 ⇒ 内容高于视口时顶边归零（y ≥ 0）", () => {
    for (const width of VIEWPORTS) {
      const decls = declsFor(CSS_RULES, ".auth-shell", width);
      expect(decls.margin).toBe("auto");
    }
  });

  it("全文件零 backdrop-filter（线上实测已失效，不得作为视觉手段）", () => {
    expect(STYLE_BLOCK).not.toMatch(/backdrop-filter/);
    expect(SFC_SOURCE).not.toMatch(/backdrop-filter\s*:/);
  });

  it("徽章枚内文案永不折行：nowrap + min-width:max-content + 容器 flex-wrap", () => {
    for (const width of VIEWPORTS) {
      const chip = declsFor(CSS_RULES, ".chip", width);
      expect(chip["white-space"]).toBe("nowrap");
      expect(chip["min-width"]).toBe("max-content");
      expect(chip["flex"]).toContain("0 0 auto");
      const container = declsFor(CSS_RULES, ".brand-chips", width);
      expect(container["flex-wrap"]).toBe("wrap");
      // 文案节点自身也不折行
      const t = declsFor(CSS_RULES, ".chip-t", width);
      expect(t["white-space"]).toBe("nowrap");
    }
  });

  it("四档宽度下均无横向溢出（外壳 + 两侧留白 ≤ 视口宽）", () => {
    for (const width of VIEWPORTS) {
      const page = declsFor(CSS_RULES, ".auth-page", width);
      const shell = declsFor(CSS_RULES, ".auth-shell", width);
      const padding = px(page.padding);
      const maxWidth = px(shell["max-width"]);
      expect(Number.isNaN(padding)).toBe(false);
      // ≤480 铺满：padding 0 + max-width:none ⇒ 内容宽度 = 视口宽
      const shellWidth = Number.isNaN(maxWidth)
        ? width
        : Math.min(maxWidth, width - padding * 2);
      expect(shellWidth + padding * 2).toBeLessThanOrEqual(width);
    }
  });

  it("四档宽度下徽章行数符合设计基线（整枚换行允许，文案不折行）", () => {
    // 徽章实测宽度：桌面 12px 字体 127 / 109 / 94；≤480（11.5px 字体）118 / 101 / 86
    // 设计规范 §8.1：窗口更窄时整枚下移换行，枚内文案永不折断。
    const EXPECTED_ROWS: Record<number, number> = {
      1440: 1,
      1024: 2, // 品牌栏收窄到 412px（内宽 332 < 需 346），与原型同档实测一致
      768: 1,
      390: 1,
    };

    for (const width of VIEWPORTS) {
      const page = declsFor(CSS_RULES, ".auth-page", width);
      const shell = declsFor(CSS_RULES, ".auth-shell", width);
      const brand = declsFor(CSS_RULES, ".auth-brand", width);
      const chips = declsFor(CSS_RULES, ".brand-chips", width);
      const lockWidth = px(declsFor(CSS_RULES, ".brand-lock", width).width);

      const cipherWidths = width <= 480 ? [118, 101, 86] : [127, 109, 94];
      const gap = px(chips.gap) || 8;
      const needed =
        cipherWidths.reduce((a, b) => a + b, 0) +
        gap * (cipherWidths.length - 1);

      const padding = px(page.padding);
      const maxWidth = px(shell["max-width"]);
      const shellWidth = Number.isNaN(maxWidth)
        ? width - padding * 2
        : Math.min(maxWidth, width - padding * 2);

      // 双栏时徽章可用宽取决于品牌栏弹性基准（flex-basis / flex 简写第三值），
      // 单列（≤950，品牌栏转 row）时才取决于整卡内宽减去 logo 与间距。
      const flexShorthand = brand.flex ? brand.flex.split(/\s+/) : [];
      const brandBasis = px(
        brand["flex-basis"] ??
          flexShorthand[2] ??
          CSS_RULES.filter(
            (r) =>
              selectorsOf(r.selector).includes(".auth-brand") && r.decls.flex,
          ).map((r) => r.decls.flex.split(/\s+/)[2])[0],
      );
      const brandPad = brand.padding.split(/\s+/).map(px);
      const brandPadX = brandPad.length === 1 ? brandPad[0] : brandPad[1];

      const isStacked = brand["flex-direction"] === "row";
      const available = isStacked
        ? shellWidth - brandPadX * 2 - lockWidth - px(brand.gap || "16")
        : brandBasis - brandPadX * 2;

      // 行数 = 需要几行才放得下（flex-wrap:wrap + 每枚 flex:0 0 auto）
      const rows = available >= needed ? 1 : 2;
      expect(
        rows,
        `${width}px 视口：品牌栏可用宽 ${available}px / 需要 ${needed}px`,
      ).toBe(EXPECTED_ROWS[width]);
      // 无论几行，枚内文案都不折行（上一条用例已声明 nowrap + max-content；
      // 这里再保证单枚宽度不会被压到文字宽度以下）
      expect(available + 1).toBeGreaterThan(cipherWidths[0]);
    }
  });

  it("表单列在四档下不窄于设计下限（384 / 352 / 400 / 全宽）", () => {
    const EXPECTED: Record<number, number> = {
      1440: 384,
      1024: 352,
      768: 400,
      390: 358,
    };
    for (const width of VIEWPORTS) {
      const page = declsFor(CSS_RULES, ".auth-page", width);
      const shell = declsFor(CSS_RULES, ".auth-shell", width);
      const panel = declsFor(CSS_RULES, ".auth-panel", width);
      const col = declsFor(CSS_RULES, ".auth-col", width);

      const padding = px(page.padding);
      const maxWidth = px(shell["max-width"]);
      const shellWidth = Number.isNaN(maxWidth)
        ? width - padding * 2
        : Math.min(maxWidth, width - padding * 2);
      const panelPad = panel.padding.split(/\s+/).map(px);
      const panelPadX = panelPad.length === 1 ? panelPad[0] : panelPad[1];
      const colMax = px(col["max-width"]);
      const colWidth = Number.isNaN(colMax)
        ? shellWidth - panelPadX * 2
        : Math.min(colMax, shellWidth - panelPadX * 2);
      expect(colWidth, `${width}px 视口表单列宽`).toBeGreaterThanOrEqual(
        EXPECTED[width],
      );
    }
  });
});
