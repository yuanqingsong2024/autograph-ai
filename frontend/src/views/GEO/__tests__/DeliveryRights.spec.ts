import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, expect, it, vi } from "vitest";
import BatchDesk from "../components/BatchDesk.vue";
import DeliverySettings from "../components/DeliverySettings.vue";
import { delivery } from "@/api/modules/geo_delivery";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    queue: vi.fn(),
    settings: vi.fn(),
    history: vi.fn(),
    detail: vi.fn(),
    submit: vi.fn(),
    brand: vi.fn(),
    issue: vi.fn(),
    revoke: vi.fn(),
    retry: vi.fn(),
    controlBatch: vi.fn(),
  },
}));
vi.mock("@/api/modules/geo_trusted", () => ({
  GENERATION_TYPE_LABELS: { article: "文章" },
}));
vi.mock("element-plus", async (importOriginal) => ({
  ...(await importOriginal<typeof import("element-plus")>()),
  ElMessageBox: { confirm: vi.fn().mockResolvedValue(true) },
  ElMessage: { error: vi.fn(), success: vi.fn() },
}));
const global = {
  stubs: {
    ElInput: {
      props: ["modelValue"],
      template:
        '<input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
    },
    ElButton: { template: "<button><slot/></button>" },
    ElCheckbox: true,
    ElCheckboxGroup: true,
    ElDrawer: true,
  },
};
const plan = {
  api_access: true,
  white_label: true,
  batch_generation: true,
  keys: [],
  branding: null,
};
const props = { campaignId: 7, snapshot: 4, questions: [9, 10], styleText: "" };

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(delivery.settings).mockResolvedValue(plan);
  vi.mocked(delivery.queue).mockResolvedValue([]);
  vi.mocked(delivery.history).mockResolvedValue([]);
});

it("没有授权时不展示交付工具，也不读取批次", async () => {
  vi.mocked(delivery.settings).mockResolvedValue({
    ...plan,
    api_access: false,
    white_label: false,
    batch_generation: false,
  });
  const desk = mount(BatchDesk, { props, global });
  const settings = mount(DeliverySettings, {
    props: { campaignId: 7 },
    global,
  });
  await flushPromises();
  expect(desk.find(".batch").exists()).toBe(false);
  expect(settings.find(".delivery-tools").exists()).toBe(false);
  expect(delivery.history).not.toHaveBeenCalled();
  desk.unmount();
  settings.unmount();
});

it("企业版只展示白标，保存出品方时使用当前项目", async () => {
  vi.mocked(delivery.settings).mockResolvedValue({
    ...plan,
    api_access: false,
  });
  const w = mount(DeliverySettings, { props: { campaignId: 7 }, global });
  await flushPromises();
  expect(w.text()).not.toContain("创建项目密钥");
  await w.get("input[placeholder=出品方名称]").setValue("青禾");
  await w.get("button").trigger("click");
  await flushPromises();
  expect(delivery.brand).toHaveBeenCalledWith(
    7,
    expect.objectContaining({ publisher: "青禾" }),
  );
  w.unmount();
});

it("密钥默认为只读，隐藏后不再展示明文", async () => {
  vi.mocked(delivery.issue).mockResolvedValue({ id: 42, key: "local-fixture" });
  const w = mount(DeliverySettings, { props: { campaignId: 7 }, global });
  await flushPromises();
  await w.get("input[placeholder^=密钥用途]").setValue("看板");
  await w
    .findAll("button")
    .find((b) => b.text() === "创建项目密钥")!
    .trigger("click");
  await flushPromises();
  expect(delivery.issue).toHaveBeenCalledWith(7, "看板", false);
  expect(w.get<HTMLInputElement>("input[readonly]").element.value).toBe(
    "local-fixture",
  );
  await w.get(".secret button").trigger("click");
  expect(w.find("input[readonly]").exists()).toBe(false);
  w.unmount();
});

