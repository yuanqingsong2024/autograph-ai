/**
 * FIX-R1 · C-S7 两处展示缺陷（QA 新发现 N-A / N-B）
 *
 * N-A：`impact` 显示「5%」而非「+5 分」。
 *   根因：后端 geo_score.py 返回 `impact_unit = "score_points"`（impact 是
 *   「预估提升分数」0-10 分，非百分比），`impact_note` 明确要求「+{impact} 分」，
 *   但页面无条件用 formatImpactPercent 把 impact 渲染成百分比。
 *
 * N-B：建议分类码 `structure` / `statistics` / `answer_block` 未映射中文，
 *   页面直接渲染机器码。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M1 把 formatImpactByUnit 的 score_points 分支改回百分比 ⇒ 本用例打红；
 *   M2 从 CITABILITY_SUGGESTION_CATEGORY_LABELS 删掉任一码 ⇒ 本用例打红；
 *   M3 把未知码回落改成「原样返回机器码」⇒ 本用例打红。
 */
import { describe, it, expect } from "vitest";
import {
  formatImpactByUnit,
  normalizeImpactUnit,
  citabilitySuggestionCategoryLabel,
  CITABILITY_SUGGESTION_CATEGORY_LABELS,
} from "../citabilityDisplay";

describe("N-A · impact_unit=score_points ⇒ 显示「+N 分」", () => {
  it("后端契约值 score_points：5 → 「+5 分」", () => {
    // ⛔ 变异鉴别：改回百分比口径 ⇒ 本条打红
    expect(formatImpactByUnit(5, "score_points")).toBe("+5 分");
  });

  it.each([
    [10, "+10 分"],
    [5, "+5 分"],
    [4, "+4 分"],
    [3, "+3 分"],
  ])("impact %i → %s", (impact, expected) => {
    expect(formatImpactByUnit(impact, "score_points")).toBe(expected);
  });

  it("绝不出现在任何百分比形态（缺陷原状是「5%」）", () => {
    const out = formatImpactByUnit(5, "score_points")!;
    expect(out).not.toContain("%");
    expect(out).not.toBe("5%");
  });

  it("小数 impact 保留一位小数（如 4.5 → 「+4.5 分」）", () => {
    expect(formatImpactByUnit(4.5, "score_points")).toBe("+4.5 分");
  });

  it("0 展示为「0 分」（0 提升没有「+」可言，如实呈现）", () => {
    expect(formatImpactByUnit(0, "score_points")).toBe("0 分");
  });

  it("空值返回 null（不渲染标签）", () => {
    expect(formatImpactByUnit(undefined, "score_points")).toBeNull();
    expect(formatImpactByUnit(null, "score_points")).toBeNull();
  });

  it("normalizeImpactUnit 归一化受控类型", () => {
    expect(normalizeImpactUnit("score_points")).toBe("score_points");
    expect(normalizeImpactUnit("SCORE_POINTS")).toBe("score_points");
    expect(normalizeImpactUnit("percent")).toBe("percent");
    expect(normalizeImpactUnit(undefined)).toBe("unknown");
    expect(normalizeImpactUnit("")).toBe("unknown");
  });

  it("显式 percent 单位仍按百分比渲染（不破坏既有契约）", () => {
    expect(formatImpactByUnit(20, "percent")).toBe("20%");
  });

  it("未知单位不做假设：给裸数值，不臆造 % 或 分", () => {
    const out = formatImpactByUnit(5, "some_future_unit");
    expect(out).toBe("5");
    expect(out).not.toContain("%");
    expect(out).not.toContain("分");
  });
});

describe("N-B · 建议分类码映射中文", () => {
  it.each([
    ["structure", "内容结构"],
    ["statistics", "数据支撑"],
    ["answer_block", "答案块"],
  ])("分类码 %s → %s", (code, expected) => {
    // ⛔ 变异鉴别：把映射表里的码删掉 ⇒ 本条打红
    expect(citabilitySuggestionCategoryLabel(code)).toBe(expected);
  });

  it("QA 点名的三个码全部有中文映射", () => {
    for (const code of ["structure", "statistics", "answer_block"]) {
      expect(CITABILITY_SUGGESTION_CATEGORY_LABELS[code]).toBeTruthy();
      expect(citabilitySuggestionCategoryLabel(code)).not.toBe(code);
    }
  });

  it("未知码回落「其它建议」（⛔ 绝不把机器码丢给用户看）", () => {
    // ⛔ 变异鉴别：回落改成原样返回 ⇒ 本条打红
    expect(citabilitySuggestionCategoryLabel("some_new_machine_code")).toBe(
      "其它建议",
    );
    expect(
      citabilitySuggestionCategoryLabel("some_new_machine_code"),
    ).not.toContain("machine_code");
  });

  it("空值回落「其它建议」", () => {
    expect(citabilitySuggestionCategoryLabel(undefined)).toBe("其它建议");
    expect(citabilitySuggestionCategoryLabel(null)).toBe("其它建议");
    expect(citabilitySuggestionCategoryLabel("")).toBe("其它建议");
  });

  it("大小写不敏感（后端大小写不一致时也能映射）", () => {
    expect(citabilitySuggestionCategoryLabel("STRUCTURE")).toBe("内容结构");
    expect(citabilitySuggestionCategoryLabel("Answer_Block")).toBe("答案块");
  });

  it("freshness 也已映射（后端 analyzer 的第 4 个 category）", () => {
    expect(citabilitySuggestionCategoryLabel("freshness")).toBe("时效性");
  });
});

describe("N-A / N-B · 页面模板不得再直接渲染机器码", () => {
  it("GeoCitability.vue 模板用 formatImpact / suggestionCategoryLabel", async () => {
    const fs = await import("node:fs");
    const src = fs.readFileSync("src/views/GEO/GeoCitability.vue", "utf-8");

    // ⛔ 变异鉴别：把模板改回 {{ suggestion.category }} ⇒ 本条打红
    expect(src).not.toMatch(/\{\{\s*suggestion\.category\s*\}\}/);
    expect(src).toMatch(/suggestionCategoryLabel\(suggestion\.category\)/);
    // ⛔ 变异鉴别：把模板改回 formatImpactPercent(suggestion.impact) ⇒ 本条打红
    expect(src).not.toMatch(/formatImpactPercent\(suggestion\.impact\)/);
    expect(src).toMatch(/formatImpact\(suggestion\)/);
  });
});
