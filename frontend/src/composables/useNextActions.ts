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
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { service } from '@/api/client'
import { geoBriefs } from '@/api/modules/geoBriefs'
import { geoScore } from '@/api/modules/seoGrowth'
import { websiteAudit } from '@/api/modules/websiteAudit'

// 行动项类型
export interface NextAction {
  id: string
  title: string
  reason: string
  route: string
  query?: Record<string, string>
  priority: number // 越小优先级越高
  icon: string
}

// 行动 ID 常量
const ACTION_IDS = {
  CITABILITY_ASSESS: 'citability_assess',
  CITABILITY_LOW_SCORE: 'citability_low_score',
  AUDIT_FIX_HIGH_PRIORITY: 'audit_fix_high_priority',
  BRIEF_DRAFT_EXISTS: 'brief_draft_exists',
  CITATION_PLAYBOOK: 'citation_playbook',
} as const

export function useNextActions() {
  const router = useRouter()

  // 加载状态
  const loading = ref(false)
  const error = ref<string | null>(null)

  // 各类信号状态
  const signals = ref({
    citabilityRunCount: 0,         // Citability 跑分次数
    citabilityLowScoreDimensions: [] as string[], // 低分维度
    auditFixCount: 0,              // 审计修复项数量
    auditTopPriority: null as { dimension: string; route: string } | null,
    briefDraftCount: 0,            // Brief 草稿数量
    citationTrackerViewed: false,   // 是否看过引用追踪
    citabilityLoading: false,
    briefLoading: false,
    citationLoading: false,
  })

  // 生成的行动列表
  const actions = ref<NextAction[]>([])

  /**
   * 加载 Citability 状态
   */
  async function loadCitabilitySignals() {
    signals.value.citabilityLoading = true
    try {
      // 获取用户所有评分历史（不带 url 参数获取列表）
      const response = await geoScore.history({ limit: 100 }) as {
        success: boolean
        data?: { items: any[]; total: number }
      }

      if (response.success && response.data?.items) {
        signals.value.citabilityRunCount = response.data.total || response.data.items.length || 0

        // 如果有历史记录，检查最新一条是否有低分维度
        if (response.data.items.length > 0) {
          const latestRun = response.data.items[0]
          const lowScoreDims: string[] = []

          // 检查综合分数
          if (latestRun.citability_score !== undefined) {
            if (latestRun.citability_score < 70) {
              lowScoreDims.push('综合可引用性')
            }
          }

          // 检查 E-E-A-T 维度
          if (latestRun.eeat_scores) {
            if (latestRun.eeat_scores.experience < 70) lowScoreDims.push('经验')
            if (latestRun.eeat_scores.expertise < 70) lowScoreDims.push('专业')
            if (latestRun.eeat_scores.authoritativeness < 70) lowScoreDims.push('权威')
            if (latestRun.eeat_scores.trustworthiness < 70) lowScoreDims.push('可信')
          }

          signals.value.citabilityLowScoreDimensions = lowScoreDims
        }
      }
    } catch (err) {
      console.warn('[NextActions] 加载 Citability 信号失败:', err)
    } finally {
      signals.value.citabilityLoading = false
    }
  }

  /**
   * 加载 Brief 状态
   */
  async function loadBriefSignals() {
    signals.value.briefLoading = true
    try {
      const response = await geoBriefs.list({ page_size: 20 }) as {
        success: boolean
        data?: { items: any[] }
      }

      if (response.success && response.data?.items) {
        // 统计草稿数量
        signals.value.briefDraftCount = response.data.items.filter(
          (b: any) => b.status === 'draft'
        ).length
      }
    } catch (err) {
      console.warn('[NextActions] 加载 Brief 信号失败:', err)
    } finally {
      signals.value.briefLoading = false
    }
  }

  /**
   * 加载引用追踪状态
   * 注：无法准确判断用户是否看过 Playbook，用追踪记录数量粗略判断
   */
  async function loadCitationSignals() {
    signals.value.citationLoading = true
    try {
      // 获取引用追踪列表
      const response = await service.get('/citation/track', { params: { limit: 1 } }) as {
        success: boolean
        data?: { items: any[] }
      }

      // 有追踪记录说明用户至少看过引用追踪页面
      if (response.success && response.data?.items !== undefined) {
        signals.value.citationTrackerViewed = (response.data.items?.length ?? 0) > 0
      }
    } catch (err) {
      console.warn('[NextActions] 加载引用追踪信号失败:', err)
    } finally {
      signals.value.citationLoading = false
    }
  }

  /**
   * F17 修复：加载审计 fix_list 信号
   * 从 website-audit 历史获取最近的审计报告，获取 issues 计数
   * 不再使用不存在的 /geo-audit/recent
   */
  async function loadAuditSignals() {
    signals.value.citabilityLoading = true  // 复用 loading 状态
    try {
      // 获取审计历史列表（最近 1 条）
      const response = await websiteAudit.getHistory({ page: 1, page_size: 1 }) as {
        success: boolean
        data?: {
          items?: Array<{
            id?: number
            status?: string
            issues_critical?: number
            issues_warning?: number
            issues_suggestion?: number
          }>
        }
      }

      if (response.success && response.data?.items?.length) {
        const latestAudit = response.data.items[0]
        // 计算总问题数
        const totalIssues =
          (latestAudit.issues_critical || 0) +
          (latestAudit.issues_warning || 0) +
          (latestAudit.issues_suggestion || 0)
        signals.value.auditFixCount = totalIssues

        // 若有 critical 问题，设为高优先级
        if (latestAudit.issues_critical && latestAudit.issues_critical > 0) {
          signals.value.auditTopPriority = {
            dimension: 'critical',
            route: '/geo/site-audit',
          }
        }
      }
      // 无历史时保持 auditFixCount=0, auditTopPriority=null（诚实空态）
    } catch (err) {
      // 审计信号加载失败不影响其他功能，诚实空态
      console.warn('[NextActions] 加载审计信号失败:', err)
      signals.value.auditFixCount = 0
      signals.value.auditTopPriority = null
    } finally {
      signals.value.citabilityLoading = false
    }
  }

  /**
   * 核心规则：根据信号生成行动列表
   */
  function generateActions(): NextAction[] {
    const result: NextAction[] = []
    let priority = 1

    // 规则 1: 尚无 Citability 跑分 → 最高优先级
    if (signals.value.citabilityRunCount === 0) {
      result.push({
        id: ACTION_IDS.CITABILITY_ASSESS,
        title: '评估内容可引用性',
        reason: '还没有分析过正文，了解内容在 AI 生成结果中的可见性',
        route: '/geo/citability',
        priority: priority++,
        icon: 'Aim',
      })
    }

    // 规则 2: 有低分维度 → 去优化
    if (signals.value.citabilityLowScoreDimensions.length > 0) {
      const dims = signals.value.citabilityLowScoreDimensions.slice(0, 2).join('、')
      result.push({
        id: ACTION_IDS.CITABILITY_LOW_SCORE,
        title: '优化低分维度',
        reason: `${dims} 分数偏低，可以针对性优化`,
        route: '/geo/schema',
        priority: priority++,
        icon: 'DataLine',
      })
    }

    // 规则 3: 有审计修复项 → 去修
    if (signals.value.auditFixCount > 0) {
      const route = signals.value.auditTopPriority?.route || '/geo/site-audit'
      result.push({
        id: ACTION_IDS.AUDIT_FIX_HIGH_PRIORITY,
        title: '处理网站审计问题',
        reason: `有 ${signals.value.auditFixCount} 个问题待修复，优先处理高优先级项`,
        route: route,
        priority: priority++,
        icon: 'Tools',
      })
    }

    // 规则 4: 有 Brief 草稿 → 去完成
    if (signals.value.briefDraftCount > 0) {
      result.push({
        id: ACTION_IDS.BRIEF_DRAFT_EXISTS,
        title: '完善内容 Brief',
        reason: `有 ${signals.value.briefDraftCount} 个草稿待完善，为创作提供指引`,
        route: '/seo/briefs',
        query: { status: 'draft' },
        priority: priority++,
        icon: 'Document',
      })
    }

    // 规则 5: 未看过引用追踪 → 了解引用机制
    if (!signals.value.citationTrackerViewed) {
      result.push({
        id: ACTION_IDS.CITATION_PLAYBOOK,
        title: '了解 AI 引用追踪',
        reason: '追踪内容被 AI 引用的情况，掌握可引用性变化',
        route: '/geo/citation-tracker',
        priority: priority++,
        icon: 'TrendCharts',
      })
    }

    // 按优先级排序，最多返回 5 条
    return result
      .sort((a, b) => a.priority - b.priority)
      .slice(0, 5)
  }

  /**
   * 加载所有信号
   */
  async function loadSignals() {
    loading.value = true
    error.value = null

    try {
      await Promise.all([
        loadCitabilitySignals(),
        loadBriefSignals(),
        loadCitationSignals(),
        loadAuditSignals(), // F17 修复：加载审计信号
      ])

      actions.value = generateActions()
    } catch (err) {
      error.value = '加载信号失败'
      console.error('[NextActions] 加载信号失败:', err)
    } finally {
      loading.value = false
    }
  }

  /**
   * 导航到指定行动
   */
  function navigateToAction(action: NextAction) {
    router.push({
      path: action.route,
      query: action.query,
    })
  }

  /**
   * 空态行动列表（无任何信号时）
   * 与 Dashboard onboarding 区分：Dashboard 侧重"快速开始"，这里侧重"持续价值"
   * 标题/reason 诚实，聚焦首胜而非功能罗列
   */
  const emptyStateActions = computed<NextAction[]>(() => [
    {
      id: 'empty_citability',
      title: '跑出可引用性基线',
      reason: '输入 URL，获得内容在 AI 引用中的可见性评分与改进方向',
      route: '/geo/citability',
      priority: 1,
      icon: 'Aim',
    },
    {
      id: 'empty_brief',
      title: '建立内容 Brief',
      reason: '用关键词和 E-E-A-T 要点结构化创作方向，减少返工',
      route: '/seo/briefs',
      priority: 2,
      icon: 'Document',
    },
    {
      id: 'empty_audit',
      title: '发现待修复问题',
      reason: '扫描网站获取结构化问题清单，按优先级逐一处理',
      route: '/geo/site-audit',
      priority: 3,
      icon: 'Tools',
    },
  ])

  // 最终使用的行动列表（有数据用真实信号，否则用空态引导）
  const finalActions = computed(() => {
    if (loading.value) return []
    if (actions.value.length === 0) return emptyStateActions.value
    return actions.value
  })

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
  }
}
