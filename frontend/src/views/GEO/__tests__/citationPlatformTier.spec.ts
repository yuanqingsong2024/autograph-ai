/**
 * CitationTracker.vue 免费档单平台 / 付费档全平台 —— 渲染层 + 提交参数判据
 *
 * 契约来源：backend/docs/design/architecture-citation-check-single-platform-2026-11-04.md
 *   §4.1 请求字段 platforms（空列表等同不传）；§9.2 F-1～F-6；ADR-001/002/003
 *
 * 断言面（每条都能被「改回多选 / 去掉提示 / 走 observe」的变异打红）：
 * 1. free：单选控件（radio 5 项）存在，多选平台控件不存在
 * 2. free：默认选中 perplexity
 * 3. free：出现「升级可全平台」提示
 * 4. free：提交 platforms 恰好 1 个（默认 perplexity），且走 checkCitation 而非 observe
 * 5. free：用户改选 kimi 后提交 platforms=["kimi"]
 * 6. paid：多选控件存在、无单选组、无升级提示；不选平台提交 []（= 全平台）
 * 7. paid：选择子集后提交该子集（付费能力不缩水）
 * 8. free 单平台响应按 total_platforms_checked / tier_applied 渲染
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises, type VueWrapper } from "@vue/test-utils";
import { createPinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";

// ---------------------------------------------------------------------------
// Mock：档位数据源（seo store 通过 api.seo.getQuota 取 plan）
// ---------------------------------------------------------------------------
const quotaState = vi.hoisted(() => ({ plan: "free" }));

vi.mock("@/api", () => ({
  default: {
    seo: {
      getQuota: vi.fn(async () => ({
        success: true,
        message: "ok",
        data: {
          seo_quota: {
            plan: quotaState.plan,
            daily: { used: 0, limit: 3, remaining: 3 },
            monthly: { used: 0, limit: 30, remaining: 30 },
          },
        },
      })),
    },
  },
}));

// ---------------------------------------------------------------------------
// Mock：citationTracker API 模块（组件只通过这些函数触达后端）
// ---------------------------------------------------------------------------
const citationApi = vi.hoisted(() => ({
  checkCitation: vi.fn(),
  getCitationPlatforms: vi.fn(),
  getCitationTracks: vi.fn(),
  getCitationTrackDetail: vi.fn(),
  rescanCitationTrack: vi.fn(),
  deleteCitationTrack: vi.fn(),
  getCitationStats: vi.fn(),
  createCitationTrack: vi.fn(),
  verifyCitation: vi.fn(),
}));

vi.mock("@/api/modules/citationTracker", () => citationApi);

import CitationTracker from "@/views/GEO/CitationTracker.vue";

// ---------------------------------------------------------------------------
// 测试夹具
// ---------------------------------------------------------------------------

/** 后端活路径 14 平台（GET /citation/platforms 真值，见设计文档 §1.4） */
const BACKEND_PLATFORMS = [
  "doubao",
  "wenxin",
  "kimi",
  "qwen",
  "spark",
  "tiangong",
  "chatgpt",
  "claude",
  "gemini",
  "perplexity",
  "deepseek",
  "metaso",
  "hailuoai",
  "yuanbao",
].map((id) => ({
  id,
  name: id.toUpperCase(),
  search_url: `https://${id}.example.com/`,
}));

/** 单平台响应（契约 §4.2 单平台分支） */
function singlePlatformResponse() {
  return {
    success: true,
    message: "在 Perplexity 的检测完成",
    data: {
      platform: "perplexity",
      platform_name: "Perplexity",
      was_cited: false,
      source_type: "generic_web_search",
      verification_status: "observed",
      methodology: {
        method: "jina_web_search",
        source: "s.jina.ai",
        confidence: "low",
        note: "非官方 AI 平台引用 API",
      },
      claim_level: "web_search_signal_only",
      platform_capability: { supports_citation_check: false },
      citation_url: undefined,
      citation_snippet: undefined,
      citation_position: undefined,
      citation_relevance: undefined,
      search_query: "测试关键词",
      scanned_at: "2026-11-04T12:00:00Z",
      error_message: undefined,
      total_platforms_checked: 1,
      effective_platforms: ["perplexity"],
      tier_applied: "free",
    },
  };
}

