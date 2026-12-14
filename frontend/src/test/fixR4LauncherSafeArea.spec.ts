/**
 * FIX-R4 回归用例：Agent 浮球不得遮挡页面可交互元素（安全区契约）
 *
 * 缺陷（QA-R2 §四 N-新2，P1）：`.agent-launcher`（固定浮层，右下 56×56、24px 底距、
 * z-index 2000）与 `/geo/chat` 的 `.send-btn`（48×48）完全重合 —— 真实鼠标点按钮中心
 * 会点到浮球（三视口 100% 覆盖）。
 *
 * 为什么这里锁「样式契约」而不是「几何结果」：
 *   jsdom 没有布局引擎（getBoundingClientRect 恒为 0、elementFromPoint 不存在），
 *   无法复现「矩形相交 + 中心点命中」这种几何遮挡。真实几何由
 *   workspace/residual-2026-12-10/fix-r4-evidence/probe-launcher-overlap.mjs
 *   在真实 Chrome 中实测（三视口 × 11 路由，before/after 对照见 FIX-R4-report.md）。
 *
 * 本用例守的是产生正确几何的**单一来源**：
 *   浮球几何（size / offset）与页面内容底部安全区必须来自同一组令牌，
 *   且安全区必须由令牌推导（calc），不得各自写死 px —— 各自写死正是原缺陷成因
 *   （浮球位置写在组件内联样式里，与页面内容布局毫无关联）。
 *
 * 变异防线（改坏任一项 ⇒ 必须转红）：
 *   1) `.app-main` 的 padding-bottom 去掉 var(--app-content-bottom-gutter) ⇒ 红
 *   2) `.agent-launcher` 的 bottom/right 改回写死 24px ⇒ 红
 *   3) `.launcher-btn` 的 width/height 改回写死 56px ⇒ 红
 *   4) 安全区令牌的 calc 少算一个分量（尺寸/底距/间隙）⇒ 红
 *   5) 小屏媒体查询把 padding 归零 ⇒ 红
 *   6) `.agent-panel` 不再让出安全区 ⇒ 红（面板展开时浮球压在面板自己的发送键上）
 *   7) 浮球几何改回组件内联样式（launcherStyle）⇒ 红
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

/** 抽 .vue 的 <style> 块（含 scoped） */
function styleOf(vue: string): string {
  const m = vue.match(/<style[^>]*>([\s\S]*?)<\/style>/);
  return m ? m[1] : "";
}

/** 取某个选择器的所有声明块 body（宽松匹配，支持嵌套 & 前缀） */
function ruleBodies(css: string, selector: string): string[] {
  const out: string[] = [];
  const re = /([^{}]+)\{([^{}]*)\}/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(css))) {
    const sel = m[1].replace(/\s+/g, " ").trim();
    if (sel.split(",").some((s) => s.trim().endsWith(selector) || s.trim() === selector)) {
      out.push(m[2]);
    }
  }
  return out;
}

function declOf(body: string, prop: string): string | null {
  const re = new RegExp(`(?:^|[;{\\s])${prop}\\s*:\\s*([^;]+)`, "i");
  const m = body.match(re);
  return m ? m[1].trim() : null;
}

const SAFE_AREA_CSS = read("styles/components/agent-launcher-safe-area.css");
const LAYOUT = styleOf(read("layout/Layout.vue"));
const LAUNCHER = styleOf(read("components/Agent/AgentLauncher.vue"));
const LAUNCHER_VUE = read("components/Agent/AgentLauncher.vue");
const PANEL = styleOf(read("components/Agent/AgentPanel.vue"));

