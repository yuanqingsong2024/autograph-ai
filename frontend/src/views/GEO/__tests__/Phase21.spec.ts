import { mount, flushPromises } from "@vue/test-utils";
import { it, expect, vi } from "vitest";
import ProductionMetrics from "../components/ProductionMetrics.vue";
import PairArchive from "../components/PairArchive.vue";
import { delivery } from "@/api/modules/geo_delivery";
vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    performance: vi.fn(),
    candidates: vi.fn(),
    previewPair: vi.fn(),
    savePair: vi.fn(),
  },
}));
it("成本面板按需加载、未知不记零，可跳回指定批次", async () => {
  const summary = {
    total: 3,
    success: 2,
    failed: 1,
    checked: 2,
    passed: 1,
    score: 74,
    density: 22,
    linked: 1,
    available: 2,
    requested: 1,
    paired: 1,
    requests: 5,
    tokens: null,
    unknown_tokens: 2,
    usd: null,
    unknown_cost: 2,
  };
  vi.mocked(delivery.performance).mockResolvedValue({
    summary,
    batches: [{ ...summary, batch: 55 }],
    models: [{ ...summary, model: "离线模型" }],
  });
  const w = mount(ProductionMetrics, { props: { campaign: 5 } });
  expect(delivery.performance).not.toHaveBeenCalled();
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("缺 2 项");
  await w.get("th button").trigger("click");
  expect(w.emitted("open")).toEqual([[55]]);
  await w.get("select").setValue("models");
  expect(w.text()).toContain("离线模型");
  w.unmount();
});
it("按章选稿更换来源后必须重新预览，再另存为新版本", async () => {
  const pin = { batch: 8, version: 4, job: 2 };
  vi.mocked(delivery.candidates).mockResolvedValue({
    editable: true,
    outline: ["开篇", "结尾"],
    feedback: [],
    candidates: [],
    bias: { count: 1, agree: 1, comparable: 1, delta: 4, mae: 5 },
  });
  vi.mocked(delivery.previewPair).mockResolvedValue({
    passed: true,
    issues: [],
    units: 2111,
    title: "组合",
    content: "新正文",
    changed: true,
  });
  vi.mocked(delivery.savePair).mockResolvedValue({ version: 7 });
  const w = mount(PairArchive, { props: { campaign: 3, pin, selected: 1 } });
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("平均绝对偏差 5");
  await w.get("input").setValue(true);
  await w.get("fieldset button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("新正文");
  await w.findAll("select")[2].setValue("2");
  expect(w.text()).not.toContain("新正文");
  await w.get("fieldset button").trigger("click");
  await flushPromises();
  await w.findAll("fieldset button")[1].trigger("click");
  await flushPromises();
  expect(delivery.savePair).toHaveBeenCalledWith(3, pin, 1, [1, 2]);
  expect(w.emitted("saved")).toEqual([[7]]);
  w.unmount();
});
