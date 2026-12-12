/**
 * FE-R2a · SEO 域前端残留回归用例（B-S2 / N7、B-S3、B-S4 / N9）
 *
 * 设计原则：每条断言都能被定向变异打红（变异清单见 workspace/residual-2026-12-10/FE-R2a-report.md）。
 *  - 关键词空壳行：允许字符串/半空行通过归一化 → 用例 K1/K2/K3 转红
 *  - 建议直出 JSON：模板退回 `{{ s }}` → 用例 A1 转红
 *  - 评分口径：不渲染 scoring 块 → 用例 A2 转红；前端自造口径 → A3 转红
 *  - 竞品：无条件报「竞品已添加」→ 用例 C1/C2/C4 转红；不区分 409 → C1/C2 转红
 *  - 列表一致性：不校验 total → C5 转红
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { defineComponent, h, reactive } from "vue";

/* ---------------------------- 依赖 seam ---------------------------- */
const { discoverMock, listMock, addMock } = vi.hoisted(() => ({
  discoverMock: vi.fn(),
  listMock: vi.fn(),
  addMock: vi.fn(),
}));

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: vi.fn() }),
  useRoute: () => ({ query: {}, path: "/seo/keywords" }),
}));

vi.mock("@/components/PageHeader.vue", () => ({
  default: defineComponent({ name: "PageHeader", setup: () => () => h("div") }),
}));

vi.mock("@/components/SkeletonGrid.vue", () => ({
  default: defineComponent({
    name: "SkeletonGrid",
    setup: () => () => h("div"),
  }),
}));

vi.mock("@/api/modules/seo", () => ({
  seoKeywords: {
    discover: discoverMock,
    getTracked: vi
      .fn()
      .mockResolvedValue({ success: true, data: { keywords: [] } }),
    expand: vi.fn(),
    fanoutQuestions: vi.fn(),
    addTracked: vi.fn(),
    removeTracked: vi.fn(),
  },
  seoCompetitors: {
    list: listMock,
    add: addMock,
    delete: vi.fn(),
    analyze: vi.fn(),
  },
}));

vi.mock("@/api/modules/geoBriefs", () => ({
  geoBriefs: { create: vi.fn() },
}));

// Analyze.vue 走 pinia store：这里用 reactive 对象替身，直接控制 analyzeResult
const storeState = reactive<Record<string, unknown>>({
  analyzeResult: null,
  loadingAnalyze: false,
  hasAnalyzeResult: false,
});
vi.mock("@/stores/seo", () => ({
  useSeoStore: () => ({
    get analyzeResult() {
      return storeState.analyzeResult;
    },
    get loadingAnalyze() {
      return storeState.loadingAnalyze;
    },
    get hasAnalyzeResult() {
      return storeState.analyzeResult !== null;
    },
    runAnalyze: vi.fn(),
    clearResults: vi.fn(),
  }),
}));

import { ElMessage, ElMessageBox } from "element-plus";
import Keywords from "@/views/SEO/Keywords.vue";
import Analyze from "@/views/SEO/Analyze.vue";
import Competitors from "@/views/SEO/Competitors.vue";

let msgSuccess: ReturnType<typeof vi.spyOn>;
let msgError: ReturnType<typeof vi.spyOn>;
let msgWarning: ReturnType<typeof vi.spyOn>;
let msgInfo: ReturnType<typeof vi.spyOn>;
let boxConfirm: ReturnType<typeof vi.spyOn>;

