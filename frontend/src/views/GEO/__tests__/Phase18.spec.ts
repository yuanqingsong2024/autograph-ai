import { mount, flushPromises } from "@vue/test-utils";
import { afterEach, it, vi, expect } from "vitest";
import {
  delivery,
  type WorkJob,
  type ReviewTicket,
} from "@/api/modules/geo_delivery";
import BrandHub from "../components/BrandHub.vue";
import ChapterEditor from "../components/ChapterEditor.vue";
import BrandShelf from "../components/BrandShelf.vue";
import BrandPortfolio from "../components/BrandPortfolio.vue";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    hub: vi.fn(),
    controlBatch: vi.fn(),
    compareRounds: vi.fn(),
    reuse: vi.fn(),
    rewrite: vi.fn(),
    presets: vi.fn(),
    blend: vi.fn(),
    portfolio: vi.fn(),
  },
}));
const global = {
  stubs: {
    ElDrawer: {
      props: ["modelValue"],
      template: '<div v-if="modelValue"><slot /></div>',
    },
    ElButton: { template: "<button><slot/></button>" },
  },
  directives: { loading: () => {} },
};

afterEach(() => {
  vi.restoreAllMocks();
  vi.resetAllMocks();
});

async function opened(label: string, items: (WorkJob | ReviewTicket)[]) {
  const api = vi.mocked(delivery.hub);
  api.mockResolvedValue({
    items: [],
    next: null,
    counts: {},
    production: true,
    delivery: true,
  });
  const w = mount(BrandHub, { props: { brand: "模拟", campaign: 5 }, global });
  await flushPromises();
  await w.get("button").trigger("click");
  await flushPromises();
  api.mockResolvedValue({ items, next: null, counts: { all: items.length } });
  await w
    .findAll("button")
    .find((x) => x.text() === label)!
    .trigger("click");
  await flushPromises();
  return w;
}

it("暂停后显示完整章节；取消须确认，继续作用到当前品牌的整个批次", async () => {
  const w = await opened("批量任务中心", [
    {
      id: 66,
      batch: 12,
      status: "paused",
      saved: 3,
      kind: "article",
    } as WorkJob,
  ]);
  expect(w.text()).toContain("已保留 3 章");
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
  await w
    .findAll("button")
    .find((b) => b.text().includes("取消批次"))!
    .trigger("click");
  expect(delivery.controlBatch).not.toHaveBeenCalled();
  confirm.mockReturnValue(true);
  vi.mocked(delivery.controlBatch).mockResolvedValue(2);
  await w
    .findAll("button")
    .find((b) => b.text().includes("继续批次"))!
    .trigger("click");
  await flushPromises();
  expect(delivery.controlBatch).toHaveBeenCalledWith(5, 12, "resume");
  expect(w.text()).toContain("已更新 2 项");
  w.unmount();
});

it("复用预览仅呈现文字，切换页面不保留输出", async () => {
  const w = await opened("批量任务中心", [
    { id: 1, batch: 12, approval: "approved", version: 15 } as WorkJob,
  ]);
  vi.mocked(delivery.reuse).mockResolvedValue({
    article: "原文",
    script: "分镜",
    social: "简讯",
  });
  await w
    .findAll("button")
    .find((b) => b.text() === "复用批准稿")!
    .trigger("click");
  await flushPromises();
  await w.get('[aria-label="输出格式"]').setValue("social");
  expect(w.get("textarea").element.value).toBe("简讯");
  await w
    .findAll("button")
    .find((b) => b.text() === "客户交付中心")!
    .trigger("click");
  expect(w.find("textarea").exists()).toBe(false);
  w.unmount();
});

