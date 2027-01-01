/**
 * FE-5 · GEOAnalyze 建议去重（C-G5）
 *
 * 缺陷：分析页 12 条建议多处重复（[ARTICLE] 占位、同一建议两种表述）。
 * 鉴别力：构造含重复签名（含 [ARTICLE] 占位）的建议列表，验证去重后数量减少。
 */
import { describe, it, expect, vi } from "vitest";
import { mount } from "@vue/test-utils";

vi.mock("@/stores/geo", () => ({
  useGeoStore: () => ({
    platforms: [],
    loadingAnalyze: false,
    hasAnalyzeResult: true,
    analyzeResult: {
      score: 57,
      grade: "fair",
      summary: "测试摘要",
      entity_score: { score: 30, total_entities: 2 },
      citation_score: { score: 70, faq_count: 0, data_references: 0 },
      structure_score: { score: 60, headings: { h2: 1 }, lists: 0 },
      readability_score: {
        score: 65,
        word_count: 110,
        avg_sentence_length: 18,
      },
      platform_scores: {
        chatgpt: { name: "ChatGPT", score: 72, fit: "medium" },
      },
      suggestions: [
        {
          category: "实体识别",
          priority: "high",
          message: "实体数量偏少，建议增加",
          action: "a",
          impact: "i",
        },
        // 重复：同一建议第二种表述（去 [ARTICLE] 占位后签名相同）
        {
          category: "实体识别",
          priority: "high",
          message: "实体数量偏少，建议增加 [ARTICLE]",
          action: "a",
          impact: "i",
        },
        {
          category: "引用友好度",
          priority: "high",
          message: "缺少 FAQ 结构，建议添加问答",
          action: "b",
          impact: "i",
        },
      ],
    },
    fetchPlatforms: vi.fn(),
    runAnalyze: vi.fn(),
    resetResult: vi.fn(),
  }),
}));

import GeoAnalyze from "../GEOAnalyze.vue";

describe("C-G5 · GEOAnalyze 建议去重", () => {
  it("含 [ARTICLE] 占位的重复建议被合并，建议条数减少", async () => {
    const wrapper = mount(GeoAnalyze, {
      global: {
        stubs: {
          "el-card": { template: "<div><slot name='header' /><slot /></div>" },
          "el-progress": true,
          "el-tag": { template: "<span><slot /></span>" },
        },
      },
    });
    const text = wrapper.text();
    // 原始 3 条（含 1 条 [ARTICLE] 占位重复）→ 去重后应为 2 条
    expect(text).toContain("2 条建议");
    // 去重后不应再出现 [ARTICLE] 占位字样
    expect(text).not.toContain("[ARTICLE]");
  });
});
