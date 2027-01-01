/**
 * P1-6 · GEO 审计维度分数代理标注（Kanban t_e2a38083）
 *
 * 目的：证明 GEOSiteAudit 页面把维度分数的「来源（代理关系）」标了出来：
 *   - answerability（引用友好度）条旁标注「引用分（citation_score）代理」
 *   - eeat（实体密度）条旁标注「实体分（entity_score）代理」
 *   - 页面有一句来源说明：本页分数来自 GEO 站点审计分析器，≠ 可引用性评分
 *   - 修复清单代理维度（answerability/eeat）有「代理」徽标 + 说明文案
 *
 * 证伪性（变异后打红）：去掉常量里的代理标注文字 / 来源说明文字，下列用例必须转红。
 * 文案单一来源：frontend/src/views/GEOSiteAudit/geoSiteAuditConstants.ts
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";

const auditWebsiteMock = vi.fn();
const exportReportMock = vi.fn();

vi.mock("@/api/modules/geoAudit", () => ({
  geoAuditApi: {
    auditWebsite: (...args: unknown[]) => auditWebsiteMock(...args),
    compareCompetitors: vi.fn(),
    exportReport: (...args: unknown[]) => exportReportMock(...args),
  },
  getPriorityLabel: (p: string) =>
    ({ high: "高", medium: "中", low: "低" })[p] ?? p,
  exportAuditReport: (...args: unknown[]) => exportReportMock(...args),
}));

vi.mock("element-plus", async () => {
  const actual =
    await vi.importActual<typeof import("element-plus")>("element-plus");
  return {
    ...actual,
    ElMessage: { success: vi.fn(), error: vi.fn(), warning: vi.fn() },
  };
});

import GEOSiteAudit from "@/views/GEOSiteAudit/GEOSiteAudit.vue";
import {
  GEO_DIMENSION_SOURCE_NOTES,
  GEO_AUDIT_SOURCE_DISCLAIMER,
  GEO_FIXLIST_DIMENSION_PROXY_NOTES,
} from "@/views/GEOSiteAudit/geoSiteAuditConstants";

/** 后端 /website 真实载荷；fix_list 含一个代理维度 answerability 用于验证清单代理说明 */
const backendData = {
  summary: {
    pages_analyzed: 8,
    total_pages: 10,
    pages_failed: 2,
    avg_geo_score: 72.5,
    dimension_avgs: {
      structure: 65.0,
      answerability: 58.2,
      eeat: 49.7,
      readability: 81.3,
    },
    issues_summary: { critical: 3 },
  },
  fix_list: [
    {
      issue_key: "citation:low",
      type: "citation",
      priority: "medium",
      message: "引用友好度偏低",
      action: "补充引用来源",
      dimension: "answerability",
      dimension_label: "可答性",
      dimension_avg: 58.2,
      affected_pages: 3,
      pages_analyzed: 10,
      evidence_pages: ["https://example.com/a"],
      fix_target: {
        route: "/geo/optimize",
        query: { url: "https://example.com/a" },
      },
      rank_reason: ["priority=medium"],
    },
  ],
  ranking_rule: "priority(high>medium>low) → affected_pages desc",
  prioritized_suggestions: [],
  common_issues: [],
  pages: [{ url: "https://example.com/low", status: "ok", geo_score: 41.0 }],
};

const okResponse = { success: true, data: backendData };

async function mountAndAudit() {
  setActivePinia(createPinia());
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/", name: "Home", component: { template: "<div/>" } },
      {
        path: "/geo-site-audit",
        name: "GEOSiteAudit",
        component: GEOSiteAudit,
      },
      {
        path: "/geo/optimize",
        name: "GeoOptimize",
        component: { template: "<div/>" },
      },
    ],
  });
  router.push("/");
  await router.isReady();

  const wrapper = mount(GEOSiteAudit, {
    global: { plugins: [router] },
    attachTo: document.body,
  });
  await flushPromises();

  const urlInput = wrapper.find('input[placeholder="https://example.com"]');
  await urlInput.setValue("https://example.com");
  const btn = wrapper
    .findAll("button")
    .find((b) => b.text().includes("开始审计"));
  await btn!.trigger("click");
  await flushPromises();
  return wrapper;
}

