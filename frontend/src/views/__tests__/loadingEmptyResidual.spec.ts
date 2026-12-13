/**
 * FE-R1a · 加载态 / 空态闪烁组回归测试
 *
 * 覆盖验收（卡体）：
 * - N3  品牌档案列表：数据返回前**只显示加载态**，不闪「暂无品牌档案」；空数据才显示空态
 * - N6  追踪器「最近运行」：加载中显示骨架（不是「…」），拿不到时显示「—」
 * - N4  仪表盘成本趋势：趋势请求返回即收敛，不长时间停在「加载中...」
 * - C-G3 空态区收敛且有引导文案：/geo/brands、仪表盘 E-E-A-T 卡下
 * - C-M3 首屏骨架：导航待定且未渲染过页面时出骨架，渲染过之后不再出
 * - C-M3 pill 内边距：pill 用直边胶囊令牌 + 有横向内边距（不贴边）
 *
 * 每条用例都设计成「改回旧写法就转红」，理由写在各用例上。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { mount, shallowMount, flushPromises } from "@vue/test-utils";

// ---------------------------------------------------------------- N3 品牌档案
const { profilesList } = vi.hoisted(() => ({ profilesList: vi.fn() }));

vi.mock("@/api/modules/brandProfiles", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("@/api/modules/brandProfiles")>();
  return {
    ...actual,
    brandProfiles: {
      ...actual.brandProfiles,
      list: profilesList,
    },
  };
});

// ------------------------------------------------- N6 追踪器 / C-G3 品牌追踪
const { listTrackers, listRuns } = vi.hoisted(() => ({
  listTrackers: vi.fn(),
  listRuns: vi.fn(),
}));

vi.mock("@/api/modules/aiVisibility", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("@/api/modules/aiVisibility")>();
  return {
    ...actual,
    listTrackers,
    listRuns,
    patchTracker: vi.fn(),
    getTrackerDetail: vi.fn(),
    createRun: vi.fn(),
    createTracker: vi.fn(),
  };
});

const { getTracked, getTrend } = vi.hoisted(() => ({
  getTracked: vi.fn(),
  getTrend: vi.fn(),
}));

vi.mock("@/api/modules/geoDashboard", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("@/api/modules/geoDashboard")>();
  return {
    ...actual,
    brandTracking: { ...actual.brandTracking, getTracked, getTrend },
  };
});

vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("vue-router")>();
  return {
    ...actual,
    useRouter: () => ({ push: vi.fn() }),
    useRoute: () => ({ params: {}, query: {} }),
  };
});

vi.mock("@/stores/app", () => ({
  useAppStore: () => ({ isMobile: false, sidebar: { opened: true } }),
}));

import BrandProfile from "@/views/BrandProfile/index.vue";
import BrandTracking from "@/views/GEO/BrandTracking.vue";
import AIVisibilityTracker from "@/views/GEO/AIVisibilityTracker.vue";
import { shouldShowBootSkeleton } from "@/utils/route-pending";

beforeEach(() => {
  vi.clearAllMocks();
  listRuns.mockResolvedValue({ runs: [] });
  listTrackers.mockResolvedValue({ trackers: [], total: 0 });
  getTracked.mockResolvedValue({ data: { brands: [] } });
  getTrend.mockResolvedValue({ data: { trend: [] } });
});

describe("N3 · 品牌档案列表加载中不闪空态", () => {
  it("请求未返回时只渲染加载骨架，且**不出现**「暂无品牌档案」文案", async () => {
    // 挂起请求，让组件停在首帧 + 加载中
    let resolveList!: (v: unknown) => void;
    profilesList.mockReturnValue(
      new Promise((r) => {
        resolveList = r;
      }),
    );

    const wrapper = shallowMount(BrandProfile, {
      global: {
        stubs: {
          PageHeader: true,
          "el-card": { template: "<div><slot name='header'/><slot/></div>" },
        },
      },
    });
    await flushPromises();

    // 加载态在、空态不在（变异：把 v-if="loading" 骨架删掉 ⇒ 立刻命中 v-else 空态 ⇒ 本条转红）
    expect(wrapper.find('[data-testid="profiles-loading"]').exists()).toBe(true);
    expect(wrapper.text()).not.toContain("暂无品牌档案");
    expect(wrapper.find("table").exists()).toBe(false);

    resolveList({ data: [] });
    await flushPromises();
    wrapper.unmount();
  });

  it("数据返回为空时才显示空态（加载态消失）", async () => {
    profilesList.mockResolvedValue({ data: [] });

    const wrapper = shallowMount(BrandProfile, {
      global: {
        stubs: {
          PageHeader: true,
          "el-card": { template: "<div><slot name='header'/><slot/></div>" },
          "el-empty": { template: '<div class="empty">{{ description }}</div>', props: ["description"] },
        },
      },
    });
    await flushPromises();

    expect(wrapper.find('[data-testid="profiles-loading"]').exists()).toBe(false);
    // 变异：若把空态条件写成 profiles.length===0 而不区分 loading ⇒ 上一轮首帧就会命中空态
    expect(wrapper.text()).toContain("暂无品牌档案");
    wrapper.unmount();
  });

  it("数据非空时渲染表格，不渲染空态", async () => {
    profilesList.mockResolvedValue({
      data: [{ id: 1, name: "档案A", status: "active", current_version: 2 }],
    });

    const wrapper = shallowMount(BrandProfile, {
      global: {
        stubs: {
          PageHeader: true,
          "el-card": { template: "<div><slot name='header'/><slot/></div>" },
          "el-table": {
            template: '<div class="table" :data-count="data.length"></div>',
            props: ["data"],
          },
        },
      },
    });
    await flushPromises();

    expect(wrapper.find(".table").attributes("data-count")).toBe("1");
    expect(wrapper.text()).not.toContain("暂无品牌档案");
    wrapper.unmount();
  });
});

describe("N6 · 追踪器「最近运行」加载中显示骨架而非「…」", () => {
  const tracker = {
    id: 11,
    name: "追踪器A",
    campaign_id: 1,
    brand_profile_id: 1,
    engines: ["perplexity"],
    schedule_interval: "daily",
    enabled: true,
    next_run_at: null,
    last_run_id: 77,
    last_skip_reason: null,
    created_at: "2026-12-01T00:00:00Z",
    updated_at: "2026-12-01T00:00:00Z",
  };

  /**
   * ⛔ 不要自定义 el-table stub：那会断掉 el-table-column 的 provide/inject 链
   *    （报 `Cannot use 'in' operator to search for 'tableId' in null`）。
   * 这里用真实 el-table + narrow stubs：只 stub 与本用例无关的重组件，
   * 让「最近运行」列的作用域插槽真正渲染出来。
   */
  const mountTracker = (stubs: Record<string, unknown> = {}) =>
    mount(AIVisibilityTracker, {
      global: {
        stubs: {
          PageHeader: true,
          AITrackerDrawer: true,
          TrackerDrawer: true,
          "el-icon": true,
          "el-tooltip": true,
          "el-switch": true,
          "el-pagination": true,
          "el-select": true,
          "el-option": true,
          "el-input": true,
          "el-button": true,
          "el-tag": true,
          "el-link": true,
          "el-drawer": true,
          "el-form": true,
          "el-form-item": true,
          ...stubs,
        },
      },
    });

  afterEach(() => {
    // 清理挂起的 listRuns（用例 1 故意留了一个永不 resolve 的 promise）
    vi.clearAllMocks();
  });

  it("最近运行时间在途时渲染骨架条，且表格里**不出现**「…」占位", async () => {
    listTrackers.mockResolvedValue({ trackers: [tracker], total: 1 });
    // 让 listRuns 一直挂起 ⇒ 该行「最近运行」停在加载中
    listRuns.mockReturnValue(new Promise(() => {}));

    const wrapper = mountTracker();
    await flushPromises();

    // 变异：把 v-if="isLastRunPending(row)" 骨架删掉、lastRunText 恢复返回 "…" ⇒ 本条转红
    expect(wrapper.find('[data-testid="last-run-loading"]').exists()).toBe(true);
    expect(wrapper.text()).not.toContain("…");
    wrapper.unmount();
  });

  it("数据返回后显示真实时间；拿不到时间时显示「—」而不是「…」", async () => {
    listTrackers.mockResolvedValue({ trackers: [tracker], total: 1 });
    // runs 里没有匹配的 run ⇒ 拿不到时间
    listRuns.mockResolvedValue({ runs: [] });

    const wrapper = mountTracker();
    await flushPromises();
    await flushPromises();

    expect(wrapper.find('[data-testid="last-run-loading"]').exists()).toBe(false);
    const lastRun = wrapper.find('[data-testid="last-run"]');
    expect(lastRun.exists()).toBe(true);
    expect(lastRun.text()).toBe("—");
    expect(wrapper.text()).not.toContain("…");
    wrapper.unmount();
  });

  it("拿到时间后显示格式化时间（真实值，不是占位）", async () => {
    listTrackers.mockResolvedValue({ trackers: [tracker], total: 1 });
    listRuns.mockResolvedValue({
      runs: [{ id: 77, created_at: "2026-12-10T08:30:00Z" }],
    });

    const wrapper = mountTracker();
    await flushPromises();
    await flushPromises();

    const lastRun = wrapper.find('[data-testid="last-run"]');
    expect(lastRun.exists()).toBe(true);
    expect(lastRun.text()).not.toBe("—");
    expect(lastRun.text()).not.toBe("…");
    expect(lastRun.text().length).toBeGreaterThan(0);
    wrapper.unmount();
  });
});

