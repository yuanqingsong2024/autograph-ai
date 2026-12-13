/**
 * 技术 SEO 域残留回归用例（FE-R2c：B-S8 / N8 / B-G3 / B-G4 / B-S5）
 *
 * 覆盖的缺陷（每条都能被下方用例打红）：
 * - B-S8 / N8：「开始分析」点击后零反馈（无加载、无结果、无提示）
 * - B-G3：六项评分只有色条无数字；加载速度条与文案结论矛盾
 * - B-G4：禁用按钮无 inline 原因；校验与按钮启用状态不一致
 * - B-S5：额度用尽时按钮旁没有重置时间
 *
 * ⚠️ 用例必须对**真实组件**断言可见 DOM 文本，而不是断言内部 ref：
 *    只断言 ref 的实现，删掉模板里的提示块也照样绿（无鉴别力）。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, h, nextTick } from "vue";

const apiMocks = vi.hoisted(() => ({
  analyzeUrl: vi.fn(),
  analyzeBatch: vi.fn(),
  checkAiCrawlerAccess: vi.fn(),
  generateLlmsTxtDraft: vi.fn(),
}));

const quotaMocks = vi.hoisted(() => ({
  fetchQuotaUsage: vi.fn(),
}));

vi.mock("@/api/modules/technicalSeo", () => ({
  analyzeUrl: apiMocks.analyzeUrl,
  analyzeBatch: apiMocks.analyzeBatch,
  checkAiCrawlerAccess: apiMocks.checkAiCrawlerAccess,
  generateLlmsTxtDraft: apiMocks.generateLlmsTxtDraft,
}));

// 只 mock 取数函数：@/api/modules/quota 会 import @/api/client（→ axios/router），
// 整条链路不该进测试环境。纯展示逻辑走真实的 @/utils/quota-display。
vi.mock("@/api/modules/quota", () => ({
  fetchQuotaUsage: quotaMocks.fetchQuotaUsage,
}));

vi.mock("@/components/PageHeader.vue", () => ({
  default: defineComponent({
    name: "PageHeader",
    setup: () => () => h("div", { class: "page-header-stub" }),
  }),
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      error: vi.fn(),
      warning: vi.fn(),
      info: vi.fn(),
    },
  };
});

const InputStub = defineComponent({
  name: "ElInput",
  props: {
    modelValue: { type: String, default: "" },
    placeholder: { type: String, default: "" },
  },
  emits: ["update:modelValue"],
  setup(props, { emit }) {
    return () =>
      h("input", {
        value: props.modelValue,
        placeholder: props.placeholder,
        onInput: (event: Event) =>
          emit("update:modelValue", (event.target as HTMLInputElement).value),
      });
  },
});

const ButtonStub = defineComponent({
  name: "ElButton",
  props: {
    disabled: { type: Boolean, default: false },
    loading: { type: Boolean, default: false },
  },
  emits: ["click"],
  setup(props, { emit, slots }) {
    return () =>
      h(
        "button",
        {
          disabled: props.disabled,
          "data-loading": String(props.loading),
          onClick: () => emit("click"),
        },
        slots.default?.(),
      );
  },
});

const ProgressStub = defineComponent({
  name: "ElProgress",
  props: { percentage: { type: Number, default: 0 } },
  setup(props) {
    return () =>
      h("div", {
        class: "el-progress-stub",
        "data-percentage": String(props.percentage),
      });
  },
});

const stubs = {
  "el-form": { template: "<form><slot /></form>" },
  "el-form-item": { template: "<div class='form-item'><slot /></div>" },
  "el-input": InputStub,
  "el-input-number": { template: "<input />" },
  "el-button": ButtonStub,
  "el-card": { template: "<section><slot name='header' /><slot /></section>" },
  "el-icon": { template: "<span><slot /></span>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-empty": { template: "<div class='el-empty'><slot /></div>" },
  "el-skeleton": {
    template: "<div class='el-skeleton' data-test='skeleton' />",
  },
  "el-progress": ProgressStub,
  "el-alert": { template: "<div><slot /></div>" },
  "el-table": { template: "<div><slot /></div>" },
  "el-table-column": { template: "<div />" },
  "el-slider": { template: "<div />" },
  "el-tabs": { template: "<div><slot /></div>" },
  "el-tab-pane": { template: "<div><slot /></div>" },
  "el-scrollbar": { template: "<div><slot /></div>" },
};

import TechnicalSEO from "@/views/TechnicalSEO/TechnicalSEO.vue";

/**
 * 后端 /technical-seo/analyze 的真实返回结构。
 * 关键：page_speed_hints **没有顶层 score**，只有三个子项各自带 score。
 * 六项分量按后端 _calculate_score 的权重复算，加权合计 = 82（已用真实后端代码校验）。
 */
