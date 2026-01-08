/**
 * 模板工具函数属性测试
 * 
 * 使用 fast-check 进行属性测试
 * 
 * @module utils/__tests__/templateUtils.properties.test
 */

import { describe, it, expect } from 'vitest'
import * as fc from 'fast-check'
import {
  filterTemplatesByCategory,
  searchTemplates,
  applyTemplateToForm,
  updateRecentTemplates,
  mergeTemplates,
  incrementUsageCount,
  isSystemTemplate,
  validateTemplateCompleteness
} from '../templateUtils'
import { SYSTEM_TEMPLATES } from '@/config/systemTemplates'

// 模板生成器
const templateArbitrary = fc.record({
  id: fc.string({ minLength: 1, maxLength: 50 }),
  name: fc.string({ minLength: 1, maxLength: 100 }),
  description: fc.string({ minLength: 0, maxLength: 500 }),
  type: fc.constantFrom('system', 'user'),
  contentType: fc.constantFrom('article', 'social', 'marketing', 'video', 'news', 'blog'),
  style: fc.constantFrom('professional', 'casual', 'creative', 'formal', 'humorous'),
  platform: fc.constantFrom('wechat', 'weibo', 'xiaohongshu', 'douyin', 'toutiao', 'zhihu'),
  category: fc.constantFrom('文章', '社交媒体', '营销', '视频', '新闻', '博客'),
  tags: fc.array(fc.string({ minLength: 1, maxLength: 20 }), { minLength: 0, maxLength: 5 }),
  usageCount: fc.nat({ max: 10000 }),
  rating: fc.float({ min: 0, max: 5 }),
  scenarios: fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 0, maxLength: 5 }),
  templateContent: fc.string({ minLength: 0, maxLength: 1000 })
})

const templatesArbitrary = fc.array(templateArbitrary, { minLength: 0, maxLength: 20 })