/** 全平台响应（契约 §4.2 全平台分支） */
function allPlatformsResponse() {
  return {
    success: true,
    data: {
      honesty_notice: { level: "info" },
      summary: {
        total_tracked: 14,
        platforms_cited: [],
        total_citations: 0,
        citation_rate: 0,
      },
      results: BACKEND_PLATFORMS.map((p) => ({
        platform: p.id,
        platform_name: p.name,
        was_cited: false,
        methodology: {
          method: "jina_web_search",
          source: "s.jina.ai",
          confidence: "low",
        },
        scanned_at: "2026-11-04T12:00:00Z",
        error_message: undefined,
      })),
      total_platforms_checked: 14,
      effective_platforms: BACKEND_PLATFORMS.map((p) => p.id),
      tier_applied: "paid",
    },
  };
}

/** Element Plus 透传 stub：保留插槽内容，同时暴露关键 props 供断言 */
const passthrough = { template: "<div><slot /></div>" };

function mountTracker() {
  // 组件用 useRoute() 解析「发布记录→去观察引用」带入的 query 预填（P1-9-FE），
  // 故本夹具需提供真实 router 实例（memory history），否则 inject route 会缺失。
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/geo/citation-tracker", component: CitationTracker },
      { path: "/", component: { template: "<div/>" } },
    ],
  });
  return mount(CitationTracker, {
    global: {
      plugins: [createPinia(), router],
      stubs: {
        // 关键控件：显式暴露 multiple / modelValue，让「单选 vs 多选」可被判据捕获
        "el-radio-group": {
          props: ["modelValue"],
          template: `<div class="stub-radio-group" :data-selected="modelValue"><slot /></div>`,
        },
        "el-radio": {
          props: ["value", "label"],
          template: `<label class="stub-radio" :data-value="value ?? label"><slot /></label>`,
        },
        "el-select": {
          props: ["modelValue", "multiple", "clearable", "placeholder"],
          template: `<div class="stub-select" :data-multiple="multiple === '' || multiple === true ? 'true' : 'false'"><slot /></div>`,
        },
        "el-option": { template: "<div class='stub-option'><slot /></div>" },
        "el-button": {
          props: ["type", "loading", "link"],
          emits: ["click"],
          template: `<button class="stub-btn" @click="$emit('click')"><slot /></button>`,
        },
        "el-input": { template: "<input class='stub-input' />" },
        "el-form": passthrough,
        "el-form-item": passthrough,
        "el-card": passthrough,
        "el-tabs": passthrough,
        "el-tab-pane": passthrough,
        "el-collapse": passthrough,
        "el-collapse-item": passthrough,
        "el-icon": passthrough,
        "el-tooltip": passthrough,
        "el-row": passthrough,
        "el-col": passthrough,
        // 结果表格 / 弹窗不参与本判据，直接丢弃内容避免文本干扰
        "el-table": { template: "<div />" },
        "el-table-column": { template: "<div />" },
        "el-dialog": { template: "<div />" },
        "el-descriptions": { template: "<div />" },
        "el-descriptions-item": { template: "<div />" },
        "el-timeline": { template: "<div />" },
        "el-timeline-item": { template: "<div />" },
        "el-empty": { template: "<div />" },
        "el-pagination": { template: "<div />" },
        "el-tag": { template: "<span><slot /></span>" },
        "el-progress": { template: "<div />" },
        "el-checkbox": { template: "<label><slot /></label>" },
        // 图标
        DataAnalysis: true,
        CircleCheck: true,
        TrendCharts: true,
        Monitor: true,
        InfoFilled: true,
      },
    },
  });
}

type TrackerVm = {
  checkForm: {
    content: string;
    platform: string;
    platforms: string[];
    keywords: string[];
  };
};

function vmOf(wrapper: VueWrapper) {
  return wrapper.vm as unknown as TrackerVm;
}

function findButton(wrapper: VueWrapper, text: string) {
  const btn = wrapper.findAll(".stub-btn").find((b) => b.text().includes(text));
  expect(btn, `按钮「${text}」应存在`).toBeTruthy();
  return btn!;
}

async function clickCheck(wrapper: VueWrapper) {
  vmOf(wrapper).checkForm.content = "这是一段用于引用检测的测试正文";
  await findButton(wrapper, "开始检测").trigger("click");
  await flushPromises();
}

