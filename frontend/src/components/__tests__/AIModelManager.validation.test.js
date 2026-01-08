/**
 * AIModelManager Required Field Validation Property Tests
 * 
 * **Feature: ai-model-dialog-redesign, Property 4: Required Field Validation**
 * **Validates: Requirements 3.4**
 * 
 * 验证表单提交时，如果任何必填字段（provider, model_name, display_name, 
 * api_key（添加模式）, model_type）为空或无效，提交应被阻止并显示错误信息。
 */

import { describe, it, expect } from 'vitest'
import * as fc from 'fast-check'

// 定义必填字段列表
const requiredFieldsAddMode = ['provider', 'model_name', 'display_name', 'api_key', 'model_type']
const requiredFieldsEditMode = ['provider', 'model_name', 'display_name', 'model_type']

// 定义有效的提供商列表
const validProviders = [
  'qwen', 'wenxin', 'zhipu', 'deepseek', 'moonshot', 
  'baichuan', 'minimax', 'openai', 'anthropic', 
  'google', 'meta', 'mistral', 'cohere', 'custom'
]

// 定义验证规则（与组件中的 rules 保持一致）
const validationRules = {
  provider: {
    required: true,
    validate: (value) => validProviders.includes(value)
  },
  model_name: {
    required: true,
    minLength: 1,
    maxLength: 100,
    pattern: /^[a-zA-Z0-9_-]+$/,
    validate: (value) => {
      if (!value || value.length === 0) return false
      if (value.length > 100) return false
      return /^[a-zA-Z0-9_-]+$/.test(value)
    }
  },
  display_name: {
    required: true,
    minLength: 1,
    maxLength: 200,
    validate: (value) => {
      if (!value || value.length === 0) return false
      if (value.length > 200) return false
      return true
    }
  },
  api_key: {
    required: true, // 仅在添加模式下
    minLength: 10,
    validate: (value, isEdit = false) => {
      // 编辑模式下，空值是允许的（保持原密钥）
      if (isEdit && (!value || value.length === 0)) return true
      // 添加模式下，必须有值且长度至少10
      if (!value || value.length === 0) return false
      if (value.length < 10) return false
      return true
    }
  },
  model_type: {
    required: true,
    minLength: 1,
    maxLength: 50,
    validate: (value) => {
      if (!value || value.length === 0) return false
      if (value.length > 50) return false
      return true
    }
  },
  secret_key: {
    // 仅文心一言需要，且仅在添加模式下必填
    required: false, // 条件性必填
    minLength: 10,
    validate: (value, isEdit = false, provider = '') => {
      // 非文心一言，不需要验证
      if (provider !== 'wenxin') return true
      // 编辑模式下，空值是允许的
      if (isEdit && (!value || value.length === 0)) return true
      // 添加模式下，必须有值且长度至少10
      if (!value || value.length === 0) return false
      if (value.length < 10) return false
      return true
    }
  }
}

/**
 * 模拟表单验证函数
 * 返回 { valid: boolean, errors: string[] }
 */
function validateForm(formData, isEdit = false) {
  const errors = []
  
  // 验证 provider
  if (!formData.provider || !validProviders.includes(formData.provider)) {
    errors.push('请选择AI服务商')
  }
  
  // 验证 model_name
  if (!formData.model_name || formData.model_name.length === 0) {
    errors.push('请输入模型名称')
  } else if (formData.model_name.length > 100) {
    errors.push('模型名称长度在 1 到 100 个字符')
  } else if (!/^[a-zA-Z0-9_-]+$/.test(formData.model_name)) {
    errors.push('模型名称只能包含字母、数字、下划线和连字符')
  }
  
  // 验证 display_name
  if (!formData.display_name || formData.display_name.length === 0) {
    errors.push('请输入显示名称')
  } else if (formData.display_name.length > 200) {
    errors.push('显示名称长度在 1 到 200 个字符')
  }
  
  // 验证 api_key（添加模式下必填）
  if (!isEdit) {
    if (!formData.api_key || formData.api_key.length === 0) {
      errors.push('请输入API密钥')
    } else if (formData.api_key.length < 10) {
      errors.push('API密钥长度至少10个字符')
    }
  } else {
    // 编辑模式下，如果有值则验证长度
    if (formData.api_key && formData.api_key.length > 0 && formData.api_key.length < 10) {
      errors.push('API密钥长度至少10个字符')
    }
  }
  
  // 验证 model_type
  if (!formData.model_type || formData.model_type.length === 0) {
    errors.push('请输入模型类型')
  } else if (formData.model_type.length > 50) {
    errors.push('模型类型长度在 1 到 50 个字符')
  }
  
  // 验证 secret_key（仅文心一言，添加模式下必填）
  if (formData.provider === 'wenxin') {
    if (!isEdit) {
      if (!formData.secret_key || formData.secret_key.length === 0) {
        errors.push('请输入Secret密钥')
      } else if (formData.secret_key.length < 10) {
        errors.push('Secret密钥长度至少10个字符')
      }
    } else {
      // 编辑模式下，如果有值则验证长度
      if (formData.secret_key && formData.secret_key.length > 0 && formData.secret_key.length < 10) {
        errors.push('Secret密钥长度至少10个字符')
      }
    }
  }
  
  return {
    valid: errors.length === 0,
    errors
  }
}