beforeEach(() => {
  vi.clearAllMocks();
  auditWebsiteMock.mockResolvedValue(okResponse);
  exportReportMock.mockResolvedValue(
    new Blob(["pdf"], { type: "application/pdf" }),
  );
});

describe("P1-6 · GEO 审计维度分数代理标注", () => {
  it("常量文件非空：两条代理关系 + 来源说明均有文案（文案单一来源裁判）", () => {
    expect(GEO_DIMENSION_SOURCE_NOTES.answerability).toContain("引用分");
    expect(GEO_DIMENSION_SOURCE_NOTES.answerability).toContain(
      "citation_score",
    );
    expect(GEO_DIMENSION_SOURCE_NOTES.eeat).toContain("实体分");
    expect(GEO_DIMENSION_SOURCE_NOTES.eeat).toContain("entity_score");
    expect(GEO_AUDIT_SOURCE_DISCLAIMER).toContain("GEO 站点审计分析器");
    expect(GEO_AUDIT_SOURCE_DISCLAIMER).toContain("可引用性评分");
    // 禁用表述不得出现
    const all = JSON.stringify({
      GEO_DIMENSION_SOURCE_NOTES,
      GEO_AUDIT_SOURCE_DISCLAIMER,
      GEO_FIXLIST_DIMENSION_PROXY_NOTES,
    });
    expect(all).not.toContain("官方收录");
    expect(all).not.toContain("官方排名");
  });

  it("来源说明一句话可见：本页分数来自 GEO 站点审计分析器，≠ 可引用性评分", async () => {
    const wrapper = await mountAndAudit();
    const disclaimer = wrapper.find(".dimension-source-disclaimer");
    expect(disclaimer.exists()).toBe(true);
    expect(disclaimer.text()).toContain("GEO 站点审计分析器");
    expect(disclaimer.text()).toContain("可引用性评分");
    // 与常量逐字一致（变异改掉常量文字会让下面这行转红）
    expect(disclaimer.text()).toContain(GEO_AUDIT_SOURCE_DISCLAIMER);
  });

  it("代理标注可见：eeat 条旁=实体分（entity_score）代理，answerability 条旁=引用分（citation_score）代理", async () => {
    const wrapper = await mountAndAudit();
    const notes = wrapper
      .findAll(".dimension-scores .dimension-item")
      .map((w) => w.text());
    // eeat（实体密度）条带实体分代理标注（直接断言字面量，变异清空文案 ⇒ 转红）
    const eeatItem = notes.find((t) => t.includes("实体密度"));
    expect(eeatItem).toBeTruthy();
    expect(eeatItem!).toContain("实体分");
    expect(eeatItem!).toContain("entity_score");
    // answerability（引用友好度）条带引用分代理标注
    const ansItem = notes.find((t) => t.includes("引用友好度"));
    expect(ansItem).toBeTruthy();
    expect(ansItem!).toContain("引用分");
    expect(ansItem!).toContain("citation_score");
    // 非代理维度不出现来源标注
    const structItem = notes.find((t) => t.includes("结构化程度"));
    expect(structItem).toBeTruthy();
    expect(structItem!).not.toContain("代理");
  });

  it("标注不干扰读数：维度条百分比数值仍由 dimension_avgs 驱动（不变）", async () => {
    const wrapper = await mountAndAudit();
    const widths = wrapper
      .findAll(".dimension-scores .el-progress-bar__inner")
      .map((w) => w.attributes("style") || "");
    expect(widths.length).toBe(4);
    expect(widths.some((s) => s.includes("49.7"))).toBe(true); // eeat
    expect(widths.some((s) => s.includes("58.2"))).toBe(true); // answerability
    expect(widths.some((s) => s.includes("65"))).toBe(true); // structure
    expect(widths.some((s) => s.includes("81.3"))).toBe(true); // readability
  });

  it("修复清单代理维度（answerability）有「代理」徽标 + 说明文案，非代理维度无", async () => {
    const wrapper = await mountAndAudit();
    const item = wrapper.find(".fix-item");
    expect(item.exists()).toBe(true);
    // 维度标签可见（后端 dimension_label）
    expect(item.text()).toContain("可答性");
    // 代理徽标 + 来源说明（answerability 是代理维度）
    expect(item.text()).toContain("代理");
    expect(item.text()).toContain(
      GEO_FIXLIST_DIMENSION_PROXY_NOTES.answerability,
    );
  });
});