describe("FIX-R4 · 浮球安全区令牌（单一来源）", () => {
  it("安全区令牌必须由「浮球尺寸 + 底距 + 间隙」推导，不得写死", () => {
    // 变异防线 4：calc 里少任何一个分量 ⇒ 红
    const gutter = declOf(SAFE_AREA_CSS, "--app-content-bottom-gutter");
    expect(gutter, "缺少 --app-content-bottom-gutter 定义").not.toBeNull();
    const norm = gutter!.replace(/\s+/g, " ");
    expect(norm, "安全区必须用 calc 推导").toContain("calc(");
    expect(norm, "必须引用浮球尺寸").toContain("var(--agent-launcher-size)");
    expect(norm, "必须引用浮球底距").toContain("var(--agent-launcher-offset)");
    expect(norm, "必须引用视觉间隙").toContain("var(--agent-launcher-gap)");
  });

  it("浮球几何令牌与安全区令牌数值自洽（56 + 24 + 8 = 88）", () => {
    // 变异防线：改了浮球尺寸却不同步安全区 ⇒ 红
    const num = (name: string): number => {
      const v = declOf(SAFE_AREA_CSS, name);
      expect(v, `缺少 ${name}`).not.toBeNull();
      const m = v!.match(/^(\d+(?:\.\d+)?)px$/);
      expect(m, `${name} 必须是 px 数值`).not.toBeNull();
      return Number(m![1]);
    };
    const size = num("--agent-launcher-size");
    const offset = num("--agent-launcher-offset");
    const gap = num("--agent-launcher-gap");
    // 缺陷复现值：浮球 56×56、底距 24 ⇒ 安全区必须覆盖到 56+24=80 以上
    expect(size).toBe(56);
    expect(offset).toBe(24);
    expect(gap).toBeGreaterThan(0);
    expect(size + offset + gap).toBe(88);
  });

  it("样式入口必须引入安全区令牌（否则令牌不生效、calc 全部回落）", () => {
    const entry = read("styles/index.css");
    expect(entry).toContain("agent-launcher-safe-area.css");
  });
});

describe("FIX-R4 · 页面外壳为浮球预留底部安全区", () => {
  it(".app-main 必须用令牌预留底部安全区（不是写死 88px，也不是 0）", () => {
    const bodies = ruleBodies(LAYOUT, ".app-main");
    expect(bodies.length, "找不到 .app-main 规则").toBeGreaterThan(0);
    const withPad = bodies.find((b) => /padding/i.test(b));
    expect(withPad, ".app-main 缺少 padding 声明").toBeTruthy();
    const pad = declOf(withPad!, "padding") ?? declOf(withPad!, "padding-bottom");
    expect(pad, "找不到底部 padding").not.toBeNull();
    const norm = pad!.replace(/\s+/g, " ");
    expect(norm, "底部安全区必须消费全局令牌").toContain("var(--app-content-bottom-gutter");
    expect(norm, "底部安全区不得写死像素").not.toMatch(/\b88px\b(?!\s*\))/);
  });

  it("小屏媒体查询不得把底部安全区归零（否则移动端重现同类遮挡）", () => {
    // 变异防线 5：小屏 padding: 0 ⇒ 红
    const mediaBlocks = [...LAYOUT.matchAll(/@media[^{]+\{([\s\S]*?)\n\}/g)].map((m) => m[1]);
    expect(mediaBlocks.length).toBeGreaterThan(0);
    for (const block of mediaBlocks) {
      for (const body of ruleBodies(block, ".app-main")) {
        const pad = declOf(body, "padding");
        if (pad === null) continue;
        expect(pad.replace(/\s+/g, " "), "小屏不得把 .app-main 的 padding 归零").toContain(
          "var(--app-content-bottom-gutter",
        );
      }
    }
  });

  it("Agent 面板展开时同样让出安全区（浮球压在面板自己的发送键上）", () => {
    // 变异防线 6：删掉 .agent-panel 的 padding-bottom ⇒ 红
    const bodies = ruleBodies(PANEL, ".agent-panel");
    expect(bodies.length, "找不到 .agent-panel 规则").toBeGreaterThan(0);
    const pad = bodies.map((b) => declOf(b, "padding-bottom")).find(Boolean);
    expect(pad, ".agent-panel 未让出底部安全区").toBeTruthy();
    expect(pad!.replace(/\s+/g, " ")).toContain("var(--app-content-bottom-gutter");
  });
});

