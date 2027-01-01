/**
 * FE-R2b · C-G5 E-E-A-T 建议去重（组件级，真渲染）
 *
 * 缺陷现象（走查原始记录）：E-E-A-T 结果区的「改进建议」里 experience 条目
 * 重复出现两次 —— 同一条建议同时挂在 experience 与另一个维度下，
 * 界面上就是两行一模一样的「Experience 经验 / <同一句建议>」。
 *
 * 根因：后端四个维度各自产出 suggestions，experience 建议被挂了两次；
 * 前端 `suggestions` computed 原先只是 `all.push(...dim.suggestions)` 直接合并。
 *
 * 修复口径：按「标题 + 动作」归一化签名去重（**不含维度**，
 * 因为重复形态恰恰是同一句话挂在不同维度下），保留首次出现的那条。
 *
 * 鉴别力（每条都能被对应变异打红）：
 * - 去掉签名去重（回到 all.push 直接合并）⇒ 第 1、2 条转红
 * - 把维度并入签名 ⇒ 第 1、2 条转红（正是缺陷形态）
 * - 去重过头（按优先级/维度粗暴合并）⇒ 第 3 条转红（不同建议不得被误删）
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";

vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("vue-router")>();
  return {
    ...actual,
    useRouter: () => ({ push: vi.fn() }),
    useRoute: () => ({ params: {}, query: {} }),
  };
});

import EEATChecklist from "../EEATChecklist.vue";

const stubs = {
  "el-card": {
    name: "ElCard",
    template: `<section class="el-card"><slot name="header" /><slot /></section>`,
  },
  "el-button": {
    name: "ElButton",
    template: `<button class="el-button"><slot /></button>`,
  },
  "el-tag": { name: "ElTag", template: `<span class="el-tag"><slot /></span>` },
  "el-icon": {
    name: "ElIcon",
    template: `<span class="el-icon"><slot /></span>`,
  },
  "el-empty": {
    name: "ElEmpty",
    props: { description: { type: String, default: "" } },
    template: `<div class="el-empty">{{ description }}<slot /></div>`,
  },
  "el-input": { name: "ElInput", template: `<textarea class="el-input" />` },
  "el-select": {
    name: "ElSelect",
    template: `<div class="el-select"><slot /></div>`,
  },
  "el-option": {
    name: "ElOption",
    props: { label: String },
    template: `<div class="el-option">{{ label }}</div>`,
  },
  "el-radio": {
    name: "ElRadio",
    template: `<div class="el-radio"><slot /></div>`,
  },
  "el-radio-group": {
    name: "ElRadioGroup",
    template: `<div class="el-radio-group"><slot /></div>`,
  },
  "el-progress": {
    name: "ElProgress",
    template: `<div class="el-progress" />`,
  },
  "el-pagination": {
    name: "ElPagination",
    template: `<div class="el-pagination" />`,
  },
  "el-table": {
    name: "ElTable",
    template: `<div class="el-table"><slot /></div>`,
  },
  "el-table-column": {
    name: "ElTableColumn",
    template: `<div class="el-table-column" />`,
  },
  "el-dialog": { name: "ElDialog", template: `<div class="el-dialog" />` },
  "el-form": {
    name: "ElForm",
    template: `<form class="el-form"><slot /></form>`,
  },
  "el-form-item": {
    name: "ElFormItem",
    template: `<div class="el-form-item"><slot /></div>`,
  },
  "el-tooltip": {
    name: "ElTooltip",
    template: `<span class="el-tooltip"><slot /></span>`,
  },
  "el-divider": { name: "ElDivider", template: `<div class="el-divider" />` },
  PageHeader: {
    name: "PageHeader",
    props: { title: String },
    template: `<header class="page-header">{{ title }}</header>`,
  },
};

/** 真实缺陷形态：同一条 experience 建议在 experience 与 expertise 下各挂一份 */
function dupResult() {
  const repeated = {
    priority: "high",
    title: "补充第一人称经验",
    action: "在正文中补充「我实测过」这类第一人称描述",
    example: "我们用 3 个月实测了这套流程",
  };
  // 维度对象需补齐模板消费的字段（level/evidence/items），否则渲染中断
  const dim = (score: number, level: string, suggestions: unknown[]) => ({
    score,
    level,
    evidence: [{ text: "样例证据片段", score }],
    items: [],
    suggestions,
  });
  return {
    grade: "B",
    overall_score: 62,
    engine: "eeat",
    engine_version: "v1",
    dimensions: {
      experience: dim(55, "medium", [repeated]),
      expertise: dim(70, "high", [
        { ...repeated }, // 同一条建议第二次出现（不同对象、同内容）
        {
          priority: "medium",
          title: "补充资质说明",
          action: "列出资质与从业年限",
        },
      ]),
      authoritativeness: dim(66, "medium", []),
      trustworthiness: dim(58, "medium", []),
    },
    jsonld_signals: null,
  };
}

function mountWith(result: unknown) {
  const wrapper = mount(EEATChecklist, { global: { stubs } });
  // 直接注入结果，绕开需要后端的内容检测流程（本用例只测建议合并与渲染）
  (
    wrapper.vm as unknown as { $: { setupState: Record<string, unknown> } }
  ).$.setupState.analysisResult = result;
  return wrapper;
}

describe("C-G5 · E-E-A-T 建议去重（真渲染）", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("同一 experience 建议只渲染一行，不重复出现两次", async () => {
    const wrapper = mountWith(dupResult());
    await flushPromises();

    const titles = wrapper.findAll(".suggestion-title").map((t) => t.text());
    const same = titles.filter((t) => t === "补充第一人称经验");
    expect(same).toHaveLength(1);
    // 变异：去掉签名去重（回到 all.push 直接合并）⇒ 这里变成 2，转红
    // 变异：把维度并入签名 ⇒ 两次出现归属不同维度，同样变成 2，转红
  });

  it("重复建议的动作文案也只出现一次（不只标题被去重）", async () => {
    const wrapper = mountWith(dupResult());
    await flushPromises();

    const actions = wrapper.findAll(".suggestion-action").map((a) => a.text());
    const sameAction = actions.filter((a) => a.includes("第一人称描述"));
    expect(sameAction).toHaveLength(1);
  });

  it("去重不过头：不同建议必须全部保留", async () => {
    const wrapper = mountWith(dupResult());
    await flushPromises();

    const titles = wrapper.findAll(".suggestion-title").map((t) => t.text());
    expect(titles).toContain("补充第一人称经验");
    expect(titles).toContain("补充资质说明");
    // 变异：粗暴按维度/优先级合并 ⇒ 丢掉「补充资质说明」，转红
  });
});