/* ---------------------------- 桩：表格把行交给列 ---------------------------- */
const passthrough = { template: "<div><slot /></div>" };
const tableStubs = {
  "el-tabs": passthrough,
  "el-tab-pane": passthrough,
  "el-card": { template: "<section><slot name='header' /><slot /></section>" },
  "el-form": { template: "<form><slot /></form>" },
  "el-form-item": { template: "<div><slot /></div>" },
  "el-input": {
    props: ["modelValue"],
    emits: ["update:modelValue"],
    template:
      "<input :value='modelValue' @input=\"$emit('update:modelValue', $event.target.value)\" />",
  },
  "el-button": {
    emits: ["click"],
    template:
      "<button class='stub-btn' @click=\"$emit('click')\"><slot /></button>",
  },
  "el-icon": passthrough,
  "el-tag": {
    props: ["type", "size"],
    template: "<span class='stub-tag'><slot /></span>",
  },
  "el-alert": {
    props: ["title", "type"],
    template: "<div class='stub-alert'>{{ title }}<slot /></div>",
  },
  "el-empty": {
    props: ["description"],
    template: "<div class='stub-empty'>{{ description }}</div>",
  },
  "el-progress": { template: "<div />" },
  "el-checkbox": { template: "<label><slot /></label>" },
  "el-checkbox-group": passthrough,
  "el-select": passthrough,
  "el-option": { template: "<div />" },
  "el-dialog": {
    template: "<div class='stub-dialog'><slot /><slot name='footer' /></div>",
  },
  // el-table 通过 provide 把行交给列；列按 row 渲染默认插槽（复用仓内既有桩式样）。
  // ⚠️ 必须提供「活引用」：provide 里直接取数组会在 setup 时被快照成旧数组，
  // 列表刷新后（赋新数组）列不再更新 ⇒ 断言会读到过期数据。这里用 getter。
  "el-table": {
    props: ["data"],
    provide() {
      const self = this as unknown as { data: unknown[] };
      return {
        __rows: {
          get value() {
            return self.data || [];
          },
        },
      };
    },
    template: "<table class='stub-table'><slot /></table>",
  },
  "el-table-column": {
    inject: { rowsHolder: { from: "__rows", default: () => ({ value: [] }) } },
    props: ["prop", "label"],
    computed: {
      rows(this: any) {
        return this.rowsHolder.value;
      },
    },
    template:
      "<tr class='stub-col' :data-label='label'><template v-for='(row, i) in rows' :key='i'><td><slot :row='row' :$index='i' /></td></template></tr>",
  },
};

const flush = async () => {
  await flushPromises();
  for (let i = 0; i < 10; i++) await Promise.resolve();
};

