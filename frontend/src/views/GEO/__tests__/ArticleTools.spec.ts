import { mount, flushPromises } from "@vue/test-utils";
import { it, expect, vi, beforeEach, afterEach } from "vitest";
import ArticleTools from "../components/ArticleTools.vue";
import TeamLibrary from "../components/TeamLibrary.vue";

const api = {
  open: vi.fn(),
  save: vi.fn(),
  restore: vi.fn(),
  proof: vi.fn(),
  style: vi.fn(),
  suggestions: vi.fn(),
  suggest: vi.fn(),
  library: vi.fn(),
};
vi.mock("@/api/modules/geo_delivery", () => ({
  editorApi: () => api,
  delivery: { library: (id: number) => api.library(id) },
}));
const article = { title: "原题", content: "事实。", edition: {} };
const revised = { ...article, title: "改题" };
const create = () =>
  mount(ArticleTools, {
    props: {
      campaign: 1,
      batch: 2,
      job: 3,
      version: 4,
      article,
      offline: true,
      busy: false,
    },
  });
beforeEach(() => {
  vi.resetAllMocks();
  api.open.mockResolvedValue({ history: [], recovery: null });
  api.save.mockResolvedValue(1);
});
afterEach(() => {
  vi.useRealTimers();
});
it("合并连续输入，撤销后可重做，不发送封面字节", async () => {
  vi.useFakeTimers();
  const w = create();
  await flushPromises();
  await w.setProps({ article: revised });
  await w.get(".actions button").trigger("click");
  expect(w.emitted("replace")?.[0]).toEqual([article]);
  await w.setProps({ article });
  await w.findAll(".actions button")[1].trigger("click");
  expect(w.emitted("replace")?.[1]).toEqual([revised]);
  await w.setProps({
    article: {
      ...revised,
      edition: { cover_id: 9, cover: { alt: "图", png: "xyz" } },
    },
  });
  await vi.advanceTimersByTimeAsync(1100);
  expect(api.save).toHaveBeenCalledTimes(1);
  expect(api.save).toHaveBeenCalledWith({
    ...revised,
    edition: { cover_id: 9 },
    serial: 0,
  });
  w.unmount();
});
it("未处理的旧暂存不被覆盖，恢复需显式选择", async () => {
  vi.useFakeTimers();
  api.open.mockResolvedValue({
    history: [],
    recovery: { ...revised, serial: 2 },
  });
  const w = create();
  await flushPromises();
  await w.setProps({ article: { ...article, title: "另一个标题" } });
  await vi.advanceTimersByTimeAsync(1300);
  expect(api.save).not.toHaveBeenCalled();
  await w.get("aside button").trigger("click");
  expect(w.emitted("replace")).toEqual([[revised]]);
  w.unmount();
});
it("历史稿只加载到编辑区", async () => {
  api.open.mockResolvedValue({
    history: [{ id: 2, revision: 1, title: "初版" }],
    recovery: null,
  });
  api.restore.mockResolvedValue(revised);
  const w = create();
  await flushPromises();
  await w.get(".actions select").setValue("2");
  await flushPromises();
  expect(api.restore).toHaveBeenCalledWith(2);
  expect(w.emitted("replace")).toEqual([[revised]]);
  expect(api.save).not.toHaveBeenCalled();
  w.unmount();
});
it("改正文清除旧证据，摘要摘录要采纳才写入", async () => {
  api.proof.mockResolvedValue([
    {
      line: 1,
      status: "quoted",
      refs: [{ revision: 44, sources: [9] }],
      flags: [],
    },
  ]);
  api.suggest.mockResolvedValue({
    title: "建议标题",
    summary: "摘录",
    keywords: ["交付"],
    extractive: true,
  });
  const w = create();
  await flushPromises();
  const click = async (label: string) => {
    await w
      .findAll("button")
      .find((b) => b.text() === label)!
      .trigger("click");
    await flushPromises();
  };
  await click("核对当前正文");
  expect(w.text()).toContain("来源 #9");
  const changed = { ...article, content: "新内容" };
  await w.setProps({ article: changed });
  expect(w.text()).not.toContain("来源 #9");
  await click("AI 优化标题与摘要");
  expect(w.text()).toContain("摘要已回退");
  expect(w.emitted("replace")).toBeUndefined();
  await click("采纳建议");
  expect(w.emitted("replace")).toEqual([
    [
      {
        ...changed,
        title: "建议标题",
        edition: { summary: "摘录", keywords: ["交付"] },
      },
    ],
  ]);
  w.unmount();
});
it("可以复用同事选题但不显示移除按钮", async () => {
  api.library.mockResolvedValue([
    { id: 2, label: "合作", kind: "topic", body: "合成交接流程", mine: false },
  ]);
  const w = mount(TeamLibrary, { props: { campaign: 1 } });
  w.element.setAttribute("open", "");
  await w.trigger("toggle");
  await flushPromises();
  expect(w.text()).not.toContain("移除");
  await w.get("article button").trigger("click");
  expect(w.emitted("topic")).toEqual([["合成交接流程"]]);
  w.unmount();
});

