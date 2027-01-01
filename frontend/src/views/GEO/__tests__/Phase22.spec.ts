import { mount, flushPromises } from "@vue/test-utils";
import { it, expect, vi, afterEach } from "vitest";
import ProductionMetrics from "../components/ProductionMetrics.vue";
import ChapterEditor from "../components/ChapterEditor.vue";
import KnowledgeCoverage from "../components/KnowledgeCoverage.vue";
import { delivery } from "@/api/modules/geo_delivery";
vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: { performance: vi.fn(), coverage: vi.fn(), rewrite: vi.fn() },
}));
afterEach(() => vi.resetAllMocks());

it("按需加载知识质量，保留未定义分母，并可直接筛到缺来源项", async () => {
  const totals = {
    total: 8,
    ready: 4,
    sourced: 5,
    missing: 2,
    expired: 1,
    soon: 0,
    duplicate: 0,
  };
  vi.mocked(delivery.coverage)
    .mockResolvedValueOnce({
      totals,
      items: [{ kind: "product", ...totals }],
      source_percent: 71.4,
    })
    .mockResolvedValueOnce({
      totals: { ...totals, missing: 0, sourced: 0 },
      items: [],
      source_percent: null,
    });
  const w = mount(KnowledgeCoverage, {
    props: { campaign: 9, kinds: { product: "产品" } },
  });
  expect(delivery.coverage).not.toHaveBeenCalled();
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("71.4%");
  expect(w.text()).toContain("产品");
  await w.get(".counts button").trigger("click");
  expect(w.emitted("filter")).toEqual([["missing"]]);
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("暂无适用条目");
  w.unmount();
});

it("任务详情限制首屏条数，只定位到对应草稿的异常章节", async () => {
  const summary = {
    total: 12,
    success: 12,
    failed: 0,
    checked: 12,
    passed: 12,
    score: 88,
    density: 70,
    linked: 4,
    available: 4,
    requested: 12,
    paired: 12,
    requests: 48,
    tokens: 3200,
    unknown_tokens: 0,
    usd: null,
    unknown_cost: 12,
  };
  const items = Array.from({ length: 12 }, (_, i) => ({
    job: i + 1,
    batch: 7,
    type: "article",
    version: i + 101,
    approval: "draft",
    status: "succeeded",
    model: "离线",
    score: 88,
    requests: 4,
    tokens: 400,
    usd: null,
    queue_ms: 100,
    elapsed_ms: 3300,
    model_wait_ms: 500,
    inference_ms: 3000,
    attempt: 1,
    chapters: i === 11 ? [4] : [],
    alerts: i === 11 ? ["章节待复核"] : [],
  }));
  vi.mocked(delivery.performance).mockResolvedValue({
    summary,
    batches: [],
    models: [],
    items,
  });
  const w = mount(ProductionMetrics, { props: { campaign: 3 } });
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll(".job")).toHaveLength(10);
  await w.get("input").setValue(true);
  expect(w.findAll(".job")).toHaveLength(1);
  expect(w.get(".job").text()).toContain("3.30 秒");
  await w.get(".job button").trigger("click");
  expect(w.emitted("locate")).toEqual([[7, 12, 112, 4]]);
  w.unmount();
});

it("定向修复先预览，采纳只改变目标章节", async () => {
  const second = "复核交付时间并核对凭证。";
  const w = mount(ChapterEditor, {
    props: {
      campaignId: 5,
      batchId: 7,
      jobId: 12,
      versionId: 112,
      offline: true,
      initialChapter: 2,
      fixes: [{ chapter: 2, fixes: ["补充对照材料"] }],
      modelValue:
        "依据\n\n第一章：准备\n\n第一章内容不改。\n\n第二章：核查\n\n" + second,
    },
  });
  expect(w.get("textarea").element.value).toBe(second);
  expect(w.text()).toContain("补充对照材料");
  vi.mocked(delivery.rewrite).mockResolvedValue({
    text: "对照约定与签收凭证。",
  });
  await w
    .findAll("button")
    .find((b) => b.text().startsWith("预览本章修复"))!
    .trigger("click");
  await flushPromises();
  expect(delivery.rewrite).toHaveBeenCalledWith(
    5,
    7,
    12,
    expect.objectContaining({
      version_id: 112,
      mode: "repair",
      chapter: 1,
      text: second,
    }),
  );
  expect(w.emitted("update:modelValue")).toBeUndefined();
  await w
    .findAll("button")
    .find((b) => b.text() === "采纳改写")!
    .trigger("click");
  const saved = String(w.emitted("update:modelValue")![0][0]);
  expect(saved).toContain("第一章内容不改。");
  expect(saved).toContain("对照约定与签收凭证。");
  w.unmount();
});