it("多轮比较限制在同批次", async () => {
  const w = await opened(
    "客户交付中心",
    [3, 2, 1].map((id) => ({ id, batch: id === 1 ? 11 : 12 }) as ReviewTicket),
  );
  const picks = w.findAll('input[type="checkbox"]');
  await picks[0].setValue(true);
  expect(picks[2].attributes("disabled")).toBeDefined();
  await picks[1].setValue(true);
  vi.mocked(delivery.compareRounds).mockResolvedValue([
    {
      job: 3,
      round: 2,
      version: 1,
      title: "旧交付",
      changes: [],
      difference: null,
    },
  ]);
  await w
    .findAll("button")
    .find((b) => b.text().includes("逐版比较"))!
    .trigger("click");
  await flushPromises();
  expect(delivery.compareRounds).toHaveBeenCalledWith(5, 12, [3, 2]);
  expect(w.text()).toContain("比较基准");
  w.unmount();
});

it("局部修复仅采纳选中区，保留原文和其他章节", async () => {
  const original = "此段内容需要补充判断依据。";
  const w = mount(ChapterEditor, {
    props: {
      campaignId: 5,
      batchId: 7,
      jobId: 8,
      versionId: 11,
      offline: true,
      modelValue:
        "原文依据\n\n第一章：核实\n\n" +
        original +
        "右侧不改。\n\n第二章：复核\n\n其他章。",
    },
  });
  const t = w.get("textarea").element;
  t.setSelectionRange(0, original.length);
  vi.mocked(delivery.rewrite).mockResolvedValue({ text: "先比较两份记录。" });
  await w
    .findAll("button")
    .find((b) => b.text() === "修复选区")!
    .trigger("click");
  await flushPromises();
  expect(delivery.rewrite).toHaveBeenCalledWith(
    5,
    7,
    8,
    expect.objectContaining({ mode: "repair", text: original }),
  );
  expect(w.emitted("update:modelValue")).toBeUndefined();
  await w
    .findAll("button")
    .find((b) => b.text() === "采纳改写")!
    .trigger("click");
  const value = String(w.emitted("update:modelValue")![0][0]);
  expect(value).toContain("先比较两份记录。右侧不改。");
  expect(value).toContain("第二章：复核");
  w.unmount();
});

it("组合风格先预览，再经确认应用", async () => {
  vi.mocked(delivery.presets).mockResolvedValue(
    ["a", "b"].map((id) => ({ kind: "example", label: id, id })),
  );
  vi.mocked(delivery.blend).mockResolvedValue({
    sentence_chars: 21,
    compact: true,
  });
  const w = mount(BrandShelf, { props: { campaign: 6, busy: false } });
  w.get("details").element.open = true;
  await w.get("details").trigger("toggle");
  await flushPromises();
  for (const box of w.findAll("input[type=checkbox]")) await box.setValue(true);
  await w
    .findAll("button")
    .find((b) => b.text() === "预览组合风格")!
    .trigger("click");
  await flushPromises();
  expect(delivery.blend).toHaveBeenCalledWith(6, ["a", "b"], false);
  expect(w.text()).toContain("每句约 21 字");
  expect(w.emitted("applied")).toBeUndefined();
  vi.spyOn(window, "confirm").mockReturnValue(true);
  await w
    .findAll("button")
    .find((b) => b.text() === "应用组合风格")!
    .trigger("click");
  await flushPromises();
  expect(w.emitted("applied")).toHaveLength(1);
  w.unmount();
});

it("多品牌日历按时间合并并且只展开活动计划", async () => {
  const due = Math.floor(Date.now() / 1000) + 3600;
  const items = [1, 2].map((id) => ({
    id,
    brand: "品牌" + id,
    project: "项目" + id,
    client: "",
    active: [],
    calendar: [
      {
        id,
        state: id === 1 ? "paused" : "active",
        due: due - id,
        days: 7,
        remaining: 3,
      },
    ],
  }));
  vi.mocked(delivery.portfolio).mockResolvedValue({
    items,
    batch_generation: true,
  } as Awaited<ReturnType<typeof delivery.portfolio>>);
  const w = mount(BrandPortfolio, { props: { ready: true }, global });
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll(".slot")).toHaveLength(4);
  expect(w.get(".slot").text()).toContain("品牌2");
  await w.get('[aria-label="搜索品牌和项目"]').setValue("品牌1");
  expect(w.findAll(".slot")).toHaveLength(1);
  w.unmount();
});