describe('templateUtils 属性测试', () => {
  /**
   * Property 2: 分类筛选正确性
   * 
   * *For any* 模板列表和分类筛选条件，筛选后的结果列表中的每个模板都应该属于所选分类。
   * 
   * **Feature: template-library-sidebar-optimization, Property 2: 分类筛选正确性**
   * **Validates: Requirements 1.4**
   */
  describe('Property 2: 分类筛选正确性', () => {
    it('筛选后的所有模板都应该属于所选分类', () => {
      fc.assert(
        fc.property(
          templatesArbitrary,
          fc.constantFrom('文章', '社交媒体', '营销', '视频', '新闻', '博客'),
          (templates, category) => {
            const filtered = filterTemplatesByCategory(templates, category)
            
            // 所有筛选结果都应该属于所选分类
            return filtered.every(template => template.category === category)
          }
        ),
        { numRuns: 100 }
      )
    })

    it('筛选 "all" 或空值应该返回全部模板', () => {
      fc.assert(
        fc.property(
          templatesArbitrary,
          fc.constantFrom('all', '', null, undefined),
          (templates, category) => {
            const filtered = filterTemplatesByCategory(templates, category)
            return filtered.length === templates.length
          }
        ),
        { numRuns: 100 }
      )
    })

    it('筛选结果数量不应超过原列表', () => {
      fc.assert(
        fc.property(
          templatesArbitrary,
          fc.string(),
          (templates, category) => {
            const filtered = filterTemplatesByCategory(templates, category)
            return filtered.length <= templates.length
          }
        ),
        { numRuns: 100 }
      )
    })
  })

  /**
   * Property 10: 搜索结果包含性
   * 
   * *For any* 搜索关键词，搜索结果应该同时包含匹配的系统模板和用户模板（如果存在匹配项）。
   * 
   * **Feature: template-library-sidebar-optimization, Property 10: 搜索结果包含性**
   * **Validates: Requirements 5.5**
   */
  describe('Property 10: 搜索结果包含性', () => {
    it('搜索结果应该包含名称匹配的模板', () => {
      fc.assert(
        fc.property(
          templatesArbitrary,
          (templates) => {
            if (templates.length === 0) return true
            
            // 随机选择一个模板的名称作为搜索词
            const randomTemplate = templates[Math.floor(Math.random() * templates.length)]
            if (!randomTemplate.name) return true
            
            const keyword = randomTemplate.name.substring(0, 3)
            const results = searchTemplates(templates, keyword)
            
            // 结果应该包含该模板
            return results.some(t => t.id === randomTemplate.id)
          }
        ),
        { numRuns: 100 }
      )
    })

    it('搜索结果应该同时包含系统模板和用户模板', () => {
      fc.assert(
        fc.property(
          fc.array(templateArbitrary.map(t => ({ ...t, type: 'user' })), { minLength: 1, maxLength: 10 }),
          fc.string({ minLength: 1, maxLength: 10 }),
          (userTemplates, keyword) => {
            // 合并系统模板和用户模板
            const allTemplates = mergeTemplates(userTemplates)
            const results = searchTemplates(allTemplates, keyword)
            
            // 如果有匹配的系统模板，结果中应该包含
            const matchingSystemTemplates = SYSTEM_TEMPLATES.filter(t => 
              t.name.toLowerCase().includes(keyword.toLowerCase()) ||
              t.description.toLowerCase().includes(keyword.toLowerCase())
            )
            
            if (matchingSystemTemplates.length > 0) {
              return matchingSystemTemplates.every(st => 
                results.some(r => r.id === st.id)
              )
            }
            
            return true
          }
        ),
        { numRuns: 100 }
      )
    })

    it('空搜索词应该返回全部模板', () => {
      fc.assert(
        fc.property(
          templatesArbitrary,
          fc.constantFrom('', '   ', null, undefined),
          (templates, keyword) => {
            const results = searchTemplates(templates, keyword)
            return results.length === templates.length
          }
        ),
        { numRuns: 100 }
      )
    })

    it('搜索结果数量不应超过原列表', () => {
      fc.assert(
        fc.property(
          templatesArbitrary,
          fc.string({ minLength: 0, maxLength: 50 }),
          (templates, keyword) => {
            const results = searchTemplates(templates, keyword)
            return results.length <= templates.length
          }
        ),
        { numRuns: 100 }
      )
    })
  })

  /**
   * Property 3: 模板应用数据一致性
   * 
   * *For any* 模板应用操作，应用后的表单数据应该包含模板定义的内容类型、写作风格和目标平台。
   * 
   * **Feature: template-library-sidebar-optimization, Property 3: 模板应用数据一致性**
   * **Validates: Requirements 1.5, 3.2**
   */
  describe('Property 3: 模板应用数据一致性', () => {
    it('应用后的表单应该包含模板的内容类型', () => {
      fc.assert(
        fc.property(
          templateArbitrary,
          fc.record({}),
          (template, formData) => {
            const result = applyTemplateToForm(template, formData)
            return result.contentType === template.contentType
          }
        ),
        { numRuns: 100 }
      )
    })

    it('应用后的表单应该包含模板的写作风格', () => {
      fc.assert(
        fc.property(
          templateArbitrary,
          fc.record({}),
          (template, formData) => {
            const result = applyTemplateToForm(template, formData)
            return result.writingStyle === template.style
          }
        ),
        { numRuns: 100 }
      )
    })

    it('应用后的表单应该包含模板的目标平台', () => {
      fc.assert(
        fc.property(
          templateArbitrary,
          fc.record({}),
          (template, formData) => {
            const result = applyTemplateToForm(template, formData)
            return result.targetPlatform === template.platform
          }
        ),
        { numRuns: 100 }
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
    it('最近使用列表长度不应超过限制', () => {
      fc.assert(
        fc.property(
          fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 0, maxLength: 20 }),
          fc.string({ minLength: 1, maxLength: 50 }),
          fc.integer({ min: 1, max: 10 }),
          (recentIds, newId, maxCount) => {
            const result = updateRecentTemplates(recentIds, newId, maxCount)
            return result.length <= maxCount
          }
        ),
        { numRuns: 100 }
      )
    })

    it('默认限制为 3 个', () => {
      fc.assert(
        fc.property(
          fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 0, maxLength: 20 }),
          fc.string({ minLength: 1, maxLength: 50 }),
          (recentIds, newId) => {
            const result = updateRecentTemplates(recentIds, newId)
            return result.length <= 3
          }
        ),
        { numRuns: 100 }
      )
    })
  })

  /**
   * Property 5: 使用历史更新正确性
   * 
   * *For any* 模板应用操作，应用后的最近使用列表应该包含该模板，且该模板应该在列表的第一位。
   * 
   * **Feature: template-library-sidebar-optimization, Property 5: 使用历史更新正确性**
   * **Validates: Requirements 3.4**
   */
  describe('Property 5: 使用历史更新正确性', () => {
    it('新使用的模板应该在列表第一位', () => {
      fc.assert(
        fc.property(
          fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 0, maxLength: 10 }),
          fc.string({ minLength: 1, maxLength: 50 }),
          (recentIds, newId) => {
            const result = updateRecentTemplates(recentIds, newId)
            return result[0] === newId
          }
        ),
        { numRuns: 100 }
      )
    })

    it('新使用的模板应该在列表中', () => {
      fc.assert(
        fc.property(
          fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 0, maxLength: 10 }),
          fc.string({ minLength: 1, maxLength: 50 }),
          (recentIds, newId) => {
            const result = updateRecentTemplates(recentIds, newId)
            return result.includes(newId)
          }
        ),
        { numRuns: 100 }
      )
    })

    it('重复使用的模板不应该重复出现', () => {
      fc.assert(
        fc.property(
          fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 0, maxLength: 10 }),
          fc.string({ minLength: 1, maxLength: 50 }),
          (recentIds, newId) => {
            const result = updateRecentTemplates(recentIds, newId)
            const uniqueIds = new Set(result)
            return uniqueIds.size === result.length
          }
        ),
        { numRuns: 100 }
      )
    })
  })

  /**
   * Property 7: 系统模板标识正确性
   * 
   * *For any* 系统模板，模板卡片应该显示"系统"标签，且 type 属性应该为 'system'。
   * 
   * **Feature: template-library-sidebar-optimization, Property 7: 系统模板标识正确性**
   * **Validates: Requirements 5.2**
   */
  describe('Property 7: 系统模板标识正确性', () => {
    it('所有系统预设模板的 type 应该为 system', () => {
      SYSTEM_TEMPLATES.forEach(template => {
        expect(template.type).toBe('system')
        expect(isSystemTemplate(template)).toBe(true)
      })
    })

    it('isSystemTemplate 应该正确识别系统模板', () => {
      fc.assert(
        fc.property(
          templateArbitrary,
          (template) => {
            const result = isSystemTemplate(template)
            return result === (template.type === 'system')
          }
        ),
        { numRuns: 100 }
      )
    })
  })

  /**
   * Property 8: 模板卡片内容完整性
   * 
   * *For any* 模板，渲染后的模板卡片应该包含模板名称、描述、分类和标签信息。
   * 
   * **Feature: template-library-sidebar-optimization, Property 8: 模板卡片内容完整性**
   * **Validates: Requirements 5.3**
   */
  describe('Property 8: 模板卡片内容完整性', () => {
    it('所有系统模板应该包含必需字段', () => {
      SYSTEM_TEMPLATES.forEach(template => {
        const { valid, missingFields } = validateTemplateCompleteness(template)
        expect(valid).toBe(true)
        expect(missingFields).toHaveLength(0)
      })
    })

    it('验证函数应该正确检测缺失字段', () => {
      fc.assert(
        fc.property(
          fc.record({
            id: fc.option(fc.string({ minLength: 1 }), { nil: undefined }),
            name: fc.option(fc.string({ minLength: 1 }), { nil: undefined }),
            description: fc.option(fc.string({ minLength: 1 }), { nil: undefined }),
            category: fc.option(fc.string({ minLength: 1 }), { nil: undefined })
          }),
          (template) => {
            const { valid, missingFields } = validateTemplateCompleteness(template)
            
            const expectedMissing = []
            if (!template.id) expectedMissing.push('id')
            if (!template.name) expectedMissing.push('name')
            if (!template.description) expectedMissing.push('description')
            if (!template.category) expectedMissing.push('category')
            
            return valid === (expectedMissing.length === 0) &&
                   missingFields.length === expectedMissing.length
          }
        ),
        { numRuns: 100 }
      )
    })
  })

  /**
   * Property 9: 使用次数统计正确性
   * 
   * *For any* 模板使用操作，使用后该模板的 usageCount 应该比使用前增加 1。
   * 
   * **Feature: template-library-sidebar-optimization, Property 9: 使用次数统计正确性**
   * **Validates: Requirements 5.4**
   */
  describe('Property 9: 使用次数统计正确性', () => {
    it('使用次数应该增加 1', () => {
      fc.assert(
        fc.property(
          templateArbitrary,
          (template) => {
            const originalCount = template.usageCount || 0
            const updated = incrementUsageCount(template)
            return updated.usageCount === originalCount + 1
          }
        ),
        { numRuns: 100 }
      )
    })

    it('其他属性应该保持不变', () => {
      fc.assert(
        fc.property(
          templateArbitrary,
          (template) => {
            const updated = incrementUsageCount(template)
            return updated.id === template.id &&
                   updated.name === template.name &&
                   updated.type === template.type
          }
        ),
        { numRuns: 100 }
      )
    })
  })

  /**
   * Property 1: 系统模板数量保证
   * 
   * *For any* 模板库初始化状态，系统预设模板的数量应该至少为 6 个。
   * 
   * **Feature: template-library-sidebar-optimization, Property 1: 系统模板数量保证**
   * **Validates: Requirements 1.1, 5.1**
   */
  describe('Property 1: 系统模板数量保证', () => {
    it('系统预设模板数量应该至少为 6 个', () => {
      expect(SYSTEM_TEMPLATES.length).toBeGreaterThanOrEqual(6)
    })

    it('合并后的模板列表应该包含所有系统模板', () => {
      fc.assert(
        fc.property(
          fc.array(templateArbitrary.map(t => ({ ...t, type: 'user' })), { minLength: 0, maxLength: 10 }),
          (userTemplates) => {
            const merged = mergeTemplates(userTemplates)
            return SYSTEM_TEMPLATES.every(st => 
              merged.some(m => m.id === st.id)
            )
          }
        ),
        { numRuns: 100 }
      )
    })
  })
})