describe("C-G3/N3 · /geo/brands 空态收敛且有引导文案", () => {
  it("加载中只渲染骨架，不闪「还没有追踪中的品牌」", async () => {
    getTracked.mockReturnValue(new Promise(() => {}));

    const wrapper = mount(BrandTracking, {
      global: {
        stubs: {
          PageHeader: true,
          "el-card": { template: "<div><slot name='header'/><slot/></div>" },
        },
      },
    });
    await flushPromises();

    expect(wrapper.find('[data-testid="brands-loading"]').exists()).toBe(true);
    expect(wrapper.text()).not.toContain("还没有追踪中的品牌");
    wrapper.unmount();
  });

  it("无品牌时渲染引导块：有标题 + 说明 + 分步指引 + 可点的添加按钮", async () => {
    getTracked.mockResolvedValue({ data: { brands: [] } });

    const wrapper = mount(BrandTracking, {
      global: {
        stubs: {
          PageHeader: true,
          "el-card": { template: "<div><slot name='header'/><slot/></div>" },
        },
      },
    });
    await flushPromises();

    const empty = wrapper.find('[data-testid="brands-empty"]');
    expect(empty.exists()).toBe(true);

    // 变异：改回孤立 <el-empty description="暂无追踪的品牌"/> ⇒ 下面三条全转红
    const text = empty.text();
    expect(text).toContain("还没有追踪中的品牌");
    expect(text.length).toBeGreaterThan(80); // 有实质说明，不是一行字留白
    expect(empty.findAll("li").length).toBeGreaterThanOrEqual(3); // 分步引导
    // 引导必须可操作：点按钮能打开添加弹窗
    const buttons = empty.findAll("button");
    expect(buttons.length).toBeGreaterThanOrEqual(1);
    await buttons[buttons.length - 1].trigger("click");
    expect((wrapper.vm as any).showAddDialog).toBe(true);
    wrapper.unmount();
  });

  it("有品牌时渲染卡片网格，不渲染空态", async () => {
    getTracked.mockResolvedValue({
      data: {
        brands: [
          { id: 1, name: "品牌A", status: "active", mentions_count: 3, last_checked: "2026-12-10" },
        ],
      },
    });

    const wrapper = mount(BrandTracking, {
      global: {
        stubs: {
          PageHeader: true,
          "el-card": { template: "<div><slot name='header'/><slot/></div>" },
        },
      },
    });
    await flushPromises();

    expect(wrapper.find(".brands-grid").exists()).toBe(true);
    expect(wrapper.find('[data-testid="brands-empty"]').exists()).toBe(false);
    expect(wrapper.find('[data-testid="brands-loading"]').exists()).toBe(false);
    wrapper.unmount();
  });
});

