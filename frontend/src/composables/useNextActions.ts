/**
 * 站内「下一步」行动聚合 Composable
 *
 * 基于已有功能信号生成 3-5 条可执行的下一步行动建议。
 * 不依赖空推荐 API / 假热度指标。
 *
 * 信号源：
 * 1. 尚无 Citability 跑分 → 去评一篇正文可引用性
 * 2. 有低分维度 → 去 Schema / 优化
 * 3. 有审计 fix_list 高优先级 → 先修 Top1
 * 4. 有 Brief 草稿未生成 → 打开 Briefs
 * 5. 未看过引用说明 → 打开引用追踪 Playbook
 */
import { ref, computed } from "vue";
import { useRouter } from "vue-router";
import { geoBriefs } from "@/api/modules/geoBriefs";
import { geoScore } from "@/api/modules/seoGrowth";
import {
  websiteAudit,
  type AuditHistoryItem,
  type AuditReport,
} from "@/api/modules/websiteAudit";
import { getCitationTracks } from "@/api/modules/citationTracker";

// 行动项类型
export interface NextAction {
  id: string;
  title: string;
  reason: string;
  route: string;
  query?: Record<string, string>;
  priority: number; // 越小优先级越高
  icon: string;
  // 可选：一行证据摘要（有信号时填充；空态可不设）
  evidence?: string;
}

// 行动 ID 常量
const ACTION_IDS = {
  CITABILITY_ASSESS: "citability_assess",
  CITABILITY_LOW_SCORE: "citability_low_score",
  AUDIT_FIX_HIGH_PRIORITY: "audit_fix_high_priority",
  BRIEF_DRAFT_EXISTS: "brief_draft_exists",
  CITATION_PLAYBOOK: "citation_playbook",
} as const;

/**
 * A-S4 / N-D：从审计报告探测失败里提取**可读且不打扰**的说明文案。
 *
 * 为什么要专门提取：审计任务没跑成时后端返回 400 + 中文原因（如
 * 「审计任务已失败，无可用报告：没有页面分析成功」）。这个原因对用户是有意义的
 * （告诉 TA 审计没成功），但**不该**升级成全局 Toast 打扰全站。
 * ⛔ 只用于「探测型请求」的局部呈现，绝不放回全局拦截器。
 */
export function extractAuditProbeNotice(err: unknown): string {
  const data = (
    err as {
      response?: { data?: { detail?: unknown; message?: unknown } };
    }
  )?.response?.data;
  const raw = data?.detail ?? data?.message;
  const text = typeof raw === "string" ? raw.trim() : "";
  if (text) return `最近一次审计没有可用报告：${text}`;
  return "最近一次审计没有可用报告，暂时只显示问题数量";
}

