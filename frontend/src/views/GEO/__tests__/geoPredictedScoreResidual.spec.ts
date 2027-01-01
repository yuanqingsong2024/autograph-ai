/**
 * FE-R2b · C-G5 预测分必须标注「预测、未应用」（组件级）
 *
 * 缺陷现象：优化页「得分提升」卡把后端**本地估算**的 `optimized_score` 渲染成
 * 「优化后 100 +26 A」，与左侧「优化前」并列同款样式 ⇒ 用户以为分数已经涨到 100。
 * 后端 `/geo/optimize` 只做估算、不写回内容，也没有「应用并重新评分」端点。
 *
 * 设计说明（重要）：
 * 组件唯一调用方 `GEOOptimize.vue` 只传 `:result`，从不传「已应用」标志，
 * 因此卡片**永远**处于预测态。曾有一个 `applied?: boolean` prop，
 * 它是不可达死分支，且布尔 prop 缺省强转 false 导致「传 true」的断言恒真
 * ⇒ 任何变异都无法把它打红（实测：把默认值改坏后 6 条用例仍全绿）。
 * 该分支已删除，本用例只覆盖真实路径。
 *
 * 修复判据（每条都能被对应变异打红）：
 * - 删掉「预测、未应用」标签 ⇒ 第 1 条转红
 * - 把「预测优化后」改回「优化后」⇒ 第 2 条转红
 * - 删掉 predicted-note 解释文案 ⇒ 第 3 条转红
 * - 把「预计 +」改回「+」⇒ 第 4 条转红
 * - 去掉 predicted 类（用已达成的样式呈现）⇒ 第 5 条转红
 * - 组件重新引入「已应用」分支 ⇒ 第 6 条转红（守住不回退）
 */
import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import GEOScoreComparisonCard from "../components/GEOScoreComparisonCard.vue";

const tagStub = {
  name: "ElTag",
  props: {
    type: { type: String, default: "" },
    effect: { type: String, default: "" },
  },
  template: `<span class="el-tag"><slot /></span>`,
};

const iconStub = {
  name: "ElIcon",
  template: `<span class="el-icon"><slot /></span>`,
};

const cardStub = {
  name: "ElCard",
  template: `<section class="el-card"><div class="card-head"><slot name="header" /></div><slot /></section>`,
};

const stubs = {
  "el-card": cardStub,
  "el-tag": tagStub,
  "el-icon": iconStub,
};

const result = {
  original_score: 74,
  optimized_score: 100,
  improvement: 26,
} as never;

function mountCard() {
  return mount(GEOScoreComparisonCard, {
    props: { result },
    global: { stubs },
  });
}

describe("C-G5 · 预测分标注", () => {
  it("渲染「预测、未应用」标签", () => {
    const wrapper = mountCard();
    const tag = wrapper.find('[data-testid="predicted-tag"]');
    expect(tag.exists()).toBe(true);
    expect(tag.text()).toContain("预测");
    expect(tag.text()).toContain("未应用");
    // 变异：删掉 el-tag ⇒ 用例转红
  });

  it("右侧分数文案标注为「预测优化后」，不写成既成事实的「优化后」", () => {
    const wrapper = mountCard();
    const text = wrapper.text();
    expect(text).toContain("预测优化后");
    expect(text).not.toMatch(/优化后（已应用）/);
    // 左侧实测值必须明确是实测
    expect(text).toContain("当前（实测）");
    // 变异：把「预测优化后」改回「优化后」⇒ 用例转红
  });

  it("给出可见解释文案（不只是标签）", () => {
    const wrapper = mountCard();
    const note = wrapper.find('[data-testid="predicted-note"]');
    expect(note.exists()).toBe(true);
    expect(note.text()).toContain("预测");
    expect(note.text().length).toBeGreaterThan(15);
    // 变异：删掉 predicted-note ⇒ 用例转红
  });

  it("提升值写成「预计 +N」，不写成已达成的「+N」", () => {
    const wrapper = mountCard();
    const badge = wrapper.find(".improvement-badge");
    expect(badge.exists()).toBe(true);
    expect(badge.text()).toContain("预计");
    expect(badge.text()).toContain("26");
    // 变异：把模板改回 '+{{ result.improvement }}' ⇒ 用例转红
  });

  it("预测值样式与实测值不同（predicted 类必须存在，improvement 不得存在）", () => {
    const wrapper = mountCard();
    expect(wrapper.find(".score-value.predicted").exists()).toBe(true);
    expect(wrapper.find(".score-value.improvement").exists()).toBe(false);
    // 变异：去掉 predicted 类 ⇒ 用例转红
  });

  it("组件不再有「已应用」死分支（唯一调用方从不传该标志）", () => {
    const source = readFileSync(
      resolve(
        process.cwd(),
        "src/views/GEO/components/GEOScoreComparisonCard.vue",
      ),
      "utf8",
    );
    // 只检查代码区，剔除注释：注释里会解释这段历史，不能算作「还留着分支」。
    // （踩过：把注释里的 `applied?: boolean` 字面量当代码命中，用例误红）
    const code = source
      .replace(/<!--[\s\S]*?-->/g, "")
      .replace(/\/\*[\s\S]*?\*\//g, "")
      .replace(/^\s*\/\/.*$/gm, "");
    // 变异：重新引入 applied prop / v-if="!applied" ⇒ 用例转红
    expect(code).not.toMatch(/applied\??\s*:\s*boolean/);
    expect(code).not.toMatch(/!applied/);
    expect(code).not.toMatch(/已应用/);
  });
});
