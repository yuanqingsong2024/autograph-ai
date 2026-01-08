/**
 * Navigation Context 属性测试
 * 
 * Property 1: Navigation Context Round-Trip Preservation
 * - 导航上下文往返保持
 * - Validates: Requirements 1.2, 2.1, 2.5
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import * as fc from 'fast-check'

// Mock vue-router with actual exports
vi.mock('vue-router', async () => {
  const actual = await vi.importActual('vue-router')
  return {
    ...actual,
    useRouter: () => ({
      push: vi.fn()
    }),
    useRoute: () => ({
      query: {}
    })
  }
})

// Mock API
vi.mock('@/api', () => ({
  default: {
    dataCollection: { getList: vi.fn().mockResolvedValue({ items: [] }) },
    aiGeneration: { getList: vi.fn().mockResolvedValue({ items: [] }) },
    publishing: { getList: vi.fn().mockResolvedValue({ items: [] }) }
  }
}))

// 导入 store
import { useWorkflowStore } from '@/stores/workflow'

describe('Navigation Context Property Tests', () => {
  let workflowStore

  beforeEach(() => {
    setActivePinia(createPinia())
    workflowStore = useWorkflowStore()
  })

  /**
   * Property 1: Navigation Context Round-Trip Preservation
   * 
   * 对于任意表单状态，从 AI 生成 Tab 导航到完整 AI 生成页面再返回，
   * 应该精确保持原始表单状态
   * 
   * Validates: Requirements 1.2, 2.1, 2.5
   */
  describe('Property 1: Navigation Context Round-Trip Preservation', () => {
    it('should preserve form state during navigation round-trip', () => {
      fc.assert(
        fc.property(
          // 生成任意表单状态
          fc.record({
            dataSource: fc.array(fc.integer({ min: 1, max: 1000 }), { minLength: 0, maxLength: 10 }),
            contentType: fc.constantFrom('article', 'video', 'social', 'marketing'),
            model: fc.option(fc.string({ minLength: 1, maxLength: 50 })),
            keywords: fc.option(fc.string({ minLength: 0, maxLength: 200 })),
            requirements: fc.option(fc.string({ minLength: 0, maxLength: 500 }))
          }),
          (originalFormState) => {
            // 1. 保存原始状态到导航上下文
            workflowStore.prepareNavigateToFullPage('ai-generation', {
              form: originalFormState
            })

            // 2. 获取导航上下文
            const navContext = workflowStore.getNavigationContext()

            // 3. 验证上下文存在
            expect(navContext.from).toBe('creation-center')
            expect(navContext.context).toBeDefined()
            expect(navContext.context.form).toBeDefined()

            // 4. 验证表单状态精确保持
            const preservedForm = navContext.context.form
            expect(preservedForm.dataSource).toEqual(originalFormState.dataSource)
            expect(preservedForm.contentType).toBe(originalFormState.contentType)
            
            // 5. 清理上下文
            workflowStore.clearNavigationContext()
          }
        ),
        { numRuns: 100 }
      )
    })

    it('should preserve result data when returning from full page', () => {
      fc.assert(
        fc.property(
          // 生成任意生成结果
          fc.record({
            id: fc.integer({ min: 1, max: 100000 }),
            title: fc.string({ minLength: 1, maxLength: 100 }),
            content: fc.string({ minLength: 1, maxLength: 5000 }),
            type: fc.constantFrom('article', 'video', 'social', 'marketing'),
            wordCount: fc.integer({ min: 0, max: 10000 }),
            qualityScore: fc.integer({ min: 0, max: 100 })
          }),
          (originalResult) => {
            // 1. 模拟从完整页面返回，携带结果数据
            workflowStore.prepareReturnToCreationCenter('ai-generation', {
              generatedContent: originalResult
            })

            // 2. 获取导航上下文
            const navContext = workflowStore.getNavigationContext()

            // 3. 验证结果数据保持
            expect(navContext.from).toBe('ai-generation')
            expect(navContext.context.result).toBeDefined()
            expect(navContext.context.result.generatedContent).toEqual(originalResult)

            // 4. 清理
            workflowStore.clearNavigationContext()
          }
        ),
        { numRuns: 100 }
      )
    })

    it('should maintain context timestamp for expiry checking', () => {
      fc.assert(
        fc.property(
          fc.record({
            dataSource: fc.array(fc.integer({ min: 1, max: 100 })),
            contentType: fc.constantFrom('article', 'video', 'social', 'marketing')
          }),
          (formState) => {
            const beforeTimestamp = Date.now()
            
            workflowStore.prepareNavigateToFullPage('ai-generation', {
              form: formState
            })

            const navContext = workflowStore.getNavigationContext()
            const afterTimestamp = Date.now()

            // 验证时间戳在合理范围内
            expect(navContext.navigatedAt).toBeGreaterThanOrEqual(beforeTimestamp)
            expect(navContext.navigatedAt).toBeLessThanOrEqual(afterTimestamp)

            workflowStore.clearNavigationContext()
          }
        ),
        { numRuns: 50 }
      )
    })
  })

  /**
   * 辅助测试：验证上下文清理
   */
  describe('Context Cleanup', () => {
    it('should properly clear navigation context', () => {
      fc.assert(
        fc.property(
          fc.record({
            dataSource: fc.array(fc.integer()),
            contentType: fc.string()
          }),
          (formState) => {
            // 设置上下文
            workflowStore.prepareNavigateToFullPage('ai-generation', { form: formState })
            expect(workflowStore.hasNavigationContext()).toBe(true)

            // 清理上下文
            workflowStore.clearNavigationContext()
            expect(workflowStore.hasNavigationContext()).toBe(false)

            // 验证上下文已清空
            const navContext = workflowStore.getNavigationContext()
            expect(navContext.from).toBeNull()
            expect(navContext.context).toEqual({})
          }
        ),
        { numRuns: 50 }
      )
    })
  })
})