describe("FIX-R4 · 浮球几何取自同一组令牌（不得回退内联写死）", () => {
  it(".agent-launcher 的 bottom/right 必须用 --agent-launcher-offset", () => {
    // 变异防线 2：改回写死 24px ⇒ 红
    const body = ruleBodies(LAUNCHER, ".agent-launcher")[0];
    expect(body, "找不到 .agent-launcher 规则").toBeTruthy();
    for (const prop of ["bottom", "right"]) {
      const v = declOf(body!, prop);
      expect(v, `.agent-launcher 缺少 ${prop}`).not.toBeNull();
      expect(v!, `${prop} 必须取自令牌`).toContain("var(--agent-launcher-offset");
    }
  });

  it(".launcher-btn 的尺寸必须用 --agent-launcher-size", () => {
    // 变异防线 3：改回写死 56px ⇒ 红
    const body = ruleBodies(LAUNCHER, ".launcher-btn")[0];
    expect(body, "找不到 .launcher-btn 规则").toBeTruthy();
    for (const prop of ["width", "height"]) {
      const v = declOf(body!, prop);
      expect(v, `.launcher-btn 缺少 ${prop}`).not.toBeNull();
      expect(v!, `${prop} 必须取自令牌`).toContain("var(--agent-launcher-size");
    }
  });

  it("组件不得再用内联 launcherStyle 写死几何", () => {
    // 变异防线 7：恢复 :style="launcherStyle" + 写死 px ⇒ 红
    expect(LAUNCHER_VUE).not.toContain(':style="launcherStyle"');
    expect(LAUNCHER_VUE, "不得再出现写死 56px 的几何内联").not.toMatch(/'--launcher-size':\s*'56px'/);
    expect(LAUNCHER_VUE, "不得再出现写死 24px 的几何内联").not.toMatch(/'--launcher-bottom':\s*'24px'/);
  });
});

describe("FIX-R4 · 浮球组件本身仍可用（安全区不能把它挤出可点范围）", () => {
  it("真实挂载：浮球渲染出可点按钮，点击可切换面板；并记录 jsdom 无法复现几何遮挡", async () => {
    const { mount } = await import("@vue/test-utils");
    const { createPinia, setActivePinia } = await import("pinia");
    setActivePinia(createPinia());
    const { default: AgentLauncher } = await import("@/components/Agent/AgentLauncher.vue");
    const { useAgentStore } = await import("@/stores/agent");

    const wrapper = mount(AgentLauncher, {
      global: { stubs: { "el-tooltip": { template: "<span><slot /></span>" } } },
    });
    // 组件用 <Teleport to="body"> 渲染（避免被布局容器裁切）⇒ 必须到 body 上查节点
    const rootEl = document.body.querySelector(".agent-launcher");
    expect(rootEl, "浮球根节点未渲染").not.toBeNull();
    const btnEl = document.body.querySelector('[data-testid="agent-launcher-btn"]');
    expect(btnEl, "浮球按钮未渲染").not.toBeNull();

    const agentStore = useAgentStore();
    expect(agentStore.visible).toBe(false);
    (btnEl as HTMLElement).click();
    await new Promise((r) => setTimeout(r, 0));
    expect(agentStore.visible, "点击浮球必须能打开面板（浮球可用）").toBe(true);

    // 关键：jsdom 无法给出几何 —— 这正是本缺陷必须用真浏览器探针取证的原因。
    // 若哪天 jsdom 真的能算了，这里会转红，提醒把几何断言从探针搬回单测。
    const rect = rootEl!.getBoundingClientRect();
    expect(rect.width, "jsdom 不做布局（宽度恒为 0）").toBe(0);
    const hit = (
      document as unknown as { elementFromPoint?: (x: number, y: number) => Element | null }
    ).elementFromPoint;
    const hitResult = typeof hit === "function" ? hit.call(document, 1, 1) : null;
    expect(hitResult, "jsdom 无命中测试能力（elementFromPoint 不存在或恒 null）").toBeNull();

    wrapper.unmount();
  });
});