const analyzeFixture = {
  url: "https://example.com",
  checked_at: "2026-12-12T00:00:00Z",
  score: 82,
  grade: "B",
  meta_tags: {
    title: {
      found: true,
      value: "Example Domain",
      length: 14,
      issues: ["标题过短（建议 30-60 字符）"],
    },
    description: { found: true, value: "desc", length: 120, issues: [] },
    viewport: { found: true, issues: [] },
    charset: { found: true, value: "utf-8" },
  },
  open_graph: { coverage: 40, missing: ["og:image"] },
  twitter_cards: { coverage: 0, missing: [] },
  structured_data: { found: true, types: ["WebSite"], valid: true, issues: [] },
  mobile_friendly: {
    viewport_configured: true,
    viewport_found: true,
    issues: ["字体偏小"],
  },
  page_speed_hints: {
    image_optimization: { issues: ["图片缺少 Alt 属性"], score: 90 },
    css_optimization: { issues: [], score: 100 },
    js_optimization: {
      issues: ["存在 4 个阻塞脚本，建议添加 async 或 defer"],
      score: 80,
    },
    render_blocking: {
      issues: ["建议添加关键资源预加载（preload）"],
      score: 100,
    },
  },
  canonical: { found: true, correct: true },
  issues: [],
};

/** 额度充足（不拦截） */
const quotaOk = {
  features: [
    {
      feature: "technical_seo",
      label: "技术 SEO 分析",
      used: 0,
      limit: 1,
      remaining: 1,
      is_unlimited: false,
      reset_at: "2027-01-01",
    },
  ],
};

/** 额度已用尽（1/1），跨年重置 ⇒ 必须显示带年份的重置时间 */
const quotaExhausted = {
  features: [
    {
      feature: "technical_seo",
      label: "技术 SEO 分析",
      used: 1,
      limit: 1,
      remaining: 0,
      is_unlimited: false,
      reset_at: "2027-01-01",
    },
  ],
};

function mountPage() {
  return mount(TechnicalSEO, { global: { stubs } });
}

function findAnalyzeButton(wrapper: ReturnType<typeof mountPage>) {
  const buttons = wrapper.findAll("button");
  const target = buttons.find((btn) => btn.text().includes("开始分析"));
  if (!target) throw new Error("未找到「开始分析」按钮");
  return target;
}

beforeEach(() => {
  vi.clearAllMocks();
  quotaMocks.fetchQuotaUsage.mockResolvedValue(quotaOk);
});

