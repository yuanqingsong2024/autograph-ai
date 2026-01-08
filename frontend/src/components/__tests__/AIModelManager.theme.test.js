/**
 * AIModelManager Theme Consistency Property Tests
 * 
 * **Feature: ai-model-dialog-redesign, Property 2: Theme Color Consistency**
 * **Validates: Requirements 2.1, 2.2, 2.3, 2.4**
 * 
 * 验证 AIModelManager 组件中所有颜色值都使用 CSS 变量（var()），
 * 确保在浅色/暗色主题切换时颜色能正确适配。
 */

import { describe, it, expect, beforeEach } from 'vitest'
import * as fc from 'fast-check'
import { readFileSync } from 'fs'
import { resolve } from 'path'

// 读取 AIModelManager.vue 组件文件
const componentPath = resolve(__dirname, '../AIModelManager.vue')
const componentContent = readFileSync(componentPath, 'utf-8')

// 提取 <style> 标签内容
function extractStyleContent(vueFileContent) {
  const styleMatch = vueFileContent.match(/<style[^>]*>([\s\S]*?)<\/style>/i)
  return styleMatch ? styleMatch[1] : ''
}

// 解析 CSS 规则，提取所有颜色相关属性
function parseCSSColorProperties(cssContent) {
  const colorProperties = []
  
  // 匹配 CSS 规则块
  const ruleRegex = /([^{}]+)\{([^{}]+)\}/g
  let match
  
  while ((match = ruleRegex.exec(cssContent)) !== null) {
    const selector = match[1].trim()
    const declarations = match[2]
    
    // 颜色相关的 CSS 属性
    const colorPropertyNames = [
      'color',
      'background-color',
      'background',
      'border-color',
      'border',
      'border-top-color',
      'border-right-color',
      'border-bottom-color',
      'border-left-color',
      'border-top',
      'border-right',
      'border-bottom',
      'border-left',
      'outline-color',
      'box-shadow',
      'text-shadow',
      'fill',
      'stroke'
    ]
    
    // 匹配每个声明
    const declarationRegex = /([a-z-]+)\s*:\s*([^;]+)/gi
    let declMatch
    
    while ((declMatch = declarationRegex.exec(declarations)) !== null) {
      const property = declMatch[1].trim().toLowerCase()
      const value = declMatch[2].trim()
      
      // 检查是否是颜色相关属性
      if (colorPropertyNames.some(p => property === p || property.startsWith(p + '-'))) {
        colorProperties.push({
          selector,
          property,
          value
        })
      }
    }
  }
  
  return colorProperties
}

