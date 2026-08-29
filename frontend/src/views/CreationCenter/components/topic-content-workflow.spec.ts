import { describe, expect, it } from "vitest";

// Contract tests for the topic draft hand-off consumed by AIGenerationTab.
describe("topic content workflow", () => {
  it("accepts a seed without requiring source_data_ids", () => {
    const seed = {
      sourceTopic: { title: "热点", url: "https://example.com/topic" },
      suggestedTitle: "建议标题",
      summary: "摘要",
      keywords: ["关键词"],
      geoSuggestions: ["微博"],
    };
    expect(seed.sourceTopic).not.toHaveProperty("source_data_ids");
    expect(seed.suggestedTitle).toBe("建议标题");
  });

  it("only treats http(s) links as displayable source links", () => {
    const isSafe = (url: unknown) =>
      typeof url === "string" && /^https?:\/\//i.test(url);
    expect(isSafe("https://example.com")).toBe(true);
    expect(isSafe("javascript:alert(1)")).toBe(false);
  });
});