describe("B-S8 / N8 技术 SEO「开始分析」不得零反馈", () => {
  it("点击后立即出现加载态，且按钮在此期间禁用（防重复点击）", async () => {
    let resolveAnalyze: (value: unknown) => void = () => {};
    apiMocks.analyzeUrl.mockImplementation(
      () => new Promise((resolve) => (resolveAnalyze = resolve)),
    );

    const wrapper = mountPage();
    await flushPromises();

    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();
    await findAnalyzeButton(wrapper).trigger("click");
    await nextTick();

    // 请求未返回：右侧必须已经渲染骨架屏（此前是「什么都没发生」）
    expect(wrapper.find("[data-test='tech-analyze-loading']").exists()).toBe(true);
    expect(findAnalyzeButton(wrapper).attributes("data-loading")).toBe("true");
    expect(findAnalyzeButton(wrapper).attributes("disabled")).toBeDefined();

    resolveAnalyze({ success: true, data: analyzeFixture });
    await flushPromises();
    expect(wrapper.find("[data-test='tech-analyze-loading']").exists()).toBe(false);
  });

  it("请求失败时在页面内常驻可读原因（不只靠全局 Toast）", async () => {
    apiMocks.analyzeUrl.mockRejectedValue({
      response: {
        status: 500,
        data: { detail: "无法获取页面内容" },
      },
      message: "Request failed with status code 500",
    });

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();
    await findAnalyzeButton(wrapper).trigger("click");
    await flushPromises();

    const errorBlock = wrapper.find("[data-test='tech-analyze-error']");
    expect(errorBlock.exists()).toBe(true);
    expect(errorBlock.text()).toContain("无法获取页面内容");
    // 不能把 axios 的英文 message 直接摆给用户
    expect(errorBlock.text()).not.toContain("Request failed with status code");
  });

  it("后端 success=false 时也要把 message 摆出来（业务失败同样不能静默）", async () => {
    apiMocks.analyzeUrl.mockResolvedValue({
      success: false,
      message: "页面抓取失败，请确认 URL 可公开访问",
      data: null,
    });

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();
    await findAnalyzeButton(wrapper).trigger("click");
    await flushPromises();

    expect(wrapper.find("[data-test='tech-analyze-error']").text()).toContain(
      "页面抓取失败，请确认 URL 可公开访问",
    );
  });
});

describe("B-G3 六项评分与加载速度条文案一致", () => {
  it("六项都有数字分值，且加权合计等于后端返回的总分", async () => {
    apiMocks.analyzeUrl.mockResolvedValue({ success: true, data: analyzeFixture });

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();
    await findAnalyzeButton(wrapper).trigger("click");
    await flushPromises();

    const keys = ["meta", "og", "schema", "mobile", "speed", "canonical"];
    for (const key of keys) {
      const row = wrapper.find(`[data-test='tech-score-${key}']`);
      expect(row.exists()).toBe(true);
      // 每项都必须带「N 分」数字，而不是只有色条
      expect(row.text()).toMatch(/\d+ 分/);
    }

    // 加载速度：数字 70 与文案「加载一般」同源（70 落在 70–89 区间）
    const speedRow = wrapper.find("[data-test='tech-score-speed']");
    expect(speedRow.text()).toContain("70 分");
    expect(speedRow.text()).toContain("加载一般");

    // 六项加权合计与总分同源（82 由真实后端 _calculate_score 计算得出）
    expect(wrapper.text()).toContain("六项加权合计 82 分");
    expect(wrapper.text()).toContain("总分 82 分同源");
  });

  it("加载速度文案由分数派生：分数低时文案必须同步变慢", async () => {
    // 后端公式是「100 减去三项子检查的失分总和」，失分累加很快见底。
    // 这里取 image 70(-30) + css 100(-0) + js 90(-10) ⇒ 60 分，落在 40–69 =「加载偏慢」。
    const slowFixture = {
      ...analyzeFixture,
      score: 60,
      page_speed_hints: {
        image_optimization: { issues: ["图片未压缩"], score: 70 },
        css_optimization: { issues: [], score: 100 },
        js_optimization: { issues: ["部分脚本未异步"], score: 90 },
        render_blocking: { issues: [], score: 100 },
      },
    };
    apiMocks.analyzeUrl.mockResolvedValue({ success: true, data: slowFixture });

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();
    await findAnalyzeButton(wrapper).trigger("click");
    await flushPromises();

    const speedRow = wrapper.find("[data-test='tech-score-speed']");
    expect(speedRow.text()).toContain("60 分");
    expect(speedRow.text()).toContain("加载偏慢");
  });

  it("失分累加见底时速度分为 0，文案必须同步为「加载较慢」（数字与文案不可能矛盾）", async () => {
    // 与后端 _calculate_score 同款公式：100 - (100-40) - (100-100) - (100-10) = -50 → clamp 0
    const worstFixture = {
      ...analyzeFixture,
      score: 60,
      page_speed_hints: {
        image_optimization: { issues: ["图片未压缩"], score: 40 },
        css_optimization: { issues: [], score: 100 },
        js_optimization: { issues: ["阻塞脚本过多"], score: 10 },
        render_blocking: { issues: [], score: 100 },
      },
    };
    apiMocks.analyzeUrl.mockResolvedValue({ success: true, data: worstFixture });

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();
    await findAnalyzeButton(wrapper).trigger("click");
    await flushPromises();

    const speedRow = wrapper.find("[data-test='tech-score-speed']");
    expect(speedRow.text()).toContain("0 分");
    expect(speedRow.text()).toContain("加载较慢");
  });
});

