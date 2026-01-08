/**
 * useTemplatePreferences 属性测试
 * 
 * 使用 fast-check 进行属性测试
 * 
 * @module composables/__tests__/useTemplatePreferences.properties.test
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import * as fc from 'fast-check'

// Mock localStorage
const localStorageMock = (() => {
  let store = {}
  return {
    getItem: vi.fn((key) => store[key] || null),
    setItem: vi.fn((key, value) => { store[key] = value }),
    removeItem: vi.fn((key) => { delete store[key] }),
    clear: vi.fn(() => { store = {} }),
    get store() { return store }
  }
})()

Object.defineProperty(window, 'localStorage', { value: localStorageMock })

// 动态导入以确保 mock 生效
let useTemplatePreferences

describe('useTemplatePreferences 属性测试', () => {
  beforeEach(async () => {
    localStorageMock.clear()
    vi.clearAllMocks()
    
    // 重新导入模块
    const module = await import('../useTemplatePreferences.js')
    useTemplatePreferences = module.useTemplatePreferences
  })

  afterEach(() => {
    localStorageMock.clear()
  })

  /**
   * Property 11: 用户偏好持久化
   * 
   * *For any* 面板展开/折叠操作，下次加载时面板状态应该与上次保存的状态一致。
   * 
   * **Feature: template-library-sidebar-optimization, Property 11: 用户偏好持久化**
   * **Validates: Requirements 2.5, 6.3**
   */
  describe('Property 11: 用户偏好持久化', () => {
    it('面板状态应该被持久化', () => {
      fc.assert(
        fc.property(
          fc.constantFrom('templates', 'help', 'history'),
          fc.boolean(),
          (panelName, expanded) => {
            localStorageMock.clear()
            
            // 第一次使用，设置状态
            const { setPanelState, initPreferences } = useTemplatePreferences()
            initPreferences()
            setPanelState(panelName, expanded)
            
            // 验证 localStorage 被调用
            expect(localStorageMock.setItem).toHaveBeenCalled()
            
            // 获取保存的值
            const savedValue = JSON.parse(localStorageMock.store['autograph_sidebar_panel_states'] || '{}')
            
            return savedValue[panelName] === expanded
          }
        ),
        { numRuns: 50 }
      )
    })

    it('最近使用模板应该被持久化', () => {
      fc.assert(
        fc.property(
          fc.string({ minLength: 1, maxLength: 50 }),
          (templateId) => {
            localStorageMock.clear()
            
            const { addToRecent, initPreferences } = useTemplatePreferences()
            initPreferences()
            addToRecent(templateId)
            
            // 验证 localStorage 被调用
            expect(localStorageMock.setItem).toHaveBeenCalled()
            
            // 获取保存的值
            const savedValue = JSON.parse(localStorageMock.store['autograph_recent_templates'] || '[]')
            
            return savedValue.includes(templateId)
          }
        ),
        { numRuns: 50 }
      )
    })

    it('帮助文档已读状态应该被持久化', () => {
      localStorageMock.clear()
      
      const { markHelpDocAsRead, initPreferences } = useTemplatePreferences()
      initPreferences()
      markHelpDocAsRead()
      
      // 验证 localStorage 被调用
      expect(localStorageMock.setItem).toHaveBeenCalled()
      
      // 获取保存的值
      const savedValue = JSON.parse(localStorageMock.store['autograph_help_doc_read'] || 'false')
      
      expect(savedValue).toBe(true)
    })

    it('上次使用的分类应该被持久化', () => {
      fc.assert(
        fc.property(
          fc.constantFrom('all', '文章', '社交媒体', '营销', '视频', '新闻', '博客'),
          (category) => {
            localStorageMock.clear()
            
            const { setLastCategory, initPreferences } = useTemplatePreferences()
            initPreferences()
            setLastCategory(category)
            
            // 获取保存的值
            const savedValue = JSON.parse(localStorageMock.store['autograph_last_template_category'] || '"all"')
            
            return savedValue === category
          }
        ),
        { numRuns: 50 }
      )
    })
  })

  /**
   * Property 4: 最近使用模板数量限制
   * 
   * *For any* 模板使用历史，快速模板面板显示的最近使用模板数量应该不超过 3 个。
   * 
   * **Feature: template-library-sidebar-optimization, Property 4: 最近使用模板数量限制**
   * **Validates: Requirements 3.1**
   */
  describe('Property 4: 最近使用模板数量限制', () => {
    it('最近使用列表长度不应超过 3', () => {
      fc.assert(
        fc.property(
          fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 1, maxLength: 20 }),
          (templateIds) => {
            localStorageMock.clear()
            
            const { addToRecent, getRecentTemplateIds, initPreferences, MAX_RECENT_COUNT } = useTemplatePreferences()
            initPreferences()
            
            // 添加多个模板
            templateIds.forEach(id => addToRecent(id))
            
            const recentIds = getRecentTemplateIds()
            
            return recentIds.length <= MAX_RECENT_COUNT
          }
        ),
        { numRuns: 50 }
      )
    })

    it('添加超过限制数量的模板后，最早的应该被移除', () => {
      localStorageMock.clear()
      
      const { addToRecent, getRecentTemplateIds, initPreferences, MAX_RECENT_COUNT } = useTemplatePreferences()
      initPreferences()
      
      // 添加 5 个模板
      const templateIds = ['t1', 't2', 't3', 't4', 't5']
      templateIds.forEach(id => addToRecent(id))
      
      const recentIds = getRecentTemplateIds()
      
      // 应该只保留最近的 3 个
      expect(recentIds.length).toBe(MAX_RECENT_COUNT)
      expect(recentIds[0]).toBe('t5') // 最新的在前
      expect(recentIds).not.toContain('t1') // 最早的被移除
      expect(recentIds).not.toContain('t2')
    })

    it('重复添加同一模板不应增加列表长度', () => {
      fc.assert(
        fc.property(
          fc.string({ minLength: 1, maxLength: 50 }),
          fc.integer({ min: 1, max: 10 }),
          (templateId, repeatCount) => {
            localStorageMock.clear()
            
            const { addToRecent, getRecentTemplateIds, initPreferences } = useTemplatePreferences()
            initPreferences()
            
            // 重复添加同一模板
            for (let i = 0; i < repeatCount; i++) {
              addToRecent(templateId)
            }
            
            const recentIds = getRecentTemplateIds()
            
            // 列表中应该只有一个该模板
            return recentIds.filter(id => id === templateId).length === 1
          }
        ),
        { numRuns: 50 }
      )
    })
  })

  /**
   * 额外测试：导入导出功能
   */
  describe('导入导出功能', () => {
    it('导出的偏好应该可以被正确导入', () => {
      fc.assert(
        fc.property(
          fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 0, maxLength: 3 }),
          fc.record({
            templates: fc.boolean(),
            help: fc.boolean(),
            history: fc.boolean()
          }),
          fc.boolean(),
          fc.constantFrom('all', '文章', '社交媒体'),
          (recentIds, panelStates, helpDocRead, lastCategory) => {
            localStorageMock.clear()
            
            const preferences = {
              recentTemplateIds: recentIds,
              panelStates,
              helpDocRead,
              lastCategory
            }
            
            const { importPreferences, exportPreferences, initPreferences } = useTemplatePreferences()
            initPreferences()
            importPreferences(preferences)
            
            const exported = exportPreferences()
            
            // 验证导出的数据与导入的一致
            return exported.helpDocRead === helpDocRead &&
                   exported.lastCategory === lastCategory &&
                   exported.panelStates.templates === panelStates.templates &&
                   exported.panelStates.help === panelStates.help &&
                   exported.panelStates.history === panelStates.history
          }
        ),
        { numRuns: 50 }
      )
    })
  })

  /**
   * 额外测试：清除功能
   */
  describe('清除功能', () => {
    it('清除所有偏好后应该恢复默认值', () => {
      localStorageMock.clear()
      
      const { 
        addToRecent, 
        markHelpDocAsRead, 
        setLastCategory,
        clearAllPreferences,
        exportPreferences,
        initPreferences,
        DEFAULT_PANEL_STATES
      } = useTemplatePreferences()
      
      initPreferences()
      
      // 设置一些值
      addToRecent('test-template')
      markHelpDocAsRead()
      setLastCategory('营销')
      
      // 清除所有
      clearAllPreferences()
      
      const exported = exportPreferences()
      
      expect(exported.recentTemplateIds).toHaveLength(0)
      expect(exported.helpDocRead).toBe(false)
      expect(exported.lastCategory).toBe('all')
      expect(exported.panelStates).toEqual(DEFAULT_PANEL_STATES)
    })
  })
})
