import { mount, flushPromises } from "@vue/test-utils";
import { it, expect, vi, beforeEach } from "vitest";
import ChapterEditor from "../components/ChapterEditor.vue";
import { paragraphDiff } from "../components/paragraphDiff";
import DraftReview from "../components/DraftReview.vue";
import { delivery, type BatchItem } from "@/api/modules/geo_delivery";
vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: { rewrite: vi.fn(), previous: vi.fn() },
}));
beforeEach(() => vi.resetAllMocks());
const intro = "原文依据\n\n证据一。\n\n证据二。\n\n";
const first = "需要核查的第一段内容。";
const modelValue =
  intro +
  "第一章：起点\n\n" +
  first +
  "\n\n第二章：第二节\n\n下一段也需要认真核对。";
function create(offline = true) {
  return mount(ChapterEditor, {
    props: {
      modelValue,
      jobId: 9,
      versionId: 11,
      campaignId: 2,
      batchId: 3,
      offline,
    },
  });
}
it("移动章节重算编号，不改来源和章节正文", async () => {
  const w = create();
  await w.get("input").setValue("重新命名");
  await w
    .findAll(".actions button")
    .find((button) => button.text() === "下移本章")!
    .trigger("click");
  expect(w.emitted("update:modelValue")?.at(-1)?.[0]).toBe(
    intro +
      "第一章：第二节\n\n下一段也需要认真核对。\n\n第二章：重新命名\n\n" +
      first,
  );
});
it("选区润色仅在采纳后替换所选内容", async () => {
  const w = create();
  vi.mocked(delivery.rewrite).mockResolvedValue({ text: "新的判断依据。" });
  w.get("textarea").element.setSelectionRange(0, 8);
  await w
    .findAll(".actions button")
    .find((button) => button.text() === "润色选区")!
    .trigger("click");
  await flushPromises();
  expect(delivery.rewrite).toHaveBeenCalledWith(
    2,
    3,
    9,
    expect.objectContaining({
      version_id: 11,
      chapter: 0,
      mode: "polish",
      text: first.slice(0, 8),
    }),
  );
  expect(w.emitted("update:modelValue")).toBeUndefined();
  await w.get("aside button").trigger("click");
  expect(w.emitted("update:modelValue")?.[0][0]).toBe(
    modelValue.replace(first, "新的判断依据。" + first.slice(8)),
  );
});
it("切换章节丢弃未采纳预览，模型失败时保留编辑内容", async () => {
  const w = create();
  vi.mocked(delivery.rewrite)
    .mockResolvedValueOnce({ text: "测试改写结果。" })
    .mockRejectedValueOnce(new Error("模型繁忙"));
  await w
    .findAll(".actions button")
    .find((button) => button.text() === "重写本章")!
    .trigger("click");
  await flushPromises();
  expect(w.find("aside").exists()).toBe(true);
  await w.findAll("nav button")[1].trigger("click");
  expect(w.find("aside").exists()).toBe(false);
  await w
    .findAll(".actions button")
    .find((button) => button.text() === "重写本章")!
    .trigger("click");
  await flushPromises();
  expect(w.text()).toContain("模型繁忙");
  expect(w.get("textarea").element.value).toBe("下一段也需要认真核对。");
  expect(w.emitted("update:modelValue")).toBeUndefined();
});
it("非离线模式不提供改写操作", () => {
  const w = create(false);
  expect(w.text()).not.toContain("润色选区");
  expect(w.text()).not.toContain("重写本章");
});
it("版本对比标出不同段落，不执行历史正文", async () => {
  vi.mocked(delivery.previous).mockResolvedValue({
    revision: 1,
    title: "上一版",
    content: "未修改\n<script>测试</" + "script>",
  });
  const w = mount(DraftReview, {
    props: {
      item: {
        id: 9,
        revision: 2,
        version_id: 11,
        approval: "approved",
        title: "当前版",
        draft: "未修改\n已修改",
      } as BatchItem,
      busy: false,
      problem: "",
      campaignId: 2,
      batchId: 3,
    },
    global: {
      stubs: {
        ElDialog: true,
        ElButton: true,
        ElForm: true,
        ElFormItem: true,
        ElInput: true,
      },
    },
  });
  const prev = w.get("details");
  (prev.element as HTMLDetailsElement).open = true;
  await prev.trigger("toggle");
  await flushPromises();
  expect(w.findAll(".highlight")).toHaveLength(2);
  expect(w.find("script").exists()).toBe(false);
  expect(delivery.previous).toHaveBeenCalledWith(2, 3, 9, 11);
});

it("严格计数排除原文、标点和标题，在编辑时更新差额", async () => {
  const w = create();
  await w.setProps({ strictTarget: 20, quotes: [first] });
  expect(w.get(".prose-meter").text()).toContain("有效正文 10 字");
  await w.get("textarea").setValue("一二三四五六七八九十。");
  expect(w.get(".prose-meter").text()).toContain("篇幅达标");
  await w.get("textarea").setValue("长".repeat(20));
  expect(w.get(".prose-meter").text()).toContain("超出 8 字");
  w.unmount();
});

it("仅按光标重写完整段落，采纳时保留相邻内容", async () => {
  const other = "请核实这次活动需要携带哪些材料。";
  const source = modelValue.replace(
    first,
    first + "\n\n  " + other + "\n\n末段。",
  );
  const w = mount(ChapterEditor, {
    props: {
      modelValue: source,
      campaignId: 2,
      batchId: 3,
      jobId: 9,
      versionId: 11,
      offline: true,
    },
  });
  const button = w
    .findAll("button")
    .find((b) => b.text() === "重写光标所在段")!;
  const area = w.get("textarea").element;
  area.setSelectionRange(0, first.length + 6);
  await button.trigger("click");
  expect(delivery.rewrite).not.toHaveBeenCalled();
  area.setSelectionRange(first.length + 6, first.length + 6);
  vi.mocked(delivery.rewrite).mockResolvedValue({ text: "替换段。" });
  await button.trigger("click");
  await flushPromises();
  expect(delivery.rewrite).toHaveBeenCalledWith(
    2,
    3,
    9,
    expect.objectContaining({ mode: "paragraph", paragraph: 1, text: other }),
  );
  expect(w.get("aside").text()).toContain(other);
  expect(w.emitted("update:modelValue")).toBeUndefined();
  await w.get("aside button").trigger("click");
  expect(w.emitted("update:modelValue")?.[0][0]).toBe(
    source.replace(other, "替换段。"),
  );
});
it("重复段落、调序和空行不会被集合去重掩盖", () => {
  const delta = paragraphDiff("甲\n乙\n乙\n丙", "乙\n甲\n\n丙");
  expect(delta.map((side) => side.filter((row) => row.changed).length)).toEqual(
    [2, 1],
  );
  expect(delta[1][2]).toEqual({ number: 3, text: "丙", changed: false });
  expect(paragraphDiff("", "")).toEqual([[], []]);
});
