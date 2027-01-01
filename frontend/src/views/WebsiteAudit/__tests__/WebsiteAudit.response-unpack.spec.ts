/**
 * WebsiteAudit API 响应解包回归测试。
 *
 * fixture 模拟响应拦截器的实际返回值：res.data 是后端 data 载荷。
 */
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";

const apiMocks = vi.hoisted(() => ({
  startAudit: vi.fn(),
  getStatus: vi.fn(),
  getReport: vi.fn(),
  getPages: vi.fn(),
  getHistory: vi.fn(),
  getPageDetail: vi.fn(),
}));

vi.mock("@/api/modules/websiteAudit", () => ({
  websiteAudit: apiMocks,
}));

vi.mock("@/components/SkeletonGrid.vue", () => ({
  default: defineComponent({
    name: "SkeletonGrid",
    setup: () => () => h("div"),
  }),
}));

vi.mock("@/components/ReportExport/ReportExport.vue", () => ({
  default: defineComponent({
    name: "ReportExport",
    setup: () => () => h("div"),
  }),
}));

vi.mock("@/components/PageHeader.vue", () => ({
  default: defineComponent({
    name: "PageHeader",
    setup: () => () => h("div"),
  }),
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      error: vi.fn(),
    },
    ElMessageBox: {},
  };
});

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: vi.fn() }),
  // @/api/modules/quota → @/api/client → @/router 会在模块加载期创建 router 并挂导航钩子，
  // 只 mock useRouter 会因缺导出直接抛错，这里补齐用到的工厂与实例方法。
  createRouter: () => ({
    push: vi.fn(),
    beforeEach: vi.fn(),
    afterEach: vi.fn(),
    onError: vi.fn(),
    isReady: vi.fn(() => Promise.resolve(true)),
  }),
  createWebHistory: () => ({}),
  createWebHashHistory: () => ({}),
}));

const FormStub = defineComponent({
  name: "ElForm",
  setup(_, { expose, slots }) {
    expose({
      validate: async (callback: (valid: boolean) => unknown) => callback(true),
    });
    return () => h("form", slots.default?.());
  },
});

const InputStub = defineComponent({
  name: "ElInput",
  props: { modelValue: { type: String, default: "" } },
  emits: ["update:modelValue"],
  setup(props, { emit }) {
    return () =>
      h("input", {
        value: props.modelValue,
        onInput: (event: Event) =>
          emit("update:modelValue", (event.target as HTMLInputElement).value),
      });
  },
});

const ButtonStub = defineComponent({
  name: "ElButton",
  emits: ["click"],
  setup(_, { emit, slots }) {
    return () => h("button", { onClick: () => emit("click") }, slots.default?.());
  },
});

const SelectStub = defineComponent({
  name: "ElSelect",
  emits: ["change"],
  setup(_, { emit, slots }) {
    return () =>
      h(
        "button",
        { class: "audit-select-trigger", onClick: () => emit("change", "seo_score") },
        slots.default?.(),
      );
  },
});

const baseReport = {
  id: 17,
  url: "https://example.com",
  domain: "example.com",
  status: "completed",
  total_pages: 1,
  analyzed_pages: 1,
  scores: { seo_avg: 80, geo_avg: 70 },
  issues_summary: { critical: 0, warning: 0, suggestion: 0 },
  summary: {
    total_urls_discovered: 1,
    urls_crawled: 1,
    crawl_success_rate: 100,
    avg_seo_score: 80,
    avg_geo_score: 70,
    overall_health: "良好",
  },
  issues_by_type: {},
  top_issues: [],
  fix_categories: [
    {
      category: "title",
      label: "标题",
      icon: "Document",
      path: "/seo",
      issue_count: 1,
      severity_max: "warning",
      affected_pages_count: 1,
      deep_link: "/seo",
    },
  ],
  started_at: null,
  completed_at: "2026-12-09T00:00:00Z",
};

const baseStatus = {
  id: 17,
  url: "https://example.com",
  domain: "example.com",
  status: "pending",
  total_pages: 0,
  analyzed_pages: 0,
  seo_score_avg: 0,
  geo_score_avg: 0,
  issues: { critical: 0, warning: 0, suggestion: 0 },
  started_at: null,
  completed_at: null,
  error_message: null,
};

const historyItem = {
  id: 17,
  url: "https://example.com",
  domain: "example.com",
  status: "completed",
  total_pages: 1,
  analyzed_pages: 1,
  seo_score_avg: 80,
  geo_score_avg: 70,
  issues_critical: 0,
  issues_warning: 0,
  issues_suggestion: 0,
  created_at: "2026-12-09T00:00:00Z",
  completed_at: "2026-12-09T00:00:00Z",
};

const TableStub = defineComponent({
  name: "ElTable",
  props: { data: { type: Array, default: () => [] } },
  setup(props) {
    return () =>
      h(
        "div",
        { class: "el-table" },
        (props.data as Array<{ url: string }>).map((row) =>
          h("div", { class: "page-row" }, row.url),
        ),
      );
  },
});