it("全文建议逐条采纳，编辑后丢弃过期结果", async () => {
  const w = create();
  await flushPromises();
  const start = { ...article, content: "原句。\n其他。" };
  await w.setProps({ article: start });
  api.suggestions.mockResolvedValue([
    { line: 1, before: "原句。", after: "改句。", reasons: ["措辞"] },
    { line: 2, before: "其他。", after: null, reasons: ["核查"] },
  ]);
  await w.get(".review-lines button").trigger("click");
  await flushPromises();
  await w.get(".review-lines li button").trigger("click");
  const next = { ...start, content: "改句。\n其他。" };
  expect(w.emitted("replace")?.[0]).toEqual([next]);
  await w.setProps({ article: next });
  expect(w.findAll(".review-lines li")).toHaveLength(1);
  expect(w.get(".review-lines li button").text()).toBe("忽略");
  await w.setProps({ article });
  expect(w.findAll(".review-lines li")).toHaveLength(0);
  w.unmount();
});
it("关闭前冲刷暂存并阻止失败静默丢稿", async () => {
  const w = create();
  await flushPromises();
  await w.setProps({ article: revised });
  api.save.mockRejectedValueOnce(new Error("冲突"));
  expect(await w.vm.flush()).toBe(false);
  expect(await w.vm.flush()).toBe(true);
  expect(api.save).toHaveBeenCalledTimes(2);
  w.unmount();
});

it("打开暂存慢时，立即关闭仍等待校验后保存", async () => {
  let loaded!: (_value: unknown) => void;
  api.open.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        loaded = resolve;
      }),
  );
  const w = create();
  await w.setProps({ article: revised });
  const closed = w.vm.flush();
  expect(api.save).not.toHaveBeenCalled();
  loaded({ history: [], recovery: null });
  expect(await closed).toBe(true);
  expect(api.save).toHaveBeenCalledWith({ ...revised, serial: 0 });
  w.unmount();
});
it("保存中再次编辑，关闭时等第一份提交后按新序号冲刷", async () => {
  let saved!: (_serial: number) => void;
  api.save.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        saved = resolve;
      }),
  );
  const w = create();
  await flushPromises();
  await w.setProps({ article: revised });
  const first = w.vm.flush();
  await flushPromises();
  const next = { ...revised, title: "最终版" };
  await w.setProps({ article: next });
  const last = w.vm.flush();
  saved(1);
  await first;
  expect(await last).toBe(true);
  expect(api.save).toHaveBeenLastCalledWith({ ...next, serial: 1 });
  w.unmount();
});

it("只批量采纳预览中的勾选项，风险行不可选，正文变化时清除风格结果", async () => {
  const w = create();
  await flushPromises();
  const content = "甲。\n乙。\n丙。\n丁。";
  await w.setProps({ article: { ...article, content } });
  api.style.mockResolvedValue({ score: 50, checks: [] });
  api.suggestions.mockResolvedValue(
    content.split("\n").map((before, i) => ({
      line: i + 1,
      before,
      after: i === 1 ? null : before + "改",
      reasons: ["测试"],
    })),
  );
  async function click(label: string) {
    await w
      .findAll(".review-lines button")
      .find((b) => b.text().startsWith(label))!
      .trigger("click");
    await flushPromises();
  }
  await click("检查品牌风格");
  expect(w.text()).toContain("50 分");
  await click("检查全文");
  const boxes = w.findAll(".review-lines input[type=checkbox]");
  expect(boxes).toHaveLength(3);
  await click("全选可采纳项");
  await boxes[1].setValue(false);
  await click("预览所选");
  expect(w.findAll(".selection-preview ins").map((x) => x.text())).toEqual([
    "甲。改",
    "丁。改",
  ]);
  expect(w.emitted("replace")).toBeUndefined();
  await click("确认采纳所选");
  const next = { ...article, content: "甲。改\n乙。\n丙。\n丁。改" };
  expect(w.emitted("replace")).toEqual([[next]]);
  await w.setProps({ article: next });
  expect(w.text()).not.toContain("50 分");
  w.unmount();
});
