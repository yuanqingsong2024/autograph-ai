/**
 * 网站审计域残留回归用例（FE-R2c：B-S5 / B-G4）
 *
 * 覆盖的缺陷：
 * - B-S5：额度用尽时按钮旁没有重置时间
 * - B-S5：最大页面数填 5 仍标 [invalid]，且「校验」与「按钮可用」自相矛盾
 * - B-G4：校验失败时静默 return（点下去没有任何反馈）
 *
 * ⚠️ 断言的是**可见 DOM**：删掉模板里的提示块，用例必须打红。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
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

const quotaMocks = vi.hoisted(() => ({
  fetchQuotaUsage: vi.fn(),
}));

vi.mock("@/api/modules/websiteAudit", () => ({
  websiteAudit: apiMocks,
}));

vi.mock("@/api/modules/quota", () => ({
  fetchQuotaUsage: quotaMocks.fetchQuotaUsage,
}));

vi.mock("@/components/SkeletonGrid.vue", () => ({
  default: defineComponent({ name: "SkeletonGrid", setup: () => () => h("div") }),
}));

vi.mock("@/components/ReportExport/ReportExport.vue", () => ({
  default: defineComponent({ name: "ReportExport", setup: () => () => h("div") }),
}));

vi.mock("@/components/PageHeader.vue", () => ({
  default: defineComponent({ name: "PageHeader", setup: () => () => h("div") }),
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
    ElMessageBox: { confirm: vi.fn() },
  };
});

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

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

const InputNumberStub = defineComponent({
  name: "ElInputNumber",
  props: { modelValue: { type: [Number, String], default: 0 } },
  emits: ["update:modelValue"],
  setup(props, { emit }) {
    return () =>
      h("input", {
        class: "el-input-number",
        value: String(props.modelValue),
        onInput: (event: Event) => {
          const raw = (event.target as HTMLInputElement).value;
          // 真实 el-input-number 会把输入解析成 number（空串为 null）
          emit("update:modelValue", raw === "" ? null : Number(raw));
        },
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

const stubs = {
  "el-form": { template: "<form><slot /></form>" },
  "el-form-item": { template: "<div class='form-item'><slot /></div>" },
  "el-input": InputStub,
  "el-input-number": InputNumberStub,
  "el-button": ButtonStub,
  "el-card": { template: "<section><slot name='header' /><slot /></section>" },
  "el-icon": { template: "<span><slot /></span>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-empty": { template: "<div class='el-empty'><slot /></div>" },
  "el-skeleton": { template: "<div />" },
  "el-progress": { template: "<div />" },
  "el-select": { template: "<div><slot /></div>" },
  "el-option": { template: "<option />" },
  "el-table": { template: "<div><slot /></div>" },
  "el-table-column": { template: "<div />" },
  "el-pagination": { template: "<div />" },
  "el-drawer": { template: "<div><slot /></div>" },
  "el-collapse": { template: "<div><slot /></div>" },
  "el-collapse-item": { template: "<div><slot /></div>" },
};

import WebsiteAudit from "@/views/WebsiteAudit/WebsiteAudit.vue";

const quotaOk = {
  features: [
    {
      feature: "website_audit",
      label: "网站审计",
      used: 0,
      limit: 1,
      remaining: 1,
      is_unlimited: false,
      reset_at: "2027-01-01",
    },
  ],
};

const quotaExhausted = {
  features: [
    {
      feature: "website_audit",
      label: "网站审计",
      used: 1,
      limit: 1,
      remaining: 0,
      is_unlimited: false,
      reset_at: "2027-01-01",
    },
  ],
};

function mountPage() {
  return mount(WebsiteAudit, { global: { stubs } });
}

function findStartButton(wrapper: ReturnType<typeof mountPage>) {
  const buttons = wrapper.findAll("button");
  const target = buttons.find((btn) => btn.text().includes("开始审计"));
  if (!target) throw new Error("未找到「开始审计」按钮");
  return target;
}

function findMaxPagesInput(wrapper: ReturnType<typeof mountPage>) {
  const input = wrapper.find("input.el-input-number");
  if (!input.exists()) throw new Error("未找到最大页面数输入框");
  return input;
}

beforeEach(() => {
  vi.clearAllMocks();
  quotaMocks.fetchQuotaUsage.mockResolvedValue(quotaOk);
  apiMocks.getHistory.mockResolvedValue({
    data: {
      reports: [],
      pagination: { page: 1, page_size: 10, total: 0, total_pages: 0 },
    },
  });
});

describe("B-S5 额度用尽时按钮旁明示重置时间", () => {
  it("额度 1/1 用尽 ⇒ 按钮禁用 + 显示带年份的重置时间", async () => {
    quotaMocks.fetchQuotaUsage.mockResolvedValue(quotaExhausted);

    const wrapper = mountPage();
    await flushPromises();

    const reason = wrapper.find("[data-test='audit-quota-blocked-reason']");
    expect(reason.exists()).toBe(true);
    expect(reason.text()).toContain("网站审计额度已用尽（1/1）");
    // 2026-12 用尽的额度在 2027-01-01 重置，必须带年份
    expect(reason.text()).toContain("2027 年 1 月 1 日");
    expect(findStartButton(wrapper).attributes("disabled")).toBeDefined();
  });

  it("额度充足时不显示重置时间提示", async () => {
    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find("[data-test='audit-quota-blocked-reason']").exists()).toBe(false);
  });

  it("查不到配额（接口失败）时不得误禁用 —— 提示缺失不能升级成功能不可用", async () => {
    quotaMocks.fetchQuotaUsage.mockResolvedValue(null);

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();

    expect(wrapper.find("[data-test='audit-quota-blocked-reason']").exists()).toBe(false);
    expect(findStartButton(wrapper).attributes("disabled")).toBeUndefined();
  });
});

describe("B-S5 最大页面数校验与按钮启用状态一致", () => {
  it("填 5 是合法值：不标 invalid，且按钮可用", async () => {
    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();

    await findMaxPagesInput(wrapper).setValue("5");
    await flushPromises();

    // 不得出现任何校验提示（含「1–500 之间」这类区间文案）
    expect(wrapper.find("[data-test='audit-max-pages-error']").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("最大页面数需为 1–500 之间的整数");
    // 不标 invalid ⇒ 按钮必须可用（校验与启用状态一致）
    expect(findStartButton(wrapper).attributes("disabled")).toBeUndefined();
  });

  it("填 501 越界：标出原因，且按钮禁用（invalid ⇒ 禁用）", async () => {
    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();

    await findMaxPagesInput(wrapper).setValue("501");
    await flushPromises();

    const error = wrapper.find("[data-test='audit-max-pages-error']");
    expect(error.exists()).toBe(true);
    expect(error.text()).toContain("1–500");
    expect(findStartButton(wrapper).attributes("disabled")).toBeDefined();
  });

  it("清空最大页面数：标出原因，且按钮禁用", async () => {
    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();

    await findMaxPagesInput(wrapper).setValue("");
    await flushPromises();

    expect(wrapper.find("[data-test='audit-max-pages-error']").text()).toContain(
      "请输入最大页面数",
    );
    expect(findStartButton(wrapper).attributes("disabled")).toBeDefined();
  });
});

describe("B-G4 校验失败必须给反馈，不得静默", () => {
  it("URL 为空时按钮禁用并给出 inline 原因", async () => {
    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.text()).toContain("请输入网站 URL 后再开始审计");
    expect(findStartButton(wrapper).attributes("disabled")).toBeDefined();
  });

  it("URL 非法时给 inline 原因，且不发起请求", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.find("input").setValue("example.com");
    await flushPromises();

    expect(wrapper.text()).toContain("URL 格式不正确");
    expect(findStartButton(wrapper).attributes("disabled")).toBeDefined();
    expect(apiMocks.startAudit).not.toHaveBeenCalled();
  });

  it("校验通过后点击能真正发起审计并显示 loading", async () => {
    let resolveStart: (value: unknown) => void = () => {};
    apiMocks.startAudit.mockImplementation(
      () => new Promise((resolve) => (resolveStart = resolve)),
    );

    const wrapper = mountPage();
    await flushPromises();
    await wrapper.find("input").setValue("https://example.com");
    await flushPromises();
    await findMaxPagesInput(wrapper).setValue("5");
    await flushPromises();

    await findStartButton(wrapper).trigger("click");
    await flushPromises();

    expect(apiMocks.startAudit).toHaveBeenCalledWith({
      url: "https://example.com",
      max_pages: 5,
      target_keywords: undefined,
    });
    expect(findStartButton(wrapper).attributes("data-loading")).toBe("true");

    resolveStart({ data: { report_id: 9, url: "https://example.com", domain: "example.com", status: "pending" } });
    await flushPromises();
  });
});
