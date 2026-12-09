/**
 * FE-5 · GEO 分析与可引用性域（C-S7 / C-G5 / C-M1 / C-M2 / C-M3）
 *
 * 每条用例对应一个真实走查缺陷，具备鉴别力（变异后打红，还原转绿）。
 */
import { describe, it, expect } from "vitest";
import {
  formatImpactPercent,
  sumContributions,
  countChineseChars,
  hasExplicitDateSignal,
  CITABILITY_MAX_CONTRIBUTION,
} from "../citabilityDisplay";

describe("C-S7 · 建议影响度封顶 100%（根因：impact 是贡献分被 ×100 渲染）", () => {
  it("贡献分 10 → 10%，不是 1000%", () => {
    // 缺陷原状：(10 * 100).toFixed(0) === "1000%"
    expect(formatImpactPercent(10)).toBe("10%");
  });

  it.each([
    [5, "5%"],
    [3, "3%"],
    [4, "4%"],
  ])("贡献分 %i → %s", (impact, expected) => {
    expect(formatImpactPercent(impact)).toBe(expected);
  });

  it("超过 100 的异常值封顶为 100%", () => {
    expect(formatImpactPercent(150)).toBe("100%");
  });

  it("空值返回 null（不渲染标签）", () => {
    expect(formatImpactPercent(undefined)).toBeNull();
    expect(formatImpactPercent(null)).toBeNull();
  });

  // 变异鉴别：若有人把封顶逻辑删掉（恢复 ×100），下面这条会打红
  it("变异鉴别：绝不允许出现 500%/1000%/300% 这类超 100% 的展示", () => {
    for (const impact of [5, 10, 3]) {
      const out = formatImpactPercent(impact)!;
      const pct = parseInt(out, 10);
      expect(pct).toBeLessThanOrEqual(100);
      expect(out).not.toBe(`${impact * 100}%`);
    }
  });
});

describe("C-S7 · 总分 = 各维原始贡献分之和（页面可验证的算式）", () => {
  it("五维贡献分求和等于后端 total 口径", () => {
    const items = [
      { key: "answerBlock", weight: 30, score: 12 },
      { key: "selfContainment", weight: 25, score: 10 },
      { key: "structure", weight: 20, score: 8 },
      { key: "statistics", weight: 15, score: 6 },
      { key: "authority", weight: 10, score: 6 },
    ];
    // 12+10+8+6+6 = 42，正是走查里那次的 42/100
    expect(sumContributions(items)).toBe(42);
  });

  it("量程表与页面展示的权重(30/25/20/15/10)一致", () => {
    expect(CITABILITY_MAX_CONTRIBUTION).toEqual({
      answerBlock: 30,
      selfContainment: 25,
      structure: 20,
      statistics: 15,
      authority: 10,
    });
  });
});

describe("C-S7 · 字数按字符口径（中文不按空格分词）", () => {
  it("约 110 字中文正文的字符计数落在合理区间，绝非 13", () => {
    const text =
      "Autograph.ai 是一款面向 GEO（生成式引擎优化）的内容工具，" +
      "帮助品牌提升在 ChatGPT、豆包、Perplexity 等 AI 搜索平台的可引用性。" +
      "它提供可引用性评分、Schema 生成、E-E-A-T 评估等能力，" +
      "让内容更容易被大模型检索与引用，从而获得更多品牌曝光与转化机会。";
    const n = countChineseChars(text);
    expect(n).toBeGreaterThan(60);
    // 变异鉴别：按空格分词会得到极小值（如 13）
    expect(text.split(/\s+/).length).not.toBe(n);
  });
});

describe("C-S7 · 无日期文本不得判「365 天未更新」", () => {
  it("无日期的粘贴文本判定为无日期信号", () => {
    const text =
      "可引用性是指内容被 AI 搜索引擎直接引用为答案的能力，" +
      "它取决于内容是否结构清晰、是否自包含、是否含权威信号。";
    expect(hasExplicitDateSignal(text)).toBe(false);
  });

  it("含日期的文本能识别出日期信号", () => {
    expect(hasExplicitDateSignal("本报告更新于 2026-12-09。")).toBe(true);
    expect(hasExplicitDateSignal("最后更新：2026年3月。")).toBe(true);
    expect(hasExplicitDateSignal("发布于 2025/01/15。")).toBe(true);
  });
});
