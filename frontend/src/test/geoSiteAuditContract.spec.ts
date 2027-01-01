/**
 * P0-2-FE · GEOSiteAudit.vue 适配后端 /geo-audit/website 契约（Kanban t_fe75e08e）
 *
 * 目的：证明概览四块（GEO 总分 / 分析页面数 / 严重问题数 / 四条维度条）全部按
 * 后端实际字段有值，修复清单证据页按 URL 字符串渲染可点击，失败态明确不留空白。
 *
 * 证伪性（变异后打红）：把组件里 avg_geo_score 改回 overall_geo_score、或把
 * 证据页改回 page.url，下列用例必须转红。
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";

/* 桩掉 geoAudit API 模块：auditWebsite 返回后端 /website 真实 data 载荷，
   exportReport 走 POST /geo-audit/report 返回 Blob。 */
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

/** 后端 /geo-audit/website 的真实 data 载荷（字段名以后端 routers/geo_audit.py 为准） */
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
      issue_key: "schema:missing",
      type: "schema",
      priority: "high",
      message: "缺少 Schema 结构化标记",
      action: "补充 JSON-LD",
      dimension: "structure",
      dimension_label: "结构",
      dimension_avg: 65.0,
      affected_pages: 4,
      pages_analyzed: 10,
      evidence_pages: ["https://example.com/a", "https://example.com/b"],
      fix_target: {
        route: "/geo/optimize",
        query: { url: "https://example.com/a" },
      },
      rank_reason: ["priority=high", "affected=4/10"],
    },
  ],
  ranking_rule: "priority(high>medium>low) → affected_pages desc",
  prioritized_suggestions: [],
  common_issues: [],
  pages: [
    { url: "https://example.com/low", status: "ok", geo_score: 41.0 },
    { url: "https://example.com/high", status: "ok", geo_score: 88.0 },
  ],
};

const okResponse = { success: true, data: backendData };

/** 挂载页面并触发一次审计 */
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

  // 填入 URL 后点击「开始审计」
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

describe("P0-2-FE · GEOSiteAudit 适配后端 /website 契约", () => {
  it("概览四块全部有值：GEO 总分=avg_geo_score、分析页面=pages_analyzed/total_pages、严重问题=critical", async () => {
    const wrapper = await mountAndAudit();
    const text = wrapper.text();

    // GEO 总分读 avg_geo_score（变异成 overall_geo_score 会读到 undefined → 用例转红）
    expect(text).toContain("72.5");
    // 分析页面分子分母读 pages_analyzed / total_pages
    expect(text).toContain("8/10");
    // 严重问题读 issues_summary.critical
    expect(text).toContain("3");
    // 不得出现 undefined / NaN
    expect(text).not.toContain("undefined");
    expect(text).not.toContain("NaN");
  });

  it("四条维度条读 dimension_avgs 四键（eeat=实体密度 / answerability=引用友好度 / structure / readability）", async () => {
    const wrapper = await mountAndAudit();
    // 概览四块里 dimension_avgs 四键各归其位；变异成 dimension_scores.entity/citation 会读到 undefined
    const src = (wrapper.vm as unknown as { $options: unknown }).$options;
    expect(src).toBeTruthy();
    // 直接断言渲染出的进度条百分比由 dimension_avgs 驱动：取 el-progress 的 width 样式
    // el-progress 把百分比写在 __inner 的 width 上（aria-valuenow 在 .el-progress 上）
    const widths = wrapper
      .findAll(".dimension-scores .el-progress-bar__inner")
      .map((w) => w.attributes("style") || "");
    expect(widths.length).toBe(4);
    // eeat=49.7 → 宽度含 49.7%；answerability=58.2；structure=65；readability=81.3
    expect(widths.some((s) => s.includes("49.7"))).toBe(true);
    expect(widths.some((s) => s.includes("58.2"))).toBe(true);
    expect(widths.some((s) => s.includes("65"))).toBe(true);
    expect(widths.some((s) => s.includes("81.3"))).toBe(true);
  });

  it("修复清单证据页按 URL 字符串渲染：href=url 且显示 URL 路径，不再读 page.url/page.title", async () => {
    const wrapper = await mountAndAudit();
    // el-link 的根节点就是 <a class="... evidence-link">，href 直接在 .evidence-link 上
    const links = wrapper.findAll("a.evidence-link");
    expect(links.length).toBe(2);
    // href = URL 字符串本身（变异成 page.url 会读到 undefined）
    expect(links[0].attributes("href")).toBe("https://example.com/a");
    expect(links[1].attributes("href")).toBe("https://example.com/b");
    // 显示 URL 路径（getUrlPath）
    expect(links[0].text()).toBe("/a");
    expect(links[1].text()).toBe("/b");
    // 维度标签可见（读后端 item.dimension_label）
    expect(wrapper.text()).toContain("结构");
  });

  it("审计失败时渲染明确失败态（含 detail 文案），不出现 undefined/NaN/空白进度条", async () => {
    auditWebsiteMock.mockRejectedValue({
      response: { data: { detail: "网站审计失败: 超时" } },
    });
    const wrapper = await mountAndAudit();
    const text = wrapper.text();
    expect(text).toContain("审计失败");
    expect(text).toContain("网站审计失败: 超时");
    expect(text).not.toContain("undefined");
    expect(text).not.toContain("NaN");
    // 失败态下不渲染概览数值卡片
    expect(wrapper.find(".overview-grid").exists()).toBe(false);
  });

  it("导出按钮判据不依赖不存在的 id：有审计结果即可导出，且按真实端点重放请求", async () => {
    const wrapper = await mountAndAudit();
    const exportBtn = wrapper
      .findAll("button")
      .find((b) => b.text().includes("导出报告"));
    expect(exportBtn).toBeTruthy();
    // 未禁用（旧判据 auditResult.value?.id 恒 undefined 会让按钮逻辑失效）
    expect(exportBtn!.attributes("disabled")).toBeUndefined();
    await exportBtn!.trigger("click");
    await flushPromises();
    // exportAuditReport 以 WebsiteAuditRequest 调用（无 id 参数）
    expect(exportReportMock).toHaveBeenCalledTimes(1);
    const arg = exportReportMock.mock.calls[0][0] as { url: string };
    expect(arg.url).toBe("https://example.com");
  });
});
