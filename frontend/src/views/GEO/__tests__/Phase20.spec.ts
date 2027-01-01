import { mount, flushPromises } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import { delivery } from "@/api/modules/geo_delivery";
import BlindPair from "../components/BlindPair.vue";
import PairArchive from "../components/PairArchive.vue";
import AssetDesk from "../components/AssetDesk.vue";
import PublicationPanel from "../components/PublicationPanel.vue";
vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    blind: vi.fn(),
    vote: vi.fn(),
    candidates: vi.fn(),
    assets: vi.fn(),
    categories: vi.fn(),
    inspect: vi.fn(),
    configure: vi.fn(),
  },
}));
afterEach(() => {
  vi.restoreAllMocks();
  vi.resetAllMocks();
});
const pair = [
  { title: "甲", content: "核对来源" },
  { title: "乙", content: "交接记录" },
];
const pin = { job: 1, batch: 2, version: 4 };
it("盲评要求两组评分与理由，完成后刷新，不自动批准", async () => {
  vi.mocked(delivery.blind).mockResolvedValue(pair);
  const w = mount(BlindPair, { props: { version: 4 } });
  expect(w.text()).not.toContain("核对来源");
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll("pre")).toHaveLength(2);
  expect(w.get("form button").attributes("disabled")).toBeDefined();
  for (const el of w.findAll("fieldset select")) await el.setValue("4");
  await w.findAll("select")[6].setValue("B");
  await w.get("textarea").setValue("具体到交接");
  await w.get("form").trigger("submit");
  await flushPromises();
  const grade = { fidelity: 4, clarity: 4, substance: 4 };
  expect(delivery.vote).toHaveBeenCalledWith(4, {
    choice: "B",
    a: grade,
    b: grade,
    note: "具体到交接",
  });
  expect(w.emitted("done")).toHaveLength(1);
  w.unmount();
});
it("匿名评分允许明确跳过，取消不写入", async () => {
  vi.spyOn(window, "confirm")
    .mockReturnValueOnce(false)
    .mockReturnValueOnce(true);
  const w = mount(BlindPair, { props: { version: 4 } });
  const skip = w.findAll("button")[1];
  await skip.trigger("click");
  expect(delivery.vote).not.toHaveBeenCalled();
  await skip.trigger("click");
  expect(delivery.vote).toHaveBeenCalledWith(4, { choice: "skip" });
  w.unmount();
});
it("负责人按版本加载候选与反馈，失败不保留旧正文", async () => {
  vi.mocked(delivery.candidates)
    .mockResolvedValueOnce({
      candidates: pair.map((r) => ({
        ...r,
        score: 86,
        inspection: { density: 42, overlap: 2, chapters: [], penalty: 1 },
      })),
      feedback: [{ choice: 1, grades: [], note: "甲更明确" }],
    })
    .mockRejectedValueOnce(new Error("版本已变化"));
  const w = mount(PairArchive, { props: { campaign: 1, pin, selected: 2 } });
  expect(delivery.candidates).not.toHaveBeenCalled();
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("甲更明确");
  expect(w.findAll("pre")).toHaveLength(2);
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll("pre")).toHaveLength(0);
  w.unmount();
});
it("批量管理允许草稿质检，不得混入客户包", async () => {
  const row = {
    id: 1,
    ...pin,
    title: "稿件",
    kind: "article",
    state: "draft",
    category: "",
  };
  vi.mocked(delivery.assets).mockResolvedValue({
    items: [row],
    categories: [],
    next: null,
  });
  vi.mocked(delivery.inspect).mockResolvedValue([
    {
      ...pin,
      title: "稿件",
      approved: false,
      blockers: ["未批准"],
      citations: 2,
      platforms: [],
      quality: true,
      attention: 1,
    },
  ]);
  const w = mount(AssetDesk, { props: { campaign: 8, sharing: true } });
  const click = async (text: string) => {
    await w
      .findAll("button")
      .find((b) => b.text().includes(text))!
      .trigger("click");
    await flushPromises();
  };
  await w.get("form").trigger("submit");
  await flushPromises();
  await click("批量管理资产");
  await click("选本页前");
  await click("生成交付前报告");
  expect(delivery.inspect).toHaveBeenCalledWith(8, [pin]);
  expect(w.text()).toContain("未批准");
  expect(w.text()).not.toContain("下载客户包");
  vi.spyOn(window, "confirm").mockReturnValue(true);
  await w.get('[aria-label="统一分类"]').setValue("交接");
  await click("应用分类");
  expect(delivery.categories).toHaveBeenCalledWith(8, [pin], "交接");
  expect(w.find(".report").exists()).toBe(false);
  w.unmount();
});
it("起稿模板只填入草稿，不自动保存", async () => {
  const w = mount(PublicationPanel, {
    props: {
      campaign: 1,
      snapshot: 2,
      initial: {
        layout: null,
        offline: true,
        rules: { avoid: [], guidance: "", snapshot: null },
      },
    },
  });
  await w.get('[aria-label="企业内容起稿模板"]').setValue("采购评估");
  expect(w.get('[aria-label="长文风格"]').element).toHaveProperty(
    "value",
    "analysis",
  );
  expect(delivery.configure).not.toHaveBeenCalled();
  w.unmount();
});