it("超过二十项禁止提交，单项失败可重试", async () => {
  const item = {
    id: 9,
    type: "article" as const,
    question_id: 4,
    retryable: true,
    attempts: 1,
    status: "failed",
    error: "GENERATION_FAILED",
    quality_passed: null,
    cost_usd: null,
    version_id: null,
  };
  const batch = { id: 8, request_id: "request1", created: 1, items: [item] };
  vi.mocked(delivery.history).mockResolvedValue([
    { id: 8, count: 1, created: 1 },
  ]);
  vi.mocked(delivery.detail).mockResolvedValue(batch);
  vi.mocked(delivery.retry).mockResolvedValue(batch);
  const w = mount(BatchDesk, {
    props: { ...props, questions: Array(21).fill(9) },
    global,
  });
  await flushPromises();
  const submit = w.findAll("button").find((b) => b.text() === "提交批次")!;
  expect(submit.attributes("disabled")).toBeDefined();
  await w.get(".entry button").trigger("click");
  await flushPromises();
  expect(delivery.retry).toHaveBeenCalledWith(7, 8, item);
  expect(delivery.submit).not.toHaveBeenCalled();
  w.unmount();
});

it("行业模板随文章提交，修改工单可从项目待办找到", async () => {
  vi.mocked(delivery.queue).mockResolvedValue([
    { batch: 8, state: "changes", label: "本轮", overdue: false },
  ]);
  vi.mocked(delivery.submit).mockResolvedValue({
    id: 8,
    request_id: "stage",
    created: 1,
    items: [],
  });
  const w = mount(BatchDesk, { props, global });
  await flushPromises();
  expect(w.text()).toContain("客户要求修改");
  await w.get('[aria-label="文章模板"]').setValue("manufacturing");
  await w
    .findAll("button")
    .find((b) => b.text() === "提交批次")!
    .trigger("click");
  await flushPromises();
  expect(delivery.submit).toHaveBeenCalledWith(
    7,
    expect.objectContaining({ industry: "manufacturing", types: ["article"] }),
  );
  w.unmount();
});

it("待办读取失败仍能处理项目批次", async () => {
  vi.mocked(delivery.queue).mockRejectedValueOnce(new Error("暂不可用"));
  const w = mount(BatchDesk, { props, global });
  await flushPromises();
  expect(w.text()).toContain("待办暂不可用");
  expect(delivery.history).toHaveBeenCalledWith(7, 0);
  w.unmount();
});

it("进度与单项取消绑定当前批次、任务和尝试次数", async () => {
  const item = {
    id: 19,
    type: "article" as const,
    question_id: 4,
    retryable: false,
    attempts: 2,
    status: "running",
    error: null,
    quality_passed: null,
    cost_usd: null,
    version_id: null,
  };
  const batch = { id: 8, request_id: "progress", created: 1, items: [item] };
  vi.mocked(delivery.settings).mockResolvedValue(plan);
  vi.mocked(delivery.history).mockResolvedValue([
    { id: 8, count: 1, created: 1 },
  ]);
  vi.mocked(delivery.detail)
    .mockResolvedValueOnce({
      ...batch,
      progress: {
        finished: 0,
        blocked: 0,
        percent: 33,
        expected_at: 1234567890,
      },
    })
    .mockResolvedValueOnce({
      ...batch,
      items: [{ ...item, status: "cancelled" }],
      progress: { finished: 1, blocked: 0, percent: 100, expected_at: null },
    });
  vi.mocked(delivery.controlBatch).mockResolvedValue(1);
  const w = mount(BatchDesk, { props, global });
  await flushPromises();
  expect(w.text()).toContain("预计完成");
  expect(w.get("progress").attributes("value")).toBe("33");
  await w
    .findAll("button")
    .find((b) => b.text() === "取消此项")!
    .trigger("click");
  await flushPromises();
  expect(delivery.controlBatch).toHaveBeenCalledWith(7, 8, "cancel", {
    job: 19,
    attempt: 2,
  });
  expect(w.get("progress").attributes("value")).toBe("100");
  expect(w.text()).not.toContain("取消此项");
  w.unmount();
});