describe("C-M3 · 首屏骨架衔接（导航待定 + 首次渲染语义）", () => {
  it("首次导航待定时该显示骨架；真实页面渲染过之后不再显示", () => {
    // 纯状态机语义：变异把 shouldShowBootSkeleton 改成只看 isPending ⇒ 第二条断言转红
    expect(shouldShowBootSkeleton(true, false)).toBe(true);
    expect(shouldShowBootSkeleton(true, true)).toBe(false);
    expect(shouldShowBootSkeleton(false, false)).toBe(false);
  });

  /**
   * 这条守的是**首屏空白窗口**（C-M3 的原始缺陷形态）。
   *
   * 场景：main.js 是 `app.mount()` 立刻挂载，不等 router.isReady()；
   * 而首个导航守卫里有真实网络 await（initializeUser 校验 token）。
   * 若 pending 初值是 false，从挂载到守卫真正执行完这段就是**一屏空白**。
   *
   * 用 vi.resetModules 拿一份**全新模块实例**（其它用例已经把状态翻过了，
   * 直接断言会假通过/假失败）。
   */
  it("模块初始化即处于「导航待定」——首屏不出现空白窗口", async () => {
    vi.resetModules();
    const fresh = await import("@/utils/route-pending");

    // 变异：把 pending 初值改回 ref(false) ⇒ 本条转红
    // （那正是「首屏数秒空白」的成因：挂载后到守卫跑完之间骨架不渲染）
    expect(fresh.routePending.value).toBe(true);
    expect(fresh.routeFirstRendered.value).toBe(false);
    // 首屏骨架此刻应当显示
    expect(
      fresh.shouldShowBootSkeleton(
        fresh.routePending.value,
        fresh.routeFirstRendered.value,
      ),
    ).toBe(true);
  });

  it("settled 只退出待定态，不冒充「首屏已渲染」；首次渲染由 markFirstRendered 单独置位", () => {
    vi.resetModules();
    return import("@/utils/route-pending").then((mod) => {
      // 变异：把 markFirstRendered 合并回 markRouteSettled（旧写法）⇒ 第一条断言转红
      mod.markRouteSettled();
      expect(mod.routePending.value).toBe(false);
      expect(mod.routeFirstRendered.value).toBe(false);

      mod.markRoutePending();
      expect(mod.routePending.value).toBe(true);
      expect(
        mod.shouldShowBootSkeleton(
          mod.routePending.value,
          mod.routeFirstRendered.value,
        ),
      ).toBe(true);

      mod.markFirstRendered();
      expect(mod.routeFirstRendered.value).toBe(true);
      // 首屏已渲染 ⇒ 即便待定也不再出骨架（避免每次切页闪骨架）
      expect(
        mod.shouldShowBootSkeleton(
          mod.routePending.value,
          mod.routeFirstRendered.value,
        ),
      ).toBe(false);

      mod.markRouteSettled();
      expect(mod.routePending.value).toBe(false);
    });
  });
});