const stubs = {
  "el-form": FormStub,
  "el-form-item": { template: "<div><slot /></div>" },
  "el-input": InputStub,
  "el-input-number": { template: "<input />" },
  "el-button": ButtonStub,
  "el-card": { template: "<section><slot name='header' /><slot /></section>" },
  "el-icon": { template: "<span><slot /></span>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-empty": { template: "<div class='el-empty'><slot /></div>" },
  "el-skeleton": { template: "<div />" },
  "el-progress": { template: "<div />" },
  "el-select": SelectStub,
  "el-option": { template: "<option />" },
  "el-table": TableStub,
  "el-table-column": { template: "<div />" },
  "el-pagination": { template: "<div />" },
  "el-drawer": { template: "<div><slot /></div>" },
  "el-collapse": { template: "<div><slot /></div>" },
  "el-collapse-item": { template: "<div><slot /></div>" },
};

import WebsiteAudit from "@/views/WebsiteAudit/WebsiteAudit.vue";

function mountPage() {
  return mount(WebsiteAudit, { global: { stubs } });
}

beforeEach(() => {
  vi.clearAllMocks();
  vi.useFakeTimers();
  apiMocks.getHistory.mockResolvedValue({
    data: { reports: [], pagination: { page: 1, page_size: 10, total: 0, total_pages: 0 } },
  });
});

afterEach(() => {
  vi.useRealTimers();
});

describe("WebsiteAudit 响应解包", () => {
  it("读取 data.reports 并渲染历史列表", async () => {
    apiMocks.getHistory.mockResolvedValueOnce({
      data: {
        reports: [historyItem],
        pagination: { page: 1, page_size: 10, total: 1, total_pages: 1 },
      },
    });

    const wrapper = mountPage();
    await flushPromises();

    expect(apiMocks.getHistory).toHaveBeenCalledWith({ page_size: 10 });
    expect(wrapper.findAll(".history-item")).toHaveLength(1);
    expect(wrapper.text()).toContain("https://example.com");
  });

  it("读取 data.pages 和 data.pagination.total", async () => {
    apiMocks.getHistory.mockResolvedValueOnce({
      data: {
        reports: [historyItem],
        pagination: { page: 1, page_size: 10, total: 1, total_pages: 1 },
      },
    });
    apiMocks.getReport.mockResolvedValueOnce({ data: baseReport });
    apiMocks.getPages.mockResolvedValue({
      data: {
        pages: [
          {
            id: 31,
            url: "https://example.com/page",
            title: "页面标题",
            status: "completed",
            http_status: "200",
            seo_score: 88,
            geo_score: 77,
            word_count: 100,
            issues: [],
            analyzed_at: null,
          },
        ],
        pagination: { page: 1, page_size: 20, total: 9, total_pages: 1 },
      },
    });

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find(".history-item").trigger("click");
    await flushPromises();
    // 选中历史报告就应加载第一页，不需要先切换排序。
    expect(wrapper.find(".page-row").text()).toContain("https://example.com/page");

    expect(apiMocks.getPages).toHaveBeenCalledWith(17, {
      page: 1,
      page_size: 20,
      sort_by: "seo_score",
      order: "asc",
    });
    expect(apiMocks.getPages.mock.results).toHaveLength(1);
    await wrapper.find(".audit-select-trigger").trigger("click");
    await flushPromises();
    expect(apiMocks.getPages).toHaveBeenCalledTimes(2);
    expect(wrapper.find(".page-row").text()).toContain("https://example.com/page");
    expect(wrapper.find(".fix-categories-card").exists()).toBe(true);
  });

  it("切换至失败任务后，旧请求不得覆盖当前报告或失败原因", async () => {
    const failed = { ...historyItem, id: 19, status: "failed", error_message: "采集超时" };
    apiMocks.getHistory.mockResolvedValueOnce({ data: { reports: [historyItem, failed] } });
    let finish!: (result: unknown) => void;
    apiMocks.getReport.mockReturnValueOnce(new Promise(resolve => { finish = resolve; }));
    const wrapper = mountPage();
    await flushPromises();
    const rows = wrapper.findAll(".history-item");
    await rows[0].trigger("click");
    await rows[1].trigger("click");
    finish({ data: baseReport });
    await flushPromises();
    expect(wrapper.text()).toContain("采集超时");
    expect(wrapper.find(".report-content").exists()).toBe(false);
    expect(apiMocks.getPages).not.toHaveBeenCalled();
    wrapper.unmount();
  });

  it("启动后使用 data.report_id 作为轮询 ID", async () => {
    apiMocks.startAudit.mockResolvedValueOnce({
      data: {
        report_id: 42,
        url: "https://started.example",
        domain: "started.example",
        status: "pending",
      },
    });
    apiMocks.getStatus.mockResolvedValue({ data: baseStatus });

    const wrapper = mountPage();
    await flushPromises();
    const inputs = wrapper.findAll("input");
    await inputs[0].setValue("https://started.example");
    await wrapper.find("button").trigger("click");
    await flushPromises();
    await vi.advanceTimersByTimeAsync(3000);

    expect(apiMocks.startAudit).toHaveBeenCalledWith({
      url: "https://started.example",
      max_pages: 50,
      target_keywords: undefined,
    });
    expect(apiMocks.getStatus).toHaveBeenCalledWith(42);
  });
});