export function useNextActions() {
  const router = useRouter();

  // 加载状态
  const loading = ref(false);
  const error = ref<string | null>(null);

  // 各类信号状态
  const signals = ref({
    citabilityRunCount: 0, // Citability 跑分次数
    citabilityLowScoreDimensions: [] as string[], // 低分维度
    auditFixCount: 0, // 审计修复项数量
    auditCriticalCount: 0, // 最近一次审计 critical 数量
    auditTopIssue: null as string | null, // 最近审计 Top issue 摘要（取不到为 null，只保留计数）
    auditTopPriority: null as { dimension: string; route: string } | null,
    briefDraftCount: 0, // Brief 草稿数量
    briefLatestTitle: null as string | null, // 最新 Brief 草稿标题（无草稿为 null）
    citationTrackerViewed: false, // 是否看过引用追踪
    citabilityLoading: false,
    briefLoading: false,
    citationLoading: false,
    // A-S4 / N-D：最近一次审计报告**探测失败**（如「审计任务已失败，无可用报告」）。
    // 该失败是预期内的（审计没跑成），不是服务故障 ⇒ 不弹全局 Toast，
    // 但必须如实呈现一条不打扰的说明，让用户知道「Top issue 摘要缺失」的真实原因。
    auditReportUnavailable: false,
    auditReportNotice: null as string | null,
  });

  // 生成的行动列表
  const actions = ref<NextAction[]>([]);

  /**
   * 加载 Citability 状态
   */
  async function loadCitabilitySignals() {
    signals.value.citabilityLoading = true;
    try {
      // 获取用户所有评分历史（不带 url 参数获取列表）
      const response = (await geoScore.history({ limit: 100 })) as {
        success: boolean;
        data?: { items: any[]; total: number };
      };

      if (response.success && response.data?.items) {
        signals.value.citabilityRunCount =
          response.data.total || response.data.items.length || 0;

        // 如果有历史记录，检查最新一条是否有低分维度
        if (response.data.items.length > 0) {
          const latestRun = response.data.items[0];
          const lowScoreDims: string[] = [];

          // 检查综合分数
          if (latestRun.citability_score !== undefined) {
            if (latestRun.citability_score < 70) {
              lowScoreDims.push("综合可引用性");
            }
          }

          // 检查 E-E-A-T 维度
          if (latestRun.eeat_scores) {
            if (latestRun.eeat_scores.experience < 70)
              lowScoreDims.push("经验");
            if (latestRun.eeat_scores.expertise < 70) lowScoreDims.push("专业");
            if (latestRun.eeat_scores.authoritativeness < 70)
              lowScoreDims.push("权威");
            if (latestRun.eeat_scores.trustworthiness < 70)
              lowScoreDims.push("可信");
          }

          signals.value.citabilityLowScoreDimensions = lowScoreDims;
        }
      }
    } catch (err) {
      console.warn("[NextActions] 加载 Citability 信号失败:", err);
    } finally {
      signals.value.citabilityLoading = false;
    }
  }

  /**
   * 加载 Brief 状态
   */
  async function loadBriefSignals() {
    signals.value.briefLoading = true;
    try {
      const response = (await geoBriefs.list({ page_size: 20 })) as {
        success: boolean;
        data?: { items: any[] };
      };

      if (response.success && response.data?.items) {
        // 统计草稿数量，并取最新草稿标题（如实呈现真实数据）
        const drafts = response.data.items.filter(
          (b: any) => b.status === "draft",
        );
        signals.value.briefDraftCount = drafts.length;
        // 显式按 updated_at 取最新的草稿（不依赖后端默认排序，诚实取「最新」）
        const latestDraft = [...drafts].sort(
          (a: any, b: any) =>
            new Date(b.updated_at || 0).getTime() -
            new Date(a.updated_at || 0).getTime(),
        )[0];
        signals.value.briefLatestTitle = latestDraft?.title?.trim()
          ? String(latestDraft.title).trim()
          : null;
      }
    } catch (err) {
      console.warn("[NextActions] 加载 Brief 信号失败:", err);
    } finally {
      signals.value.briefLoading = false;
    }
  }

  /**
   * 加载引用追踪状态
   * 注：无法准确判断用户是否看过 Playbook，用追踪记录数量粗略判断
   *
   * BUG-CIT405-01：此前在 composable 内直接调用 HTTP GET 到只支持 POST 的
   * /citation/track 端点（405），且把列表端点的响应读成 data.items 而非 data.tracks
   * （只改 URL 不改字段会静默失效）。现复用 citationTracker 模块的 getCitationTracks()，
   * 走 GET /citation/tracks?page=1&page_size=1，并按真实契约读 data.tracks。
   */
  async function loadCitationSignals() {
    signals.value.citationLoading = true;
    try {
      // 获取引用追踪列表（列表端点参数为 page/page_size，无 limit）
      const response = (await getCitationTracks({ page: 1, page_size: 1 })) as {
        success: boolean;
        data?: {
          page?: number;
          page_size?: number;
          total?: number;
          tracks: any[];
        };
      };

      // 有追踪记录说明用户至少看过引用追踪页面
      if (response.success && response.data?.tracks !== undefined) {
        signals.value.citationTrackerViewed =
          (response.data.tracks?.length ?? 0) > 0;
      }
    } catch (err) {
      console.warn("[NextActions] 加载引用追踪信号失败:", err);
    } finally {
      signals.value.citationLoading = false;
    }
  }

  /**
   * F17 修复：加载审计 fix_list 信号
   * 从 website-audit 历史获取最近的审计报告，获取 issues 计数
   * 不再使用不存在的 /geo-audit/recent
   */
  async function loadAuditSignals() {
    signals.value.citabilityLoading = true; // 复用 loading 状态
    try {
      // 获取审计历史列表（最近 1 条）
      // 注意：后端 /website-audit/history 返回 data.reports（非 items），
      // 按真实契约读取，否则审计信号永远为空。
      const response = (await websiteAudit.getHistory({
        page: 1,
        page_size: 1,
      })) as {
        success: boolean;
        data?: {
          reports?: AuditHistoryItem[];
          pagination?: unknown;
        };
      };

      if (response.success && response.data?.reports?.length) {
        const latestAudit = response.data.reports[0];
        // 计算总问题数
        const totalIssues =
          (latestAudit.issues_critical || 0) +
          (latestAudit.issues_warning || 0) +
          (latestAudit.issues_suggestion || 0);
        signals.value.auditFixCount = totalIssues;
        signals.value.auditCriticalCount = latestAudit.issues_critical || 0;

        // 若有 critical 问题，设为高优先级（深链指向 WebsiteAudit 页）
        if (latestAudit.issues_critical && latestAudit.issues_critical > 0) {
          signals.value.auditTopPriority = {
            dimension: "critical",
            route: "/seo/website-audit",
          };
        }

        // 可选增强：尝试拉取报告 Top issue 摘要。
        // 拿不到就只保留计数与路由，禁止编造假 issue 标题。
        //
        // A-S4 / N-D：这是**探测型请求** —— 审计任务可能从未跑过 / 跑失败，
        // 后端此时返回 400（如「审计任务已失败，无可用报告：没有页面分析成功」）。
        // 这属于预期内的失败，不是服务故障 ⇒ 传 { silent: true } 让响应拦截器
        // 跳过全局错误提示（否则每次登录仪表盘都必弹一次「数据验证失败」Toast）。
        // ⛔ silent 只跳过**提示**：错误照常 reject，调用方仍能感知失败，
        //    并在页面上以一条不打扰的说明如实呈现（auditReportUnavailable / auditReportNotice）。
        try {
          const reportRes = (await websiteAudit.getReport(latestAudit.id, {
            silent: true,
          })) as {
            success: boolean;
            data?: AuditReport;
          };
          const top = reportRes?.data?.top_issues?.[0];
          if (top) {
            const text =
              (top.description || "").trim() || (top.type || "").trim();
            signals.value.auditTopIssue = text || null;
          }
          signals.value.auditReportUnavailable = false;
          signals.value.auditReportNotice = null;
        } catch (reportErr) {
          console.warn(
            "[NextActions] 拉取审计 Top issue 失败，仅保留计数:",
            reportErr,
          );
          signals.value.auditReportUnavailable = true;
          signals.value.auditReportNotice = extractAuditProbeNotice(reportErr);
        }
      }
      // 无历史时保持 auditFixCount=0, auditTopPriority=null（诚实空态）
    } catch (err) {
      // 审计信号加载失败不影响其他功能，诚实空态
      console.warn("[NextActions] 加载审计信号失败:", err);
      signals.value.auditFixCount = 0;
      signals.value.auditCriticalCount = 0;
      signals.value.auditTopPriority = null;
      signals.value.auditTopIssue = null;
      // 历史列表本身就拉不到 ⇒ 同样如实说明，不假装有数据
      signals.value.auditReportUnavailable = true;
      signals.value.auditReportNotice = extractAuditProbeNotice(err);
    } finally {
      signals.value.citabilityLoading = false;
    }
  }

  /**
   * 核心规则：根据信号生成行动列表
   */
  function generateActions(): NextAction[] {
    const result: NextAction[] = [];
    let priority = 1;

    // 规则 1: 尚无 Citability 跑分 → 最高优先级
    if (signals.value.citabilityRunCount === 0) {
      result.push({
        id: ACTION_IDS.CITABILITY_ASSESS,
        title: "评估内容可引用性",
        reason: "还没有分析过正文，了解内容在 AI 生成结果中的可见性",
        route: "/geo/citability",
        priority: priority++,
        icon: "Aim",
      });
    }

    // 规则 2: 有低分维度 → 去优化
    if (signals.value.citabilityLowScoreDimensions.length > 0) {
      const dims = signals.value.citabilityLowScoreDimensions
        .slice(0, 2)
        .join("、");
      result.push({
        id: ACTION_IDS.CITABILITY_LOW_SCORE,
        title: "优化低分维度",
        reason: `${dims} 分数偏低，可以针对性优化`,
        evidence: `最近跑分偏低：${dims}`,
        route: "/geo/schema",
        priority: priority++,
        icon: "DataLine",
      });
    }

    // 规则 3: 有审计修复项 → 去修
    if (signals.value.auditFixCount > 0) {
      const route =
        signals.value.auditTopPriority?.route || "/seo/website-audit";
      // 证据行：critical 计数为真实信号；Top issue 拉取失败时只保留计数，禁止假造标题
      let evidence = `最近审计 critical=${signals.value.auditCriticalCount}`;
      if (signals.value.auditTopIssue) {
        const topText =
          signals.value.auditTopIssue.length > 24
            ? `${signals.value.auditTopIssue.slice(0, 24)}…`
            : signals.value.auditTopIssue;
        evidence += ` · Top：${topText}`;
      }
      result.push({
        id: ACTION_IDS.AUDIT_FIX_HIGH_PRIORITY,
        title: "处理网站审计问题",
        reason: `有 ${signals.value.auditFixCount} 个问题待修复，优先处理高优先级项`,
        evidence,
        route: route,
        priority: priority++,
        icon: "Tools",
      });
    }

    // 规则 4: 有 Brief 草稿 → 去完成
    if (signals.value.briefDraftCount > 0) {
      // 证据行：能取到最新草稿标题则如实展示，取不到只写份数（reason 已有「N 个草稿待完善」）
      const evidence = signals.value.briefLatestTitle
        ? `最新草稿：《${signals.value.briefLatestTitle}》`
        : `草稿 ${signals.value.briefDraftCount} 份`;
      result.push({
        id: ACTION_IDS.BRIEF_DRAFT_EXISTS,
        title: "完善内容 Brief",
        reason: `有 ${signals.value.briefDraftCount} 个草稿待完善，为创作提供指引`,
        evidence,
        route: "/seo/briefs",
        query: { status: "draft" },
        priority: priority++,
        icon: "Document",
      });
    }

    // 规则 5: 未看过引用追踪 → 了解引用机制
    if (!signals.value.citationTrackerViewed) {
      result.push({
        id: ACTION_IDS.CITATION_PLAYBOOK,
        title: "了解 AI 引用追踪",
        reason: "追踪内容被 AI 引用的情况，掌握可引用性变化",
        route: "/geo/citation-tracker",
        priority: priority++,
        icon: "TrendCharts",
      });
    }

    // 按优先级排序，最多返回 5 条
    return result.sort((a, b) => a.priority - b.priority).slice(0, 5);
  }

  /**
   * 加载所有信号
   */
  async function loadSignals() {
    loading.value = true;
    error.value = null;

    try {
      await Promise.all([
        loadCitabilitySignals(),
        loadBriefSignals(),
        loadCitationSignals(),
        loadAuditSignals(), // F17 修复：加载审计信号
      ]);

      actions.value = generateActions();
    } catch (err) {
      error.value = "加载信号失败";
      console.error("[NextActions] 加载信号失败:", err);
    } finally {
      loading.value = false;
    }
  }

  /**
   * 导航到指定行动
   */
  function navigateToAction(action: NextAction) {
    router.push({
      path: action.route,
      query: action.query,
    });
  }

  /**
   * 空态行动列表（无任何信号时）
   * 与 Dashboard onboarding 区分：Dashboard 侧重"快速开始"，这里侧重"持续价值"
   * 标题/reason 诚实，聚焦首胜而非功能罗列
   */
  const emptyStateActions = computed<NextAction[]>(() => [
    {
      id: "empty_citability",
      title: "跑出可引用性基线",
      reason: "输入 URL，获得内容在 AI 引用中的可见性评分与改进方向",
      route: "/geo/citability",
      priority: 1,
      icon: "Aim",
    },
    {
      id: "empty_brief",
      title: "建立内容 Brief",
      reason: "用关键词和 E-E-A-T 要点结构化创作方向，减少返工",
      route: "/seo/briefs",
      priority: 2,
      icon: "Document",
    },
    {
      id: "empty_audit",
      title: "发现待修复问题",
      reason: "扫描网站获取结构化问题清单，按优先级逐一处理",
      // 空态为引导性质，无真实审计信号，不设 evidence（避免编造数据）
      route: "/seo/website-audit",
      priority: 3,
      icon: "Tools",
    },
  ]);

  // 最终使用的行动列表（有数据用真实信号，否则用空态引导）
  const finalActions = computed(() => {
    if (loading.value) return [];
    if (actions.value.length === 0) return emptyStateActions.value;
    return actions.value;
  });

  return {
    // 状态
    loading,
    error,
    signals,
    actions: finalActions,

    // 空态引导与规则函数（单测与面板复用，QA-1016 BUG-010）
    emptyStateActions,

    // 方法
    loadSignals,
    navigateToAction,
    generateActions,

    // 常量
    ACTION_IDS,
  };
}
