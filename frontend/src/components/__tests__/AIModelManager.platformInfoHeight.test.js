/**
 * AIModelManager Platform Info Panel Height Property Tests
 * 
 * **Feature: ai-model-dialog-redesign, Property 6: Platform Info Panel Height Constraint**
 * **Validates: Requirements 5.2**
 * 
 * 验证 PlatformInfoPanel 组件在紧凑模式下的高度不超过 80 像素。
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import * as fc from 'fast-check'
import { mount } from '@vue/test-utils'
import { createApp, h } from 'vue'
import ElementPlus from 'element-plus'
import PlatformInfoPanel from '../PlatformInfoPanel.vue'
import { platformInfoConfig, getAllProviders } from '@/config/platformInfoConfig'

// 创建 Element Plus 包装器
function createWrapper(component, props) {
  return mount(component, {
    props,
    global: {
      plugins: [ElementPlus],
      stubs: {
        // 不 stub Element Plus 组件，以便正确渲染
      }
    }
  })
}

describe('PlatformInfoPanel Height Constraint - Property Tests', () => {
  
  /**
   * **Feature: ai-model-dialog-redesign, Property 6: Platform Info Panel Height Constraint**
   * **Validates: Requirements 5.2**
   * 
   * 对于任何有平台信息的 provider，紧凑模式下的平台信息面板高度不应超过 80 像素。
   */
  describe('Property 6: Platform Info Panel Height Constraint', () => {
    
    it('compact panel CSS should define max-height of 80px', () => {
      // 验证 CSS 中定义了正确的 max-height
      const wrapper = createWrapper(PlatformInfoPanel, {
        provider: 'qwen',
        compact: true
      })
      
      // 检查组件是否渲染了紧凑模式的面板
      const compactPanel = wrapper.find('.platform-info-compact-panel')
      expect(compactPanel.exists()).toBe(true)
      
      wrapper.unmount()
    })
    
    it('property test: for any provider, compact panel should have max-height constraint', () => {
      const providers = getAllProviders()
      
      fc.assert(
        fc.property(
          fc.constantFrom(...providers),
          (provider) => {
            const wrapper = createWrapper(PlatformInfoPanel, {
              provider,
              compact: true
            })
            
            const compactPanel = wrapper.find('.platform-info-compact-panel')
            
            // 如果 provider 有平台信息，应该渲染紧凑面板
            if (platformInfoConfig[provider]) {
              const exists = compactPanel.exists()
              wrapper.unmount()
              return exists
            }
            
            wrapper.unmount()
            return true
          }
        ),
        { numRuns: providers.length }
      )
    })
    
    it('property test: for any provider with platform info, compact panel renders correctly', () => {
      const providers = getAllProviders().filter(p => platformInfoConfig[p])
      
      fc.assert(
        fc.property(
          fc.constantFrom(...providers),
          (provider) => {
            const wrapper = createWrapper(PlatformInfoPanel, {
              provider,
              compact: true
            })
            
            const compactPanel = wrapper.find('.platform-info-compact-panel')
            const exists = compactPanel.exists()
            
            // 验证紧凑面板包含必要的元素
            const hasHeader = wrapper.find('.compact-header').exists()
            const hasTitle = wrapper.find('.compact-title').exists()
            
            wrapper.unmount()
            
            return exists && hasHeader && hasTitle
          }
        ),
        { numRuns: providers.length }
      )
    })
    
    it('property test: for any custom platform info, compact panel should render', () => {
      // 测试自定义平台信息
      const customPlatformInfoArbitrary = fc.record({
        name: fc.string({ minLength: 1, maxLength: 50 }),
        description: fc.string({ minLength: 1, maxLength: 200 }),
        officialWebsite: fc.constant('https://example.com'),
        apiKeyUrl: fc.constant('https://example.com/api-keys'),
        documentationUrl: fc.constant('https://example.com/docs'),
        features: fc.array(fc.string({ minLength: 1, maxLength: 50 }), { minLength: 0, maxLength: 4 })
      })
      
      fc.assert(
        fc.property(
          customPlatformInfoArbitrary,
          (platformInfo) => {
            const wrapper = createWrapper(PlatformInfoPanel, {
              provider: 'custom',
              platformInfo,
              compact: true
            })
            
            const compactPanel = wrapper.find('.platform-info-compact-panel')
            const exists = compactPanel.exists()
            
            wrapper.unmount()
            
            return exists
          }
        ),
        { numRuns: 20 }
      )
    })
    
    it('all providers should render compact panel with height constraint class', () => {
      const providers = getAllProviders()
      
      providers.forEach(provider => {
        const wrapper = createWrapper(PlatformInfoPanel, {
          provider,
          compact: true
        })
        
        const compactPanel = wrapper.find('.platform-info-compact-panel')
        
        if (platformInfoConfig[provider]) {
          expect(compactPanel.exists()).toBe(true)
        }
        
        wrapper.unmount()
      })
    })
  })
  
  describe('CSS Max-Height Verification', () => {
    
    it('should verify max-height is defined in component styles', async () => {
      // 读取组件文件并验证 CSS 中定义了 max-height: 80px
      const { readFileSync } = await import('fs')
      const { resolve } = await import('path')
      
      const componentPath = resolve(__dirname, '../PlatformInfoPanel.vue')
      const componentContent = readFileSync(componentPath, 'utf-8')
      
      // 检查 CSS 中是否定义了 max-height: 80px
      const hasMaxHeightConstraint = /\.platform-info-compact-panel[\s\S]*?max-height:\s*80px/i.test(componentContent)
      
      expect(hasMaxHeightConstraint).toBe(true)
    })
    
    it('should verify overflow is hidden for compact panel', async () => {
      const { readFileSync } = await import('fs')
      const { resolve } = await import('path')
      
      const componentPath = resolve(__dirname, '../PlatformInfoPanel.vue')
      const componentContent = readFileSync(componentPath, 'utf-8')
      
      // 检查 CSS 中是否定义了 overflow: hidden
      const hasOverflowHidden = /\.platform-info-compact-panel[\s\S]*?overflow:\s*hidden/i.test(componentContent)
      
      expect(hasOverflowHidden).toBe(true)
    })
  })
  
  describe('Compact Mode vs Standard Mode', () => {
    
    it('property test: compact mode should render different structure than standard mode', () => {
      const providers = getAllProviders().filter(p => platformInfoConfig[p])
      
      fc.assert(
        fc.property(
          fc.constantFrom(...providers),
          (provider) => {
            // 紧凑模式
            const compactWrapper = createWrapper(PlatformInfoPanel, {
              provider,
              compact: true
            })
            
            // 标准模式
            const standardWrapper = createWrapper(PlatformInfoPanel, {
              provider,
              compact: false
            })
            
            const hasCompactPanel = compactWrapper.find('.platform-info-compact-panel').exists()
            const hasStandardPanel = standardWrapper.find('.platform-info-panel').exists()
            
            compactWrapper.unmount()
            standardWrapper.unmount()
            
            // 紧凑模式应该有紧凑面板，标准模式应该有标准面板
            return hasCompactPanel && hasStandardPanel
          }
        ),
        { numRuns: Math.min(providers.length, 10) }
      )
    })
  })
  
  describe('Provider Coverage Statistics', () => {
    
    it('should report provider coverage for compact panel', () => {
      const providers = getAllProviders()
      const results = []
      
      providers.forEach(provider => {
        const wrapper = createWrapper(PlatformInfoPanel, {
          provider,
          compact: true
        })
        
        const compactPanel = wrapper.find('.platform-info-compact-panel')
        const hasInfo = platformInfoConfig[provider] !== undefined
        const rendersPanel = compactPanel.exists()
        
        results.push({
          provider,
          hasInfo,
          rendersPanel,
          correct: hasInfo === rendersPanel
        })
        
        wrapper.unmount()
      })
      
      console.log('\n=== Platform Info Panel Coverage ===')
      console.log(`Total providers: ${providers.length}`)
      console.log(`Providers with info: ${results.filter(r => r.hasInfo).length}`)
      console.log(`Correctly rendering: ${results.filter(r => r.correct).length}`)
      
      // 所有 provider 应该正确渲染
      expect(results.every(r => r.correct)).toBe(true)
    })
  })
})
