/**
 * useNextActions Composable 单元测试
 *
 * 测试行动聚合逻辑
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import { createRouter, createWebHistory } from "vue-router";

// Mock vue-router
vi.mock("vue-router", async () => {
  const actual = await vi.importActual("vue-router");
  return {
    ...(actual as any),
    useRouter: () => ({
      push: vi.fn(),
    }),
  };
});

// Mock API
vi.mock("@/api/client", () => ({
  service: {
    get: vi.fn(),
  },
}));

vi.mock("@/api/modules/geoBriefs", () => ({
  geoBriefs: {
    list: vi.fn(),
  },
}));

vi.mock("@/api/modules/seoGrowth", () => ({
  geoScore: {
    history: vi.fn(),
  },
}));

vi.mock("@/api/modules/websiteAudit", () => ({
  websiteAudit: {
    getHistory: vi.fn(),
    getReport: vi.fn(),
  },
}));

vi.mock("@/api/modules/citationTracker", () => ({
  getCitationTracks: vi.fn(),
}));

describe("useNextActions", () => {
  beforeEach(async () => {
    setActivePinia(createPinia());
    createRouter({
      history: createWebHistory(),
      routes: [
        { path: "/", redirect: "/dashboard" },
        { path: "/dashboard", component: { template: "<div>Dashboard</div>" } },
        {
          path: "/geo/citability",
          component: { template: "<div>Citability</div>" },
        },
        { path: "/geo/schema", component: { template: "<div>Schema</div>" } },
        {
          path: "/seo/website-audit",
          component: { template: "<div>Website Audit</div>" },
        },
        { path: "/seo/briefs", component: { template: "<div>Briefs</div>" } },
        {
          path: "/geo/citation-tracker",
          component: { template: "<div>Citation</div>" },
        },
      ],
    });
    vi.clearAllMocks();
  });

  describe("空态行动列表", () => {
    it("应返回 3 条空态引导", async () => {
      const { useNextActions } = await import("@/composables/useNextActions");
      const { emptyStateActions } = useNextActions();

      expect(emptyStateActions.value).toHaveLength(3);
      expect(emptyStateActions.value[0].id).toBe("empty_citability");
      expect(emptyStateActions.value[1].id).toBe("empty_brief");
      expect(emptyStateActions.value[2].id).toBe("empty_audit");
    });

    it("空态行动应包含必要字段", async () => {
      const { useNextActions } = await import("@/composables/useNextActions");
      const { emptyStateActions } = useNextActions();

      for (const action of emptyStateActions.value) {
        expect(action).toHaveProperty("id");
        expect(action).toHaveProperty("title");
        expect(action).toHaveProperty("reason");
        expect(action).toHaveProperty("route");
        expect(action).toHaveProperty("priority");
        expect(action).toHaveProperty("icon");
        expect(typeof action.route).toBe("string");
        expect(action.route).toMatch(/^\//);
      }
    });
  });

  describe("行动生成规则", () => {
    it("应限制最多 5 条行动", async () => {
      const { useNextActions } = await import("@/composables/useNextActions");
      const { generateActions, signals: state } = useNextActions();

      // 模拟所有信号都存在
      const signals = {
        citabilityRunCount: 5,
        citabilityLowScoreDimensions: ["综合可引用性", "经验"],
        auditFixCount: 3,
        auditTopPriority: { dimension: "schema", route: "/geo/schema" },
        briefDraftCount: 2,
        citationTrackerViewed: false,
        citabilityLoading: false,
        briefLoading: false,
        citationLoading: false,
      };

      Object.assign(state.value, signals);
      const actions = generateActions();
      expect(actions.length).toBeLessThanOrEqual(5);
    });

    it("行动应按优先级排序", async () => {
      const { useNextActions } = await import("@/composables/useNextActions");
      const { generateActions } = useNextActions();

      const actions = generateActions();

      // 验证优先级递增
      for (let i = 1; i < actions.length; i++) {
        expect(actions[i].priority).toBeGreaterThanOrEqual(
          actions[i - 1].priority,
        );
      }
    });
  });

  describe("行动 ID 常量", () => {
    it("应导出正确的 ACTION_IDS", async () => {
      const { useNextActions } = await import("@/composables/useNextActions");
      const { ACTION_IDS } = useNextActions();

      expect(ACTION_IDS.CITABILITY_ASSESS).toBe("citability_assess");
      expect(ACTION_IDS.CITABILITY_LOW_SCORE).toBe("citability_low_score");
      expect(ACTION_IDS.AUDIT_FIX_HIGH_PRIORITY).toBe(
        "audit_fix_high_priority",
      );
      expect(ACTION_IDS.BRIEF_DRAFT_EXISTS).toBe("brief_draft_exists");
      expect(ACTION_IDS.CITATION_PLAYBOOK).toBe("citation_playbook");
    });
  });

  describe("NextAction 类型", () => {
    it("应包含所有必需字段", async () => {
      const { useNextActions } = await import("@/composables/useNextActions");
      const { emptyStateActions } = useNextActions();

      for (const action of emptyStateActions.value) {
        // 基本字段
        expect(typeof action.id).toBe("string");
        expect(typeof action.title).toBe("string");
        expect(typeof action.reason).toBe("string");
        expect(typeof action.route).toBe("string");
        expect(typeof action.priority).toBe("number");
        expect(typeof action.icon).toBe("string");

        // 优先级应为正整数
        expect(action.priority).toBeGreaterThan(0);

        // 路由应为绝对路径
        expect(action.route).toMatch(/^\//);
      }
    });
  });

  describe("evidence 证据条（CI-28-03）", () => {
    it("evidence 为可选字段：空态行动不应携带 evidence", async () => {
      const { useNextActions } = await import("@/composables/useNextActions");
      const { emptyStateActions } = useNextActions();

      for (const action of emptyStateActions.value) {
        expect(action.evidence).toBeUndefined();
      }
    });

    it("空态审计行动深链应为 /seo/website-audit", async () => {
      const { useNextActions } = await import("@/composables/useNextActions");
      const { emptyStateActions } = useNextActions();

      const auditAction = emptyStateActions.value.find(
        (a) => a.id === "empty_audit",
      );
      expect(auditAction?.route).toBe("/seo/website-audit");
    });

    it("有信号时三类行动携带 evidence，审计行动路由为 /seo/website-audit", async () => {
      // 动态 import，确保拿到 vi.mock 后的模块
      const { geoScore } = await import("@/api/modules/seoGrowth");
      const { geoBriefs } = await import("@/api/modules/geoBriefs");
      const { websiteAudit } = await import("@/api/modules/websiteAudit");
      const { getCitationTracks } =
        await import("@/api/modules/citationTracker");

      // Citability：有 1 次跑分，最新一条综合分 65 + 经验 60 → 低分维度
      vi.mocked(geoScore.history).mockResolvedValue({
        success: true,
        data: {
          items: [
            {
              citability_score: 65,
              eeat_scores: {
                experience: 60,
                expertise: 80,
                authoritativeness: 85,
                trustworthiness: 90,
              },
            },
          ],
          total: 1,
        },
      });

      // 审计：最新报告 critical=3，且能取到 top issue description
      vi.mocked(websiteAudit.getHistory).mockResolvedValue({
        success: true,
        data: {
          reports: [
            {
              id: 7,
              url: "https://example.com",
              domain: "example.com",
              status: "completed",
              total_pages: 1,
              analyzed_pages: 1,
              seo_score_avg: 80,
              geo_score_avg: 75,
              issues_critical: 3,
              issues_warning: 2,
              issues_suggestion: 1,
              created_at: "2026-10-28T10:00:00Z",
              completed_at: "2026-10-28T10:05:00Z",
            },
          ],
        },
      });
      vi.mocked(websiteAudit.getReport).mockResolvedValue({
        success: true,
        data: {
          id: 7,
          url: "https://example.com",
          domain: "example.com",
          status: "completed",
          total_pages: 1,
          analyzed_pages: 1,
          scores: { seo_avg: 80, geo_avg: 75 },
          issues_summary: { critical: 3, warning: 2, suggestion: 1 },
          summary: {},
          issues_by_type: {},
          top_issues: [
            {
              type: "missing_meta",
              count: 5,
              severity: "critical",
              affected_urls: ["https://example.com/a"],
              description: "多个页面缺少 meta description，会影响搜索结果摘要",
              recommendation: "为每个页面补充独特的 meta description",
            },
          ],
          started_at: "2026-10-28T10:00:00Z",
          completed_at: "2026-10-28T10:05:00Z",
        },
      });

      // Brief：1 个草稿，有标题
      vi.mocked(geoBriefs.list).mockResolvedValue({
        success: true,
        data: {
          items: [
            {
              id: 1,
              title: "AI 写作内容指南",
              status: "draft",
              updated_at: "2026-10-28T09:00:00Z",
            },
          ],
        },
      });

      // 引用追踪：无记录 → citationTrackerViewed=false
      vi.mocked(getCitationTracks).mockResolvedValue({
        success: true,
        data: { page: 1, page_size: 1, total: 0, tracks: [] },
      });

      const { useNextActions } = await import("@/composables/useNextActions");
      const { loadSignals, actions } = useNextActions();
      await loadSignals();

      // 审计行动：路由纠正 + evidence 含 critical 计数与 Top issue
      const auditAction = actions.value.find(
        (a) => a.id === "audit_fix_high_priority",
      );
      expect(auditAction?.route).toBe("/seo/website-audit");
      expect(auditAction?.evidence).toContain("critical=3");
      expect(auditAction?.evidence).toContain("Top：");

      // Citability 低分行动：evidence 用实际低分维度
      const lowScoreAction = actions.value.find(
        (a) => a.id === "citability_low_score",
      );
      expect(lowScoreAction?.evidence).toBe("最近跑分偏低：综合可引用性、经验");

      // Brief 行动：最新草稿标题
      const briefAction = actions.value.find(
        (a) => a.id === "brief_draft_exists",
      );
      expect(briefAction?.evidence).toBe("最新草稿：《AI 写作内容指南》");
    });

    it("审计 Top issue 拉取失败时只保留计数，evidence 不包含假标题", async () => {
      const { geoScore } = await import("@/api/modules/seoGrowth");
      const { geoBriefs } = await import("@/api/modules/geoBriefs");
      const { websiteAudit } = await import("@/api/modules/websiteAudit");
      const { getCitationTracks } =
        await import("@/api/modules/citationTracker");

      // 无 Citability 记录 → 走规则 1（首次评估），可减少干扰
      vi.mocked(geoScore.history).mockResolvedValue({
        success: true,
        data: { items: [], total: 0 },
      });
      // 审计有 critical，但 getReport 失败 → 只写计数
      vi.mocked(websiteAudit.getHistory).mockResolvedValue({
        success: true,
        data: {
          reports: [
            {
              id: 9,
              url: "https://example.com",
              domain: "example.com",
              status: "completed",
              total_pages: 1,
              analyzed_pages: 1,
              seo_score_avg: 80,
              geo_score_avg: 75,
              issues_critical: 2,
              issues_warning: 1,
              issues_suggestion: 0,
              created_at: "2026-10-28T10:00:00Z",
              completed_at: "2026-10-28T10:05:00Z",
            },
          ],
        },
      });
      vi.mocked(websiteAudit.getReport).mockRejectedValue(
        new Error("report not ready"),
      );
      vi.mocked(geoBriefs.list).mockResolvedValue({
        success: true,
        data: { items: [] },
      });
      vi.mocked(getCitationTracks).mockResolvedValue({
        success: true,
        data: { page: 1, page_size: 1, total: 0, tracks: [] },
      });

      const { useNextActions } = await import("@/composables/useNextActions");
      const { loadSignals, actions } = useNextActions();
      await loadSignals();

      const auditAction = actions.value.find(
        (a) => a.id === "audit_fix_high_priority",
      );
      expect(auditAction?.route).toBe("/seo/website-audit");
      expect(auditAction?.evidence).toBe("最近审计 critical=2");
      // 拉取失败时不得追加任何 issue 标题
      expect(auditAction?.evidence).not.toContain("Top：");
    });
  });

  describe("引用追踪信号（BUG-CIT405-01）", () => {
    /**
     * 其余信号统一置空，聚焦引用追踪分支。
     * 返回 getCitationTracks 的 vi.fn，供各用例单独设置返回值。
     */
    async function setupEmptySignals() {
      const { geoScore } = await import("@/api/modules/seoGrowth");
      const { geoBriefs } = await import("@/api/modules/geoBriefs");
      const { websiteAudit } = await import("@/api/modules/websiteAudit");
      const { getCitationTracks } =
        await import("@/api/modules/citationTracker");
      const { service } = await import("@/api/client");

      vi.mocked(geoScore.history).mockResolvedValue({
        success: true,
        data: { items: [], total: 0 },
      });
      vi.mocked(geoBriefs.list).mockResolvedValue({
        success: true,
        data: { items: [] },
      });
      vi.mocked(websiteAudit.getHistory).mockResolvedValue({
        success: true,
        data: { reports: [] },
      });

      return { getCitationTracks, service };
    }

    it("应请求列表端点 GET /citation/tracks（参数 page/page_size），不直接调用 service.get", async () => {
      const { getCitationTracks, service } = await setupEmptySignals();
      vi.mocked(getCitationTracks).mockResolvedValue({
        success: true,
        data: { page: 1, page_size: 1, total: 0, tracks: [] },
      });

      const { useNextActions } = await import("@/composables/useNextActions");
      const { loadSignals } = useNextActions();
      await loadSignals();

      // 第一必改点：必须走列表端点封装，且参数名是 page/page_size（后端无 limit）
      expect(getCitationTracks).toHaveBeenCalledTimes(1);
      expect(getCitationTracks).toHaveBeenCalledWith({ page: 1, page_size: 1 });
      // 变异鉴别：若改回 service.get('/citation/track', { params: { limit: 1 } })，本断言变红
      expect(service.get).not.toHaveBeenCalled();
    });

    it("有追踪记录（data.tracks 非空）时 citationTrackerViewed=true，不再推荐引用追踪行动", async () => {
      const { getCitationTracks } = await setupEmptySignals();
      // 只给 tracks 字段，不给 items —— 若代码改回读 data.items，本用例即红（静默失效鉴别）
      vi.mocked(getCitationTracks).mockResolvedValue({
        success: true,
        data: {
          page: 1,
          page_size: 1,
          total: 1,
          tracks: [{ id: 1, content_title: "QA 追踪记录", platform: "google" }],
        },
      });

      const { useNextActions } = await import("@/composables/useNextActions");
      const { loadSignals, signals, actions } = useNextActions();
      await loadSignals();

      expect(signals.value.citationTrackerViewed).toBe(true);
      // 已看过引用追踪 → 规则 5 不再产出「了解 AI 引用追踪」
      expect(
        actions.value.find((a) => a.id === "citation_playbook"),
      ).toBeUndefined();
    });

    it("无追踪记录（data.tracks 为空数组）时 citationTrackerViewed=false，保留引用追踪行动", async () => {
      const { getCitationTracks } = await setupEmptySignals();
      vi.mocked(getCitationTracks).mockResolvedValue({
        success: true,
        data: { page: 1, page_size: 1, total: 0, tracks: [] },
      });

      const { useNextActions } = await import("@/composables/useNextActions");
      const { loadSignals, signals, actions } = useNextActions();
      await loadSignals();

      expect(signals.value.citationTrackerViewed).toBe(false);
      expect(
        actions.value.find((a) => a.id === "citation_playbook"),
      ).toBeDefined();
    });

    it("契约异常（data.tracks 缺失）时按未查看处理，不误报已查看", async () => {
      const { getCitationTracks } = await setupEmptySignals();
      // 模拟响应结构完全不含 tracks（后端契约变化或静默失败场景）
      vi.mocked(getCitationTracks).mockResolvedValue({
        success: true,
        data: { page: 1, page_size: 1, total: 0, tracks: undefined },
      } as any);

      const { useNextActions } = await import("@/composables/useNextActions");
      const { loadSignals, signals } = useNextActions();
      await loadSignals();

      // 无 tracks 字段时不应误判「已查看」（诚实空态，宁缺毋假）
      expect(signals.value.citationTrackerViewed).toBe(false);
    });
  });
});