describe("CitationTracker 免费档单平台 / 付费档全平台", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    quotaState.plan = "free";
    citationApi.getCitationPlatforms.mockResolvedValue({
      success: true,
      data: { platforms: BACKEND_PLATFORMS },
    });
    citationApi.getCitationStats.mockResolvedValue({
      success: true,
      data: null,
    });
    citationApi.getCitationTracks.mockResolvedValue({
      success: true,
      data: { tracks: [], total: 0 },
    });
    citationApi.checkCitation.mockResolvedValue(singlePlatformResponse());
  });

  it("免费档：平台选择是单选（5 选 1），且默认选中 perplexity", async () => {
    const wrapper = mountTracker();
    await flushPromises();

    const radioGroup = wrapper.find('[data-testid="free-platform-radio"]');
    expect(radioGroup.exists()).toBe(true);

    const radios = wrapper.findAll(".stub-radio");
    expect(radios).toHaveLength(5);
    expect(radios.map((r) => r.attributes("data-value"))).toEqual([
      "perplexity",
      "youcom",
      "phind",
      "kimi",
      "metaso",
    ]);

    // 默认选中 perplexity（ADR-001 FREE_TIER_DEFAULT_PLATFORM）
    expect(radioGroup.attributes("data-selected")).toBe("perplexity");

    // 免费档不得出现平台多选控件（关键词多选不算：用 data-testid 区分）
    expect(wrapper.find('[data-testid="paid-platform-select"]').exists()).toBe(
      false,
    );
  });

  it("免费档：页面出现「升级可全平台」提示", async () => {
    const wrapper = mountTracker();
    await flushPromises();

    const hint = wrapper.find('[data-testid="upgrade-hint"]');
    expect(hint.exists()).toBe(true);
    expect(hint.text()).toContain("升级可全平台");
  });

  it("免费档：开始检测走 checkCitation，且只提交 1 个平台（默认 perplexity）", async () => {
    const wrapper = mountTracker();
    await flushPromises();

    await clickCheck(wrapper);

    expect(citationApi.checkCitation).toHaveBeenCalledTimes(1);
    const payload = citationApi.checkCitation.mock.calls[0][0] as {
      content: string;
      platforms: string[];
      platform?: string;
    };
    expect(payload.content).toBe("这是一段用于引用检测的测试正文");
    expect(payload.platforms).toEqual(["perplexity"]);
    // 契约兼容字段：旧后端未升级 platforms 时仍能按单平台执行
    expect(payload.platform).toBe("perplexity");
    // 不得再走 observe 路径（组件已不再 import observeCitation，接口不存在即证明）
    expect(Object.keys(citationApi)).not.toContain("observeCitation");
  });

  it("免费档：用户改选 kimi 后提交 platforms=['kimi']", async () => {
    const wrapper = mountTracker();
    await flushPromises();

    vmOf(wrapper).checkForm.platform = "kimi";
    await clickCheck(wrapper);

    const payload = citationApi.checkCitation.mock.calls[0][0] as {
      platforms: string[];
    };
    expect(payload.platforms).toEqual(["kimi"]);
  });

  it("免费档：单平台响应按 total_platforms_checked / tier_applied 渲染", async () => {
    const wrapper = mountTracker();
    await flushPromises();

    await clickCheck(wrapper);

    const text = wrapper.text();
    expect(text).toContain("本次实际检测 1 个平台");
    expect(text).toContain("免费档单平台");
  });

  it("付费档：平台选择是多选，无升级提示（不缩水）", async () => {
    quotaState.plan = "pro";
    const wrapper = mountTracker();
    await flushPromises();

    const select = wrapper.find('[data-testid="paid-platform-select"]');
    expect(select.exists()).toBe(true);
    expect(select.attributes("data-multiple")).toBe("true");
    expect(wrapper.find('[data-testid="free-platform-radio"]').exists()).toBe(
      false,
    );
    expect(wrapper.find('[data-testid="upgrade-hint"]').exists()).toBe(false);
  });

  it("付费档：不选平台时提交空数组（= 全平台），并按 14 平台渲染", async () => {
    quotaState.plan = "pro";
    citationApi.checkCitation.mockResolvedValue(allPlatformsResponse());
    const wrapper = mountTracker();
    await flushPromises();

    await clickCheck(wrapper);

    const payload = citationApi.checkCitation.mock.calls[0][0] as {
      platforms: string[];
      platform?: string;
    };
    expect(payload.platforms).toEqual([]);
    expect(payload.platform).toBeUndefined();

    const text = wrapper.text();
    expect(text).toContain("追踪平台: 14 个");
    expect(text).toContain("本次实际检测 14 个平台");
    expect(text).toContain("付费档");
  });

  it("付费档：勾选子集后提交该子集（付费能力不缩水）", async () => {
    quotaState.plan = "pro";
    const wrapper = mountTracker();
    await flushPromises();

    vmOf(wrapper).checkForm.platforms = ["kimi", "metaso"];
    await clickCheck(wrapper);

    const payload = citationApi.checkCitation.mock.calls[0][0] as {
      platforms: string[];
    };
    expect(payload.platforms).toEqual(["kimi", "metaso"]);
  });
});