/* ==================================================================== */
describe("K · B-S2 / N7 关键词发现：五项真实指标 + 空壳行兜底", () => {
  beforeEach(() => {
    discoverMock.mockReset();
  });

  /** 后端契约行（BE-R1）：keyword / search_volume / unit / competition / intent / cpc / currency */
  const GOOD_ROW = {
    keyword: "人工智能技巧",
    search_volume: 1200,
    search_volume_unit: "/月",
    competition: "high",
    intent: "informational",
    cpc: 1.35,
    cpc_currency: "USD",
  };

  async function mountAndDiscover(keywords: unknown) {
    discoverMock.mockResolvedValue({
      success: true,
      message: "关键词发现完成",
      data: { keywords },
    });
    const wrapper = mount(Keywords, { global: { stubs: tableStubs } });
    const vm = wrapper.vm as any;
    vm.seedKeyword = "人工智能";
    await vm.discoverKeywords();
    await flush();
    return wrapper;
  }

  it("K1 · 五项指标全部渲染为真实值（含数值单位），不出现「/月」「¥」空壳", async () => {
    const wrapper = await mountAndDiscover([GOOD_ROW]);
    const text = wrapper.text();

    expect(text).toContain("人工智能技巧"); // 关键词
    expect(text).toContain("1,200/月"); // 搜索量 + 单位
    expect(text).toContain("高"); // 竞争度
    expect(text).toContain("信息型"); // 意图
    expect(text).toContain("$1.35"); // CPC + 币种

    // ⛔ 空壳形态：裸「/月」、裸「¥」
    expect(wrapper.findAll(".kw-metric").map((n) => n.text())).not.toContain(
      "/月",
    );
    expect(wrapper.findAll(".kw-metric").map((n) => n.text())).not.toContain(
      "¥",
    );
    wrapper.unmount();
  });

  it("K2 · 旧契约字符串数组（20 条裸词）→ 一行都不渲染，并给可读空态说明", async () => {
    const legacy = Array.from({ length: 20 }, (_, i) => `关键词${i}`);
    const wrapper = await mountAndDiscover(legacy);

    const vm = wrapper.vm as any;
    expect(vm.discoveredKeywords).toHaveLength(0); // ⛔ 不得渲染字符串数组
    expect(vm.droppedRows).toBe(20);

    const notice = wrapper.find('[data-testid="keyword-dropped-notice"]');
    expect(notice.exists()).toBe(true);
    expect(notice.text()).toContain("20");
    expect(notice.text()).toContain("缺少完整指标");
    wrapper.unmount();
  });

  it("K3 · 字段不全的行不渲染（不出现半空行），只保留完整行", async () => {
    const missingCpc = { ...GOOD_ROW, keyword: "缺CPC的词", cpc: undefined };
    const missingIntent = { ...GOOD_ROW, keyword: "缺意图的词", intent: "" };
    const wrapper = await mountAndDiscover([
      GOOD_ROW,
      missingCpc,
      missingIntent,
    ]);

    const vm = wrapper.vm as any;
    expect(vm.discoveredKeywords).toHaveLength(1);
    expect(vm.droppedRows).toBe(2);

    const text = wrapper.text();
    expect(text).toContain("人工智能技巧");
    expect(text).not.toContain("缺CPC的词");
    expect(text).not.toContain("缺意图的词");
    wrapper.unmount();
  });

  it("K4 · 后端未配置数据源 → 提示缺哪个配置（不谎报「未找到关键词」）", async () => {
    discoverMock.mockResolvedValue({
      success: true,
      data: {
        keywords: [],
        metrics_provider: "not_configured",
        missing_config: ["DATAFORSEO_API_KEY"],
        next_action: "设置 → API 服务：配置 DataForSEO API Key",
      },
    });
    const wrapper = mount(Keywords, { global: { stubs: tableStubs } });
    const vm = wrapper.vm as any;
    vm.seedKeyword = "人工智能";
    await vm.discoverKeywords();
    await flush();

    expect(vm.discoverError).toContain("DATAFORSEO_API_KEY");
    expect(vm.discoverError).not.toContain("未找到相关关键词");
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("A · B-S3 SEO 分析：建议结构化渲染 + 评分口径可解释", () => {
  const RESULT = {
    overall_score: 75,
    overall_grade: "C",
    summary: "内容整体尚可",
    seo: {
      score: 39,
      grade: "F",
      title: { issues: [] },
      keywords: { issues: [] },
    },
    readability: {
      score: 80,
      level: "easy",
      avg_sentence_length: 18,
      avg_word_length: 4,
      long_sentences_count: 1,
      issues: [],
    },
    sentiment: {
      sentiment: "neutral",
      confidence: 0.6,
      positive_words: 1,
      negative_words: 1,
    },
    sensitive: { has_sensitive: false, count: 0, words: [] },
  };

  beforeEach(() => {
    storeState.analyzeResult = null;
  });

  it("A1 · suggestions 为 JSON 串时按可读字段渲染，⛔ 不直出 JSON", async () => {
    storeState.analyzeResult = {
      ...RESULT,
      // 旧后端原样透传的形态：JSON 字符串
      suggestions: [
        '{"type": "keywords", "priority": "high", "message": "关键词 \\"SEO优化\\" 未出现", "action": "在正文自然引入该关键词"}',
        "段落偏少，建议分段",
      ],
    };
    const wrapper = mount(Analyze, { global: { stubs: tableStubs } });
    await flush();

    const text = wrapper.text();
    expect(text).toContain('关键词 "SEO优化" 未出现'); // 结构化字段被拆出
    expect(text).toContain("在正文自然引入该关键词"); // action 字段
    expect(text).toContain("高优先级"); // priority 字段
    expect(text).toContain("关键词"); // type 字段
    // ⛔ 不得把 JSON 原样吐到界面上
    expect(text).not.toContain('{"type"');
    expect(text).not.toContain('"priority"');
    wrapper.unmount();
  });

  it("A2 · 后端回传 scoring → 展示 scope + 权重算式，使两处分可解释", async () => {
    storeState.analyzeResult = {
      ...RESULT,
      suggestions: ["关键词密度偏低"],
      score_note: "综合分与 SEO 分来自不同分析器，请分别看各自权重",
      scoring: {
        overall: {
          scope: "CONTENT_OVERALL",
          weights: { seo: 0.4, readability: 0.3, sensitive: 0.3 },
          formula: "综合分 = SEO分*0.4 + 可读性*0.3 + 敏感词*0.3",
          components: { seo: 39, readability: 80, sensitive: 100 },
        },
        seo: {
          scope: "SEO",
          weights: {
            title: 0.2,
            keywords: 0.25,
            content: 0.25,
            structure: 0.2,
            readability: 0.1,
          },
          formula:
            "SEO总分 = 标题*0.2 + 关键词*0.25 + 内容*0.25 + 结构*0.2 + 可读性*0.1",
          components: {
            title: 50,
            keywords: 50,
            content: 70,
            structure: 35,
            readability: 50,
          },
        },
      },
    };
    const wrapper = mount(Analyze, { global: { stubs: tableStubs } });
    await flush();

    const text = wrapper.text();
    expect(text).toContain("评分口径说明");
    // 两个 scope 代码都可见（可解释「综合 75 / SEO 39」）
    expect(text).toContain("CONTENT_OVERALL");
    expect(text).toContain("SEO");
    // 权重算式（后端原文）
    expect(text).toContain("综合分 = SEO分*0.4");
    expect(text).toContain("SEO总分 = 标题*0.2");
    // 权重值
    expect(text).toContain("0.40");
    expect(text).toContain("0.25");
    // score_note
    expect(wrapper.find('[data-testid="score-note"]').exists()).toBe(true);
    wrapper.unmount();
  });

  it("A3 · 后端未回传 scoring → 如实说明无法解释，⛔ 不前端自造权重", async () => {
    storeState.analyzeResult = { ...RESULT, suggestions: ["x"] };
    const wrapper = mount(Analyze, { global: { stubs: tableStubs } });
    await flush();

    // 没有 scoring / score_note 时整块不渲染，也不会凭空出现权重算式
    expect(wrapper.text()).not.toContain("权重算式");
    expect(wrapper.find('[data-testid="scoring-missing"]').exists()).toBe(
      false,
    );
    wrapper.unmount();
  });

  it("A4 · 有 score_note 但无 scoring 块 → 如实标注缺口径（不编造算式）", async () => {
    storeState.analyzeResult = {
      ...RESULT,
      suggestions: ["x"],
      score_note: "两套分析器口径不同",
    };
    const wrapper = mount(Analyze, { global: { stubs: tableStubs } });
    await flush();

    const missing = wrapper.find('[data-testid="scoring-missing"]');
    expect(missing.exists()).toBe(true);
    expect(missing.text()).toContain("未返回评分口径");
    expect(wrapper.text()).not.toContain("*0.4");
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("C · B-S4 / N9 竞品添加：按后端状态标分支 + 列表一致性", () => {
  const ROWS = [
    {
      id: 1,
      name: "竞品A",
      url: "https://example.com",
      domain_authority: 50,
      backlinks: 10,
    },
  ];

  function conflictError() {
    return {
      response: {
        status: 409,
        data: {
          success: false,
          status: "error",
          error_code: "COMPETITOR_ALREADY_EXISTS",
          message:
            "竞品「example.com」已存在于您的竞品列表（当前名称：竞品A）。",
          data: {
            id: 1,
            name: "竞品A",
            domain: "example.com",
            created: false,
            updated: false,
          },
        },
      },
      message: "Request failed with status code 409",
    };
  }

  beforeEach(() => {
    listMock.mockResolvedValue({
      success: true,
      data: { competitors: ROWS, total: 1 },
    });
    addMock.mockReset();
  });

  async function mountPage() {
    const wrapper = mount(Competitors, { global: { stubs: tableStubs } });
    await flush();
    const vm = wrapper.vm as any;
    vm.addForm.name = "新名称";
    vm.addForm.url = "https://example.com";
    return { wrapper, vm };
  }

  it("C1 · 409 已存在 → 弹「已存在」并给覆盖/取消；确认覆盖后带 overwrite=true 且报「已更新」", async () => {
    addMock.mockRejectedValueOnce(conflictError());
    addMock.mockResolvedValueOnce({
      success: true,
      message: "竞品已更新",
      data: {
        id: 1,
        name: "新名称",
        domain: "example.com",
        created: false,
        updated: true,
      },
    });
    boxConfirm.mockResolvedValueOnce("confirm");

    const { wrapper, vm } = await mountPage();
    await vm.handleAdd();
    await flush();

    // 弹出「已存在」+ 覆盖/取消
    expect(boxConfirm).toHaveBeenCalledTimes(1);
    const [msg, title, opts] = boxConfirm.mock.calls[0] as [
      string,
      string,
      Record<string, unknown>,
    ];
    expect(title).toBe("竞品已存在");
    expect(msg).toContain("竞品A");
    expect(opts.confirmButtonText).toBe("覆盖名称");
    expect(opts.cancelButtonText).toBe("取消");

    // 覆盖提交：overwrite=true，且只有 updated 才报「已更新」
    expect(addMock).toHaveBeenCalledTimes(2);
    expect(addMock.mock.calls[1][2]).toBe(true);
    expect(msgSuccess.mock.calls.map((c: unknown[]) => c[0])).toContain(
      "竞品名称已更新",
    );
    // ⛔ 第一次（409）不得报成功
    expect(msgSuccess.mock.calls.map((c: unknown[]) => c[0])).not.toContain(
      "竞品已添加",
    );
    wrapper.unmount();
  });

  it("C2 · 409 后取消 → 不覆盖、不报成功，只提示已取消", async () => {
    addMock.mockRejectedValueOnce(conflictError());
    boxConfirm.mockRejectedValueOnce("cancel");

    const { wrapper, vm } = await mountPage();
    await vm.handleAdd();
    await flush();

    expect(addMock).toHaveBeenCalledTimes(1); // 没有第二次提交
    expect(msgSuccess).not.toHaveBeenCalled();
    expect(msgInfo.mock.calls.map((c: unknown[]) => c[0])).toContain(
      "已取消，未修改竞品名称",
    );
    wrapper.unmount();
  });

  it("C3 · created=true → 报「竞品已添加」；created=false/updated=false → 不报成功", async () => {
    addMock.mockResolvedValueOnce({
      success: true,
      message: "竞品添加成功",
      data: {
        id: 2,
        name: "新名称",
        domain: "example.com",
        created: true,
        updated: false,
      },
    });
    const first = await mountPage();
    await first.vm.handleAdd();
    await flush();
    expect(msgSuccess.mock.calls.map((c: unknown[]) => c[0])).toContain(
      "竞品已添加",
    );
    first.wrapper.unmount();

    msgSuccess.mockClear();
    addMock.mockResolvedValueOnce({
      success: true,
      message: "竞品添加成功",
      data: {
        id: 1,
        name: "竞品A",
        domain: "example.com",
        created: false,
        updated: false,
      },
    });
    const second = await mountPage();
    await second.vm.handleAdd();
    await flush();
    // ⛔ 无状态标不得报成功
    expect(msgSuccess).not.toHaveBeenCalled();
    expect(msgWarning).toHaveBeenCalled();
    second.wrapper.unmount();
  });

  it("C4 · 覆盖成功后刷新：自定义名称不被丢弃，列表行数与 total 一致", async () => {
    listMock.mockReset();
    listMock
      .mockResolvedValueOnce({
        success: true,
        data: { competitors: ROWS, total: 1 },
      })
      .mockResolvedValueOnce({
        success: true,
        data: {
          competitors: [{ ...ROWS[0], name: "我的自定义名称" }],
          total: 1,
        },
      });
    addMock.mockResolvedValueOnce({
      success: true,
      data: {
        id: 1,
        name: "我的自定义名称",
        domain: "example.com",
        created: false,
        updated: true,
      },
    });

    const { wrapper, vm } = await mountPage();
    vm.addForm.name = "我的自定义名称";
    await vm.handleAdd();
    await flush();

    expect(wrapper.text()).toContain("我的自定义名称");
    expect(
      wrapper.find('[data-testid="competitor-list-mismatch"]').exists(),
    ).toBe(false);
    wrapper.unmount();
  });

  it("C5 · 列表行数与后端 total 不一致 → 可见提示（⛔ 不静默）", async () => {
    listMock.mockReset();
    listMock.mockResolvedValue({
      success: true,
      data: { competitors: ROWS, total: 5 },
    });
    const wrapper = mount(Competitors, { global: { stubs: tableStubs } });
    await flush();

    const alert = wrapper.find('[data-testid="competitor-list-mismatch"]');
    expect(alert.exists()).toBe(true);
    expect(alert.text()).toContain("1");
    expect(alert.text()).toContain("5");
    wrapper.unmount();
  });

  it("C6 · 后端未回传 total → 不谎报不一致（无法校验就如实留空）", async () => {
    listMock.mockReset();
    listMock.mockResolvedValue({ success: true, data: { competitors: ROWS } });
    const wrapper = mount(Competitors, { global: { stubs: tableStubs } });
    await flush();

    expect(
      wrapper.find('[data-testid="competitor-list-mismatch"]').exists(),
    ).toBe(false);
    wrapper.unmount();
  });
});

beforeEach(() => {
  msgSuccess = vi
    .spyOn(ElMessage, "success")
    .mockImplementation((() => ({})) as never);
  msgError = vi
    .spyOn(ElMessage, "error")
    .mockImplementation((() => ({})) as never);
  msgWarning = vi
    .spyOn(ElMessage, "warning")
    .mockImplementation((() => ({})) as never);
  msgInfo = vi
    .spyOn(ElMessage, "info")
    .mockImplementation((() => ({})) as never);
  boxConfirm = vi
    .spyOn(ElMessageBox, "confirm")
    .mockImplementation((() => Promise.resolve("confirm")) as never);
});