describe("C-M3 · 仪表盘 pill 内边距（不贴边）", () => {
  it("pill 走直边胶囊令牌且有横向内边距，不再用被重定义成 50% 的 --radius-full", async () => {
    const { readFileSync } = await import("node:fs");
    const { resolve } = await import("node:path");
    const src = readFileSync(
      resolve(__dirname, "../GEO/Dashboard/index.vue"),
      "utf8",
    );

    // 定位 .summary-trend 规则块
    const start = src.indexOf(".summary-trend {");
    expect(start).toBeGreaterThan(-1);
    // ⛔ 断言必须只看**真实声明**，不能被注释里的说明文字骗过
    //    （注释里会出现 "原先用的 --radius-full" 这类解释，属正常文字，不是违规声明）
    const block = src
      .slice(start, src.indexOf("}", start))
      .replace(/\/\*[\s\S]*?\*\//g, "");

    // 变异：把 border-radius 改回 --radius-full ⇒ 该令牌在 design-system/shadows.css
    // 被重定义为 50%，胶囊渲染成椭圆、文字中线正好落在最宽处 ⇒ 视觉贴边 ⇒ 本条转红
    expect(block).not.toContain("--radius-full");
    expect(block).toContain("--radius-pill");
    // 横向内边距必须是令牌值，不是 8px 这种贴边小值
    expect(block).toMatch(/padding:\s*4px\s+var\(--space-2/);
  });

  it("根因复核：--radius-full 在设计系统里确实是 50%，--radius-pill 才是直边胶囊", async () => {
    const { readFileSync } = await import("node:fs");
    const { resolve } = await import("node:path");
    const shadows = readFileSync(
      resolve(__dirname, "../../styles/design-system/shadows.css"),
      "utf8",
    );

    // 这两条是「选错令牌 ⇒ 椭圆 ⇒ 贴边」这一根因的事实依据；
    // 若有人把 --radius-full 改回 9999px，本条转红，提示重新评估 pill 的令牌选择。
    expect(shadows).toMatch(/--radius-full:\s*50%/);
    expect(shadows).toMatch(/--radius-pill:\s*9999px/);
  });
});

/**
 * C-G3：四处空白区收敛。
 *
 * 这四处都是「空态只占一个角落 + 卡片/栏位照常撑高 ⇒ 大片死空白」，
 * 判据不能只看「有没有文案」，还要看**空态块是否真的撑满了它所在的容器**，
 * 否则就退回「上半部一行字 + 下半屏空白」的原始缺陷形态。
 */
describe("C-G3 · 四处空白区收敛且有引导文案", () => {
  /** 读 .vue 源码并剥掉注释（避免断言被说明文字骗过） */
  const readVueStripped = async (rel: string) => {
    const { readFileSync } = await import("node:fs");
    const { resolve } = await import("node:path");
    const src = readFileSync(resolve(__dirname, rel), "utf8");
    return src.replace(/<!--[\s\S]*?-->/g, "").replace(/\/\*[\s\S]*?\*\//g, "");
  };

  /**
   * 取某选择器在文件里的**所有**规则块。
   *
   * Why 不能用「indexOf(selector + ' {') 取第一个」：本仓大量使用合并选择器
   * （`.input-panel,\n.result-panel { ... }`、`.result-loading,\n.result-empty { ... }`），
   * 第一个命中往往是那个合并块，断言会看错地方（例如 `flex: 1` 在独立的
   * `.result-empty` 块里，合并块里没有 ⇒ 假红）。
   */
  const ruleBlocks = (src: string, selector: string) => {
    const esc = selector.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const re = new RegExp(esc + "\\s*\\{([^}]*)\\}", "g");
    return [...src.matchAll(re)].map((m) => m[1]);
  };

  /** 任一规则块里出现该声明即算成立 */
  const ruleHas = (src: string, selector: string, prop: RegExp) =>
    ruleBlocks(src, selector).some((b) => prop.test(b));

  it("仪表盘 E-E-A-T 空态：紧凑引导块（标题+说明+可点按钮），不再是孤立 el-empty", async () => {
    const src = await readVueStripped("../GEO/Dashboard/index.vue");

    // 变异：改回 <el-empty description="暂无足够样本计算 E-E-A-T" :image-size="60"/>
    // ⇒ 第一条断言转红（那是 ~311px 近空白卡的成因）
    expect(src).toContain('data-testid="eeat-empty"');
    expect(src).not.toMatch(/<el-empty[^>]*暂无足够样本计算 E-E-A-T/);

    // 引导必须三段齐全：标题 / 说明 / 可操作按钮
    const block = src.slice(
      src.indexOf('data-testid="eeat-empty"'),
      src.indexOf("</el-card>", src.indexOf('data-testid="eeat-empty"')),
    );
    expect(block).toMatch(/eeat-empty__title/);
    expect(block).toMatch(/eeat-empty__desc/);
    expect(block).toMatch(/goCreateTracker/); // 引导是「去创建追踪器」，不是干瞪眼

    // 空态块自身必须是紧凑的：⛔ 不得靠 min-height 撑高度（那就是空白本身）
    expect(ruleHas(src, ".eeat-empty", /flex-direction:\s*column/)).toBe(true);
    expect(ruleHas(src, ".eeat-empty", /min-height:\s*(2[0-9]{2}|[3-9][0-9]{2})px/)).toBe(false);
  });

  it("/geo/site-audit 初始态：引导块撑满右栏（flex:1），右栏本身是 flex 列", async () => {
    const src = await readVueStripped("../GEOSiteAudit/GEOSiteAudit.vue");

    // 变异：改回 <el-empty description="输入网站 URL 开始 GEO 审计"/> ⇒ 断言转红
    expect(src).toContain('data-testid="result-placeholder"');
    expect(src).not.toMatch(/<el-empty[^>]*输入网站 URL 开始 GEO 审计/);

    // 引导内容要「说清会产出什么」，不是一行字
    expect(src).toMatch(/result-placeholder__desc/);
    expect(src).toMatch(/result-placeholder__steps/);

    // 关键：撑满所在容器。`flex: 1` 只有父级是 flex 列时才有效，
    // 所以必须同时锁住 .right-section 的 flex 方向 —— 否则父级一变，
    // flex:1 静默失效、空白又回来了，而只断言 flex:1 的用例抓不到。
    expect(ruleHas(src, ".result-placeholder", /flex:\s*1/)).toBe(true);
    expect(ruleHas(src, ".right-section", /display:\s*flex/)).toBe(true);
    expect(ruleHas(src, ".right-section", /flex-direction:\s*column/)).toBe(true);
  });

  it("/geo/eeat 结果区空态：撑满右栏，且右栏在 grid 里必须 stretch", async () => {
    const src = await readVueStripped("../GEO/EEATChecklist.vue");

    // 变异：删掉 result-empty 的引导清单 ⇒ 第一条转红
    expect(src).toContain('data-testid="eeat-result-empty"');
    expect(src).toMatch(/result-empty__steps/);

    expect(ruleHas(src, ".result-empty", /flex:\s*1/)).toBe(true);

    // ⛔ 这是本条真正的鉴别点：
    // .analyze-layout 是 grid 且 align-items: start ⇒ 右栏被压到内容高度，
    // 此时 .result-empty 的 flex:1 撑的是一个已压扁的容器，空白原样保留。
    // 必须有 align-self: stretch 把右栏拉回行高。
    // 变异：删掉 .result-panel 的 align-self: stretch ⇒ 本条转红
    expect(ruleHas(src, ".result-panel", /align-self:\s*stretch/)).toBe(true);

    // 反向锁：容器的 align-items: start 还在（说明上面那条不是空转的）
    expect(ruleHas(src, ".analyze-layout", /align-items:\s*start/)).toBe(true);
  });

  it("/geo/brands 空态收敛：引导块替代孤立 el-empty，且加载中不先判空", async () => {
    const src = await readVueStripped("../GEO/BrandTracking.vue");

    // 变异：改回 <el-empty description="暂无追踪的品牌" :image-size="60"/> ⇒ 转红
    expect(src).toContain('data-testid="brands-empty"');
    expect(src).not.toMatch(/<el-empty[^>]*暂无追踪的品牌/);

    // 骨架必须先于判空（否则首帧闪空态）
    const skeletonAt = src.indexOf('data-testid="brands-loading"');
    const emptyAt = src.indexOf('data-testid="brands-empty"');
    expect(skeletonAt).toBeGreaterThan(-1);
    expect(emptyAt).toBeGreaterThan(-1);
    expect(skeletonAt).toBeLessThan(emptyAt);
  });
});

