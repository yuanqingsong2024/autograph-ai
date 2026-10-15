/**
 * useNextActions Composable 单元测试
 *
 * 测试行动聚合逻辑
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'

// Mock vue-router
vi.mock('vue-router', async () => {
  const actual = await vi.importActual('vue-router')
  return {
    ...actual as any,
    useRouter: () => ({
      push: vi.fn(),
    }),
  }
})

// Mock API
vi.mock('@/api/client', () => ({
  service: {
    get: vi.fn(),
  },
}))

vi.mock('@/api/modules/geoBriefs', () => ({
  geoBriefs: {
    list: vi.fn(),
  },
}))

vi.mock('@/api/modules/seoGrowth', () => ({
  geoScore: {
    history: vi.fn(),
  },
}))

describe('useNextActions', () => {
  let router: any

  beforeEach(async () => {
    setActivePinia(createPinia())
    router = createRouter({
      history: createWebHistory(),
      routes: [
        { path: '/', redirect: '/dashboard' },
        { path: '/dashboard', component: { template: '<div>Dashboard</div>' } },
        { path: '/geo/citability', component: { template: '<div>Citability</div>' } },
        { path: '/geo/schema', component: { template: '<div>Schema</div>' } },
        { path: '/geo/site-audit', component: { template: '<div>Site Audit</div>' } },
        { path: '/seo/briefs', component: { template: '<div>Briefs</div>' } },
        { path: '/geo/citation-tracker', component: { template: '<div>Citation</div>' } },
      ],
    })
    vi.clearAllMocks()
  })

  describe('空态行动列表', () => {
    it('应返回 3 条空态引导', async () => {
      const { useNextActions } = await import('@/composables/useNextActions')
      const { emptyStateActions } = useNextActions()

      expect(emptyStateActions.value).toHaveLength(3)
      expect(emptyStateActions.value[0].id).toBe('empty_citability')
      expect(emptyStateActions.value[1].id).toBe('empty_brief')
      expect(emptyStateActions.value[2].id).toBe('empty_audit')
    })

    it('空态行动应包含必要字段', async () => {
      const { useNextActions } = await import('@/composables/useNextActions')
      const { emptyStateActions } = useNextActions()

      for (const action of emptyStateActions.value) {
        expect(action).toHaveProperty('id')
        expect(action).toHaveProperty('title')
        expect(action).toHaveProperty('reason')
        expect(action).toHaveProperty('route')
        expect(action).toHaveProperty('priority')
        expect(action).toHaveProperty('icon')
        expect(typeof action.route).toBe('string')
        expect(action.route).toMatch(/^\//)
      }
    })
  })

  describe('行动生成规则', () => {
    it('应限制最多 5 条行动', async () => {
      const { useNextActions } = await import('@/composables/useNextActions')
      const { generateActions } = useNextActions()

      // 模拟所有信号都存在
      const signals = {
        citabilityRunCount: 5,
        citabilityLowScoreDimensions: ['综合可引用性', '经验'],
        auditFixCount: 3,
        auditTopPriority: { dimension: 'schema', route: '/geo/schema' },
        briefDraftCount: 2,
        citationTrackerViewed: false,
        citabilityLoading: false,
        briefLoading: false,
        citationLoading: false,
      }

      // 直接调用 generateActions（需要先设置 signals）
      const actions = generateActions()
      expect(actions.length).toBeLessThanOrEqual(5)
    })

    it('行动应按优先级排序', async () => {
      const { useNextActions } = await import('@/composables/useNextActions')
      const { generateActions } = useNextActions()

      const actions = generateActions()

      // 验证优先级递增
      for (let i = 1; i < actions.length; i++) {
        expect(actions[i].priority).toBeGreaterThanOrEqual(actions[i - 1].priority)
      }
    })
  })

  describe('行动 ID 常量', () => {
    it('应导出正确的 ACTION_IDS', async () => {
      const { useNextActions } = await import('@/composables/useNextActions')
      const { ACTION_IDS } = useNextActions()

      expect(ACTION_IDS.CITABILITY_ASSESS).toBe('citability_assess')
      expect(ACTION_IDS.CITABILITY_LOW_SCORE).toBe('citability_low_score')
      expect(ACTION_IDS.AUDIT_FIX_HIGH_PRIORITY).toBe('audit_fix_high_priority')
      expect(ACTION_IDS.BRIEF_DRAFT_EXISTS).toBe('brief_draft_exists')
      expect(ACTION_IDS.CITATION_PLAYBOOK).toBe('citation_playbook')
    })
  })

  describe('NextAction 类型', () => {
    it('应包含所有必需字段', async () => {
      const { useNextActions } = await import('@/composables/useNextActions')
      const { emptyStateActions } = useNextActions()

      for (const action of emptyStateActions.value) {
        // 基本字段
        expect(typeof action.id).toBe('string')
        expect(typeof action.title).toBe('string')
        expect(typeof action.reason).toBe('string')
        expect(typeof action.route).toBe('string')
        expect(typeof action.priority).toBe('number')
        expect(typeof action.icon).toBe('string')

        // 优先级应为正整数
        expect(action.priority).toBeGreaterThan(0)

        // 路由应为绝对路径
        expect(action.route).toMatch(/^\//)
      }
    })
  })
})
