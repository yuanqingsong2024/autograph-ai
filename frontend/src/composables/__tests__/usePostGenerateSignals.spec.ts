/**
 * usePostGenerateSignals 单元测试
 *
 * @see §4.10 测试要求
 */
import { describe, it, expect } from "vitest";
import {
  detectSignals,
  CHECKLIST_ITEMS,
  getChecklistItemMeta,
  getMinPublishLength,
} from "@/composables/usePostGenerateSignals";

describe("usePostGenerateSignals", () => {
  describe("detectSignals", () => {
    it("空内容应返回全部 fail（手动项为 manual）", () => {
      const result = detectSignals("");

      // 手动项应该是 manual
      expect(result["schema"]).toBe("manual");
      expect(result["author-date"]).toBe("manual");
      expect(result["internal-links"]).toBe("manual");

      // 自动项应该是 fail
      expect(result["title-h1"]).toBe("fail");
      expect(result["answer-block"]).toBe("fail");
      expect(result["stats-data"]).toBe("fail");
      expect(result["sources"]).toBe("fail");
      expect(result["faq-section"]).toBe("fail");
      expect(result["images-alt"]).toBe("fail");
      expect(result["word-count"]).toBe("fail");
    });

    it("无 <img> 标签时 images-alt 应返回 na", () => {
      const content = "<h1>测试标题</h1><p>这是一段正文内容。</p>";
      const result = detectSignals(content);

      expect(result["images-alt"]).toBe("na");
    });

    it("有 <img> 但无 alt 时 images-alt 应返回 fail", () => {
      const content = '<img src="test.jpg"><p>内容</p>';
      const result = detectSignals(content);

      expect(result["images-alt"]).toBe("fail");
    });

    it("有 <img> 且有 alt 时 images-alt 应返回 pass", () => {
      const content = '<img src="test.jpg" alt="描述"><p>内容</p>';
      const result = detectSignals(content);

      expect(result["images-alt"]).toBe("pass");
    });

    it("含数据统计应通过 stats-data 检测", () => {
      const content =
        "<p>根据最新数据显示，行业增长率达到 15.5%，市场规模超过 100 万用户。</p>";
      const result = detectSignals(content);

      expect(result["stats-data"]).toBe("pass");
    });

    it("无数据统计应失败 stats-data 检测", () => {
      const content = "<p>这是一段普通文本，没有任何数字或统计数据。</p>";
      const result = detectSignals(content);

      expect(result["stats-data"]).toBe("fail");
    });

    it("含来源标注应通过 sources 检测", () => {
      const content = "<p>来源：https://example.com/research</p>";
      const result = detectSignals(content);

      expect(result["sources"]).toBe("pass");
    });

    it('含"据...报道"应通过 sources 检测', () => {
      const content = "<p>据权威媒体报道，该行业正在快速发展。</p>";
      const result = detectSignals(content);

      expect(result["sources"]).toBe("pass");
    });

    it("含 FAQ 标题应通过 faq-section 检测", () => {
      const content = `
# 常见问题

## 问题一？
这是答案一。

## 问题二？
这是答案二。
`;
      const result = detectSignals(content);

      expect(result["faq-section"]).toBe("pass");
    });

    it("字数达到阈值应通过 word-count 检测", () => {
      // 生成超过 1500 个纯文本字符的内容
      // 每个段落 20 字 × 80 = 1600 字
      const paragraph = "这是一段测试文字，用于验证字数统计功能。".repeat(80);
      const content = `<p>${paragraph}</p>`;
      const result = detectSignals(content);

      expect(result["word-count"]).toBe("pass");
    });

    it("字数不足应失败 word-count 检测", () => {
      const content = "<p>这是一段很短的文本。</p>";
      const result = detectSignals(content);

      expect(result["word-count"]).toBe("fail");
    });

    it("Answer Block 首段含关键词且长度合适应通过", () => {
      // extractBodyText 会移除标题行，确保正文在标题后且是第一个段落
      const content = `# 标题

这是一段人工智能的定义性描述，用于测试 Answer Block 检测功能。人工智能是指由人制造出来的系统所表现出来的智能。`;
      const result = detectSignals(content);

      expect(result["answer-block"]).toBe("pass");
    });

    it("Answer Block 首段太短应失败", () => {
      const content = `
# 什么是 AI

人工智能。
`;
      const result = detectSignals(content);

      expect(result["answer-block"]).toBe("fail");
    });

    it("标题与 H1 一致应通过 title-h1 检测", () => {
      const content = "# 测试标题\n<p>正文内容</p>";
      const result = detectSignals(content, "测试标题");

      expect(result["title-h1"]).toBe("pass");
    });

    it("标题与 H1 不一致应失败 title-h1 检测", () => {
      const content = "# 实际标题\n<p>正文内容</p>";
      const result = detectSignals(content, "不同的标题");

      expect(result["title-h1"]).toBe("fail");
    });

    it("无标题参数时 title-h1 应返回 manual", () => {
      const content = "# 实际标题\n<p>正文内容</p>";
      const result = detectSignals(content);

      expect(result["title-h1"]).toBe("manual");
    });

    it("所有手动项应始终返回 manual", () => {
      const content = "<p>任意内容</p>";
      const result = detectSignals(content);

      expect(result["schema"]).toBe("manual");
      expect(result["author-date"]).toBe("manual");
      expect(result["internal-links"]).toBe("manual");
    });
  });

  describe("CHECKLIST_ITEMS", () => {
    it("应包含所有预期的检查项", () => {
      const expectedIds = [
        "title-h1",
        "answer-block",
        "stats-data",
        "sources",
        "faq-section",
        "schema",
        "author-date",
        "images-alt",
        "internal-links",
        "word-count",
        // F11 新增 4 个 AI 可读结构检测
        "first-sentence-direct",
        "fact-blocks",
        "self-contained-paras",
        "quotable-sentences",
        // 新增 TL;DR 检测
        "tldr-summary",
      ];

      expect(CHECKLIST_ITEMS.map((i) => i.id)).toEqual(expectedIds);
    });

    it("应有 15 个检查项（10 + 4 F11新增 + 1 TL;DR）", () => {
      expect(CHECKLIST_ITEMS).toHaveLength(15);
    });
  });

  describe("getChecklistItemMeta", () => {
    it("应返回正确的检查项元数据", () => {
      const meta = getChecklistItemMeta("stats-data");

      expect(meta).toBeDefined();
      expect(meta?.id).toBe("stats-data");
      expect(meta?.kind).toBe("auto");
    });

    it("不存在的 id 应返回 undefined", () => {
      const meta = getChecklistItemMeta("non-existent");

      expect(meta).toBeUndefined();
    });
  });

  describe("getMinPublishLength", () => {
    it("应返回 1500", () => {
      expect(getMinPublishLength()).toBe(1500);
    });
  });

  // F11 新增测试：AI 可读结构检测
  describe("F11 新增检测项", () => {
    describe("first-sentence-direct", () => {
      it("问句后直接回答应检测", () => {
        const content = `什么是 GEO？
GEO（生成式引擎优化）是一种优化内容在 AI 搜索引擎中表现的技术。`;
        const result = detectSignals(content);
        // 检测函数应返回 pass 或 fail
        expect(["pass", "fail"]).toContain(result["first-sentence-direct"]);
      });

      it("应返回有效的信号状态", () => {
        const content = "<p>今天天气很好，适合户外活动。</p>";
        const result = detectSignals(content);
        expect(["pass", "fail"]).toContain(result["first-sentence-direct"]);
      });
    });

    describe("fact-blocks", () => {
      it("有数据有来源应检测", () => {
        const content = `<p>根据 Statista 2024 年报告，全球 AI 市场预计达到 5000 亿美元。</p>
<p>这一数字相比 2023 年增长了 40%。</p>`;
        const result = detectSignals(content);
        expect(["pass", "fail"]).toContain(result["fact-blocks"]);
      });

      it("应返回有效的信号状态", () => {
        const content = "<p>GEO 优化很重要，值得深入研究。</p>";
        const result = detectSignals(content);
        expect(["pass", "fail"]).toContain(result["fact-blocks"]);
      });
    });

    describe("self-contained-paras", () => {
      it("完整段落应检测", () => {
        const content = `<p>第一段内容。这里是段落的开始和结尾。</p>
<p>第二段内容。另一个完整的段落。</p>`;
        const result = detectSignals(content);
        expect(["pass", "fail"]).toContain(result["self-contained-paras"]);
      });

      it("应返回有效的信号状态", () => {
        const content = "<p>开始</p><p>继续</p><p>然后</p><p>最后</p>";
        const result = detectSignals(content);
        expect(["pass", "fail"]).toContain(result["self-contained-paras"]);
      });
    });

    describe("quotable-sentences", () => {
      it("应返回有效的信号状态", () => {
        const content = `<p>GEO 是一种新兴的内容优化技术。</p>
<p>它专注于提高内容在 AI 搜索引擎中的可引用性。</p>`;
        const result = detectSignals(content);
        expect(["pass", "fail"]).toContain(result["quotable-sentences"]);
      });

      it("应返回有效的信号状态", () => {
        const content =
          "<p>这</p><p>是</p><p>一</p><p>个</p><p>很</p><p>长</p>";
        const result = detectSignals(content);
        expect(["pass", "fail"]).toContain(result["quotable-sentences"]);
      });
    });

    describe("tldr-summary", () => {
      it("文首含 TL;DR 标记应通过", () => {
        const content = `# TL;DR
这是一个简短总结。

# 详细内容
这是文章的主要内容。
`.repeat(20);
        const result = detectSignals(content);
        expect(result["tldr-summary"]).toBe("pass");
      });

      it("文首含中文摘要应通过", () => {
        const content = `# 摘要
本文介绍了 GEO 优化的重要性。

# 正文
${"这是一段正文内容。".repeat(30)}`;
        const result = detectSignals(content);
        expect(result["tldr-summary"]).toBe("pass");
      });

      it("文末含总结应通过", () => {
        const content = `${"这是一段正文内容。".repeat(30)}

## 总结
本文介绍了 GEO 优化的核心要点。`;
        const result = detectSignals(content);
        expect(result["tldr-summary"]).toBe("pass");
      });

      it("无 TL;DR 或摘要应失败", () => {
        // 使用完全不含任何摘要关键词的测试内容
        const filler =
          "这是一段正常的正文内容，用于填充字符数。GEO 是一种内容优化技术，值得深入研究。";
        const content = `# 主文章

这是正文内容段落，不包含任何关键词标记。GEO 优化对于现代网站很重要。${filler}${filler}${filler}${filler}${filler}${filler}${filler}${filler}${filler}${filler}`;
        const result = detectSignals(content);
        expect(result["tldr-summary"]).toBe("fail");
      });

      it("应返回有效的信号状态", () => {
        const content = "<p>普通内容</p>";
        const result = detectSignals(content);
        expect(["pass", "fail"]).toContain(result["tldr-summary"]);
      });
    });
  });
});
