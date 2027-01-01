import { mount, flushPromises } from "@vue/test-utils";
import { it, expect, vi } from "vitest";
import ArticleTools from "../components/ArticleTools.vue";
import ChapterEditor from "../components/ChapterEditor.vue";

const suggestions = vi.fn();
vi.mock("@/api/modules/geo_delivery", () => ({
  editorApi: () => ({
    open: async () => ({ history: [], recovery: null }),
    suggestions,
  }),
  delivery: {},
}));

it("时间对照只读，定位不改稿，修改正文使旧选择和预览失效", async () => {
  const before = "如果周四下午三点开放，是否要预约？";
  const safe = "场地是否变更？材料是否齐备？";
  const article = { title: "复核", content: before + "\n" + safe, edition: {} };
  const w = mount(ArticleTools, {
    props: {
      campaign: 1,
      batch: 2,
      job: 3,
      version: 4,
      offline: true,
      busy: false,
      article,
    },
  });
  suggestions.mockResolvedValue([
    {
      line: 1,
      before,
      after: null,
      reasons: ["来源未列明时间"],
      missing_times: ["周四下午三点"],
      references: [{ revision: 3, text: "周五开放。" }],
    },
    {
      line: 2,
      before: safe,
      after: "可分别核实场地是否变更，以及材料是否齐备。",
      reasons: ["合并问题"],
    },
  ]);
  await flushPromises();
  const box = w.get(".review-lines");
  async function click(text: string) {
    await box
      .findAll("button")
      .find((b) => b.text().startsWith(text))!
      .trigger("click");
    await flushPromises();
  }
  await click("检查全文");
  expect(box.get(".time-check").text()).toContain("周五开放");
  expect(box.findAll("input[type=checkbox]")).toHaveLength(1);
  await click("定位第 1 行");
  expect(w.emitted("locate")?.[0]).toEqual([1, before]);
  await click("全选可采纳项");
  await click("预览所选");
  expect(box.get(".selection-preview").text()).not.toContain("周四");
  await w.setProps({ article: { ...article, content: "新稿" } });
  expect(box.find(".selection-preview").exists()).toBe(false);
  expect(box.find(".time-check").exists()).toBe(false);
  expect(w.emitted("replace")).toBeUndefined();
  w.unmount();
});

it("重复的正文按行定位至目标章节，不选中来源或错误位置", async () => {
  const line = "同一行内容。";
  const content =
    "原文依据\n\n" +
    line +
    "\n\n第一章：原题\n\n" +
    line +
    "\n\n第二章：新题\n\n前言。\n" +
    line;
  const w = mount(ChapterEditor, {
    props: {
      campaignId: 1,
      batchId: 2,
      jobId: 3,
      versionId: 4,
      modelValue: content,
      offline: false,
    },
  });
  expect(await w.vm.locate(content.indexOf(line), line)).toBe(false);
  expect(await w.vm.locate(content.lastIndexOf(line), "已变化")).toBe(false);
  expect(await w.vm.locate(content.lastIndexOf(line), line)).toBe(true);
  const area = w.get("textarea").element as HTMLTextAreaElement;
  expect(area.value).toBe("前言。\n" + line);
  expect(area.value.slice(area.selectionStart, area.selectionEnd)).toBe(line);
  expect(w.emitted("update:modelValue")).toBeUndefined();
  w.unmount();
});
