import { mount, flushPromises } from "@vue/test-utils";
import { it, expect, vi, beforeEach } from "vitest";
import GenerationWorkspace from "../components/GenerationWorkspace.vue";
import { pageStubs, slotStub } from "./aiVisibilityTestUtils";

vi.mock("@/composables/useExperience", () => ({
  useDismissal: () => ({ seen: true, dismiss: vi.fn() }),
}));
const api = vi.hoisted(() => ({
  listSnapshots: vi.fn(),
  getQuestionSet: vi.fn(),
  createGenerationJob: vi.fn(),
}));
const query: Record<string, string> = {};
const store = {
  currentCampaignId: 8,
  questionSets: [{ id: 2, status: "frozen" }],
  generationJobs: [],
  fetchGenerationJobs: vi.fn(),
};
vi.mock("vue-router", () => ({ useRoute: () => ({ query }) }));
vi.mock("@/stores/geo_trusted", () => ({ useGeoTrustedStore: () => store }));
vi.mock("@/api/modules/geo_trusted", () => ({
  geoTrustedApi: api,
  GENERATION_TYPE_LABELS: { article: "文章" },
}));
vi.mock("../components/BatchDesk.vue", () => ({
  __esModule: true,
  default: { name: "BatchDesk", template: "<div class='desk'>专业工具</div>" },
}));
const question = (id: number, set = 2, is_active = true) => ({
  id,
  question_set_id: set,
  is_active,
  question_text: "内容",
});
beforeEach(() => {
  localStorage.clear();
  vi.resetAllMocks();
  delete query.batch;
  query.campaign = "8";
  store.questionSets = [
    { id: 2, status: "frozen" },
    { id: 1, status: "draft" },
  ];
  api.listSnapshots.mockResolvedValue([{ id: 7, snapshot_hash: "demo" }]);
  api.getQuestionSet.mockResolvedValue({
    questions: [question(3), question(1, 2, false), question(4, 9)],
  });
});
async function start() {
  const w = mount(GenerationWorkspace, {
    attachTo: document.body,
    global: {
      stubs: {
        ...pageStubs,
        "el-form": slotStub("ElForm"),
        "el-select": {
          name: "ElSelect",
          props: ["modelValue"],
          template: "<div/>",
        },
        GlossaryTooltip: true,
        ElRadioGroup: slotStub("ElRadioGroup"),
        ElRadioButton: true,
      },
    },
  });
  await flushPromises();
  return w;
}
it("只预选唯一有效组合，显式提交，阻止重复请求", async () => {
  const w = await start();
  expect(w.text()).toContain("已选快照 #7 · 1 题");
  expect(api.createGenerationJob).not.toHaveBeenCalled();
  api.createGenerationJob.mockReturnValue(new Promise(() => {}));
  const btn = w.findAll("button").find((b) => b.text() === "创建生成任务")!;
  await btn.trigger("click");
  await btn.trigger("click");
  expect(api.createGenerationJob).toHaveBeenCalledTimes(1);
  expect(api.createGenerationJob).toHaveBeenCalledWith({
    campaign_id: 8,
    knowledge_snapshot_id: 7,
    question_ids: [3],
    generation_type: "article",
    input_params: {},
  });
  w.unmount();
});
it("多个快照和多题都不代选", async () => {
  api.listSnapshots.mockResolvedValue([
    { id: 7, snapshot_hash: "a" },
    { id: 8, snapshot_hash: "b" },
  ]);
  api.getQuestionSet.mockResolvedValue({
    questions: [question(1), question(2)],
  });
  const w = await start();
  const selects = w.findAllComponents({ name: "ElSelect" });
  expect(selects[0].props("modelValue")).toBeNull();
  expect(selects[2].props("modelValue")).toEqual([]);
  expect(w.text()).toContain("请选择本次使用");
});
it("资料缺失时直接导航而不提交", async () => {
  api.listSnapshots.mockResolvedValue([]);
  const w = await start();
  await w.get(".creation-status button").trigger("click");
  expect(w.emitted("prepare")).toEqual([["knowledge"]]);
  expect(api.createGenerationJob).not.toHaveBeenCalled();
});
it("题目失败可原地重试", async () => {
  api.getQuestionSet.mockRejectedValueOnce(new Error("internal"));
  const w = await start();
  expect(w.text()).toContain("题目加载失败");
  await w.get(".creation-status button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("1 题");
});
it("首次不加载批次，切换保留工具，记住模式", async () => {
  const w = await start();
  expect(w.find(".desk").exists()).toBe(false);
  const buttons = w.findAll(".creation-mode button");
  await buttons[1].trigger("click");
  await flushPromises();
  const desk = w.get(".desk").element;
  await buttons[0].trigger("click");
  expect(desk.parentElement?.style.display).toBe("none");
  expect(buttons[0].attributes("aria-pressed")).toBe("true");
  await buttons[1].trigger("click");
  expect(w.get(".desk").element).toBe(desk);
  expect(desk.parentElement?.style.display).not.toBe("none");
  w.unmount();
  expect((await start()).get(".desk").isVisible()).toBe(true);
});
it("批次链接只对匹配项目自动打开", async () => {
  query.batch = "19";
  expect((await start()).get(".desk").isVisible()).toBe(true);
  query.campaign = "9";
  expect((await start()).find(".desk").exists()).toBe(false);
});
it("快照失败与空态分开，重试后只有草稿题集时直达诊断", async () => {
  store.questionSets = [{ id: 1, status: "draft" }];
  api.listSnapshots.mockRejectedValueOnce(new Error("internal"));
  const w = await start();
  expect(w.text()).toContain("知识快照加载失败");
  await w.get(".creation-status button").trigger("click");
  await flushPromises();
  await w.get(".creation-status button").trigger("click");
  expect(w.emitted("prepare")).toEqual([["diagnosis"]]);
  expect(api.getQuestionSet).not.toHaveBeenCalled();
});
it("快速切换题集时，迟到的旧题目不覆盖当前选择", async () => {
  store.questionSets.push({ id: 9, status: "frozen" });
  let resolveOld!: (_value: unknown) => void;
  api.getQuestionSet.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        resolveOld = resolve;
      }),
  );
  const w = await start();
  const fields = w.findAllComponents({ name: "ElSelect" });
  for (const id of [9, 2]) {
    fields[1].vm.$emit("update:modelValue", id);
    fields[1].vm.$emit("change", id);
    await flushPromises();
  }
  resolveOld({ questions: [question(99, 9)] });
  await flushPromises();
  expect(fields[2].props("modelValue")).toEqual([3]);
});
