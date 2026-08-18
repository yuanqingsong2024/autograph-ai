/**
 * AI 搜索模拟 API 模块
 */
import { service } from '@/api/client'

// AI 搜索平台配置
export interface AISearchPlatform {
  id: string
  name: string
  icon: string
  region: string
  features: string[]
  max_response_length: number
}

// AI 响应模拟结果
export interface AIResponseResult {
  platform: string
  platform_name: string
  content_in_response: boolean
  relevance_score: number
  mentioned_entities: string[]
  quoted_texts: string[]
  response_excerpt: string
  citation_probability: number
}

// SERP 模拟结果
export interface SERPResult {
  platform: string
  platform_name: string
  position: number
  click_probability: number
  impression_probability: number
  content_preview: string
  snippet: string
  meta_description: string
  title_tag: string
  url_display: string
  rich_snippet?: {
    rating: number
    votes: number
  }
}

// =============================================================================
// API 函数
// =============================================================================

/**
 * 获取支持的 AI 搜索平台列表
 */
export function getAISearchPlatforms() {
  return service.get('/ai-search/platforms')
}

/**
 * 模拟 AI 搜索响应
 */
export function simulateAISearch(data: {
  content: string
  title?: string
  query?: string
  platform?: string
}) {
  return service.post('/ai-search/simulate', data)
}

/**
 * 模拟 SERP 展示效果
 */
export function simulateSERP(data: {
  content: string
  title?: string
  url?: string
  keyword?: string
}) {
  return service.post('/ai-search/serp', data)
}

/**
 * 对比多平台模拟效果
 */
export function compareAISearchPlatforms(params: {
  content: string
  title?: string
  query?: string
  platforms?: string[]
}) {
  return service.post('/ai-search/compare', null, { params })
}
