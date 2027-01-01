/**
 * FE-R2b · N15 平台归属规范化 + C-G5 建议文案映射（纯函数层）
 *
 * 鉴别力（每条都能被「把对应逻辑删掉」的变异打红）：
 * - 删掉 normalizePlatformAttribution 的错标去重 → 「Claude 只出现一次」转红
 * - 删掉归属纠正 → 「Claude 归属 Anthropic」转红
 * - 删掉 humanizeSuggestionText 的映射 → 「不再出现 [ARTICLE]」转红
 * - 把「删掉该条建议」当修复 → 「建议条数不减」转红（防过度修复）
 */
import { describe, it, expect } from "vitest";
import {
  normalizePlatformAttribution,
  canonicalProviderOf,
  countPlatformStatus,
} from "../platformAttribution";
import {
  humanizeSuggestionText,
  normalizeSuggestions,
  contentTypeLabelOf,
} from "../suggestionCopy";

describe("N15 · 平台归属规范化", () => {
  /** 复刻后端 `backend/routers/geo.py` 的真实错标形态：
   *  `hailuoai`（name=Claude, provider=字节跳动）与 `claude`（Anthropic）并列。 */
  const backendPlatforms = [
    { id: "doubao", name: "豆包", provider: "字节跳动", status: "active" },
    { id: "claude", name: "Claude", provider: "Anthropic", status: "active" },
    {
      id: "hailuoai",
      name: "Claude",
      provider: "字节跳动",
      status: "coming_soon",
    },
    { id: "gemini", name: "Gemini", provider: "Google", status: "active" },
  ];

  it("Claude 只出现一次（错标重复项被丢弃）", () => {
    const out = normalizePlatformAttribution(backendPlatforms);
    const claudes = out.filter((p) => p.name === "Claude");
    expect(claudes).toHaveLength(1);
    // 变异：去掉 correctNameSet 判重 ⇒ 变成 2 条，用例转红
  });

  it("保留下来的 Claude 归属 Anthropic，不是字节跳动", () => {
    const out = normalizePlatformAttribution(backendPlatforms);
    const claude = out.find((p) => p.name === "Claude");
    expect(claude?.provider).toBe("Anthropic");
    expect(
      out.some((p) => p.name === "Claude" && p.provider === "字节跳动"),
    ).toBe(false);
  });

  it("字节跳动只挂在豆包上，不挂在 Claude 上", () => {
    const out = normalizePlatformAttribution(backendPlatforms);
    const bytedance = out.filter((p) => p.provider === "字节跳动");
    expect(bytedance).toHaveLength(1);
    expect(bytedance[0].name).toBe("豆包");
    // 变异：不纠正归属 ⇒ 字节跳动同时挂在豆包与 Claude，用例转红
  });

  it("同名且归属全错时保留该平台但纠正归属（不删平台）", () => {
    const out = normalizePlatformAttribution([
      {
        id: "claude-cn",
        name: "Claude",
        provider: "字节跳动",
        status: "coming_soon",
      },
    ]);
    expect(out).toHaveLength(1);
    expect(out[0].provider).toBe("Anthropic");
    // 变异：把错标项直接 drop ⇒ 长度为 0，用例转红（这会凭空少一个平台）
  });

  it("未收录的平台原样透传，不臆造归属", () => {
    const out = normalizePlatformAttribution([
      { id: "foo", name: "某个新平台", provider: "某公司", status: "active" },
    ]);
    expect(out).toHaveLength(1);
    expect(out[0].provider).toBe("某公司");
  });

  it("幂等：对已规范化结果再跑一次不变（后端修好后不会二次改动）", () => {
    const once = normalizePlatformAttribution(backendPlatforms);
    const twice = normalizePlatformAttribution(once);
    expect(twice).toEqual(once);
  });

  it("页眉统计不含被丢弃的错标重复项", () => {
    const stats = countPlatformStatus(backendPlatforms);
    // 规范化后：豆包/Claude/Gemini = 3 个 active，coming_soon = 0
    expect(stats.active).toBe(3);
    expect(stats.comingSoon).toBe(0);
    // 变异：统计仍用原始 list ⇒ comingSoon=1，用例转红
  });

  it("canonicalProviderOf 对 Claude 返回 Anthropic（大小写/空白不敏感）", () => {
    expect(canonicalProviderOf("claude")).toBe("Anthropic");
    expect(canonicalProviderOf("  CLAUDE ")).toBe("Anthropic");
    expect(canonicalProviderOf("不存在的平台")).toBeUndefined();
  });
});

