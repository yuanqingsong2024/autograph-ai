/**
 * 技术 SEO 六项评分公式回归用例（FE-R2c：B-G3）
 *
 * 这一层直接测公式，不依赖组件渲染，用于锁住「前端复算 = 后端 _calculate_score」。
 * 期望值 82 是用后端真实代码算出来的：
 *   cd backend && python -c "from backend.services.technical_seo_service import TechnicalSEOChecker; \
 *     print(TechnicalSEOChecker()._calculate_score(fixture))"   # => 82
 */
import { describe, expect, it } from "vitest";
import {
  computeScoreBreakdown,
  speedLabel,
  weightedTotal,
  weightPercent,
} from "@/views/TechnicalSEO/composables/useTechnicalSeoScoring";

const fixture = {
  meta_tags: {
    title: {
      found: true,
      value: "Example Domain",
      length: 14,
      issues: ["标题过短（建议 30-60 字符）"],
    },
    description: { found: true, value: "desc", length: 120, issues: [] },
    viewport: { found: true, issues: [] },
    charset: { found: true, value: "utf-8" },
  },
  open_graph: { coverage: 40, missing: ["og:image"] },
  structured_data: { found: true, types: ["WebSite"], valid: true, issues: [] },
  mobile_friendly: { viewport_found: true, issues: ["字体偏小"] },
  page_speed_hints: {
    image_optimization: { issues: ["图片缺少 Alt 属性"], score: 90 },
    css_optimization: { issues: [], score: 100 },
    js_optimization: {
      issues: ["存在 4 个阻塞脚本，建议添加 async 或 defer"],
      score: 80,
    },
    render_blocking: {
      issues: ["建议添加关键资源预加载（preload）"],
      score: 100,
    },
  },
  canonical: { found: true, correct: true },
} as any;

describe("六项分量与后端 _calculate_score 同源", () => {
  it("六项分量各自的分值符合后端公式", () => {
    const items = computeScoreBreakdown(fixture);
    const byKey = Object.fromEntries(
      items.map((item) => [item.key, item.score]),
    );

    expect(byKey.meta).toBe(95); // 100 - 1*5
    expect(byKey.og).toBe(40); // coverage 直接取值
    expect(byKey.schema).toBe(100); // 50 + 30 + 20
    expect(byKey.mobile).toBe(90); // 100 - 1*10
    expect(byKey.speed).toBe(70); // 100 - 10 - 0 - 20
    expect(byKey.canonical).toBe(100);
  });

  it("加权合计等于后端返回的总分（82）", () => {
    const items = computeScoreBreakdown(fixture);
    expect(weightedTotal(items)).toBe(82);
  });

  it("权重展示为百分比（25% / 15% / 20% / 10%）", () => {
    const items = computeScoreBreakdown(fixture);
    const byKey = Object.fromEntries(
      items.map((item) => [item.key, weightPercent(item.weight)]),
    );
    expect(byKey.meta).toBe("25%");
    expect(byKey.og).toBe("15%");
    expect(byKey.schema).toBe("15%");
    expect(byKey.mobile).toBe("15%");
    expect(byKey.speed).toBe("20%");
    expect(byKey.canonical).toBe("10%");
  });
});

describe("加载速度分数与文案同源", () => {
  it("区间边界：90/70/40 分别为较快/一般/偏慢/较慢", () => {
    expect(speedLabel(90)).toBe("加载较快");
    expect(speedLabel(89)).toBe("加载一般");
    expect(speedLabel(70)).toBe("加载一般");
    expect(speedLabel(69)).toBe("加载偏慢");
    expect(speedLabel(40)).toBe("加载偏慢");
    expect(speedLabel(39)).toBe("加载较慢");
  });

  it("速度项带 hint，且 hint 由该项分数派生", () => {
    const items = computeScoreBreakdown(fixture);
    const speed = items.find((item) => item.key === "speed");
    expect(speed?.score).toBe(70);
    expect(speed?.hint).toBe("加载一般");
  });

  it("接口缺失 page_speed_hints 时速度项按满分处理（后端 .get(score, 100) 同款兜底）", () => {
    const items = computeScoreBreakdown({
      ...fixture,
      page_speed_hints: {},
    } as any);
    const speed = items.find((item) => item.key === "speed");
    expect(speed?.score).toBe(100);
    expect(speed?.hint).toBe("加载较快");
  });

  it("失分累加见底时 clamp 到 0（与后端 max(0, ...) 一致）", () => {
    const items = computeScoreBreakdown({
      ...fixture,
      page_speed_hints: {
        image_optimization: { issues: [], score: 10 },
        css_optimization: { issues: [], score: 10 },
        js_optimization: { issues: [], score: 10 },
        render_blocking: { issues: [], score: 100 },
      },
    } as any);
    const speed = items.find((item) => item.key === "speed");
    expect(speed?.score).toBe(0);
    expect(speed?.hint).toBe("加载较慢");
  });
});

describe("空输入兜底", () => {
  it("结果为空时返回空数组（页面不渲染任何分数行）", () => {
    expect(computeScoreBreakdown(null)).toEqual([]);
  });
});