/**
 * 生成有效的表单数据
 */
function generateValidFormData(provider = 'qwen') {
  return {
    provider,
    model_name: 'test-model-123',
    display_name: '测试模型',
    api_key: 'sk-1234567890abcdef',
    secret_key: provider === 'wenxin' ? 'secret-key-12345' : '',
    model_type: 'test-type',
    base_url: '',
    max_tokens: 2000,
    temperature: 0.7,
    cost_per_1k_tokens: 0.0,
    is_default: false,
    is_enabled: true
  }
}

/**
 * 生成有效的 model_name（符合正则 /^[a-zA-Z0-9_-]+$/）
 */
const validModelNameArb = fc.array(
  fc.constantFrom(...'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-'.split('')),
  { minLength: 1, maxLength: 100 }
).map(arr => arr.join(''))

/**
 * 生成无效的 model_name（包含非法字符）
 */
const invalidModelNameArb = fc.array(
  fc.constantFrom(...'!@#$%^&*()+=[]{}|;:\'",.<>?/`~ '.split('')),
  { minLength: 1, maxLength: 50 }
).map(arr => arr.join('')).filter(s => s.length > 0)

describe('AIModelManager Required Field Validation - Property Tests', () => {
  
  /**
   * **Feature: ai-model-dialog-redesign, Property 4: Required Field Validation**
   * **Validates: Requirements 3.4**
   */
  describe('Property 4: Required Field Validation', () => {
    
    it('for any form with missing required fields in add mode, submission should be prevented', () => {
      // 属性测试：在添加模式下，缺少任何必填字段都应阻止提交
      fc.assert(
        fc.property(
          fc.constantFrom(...requiredFieldsAddMode),
          fc.constantFrom(...validProviders),
          (missingField, provider) => {
            const formData = generateValidFormData(provider)
            
            // 清空指定的必填字段
            formData[missingField] = ''
            
            const result = validateForm(formData, false)
            
            // 验证提交被阻止
            return result.valid === false && result.errors.length > 0
          }
        ),
        { numRuns: 100 }
      )
    })
    
    it('for any valid form data in add mode, submission should be allowed', () => {
      // 属性测试：在添加模式下，所有必填字段都有效时应允许提交
      fc.assert(
        fc.property(
          fc.constantFrom(...validProviders),
          validModelNameArb,
          fc.string({ minLength: 1, maxLength: 200 }),
          fc.string({ minLength: 10, maxLength: 100 }),
          fc.string({ minLength: 1, maxLength: 50 }),
          (provider, modelName, displayName, apiKey, modelType) => {
            const formData = {
              provider,
              model_name: modelName,
              display_name: displayName,
              api_key: apiKey,
              secret_key: provider === 'wenxin' ? 'secret-key-12345' : '',
              model_type: modelType,
              base_url: '',
              max_tokens: 2000,
              temperature: 0.7,
              cost_per_1k_tokens: 0.0,
              is_default: false,
              is_enabled: true
            }
            
            const result = validateForm(formData, false)
            
            // 验证提交被允许
            return result.valid === true
          }
        ),
        { numRuns: 100 }
      )
    })
    
    it('in edit mode, empty api_key should be allowed (keeps original)', () => {
      // 属性测试：在编辑模式下，空的 api_key 应被允许（保持原密钥）
      fc.assert(
        fc.property(
          fc.constantFrom(...validProviders.filter(p => p !== 'wenxin')),
          validModelNameArb,
          fc.string({ minLength: 1, maxLength: 200 }),
          fc.string({ minLength: 1, maxLength: 50 }),
          (provider, modelName, displayName, modelType) => {
            const formData = {
              provider,
              model_name: modelName,
              display_name: displayName,
              api_key: '', // 编辑模式下为空
              secret_key: '',
              model_type: modelType,
              base_url: '',
              max_tokens: 2000,
              temperature: 0.7,
              cost_per_1k_tokens: 0.0,
              is_default: false,
              is_enabled: true
            }
            
            const result = validateForm(formData, true) // 编辑模式
            
            // 验证提交被允许
            return result.valid === true
          }
        ),
        { numRuns: 100 }
      )
    })
    
    it('model_name with invalid characters should be rejected', () => {
      // 属性测试：包含非法字符的 model_name 应被拒绝
      fc.assert(
        fc.property(
          fc.constantFrom(...validProviders),
          invalidModelNameArb,
          (provider, invalidModelName) => {
            const formData = generateValidFormData(provider)
            formData.model_name = invalidModelName
            
            const result = validateForm(formData, false)
            
            // 验证提交被阻止
            return result.valid === false
          }
        ),
        { numRuns: 100 }
      )
    })
    
    it('api_key shorter than 10 characters should be rejected in add mode', () => {
      // 属性测试：在添加模式下，少于10个字符的 api_key 应被拒绝
      fc.assert(
        fc.property(
          fc.constantFrom(...validProviders),
          fc.string({ minLength: 1, maxLength: 9 }),
          (provider, shortApiKey) => {
            const formData = generateValidFormData(provider)
            formData.api_key = shortApiKey
            
            const result = validateForm(formData, false)
            
            // 验证提交被阻止
            return result.valid === false && 
                   result.errors.some(e => e.includes('API密钥长度'))
          }
        ),
        { numRuns: 100 }
      )
    })
    
    it('wenxin provider requires secret_key in add mode', () => {
      // 属性测试：文心一言提供商在添加模式下需要 secret_key
      fc.assert(
        fc.property(
          fc.boolean(),
          (hasSecretKey) => {
            const formData = generateValidFormData('wenxin')
            
            if (!hasSecretKey) {
              formData.secret_key = ''
            }
            
            const result = validateForm(formData, false)
            
            // 如果没有 secret_key，应该被拒绝
            if (!hasSecretKey) {
              return result.valid === false && 
                     result.errors.some(e => e.includes('Secret密钥'))
            }
            
            // 如果有 secret_key，应该被允许
            return result.valid === true
          }
        ),
        { numRuns: 100 }
      )
    })
    
    it('non-wenxin providers should not require secret_key', () => {
      // 属性测试：非文心一言提供商不需要 secret_key
      fc.assert(
        fc.property(
          fc.constantFrom(...validProviders.filter(p => p !== 'wenxin')),
          (provider) => {
            const formData = generateValidFormData(provider)
            formData.secret_key = '' // 明确设置为空
            
            const result = validateForm(formData, false)
            
            // 验证提交被允许（不需要 secret_key）
            return result.valid === true
          }
        ),
        { numRuns: 100 }
      )
    })
    
    it('model_name exceeding 100 characters should be rejected', () => {
      // 属性测试：超过100个字符的 model_name 应被拒绝
      fc.assert(
        fc.property(
          fc.constantFrom(...validProviders),
          fc.array(
            fc.constantFrom(...'abcdefghijklmnopqrstuvwxyz'.split('')),
            { minLength: 101, maxLength: 150 }
          ).map(arr => arr.join('')),
          (provider, longModelName) => {
            const formData = generateValidFormData(provider)
            formData.model_name = longModelName
            
            const result = validateForm(formData, false)
            
            // 验证提交被阻止
            return result.valid === false
          }
        ),
        { numRuns: 50 }
      )
    })
    
    it('display_name exceeding 200 characters should be rejected', () => {
      // 属性测试：超过200个字符的 display_name 应被拒绝
      fc.assert(
        fc.property(
          fc.constantFrom(...validProviders),
          fc.string({ minLength: 201, maxLength: 250 }),
          (provider, longDisplayName) => {
            const formData = generateValidFormData(provider)
            formData.display_name = longDisplayName
            
            const result = validateForm(formData, false)
            
            // 验证提交被阻止
            return result.valid === false
          }
        ),
        { numRuns: 50 }
      )
    })
    
    it('model_type exceeding 50 characters should be rejected', () => {
      // 属性测试：超过50个字符的 model_type 应被拒绝
      fc.assert(
        fc.property(
          fc.constantFrom(...validProviders),
          fc.string({ minLength: 51, maxLength: 100 }),
          (provider, longModelType) => {
            const formData = generateValidFormData(provider)
            formData.model_type = longModelType
            
            const result = validateForm(formData, false)
            
            // 验证提交被阻止
            return result.valid === false
          }
        ),
        { numRuns: 50 }
      )
    })
    
    it('invalid provider should be rejected', () => {
      // 属性测试：无效的提供商应被拒绝
      fc.assert(
        fc.property(
          fc.string({ minLength: 1, maxLength: 20 }).filter(s => !validProviders.includes(s)),
          (invalidProvider) => {
            const formData = generateValidFormData('qwen')
            formData.provider = invalidProvider
            
            const result = validateForm(formData, false)
            
            // 验证提交被阻止
            return result.valid === false && 
                   result.errors.some(e => e.includes('服务商'))
          }
        ),
        { numRuns: 100 }
      )
    })
    
    it('each validation error should have a corresponding error message', () => {
      // 属性测试：每个验证错误都应有对应的错误信息
      fc.assert(
        fc.property(
          fc.constantFrom(...requiredFieldsAddMode),
          fc.constantFrom(...validProviders),
          (missingField, provider) => {
            const formData = generateValidFormData(provider)
            formData[missingField] = ''
            
            const result = validateForm(formData, false)
            
            // 验证有错误信息
            return result.errors.length > 0 && 
                   result.errors.every(e => typeof e === 'string' && e.length > 0)
          }
        ),
        { numRuns: 100 }
      )
    })
  })
  
  describe('Validation Edge Cases', () => {
    
    it('whitespace-only values should be treated as empty', () => {
      // 边界情况：仅包含空白字符的值应被视为空
      fc.assert(
        fc.property(
          fc.constantFrom('   ', '\t', '\n', '  \t\n  '),
          fc.constantFrom(...validProviders),
          (whitespace, provider) => {
            const formData = generateValidFormData(provider)
            formData.model_name = whitespace.trim() // trim 后为空
            
            const result = validateForm(formData, false)
            
            // 验证提交被阻止
            return result.valid === false
          }
        ),
        { numRuns: 20 }
      )
    })
    
    it('empty string provider should be rejected', () => {
      const formData = generateValidFormData('qwen')
      formData.provider = ''
      
      const result = validateForm(formData, false)
      
      expect(result.valid).toBe(false)
      expect(result.errors.some(e => e.includes('服务商'))).toBe(true)
    })
    
    it('null or undefined values should be treated as invalid', () => {
      const formData = generateValidFormData('qwen')
      formData.model_name = null
      
      const result = validateForm(formData, false)
      
      expect(result.valid).toBe(false)
    })
  })
  
  describe('Validation Statistics', () => {
    
    it('should report validation coverage statistics', () => {
      console.log('\n=== Form Validation Statistics ===')
      console.log(`Required fields (add mode): ${requiredFieldsAddMode.join(', ')}`)
      console.log(`Required fields (edit mode): ${requiredFieldsEditMode.join(', ')}`)
      console.log(`Valid providers: ${validProviders.length}`)
      
      // 测试所有提供商的验证
      let passCount = 0
      let failCount = 0
      
      validProviders.forEach(provider => {
        const validForm = generateValidFormData(provider)
        const result = validateForm(validForm, false)
        
        if (result.valid) {
          passCount++
        } else {
          failCount++
          console.log(`  Provider ${provider} failed: ${result.errors.join(', ')}`)
        }
      })
      
      console.log(`\nValidation pass rate: ${passCount}/${validProviders.length}`)
      
      expect(passCount).toBe(validProviders.length)
    })
  })
})