describe("C-G5 · 建议占位符文案映射", () => {
  it("把 [ARTICLE] 映射为中文内容类型定语，而不是原样透传", () => {
    const out = humanizeSuggestionText("[ARTICLE] 建议增加 FAQ 结构");
    expect(out).not.toContain("[ARTICLE]");
    expect(out).toContain("文章");
    expect(out).toContain("FAQ");
    // 变异：改成直接 return raw ⇒ 仍含 [ARTICLE]，用例转红
  });

  it("不会把建议内容删空（防「简单删掉该条建议」式修复）", () => {
    const out = humanizeSuggestionText("[ARTICLE] 建议增加 FAQ 结构");
    expect(out.replace(/[\s：:]/g, "").length).toBeGreaterThan(4);
    expect(out).toContain("建议增加 FAQ 结构");
    // 变异：把整条建议置空 ⇒ 长度不达标，用例转红
  });

  it("连续多个占位符合并成一个定语，不重复堆叠", () => {
    const out = humanizeSuggestionText("[ARTICLE][FAQ] 建议补充问答小节");
    expect(out).not.toMatch(/\[[A-Z]+\]/);
    expect(out.split("类内容建议").length - 1).toBe(1);
  });

  it("未收录的占位符被剥离，不把英文枚举透传给用户", () => {
    const out = humanizeSuggestionText("[FOOBAR] 建议补充数据来源");
    expect(out).not.toContain("FOOBAR");
    expect(out).toContain("建议补充数据来源");
  });

  it("正文中间出现的占位符同样被剥离", () => {
    const out = humanizeSuggestionText("建议增加 [ARTICLE] 的段落层次");
    expect(out).not.toContain("[ARTICLE]");
    expect(out).toContain("段落层次");
  });

  it("空输入返回空串，不抛错", () => {
    expect(humanizeSuggestionText("")).toBe("");
    expect(humanizeSuggestionText(undefined)).toBe("");
    expect(humanizeSuggestionText(null)).toBe("");
  });

  it("contentTypeLabelOf 未收录返回 undefined（不臆造中文名）", () => {
    expect(contentTypeLabelOf("ARTICLE")).toBe("文章");
    expect(contentTypeLabelOf("UNKNOWN_TYPE")).toBeUndefined();
  });
});

describe("C-G5 · 建议去重", () => {
  it("同一占位符产生的两条表述合并为一条", () => {
    const list = [
      {
        category: "内容类型优化",
        message: "[ARTICLE] 建议增加 FAQ 结构",
        action: "增加 FAQ",
      },
      {
        category: "内容类型优化",
        message: "[ARTICLE] 建议增加 FAQ 结构",
        action: "增加 FAQ",
      },
      { category: "可读性", message: "句子偏长，建议缩短", action: "拆分长句" },
    ];
    const out = normalizeSuggestions(list);
    expect(out).toHaveLength(2);
    // 变异：不按签名去重 ⇒ 长度 3，用例转红
  });

  it("不同建议不会被误合并", () => {
    const list = [
      { category: "实体识别", message: "实体数量偏少", action: "补充实体" },
      { category: "引用友好度", message: "缺少 FAQ 结构", action: "增加 FAQ" },
    ];
    expect(normalizeSuggestions(list)).toHaveLength(2);
  });

  it("映射后列表中不再出现任何 [XXX] 占位符", () => {
    const list = [
      {
        category: "内容类型优化",
        message: "[ARTICLE] 建议增加 FAQ 结构",
        action: "[ARTICLE] 增加问答",
      },
      {
        category: "内容类型优化",
        message: "[PRODUCT] 建议补充规格表",
        action: "[PRODUCT] 补规格",
      },
    ];
    const out = normalizeSuggestions(list);
    for (const s of out) {
      expect(String(s.message)).not.toMatch(/\[[A-Z][A-Z0-9_]*\]/);
      expect(String(s.action)).not.toMatch(/\[[A-Z][A-Z0-9_]*\]/);
    }
    // 变异：只改 message 不改 action ⇒ action 仍含占位，用例转红
  });

  it("保留原始优先级与类别（不改写其它字段）", () => {
    const out = normalizeSuggestions([
      {
        category: "可读性",
        priority: "high",
        message: "句子偏长",
        action: "拆分",
        impact: "更易理解",
      },
    ]);
    expect(out[0].priority).toBe("high");
    expect(out[0].category).toBe("可读性");
    expect(out[0].impact).toBe("更易理解");
  });
});