describe("B-S5 / B-G4 额度与校验：禁用给原因、点击给反馈", () => {
  it("额度用尽时按钮禁用，且按钮旁明示重置时间", async () => {
    quotaMocks.fetchQuotaUsage.mockResolvedValue(quotaExhausted);

    const wrapper = mountPage();
    await flushPromises();

    const button = findAnalyzeButton(wrapper);
    expect(button.attributes("disabled")).toBeDefined();

    const reason = wrapper.find("[data-test='tech-analyze-blocked-reason']");
    expect(reason.exists()).toBe(true);
    expect(reason.text()).toContain("技术 SEO 分析额度已用尽（1/1）");
    // 跨年重置必须带年份，否则用户会以为是本月
    expect(reason.text()).toContain("2027 年 1 月 1 日");
  });

  it("URL 为空时按钮禁用并给出 inline 原因（不是只有 tooltip）", async () => {
    const wrapper = mountPage();
    await flushPromises();

    expect(findAnalyzeButton(wrapper).attributes("disabled")).toBeDefined();
    expect(wrapper.text()).toContain("请输入页面 URL 后再开始分析");
  });

  it("URL 非法时给 inline 校验原因，且按钮禁用（校验与启用状态一致）", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.find("input").setValue("example.com/page");
    await flushPromises();

    expect(wrapper.text()).toContain("URL 格式不正确");
    expect(findAnalyzeButton(wrapper).attributes("disabled")).toBeDefined();
    // 校验未通过时不得发请求
    expect(apiMocks.analyzeUrl).not.toHaveBeenCalled();
  });

  it("URL 合法且额度充足时按钮可用", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();

    const button = findAnalyzeButton(wrapper);
    expect(button.attributes("disabled")).toBeUndefined();
    expect(wrapper.find("[data-test='tech-analyze-blocked-reason']").exists()).toBe(false);
  });

  it("429 额度错误后自动回读配额，按钮旁出现重置时间", async () => {
    apiMocks.analyzeUrl.mockRejectedValue({
      response: {
        status: 429,
        data: {
          detail: "您的免费版本月 1 次技术 SEO 分析额度已用完（已用 1/1）。",
        },
      },
      message: "Request failed with status code 429",
    });
    quotaMocks.fetchQuotaUsage
      .mockResolvedValueOnce(quotaOk)
      .mockResolvedValue(quotaExhausted);

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();
    await findAnalyzeButton(wrapper).trigger("click");
    await flushPromises();

    // 失败原因可读（中文后端文案，不是 axios 英文）
    expect(wrapper.find("[data-test='tech-analyze-error']").text()).toContain(
      "额度已用完",
    );
    // 回读配额后，禁用原因带上重置时间
    const reason = wrapper.find("[data-test='tech-analyze-blocked-reason']");
    expect(reason.exists()).toBe(true);
    expect(reason.text()).toContain("2027 年 1 月 1 日");
  });
});