// 检查颜色值是否使用 CSS 变量
function usesThemeVariable(value) {
  // 允许的模式：
  // 1. var(--xxx) - CSS 变量
  // 2. transparent - 透明色
  // 3. inherit - 继承
  // 4. currentColor - 当前颜色
  // 5. none - 无
  // 6. initial - 初始值
  // 7. unset - 未设置
  // 8. 纯数字（如 0, 1px solid 等不含颜色的值）
  // 9. 黑色阴影 rgba(0, 0, 0, x) - 在浅色和暗色主题下都能正常工作
  
  const allowedPatterns = [
    /var\s*\(/i,                    // CSS 变量
    /^transparent$/i,               // 透明
    /^inherit$/i,                   // 继承
    /^currentColor$/i,              // 当前颜色
    /^none$/i,                      // 无
    /^initial$/i,                   // 初始值
    /^unset$/i,                     // 未设置
    /^0$/,                          // 纯 0
    /^\d+px$/,                      // 纯像素值（如边框宽度）
    /^\d+px\s+\d+px/,               // 多个像素值（如 box-shadow 偏移）
    /rgba\s*\(\s*0\s*,\s*0\s*,\s*0\s*,/i,  // 黑色阴影 rgba(0, 0, 0, x) - 主题无关
  ]
  
  // 如果值包含 var()，认为是使用了主题变量
  if (/var\s*\(/i.test(value)) {
    return true
  }
  
  // 检查是否是允许的非颜色值
  for (const pattern of allowedPatterns) {
    if (pattern.test(value)) {
      return true
    }
  }
  
  // 检查是否包含硬编码颜色
  const hardcodedColorPatterns = [
    /#[0-9a-fA-F]{3,8}\b/,          // 十六进制颜色
    /rgb\s*\(/i,                     // RGB 颜色
    /rgba\s*\(/i,                    // RGBA 颜色
    /hsl\s*\(/i,                     // HSL 颜色
    /hsla\s*\(/i,                    // HSLA 颜色
    /\b(red|blue|green|yellow|orange|purple|pink|white|black|gray|grey)\b/i  // 命名颜色
  ]
  
  for (const pattern of hardcodedColorPatterns) {
    if (pattern.test(value)) {
      // 如果同时包含 var()，仍然认为是合规的（可能是 fallback）
      if (/var\s*\(/i.test(value)) {
        return true
      }
      return false
    }
  }
  
  // 其他情况（如纯数字、关键字等）认为是合规的
  return true
}

// 获取所有不合规的颜色属性
function getNonCompliantColorProperties(colorProperties) {
  return colorProperties.filter(prop => !usesThemeVariable(prop.value))
}

describe('AIModelManager Theme Consistency - Property Tests', () => {
  let styleContent
  let colorProperties
  
  beforeEach(() => {
    styleContent = extractStyleContent(componentContent)
    colorProperties = parseCSSColorProperties(styleContent)
  })
  
  /**
   * **Feature: ai-model-dialog-redesign, Property 2: Theme Color Consistency**
   * **Validates: Requirements 2.1, 2.2, 2.3, 2.4**
   * 
   * 对于任何在弹窗组件中使用的颜色值，该值应使用 CSS 自定义属性（var()）
   * 引用主题变量，确保在浅色和暗色主题之间切换时颜色能正确适配。
   */
  describe('Property 2: Theme Color Consistency', () => {
    
    it('all color properties should use CSS variables (var()) for theme adaptation', () => {
      const nonCompliant = getNonCompliantColorProperties(colorProperties)
      
      // 如果有不合规的属性，输出详细信息
      if (nonCompliant.length > 0) {
        console.log('Non-compliant color properties found:')
        nonCompliant.forEach(prop => {
          console.log(`  Selector: ${prop.selector}`)
          console.log(`  Property: ${prop.property}`)
          console.log(`  Value: ${prop.value}`)
          console.log('---')
        })
      }
      
      expect(nonCompliant).toHaveLength(0)
    })
    
    it('property test: for any color property, it should use var() or allowed values', () => {
      // 使用 fast-check 对所有颜色属性进行属性测试
      fc.assert(
        fc.property(
          fc.constantFrom(...colorProperties),
          (colorProp) => {
            const isCompliant = usesThemeVariable(colorProp.value)
            
            if (!isCompliant) {
              // 提供详细的失败信息
              console.log(`Non-compliant: ${colorProp.selector} { ${colorProp.property}: ${colorProp.value} }`)
            }
            
            return isCompliant
          }
        ),
        { numRuns: colorProperties.length > 0 ? colorProperties.length : 1 }
      )
    })
    
    it('dialog background colors should use theme variables', () => {
      // 专门检查弹窗相关的背景色
      const dialogBackgroundProps = colorProperties.filter(prop => 
        (prop.selector.includes('dialog') || prop.selector.includes('model-form')) &&
        (prop.property === 'background-color' || prop.property === 'background')
      )
      
      fc.assert(
        fc.property(
          fc.constantFrom(...(dialogBackgroundProps.length > 0 ? dialogBackgroundProps : [{ selector: 'none', property: 'none', value: 'var(--test)' }])),
          (prop) => {
            if (prop.selector === 'none') return true
            return usesThemeVariable(prop.value)
          }
        ),
        { numRuns: dialogBackgroundProps.length > 0 ? dialogBackgroundProps.length : 1 }
      )
    })
    
    it('form section backgrounds should use theme variables', () => {
      // 专门检查表单分组的背景色
      const sectionBackgroundProps = colorProperties.filter(prop => 
        prop.selector.includes('section') &&
        (prop.property === 'background-color' || prop.property === 'background')
      )
      
      fc.assert(
        fc.property(
          fc.constantFrom(...(sectionBackgroundProps.length > 0 ? sectionBackgroundProps : [{ selector: 'none', property: 'none', value: 'var(--test)' }])),
          (prop) => {
            if (prop.selector === 'none') return true
            return usesThemeVariable(prop.value)
          }
        ),
        { numRuns: sectionBackgroundProps.length > 0 ? sectionBackgroundProps.length : 1 }
      )
    })
    
    it('border colors should use theme variables', () => {
      // 专门检查边框颜色
      const borderColorProps = colorProperties.filter(prop => 
        prop.property.includes('border')
      )
      
      fc.assert(
        fc.property(
          fc.constantFrom(...(borderColorProps.length > 0 ? borderColorProps : [{ selector: 'none', property: 'none', value: 'var(--test)' }])),
          (prop) => {
            if (prop.selector === 'none') return true
            return usesThemeVariable(prop.value)
          }
        ),
        { numRuns: borderColorProps.length > 0 ? borderColorProps.length : 1 }
      )
    })
    
    it('text colors should use theme variables', () => {
      // 专门检查文本颜色
      const textColorProps = colorProperties.filter(prop => 
        prop.property === 'color'
      )
      
      fc.assert(
        fc.property(
          fc.constantFrom(...(textColorProps.length > 0 ? textColorProps : [{ selector: 'none', property: 'none', value: 'var(--test)' }])),
          (prop) => {
            if (prop.selector === 'none') return true
            return usesThemeVariable(prop.value)
          }
        ),
        { numRuns: textColorProps.length > 0 ? textColorProps.length : 1 }
      )
    })
    
    it('should have color properties defined (sanity check)', () => {
      // 确保我们确实解析到了颜色属性
      expect(colorProperties.length).toBeGreaterThan(0)
    })
    
    it('should have dialog-related styles (sanity check)', () => {
      // 确保弹窗相关样式存在
      const dialogStyles = colorProperties.filter(prop => 
        prop.selector.includes('dialog') || 
        prop.selector.includes('model-form') ||
        prop.selector.includes('form-section')
      )
      expect(dialogStyles.length).toBeGreaterThan(0)
    })
  })
  
  describe('Theme Variable Coverage Statistics', () => {
    it('should report theme variable usage statistics', () => {
      const compliant = colorProperties.filter(prop => usesThemeVariable(prop.value))
      const nonCompliant = getNonCompliantColorProperties(colorProperties)
      
      const total = colorProperties.length
      const compliantCount = compliant.length
      const percentage = total > 0 ? ((compliantCount / total) * 100).toFixed(2) : 100
      
      console.log('\n=== Theme Variable Usage Statistics ===')
      console.log(`Total color properties: ${total}`)
      console.log(`Using theme variables: ${compliantCount}`)
      console.log(`Hardcoded colors: ${nonCompliant.length}`)
      console.log(`Compliance rate: ${percentage}%`)
      
      if (nonCompliant.length > 0) {
        console.log('\nNon-compliant properties:')
        nonCompliant.forEach(prop => {
          console.log(`  - ${prop.selector}: ${prop.property} = ${prop.value}`)
        })
      }
      
      // 期望 100% 合规
      expect(percentage).toBe('100.00')
    })
  })
})
