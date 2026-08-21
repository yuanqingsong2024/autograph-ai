/**
 * SEO API 配置管理
 * 提供 SEO 相关 API 的配置状态和设置功能
 */

import { service } from '../client'

// =============================================================================
// 类型定义
// =============================================================================

export interface ApiConfig {
  provider: string
  name: string
  description: string
  api_key_set: boolean
  is_enabled: boolean
  monthly_quota: number | null
  monthly_used: number | null
  quota_remaining: number | null
}

export interface ApiStatus {
  success: boolean
  status: 'healthy' | 'error' | 'not_configured'
  message?: string
  provider?: string
  name?: string
  api_key_set?: boolean
  is_enabled?: boolean
  quota?: {
    monthly: number | null
    used: number | null
    remaining: number | null
  }
}

export interface SetupGuide {
  provider: string
  name: string
  website: string
  description: string
  pricing: string
  free_tier: string
  is_configured: boolean
  steps: Array<{
    step: number
    action: string
    url?: string
    code?: string
  }>
}

export interface ProviderList {
  id: string
  name: string
  description: string
  configured: boolean
  enabled: boolean
}

export interface ProviderListResponse {
  providers: ProviderList[]
  total: number
  configured_count: number
}

// =============================================================================
// API 函数
// =============================================================================

/**
 * 获取所有 SEO API 配置状态
 */
export function getAllApiConfigs() {
  return service.get('/seo/apis/')
}

/**
 * 获取指定 API 提供商的配置
 * @param provider 提供商 ID (dataforseo/serpapi/jina/juhe/dify)
 */
export function getApiConfig(provider: string) {
  return service.get(`/seo/apis/${provider}`)
}

/**
 * 检查 API 状态
 * @param provider 提供商 ID
 */
export function checkApiStatus(provider: string) {
  return service.get(`/seo/apis/${provider}/status`)
}

/**
 * 获取 API 配置指南
 * @param provider 提供商 ID
 */
export function getSetupGuide(provider: string) {
  return service.get(`/seo/apis/${provider}/setup-guide`)
}

/**
 * 获取支持的 API 提供商列表
 */
export function getProviderList() {
  return service.get('/seo/apis/providers/list')
}

/**
 * 获取提供商详细信息映射
 */
export const PROVIDER_INFO: Record<string, {
  name: string
  description: string
  icon: string
  color: string
  website: string
  features: string[]
}> = {
  dataforseo: {
    name: 'DataForSEO',
    description: '专业的 SERP API，支持 Google、Bing、Baidu 等',
    icon: '🔍',
    color: '#4F46E5',
    website: 'https://dataforseo.com',
    features: [
      '支持 70+ 搜索引擎',
      '实时排名数据',
      'SERP 功能分析',
      '关键词研究'
    ]
  },
  serpapi: {
    name: 'SerpAPI',
    description: '简单易用的搜索结果 API',
    icon: '🌐',
    color: '#10B981',
    website: 'https://serpapi.com',
    features: [
      '支持 Google、Baidu 等',
      '易于集成',
      '丰富的 SERP 数据',
      '免费额度'
    ]
  },
  jina: {
    name: 'Jina Reader',
    description: 'AI 驱动的网页内容提取',
    icon: '📖',
    color: '#F59E0B',
    website: 'https://jina.ai/reader',
    features: [
      '智能内容提取',
      'Markdown 格式输出',
      '高准确性',
      '免费额度充足'
    ]
  },
  juhe: {
    name: '聚合数据',
    description: '国内数据 API（热搜、榜单等）',
    icon: '📊',
    color: '#EF4444',
    website: 'https://www.juhe.cn',
    features: [
      '微博热搜',
      '知乎热榜',
      '百度热搜',
      '抖音热点'
    ]
  },
  dify: {
    name: 'Dify AI',
    description: 'AI 应用开发平台',
    icon: '🤖',
    color: '#8B5CF6',
    website: 'https://dify.ai',
    features: [
      'AI 智能体',
      '内容优化',
      '多模型支持',
      '可自部署'
    ]
  }
}

export default {
  getAllApiConfigs,
  getApiConfig,
  checkApiStatus,
  getSetupGuide,
  getProviderList,
  PROVIDER_INFO
}
