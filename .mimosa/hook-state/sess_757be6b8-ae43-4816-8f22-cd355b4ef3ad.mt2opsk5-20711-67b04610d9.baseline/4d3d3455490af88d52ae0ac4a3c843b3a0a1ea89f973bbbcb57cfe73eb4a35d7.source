/**
 * 技术 SEO 审计 API 模块
 */
import { service } from '@/api/client'

// 分析结果类型
export interface TechnicalIssue {
  type: string
  category: string
  severity: 'critical' | 'warning' | 'info'
  message: string
  element?: string
  recommendation: string
}

export interface MetaTagsResult {
  title: {
    found: boolean
    value: string
    length: number
    issues: string[]
  }
  description: {
    found: boolean
    value: string
    length: number
    issues: string[]
  }
  viewport: {
    found: boolean
    issues: string[]
  }
  charset: {
    found: boolean
    value: string
  }
}

export interface OpenGraphResult {
  'og:title': { found: boolean; value: string }
  'og:description': { found: boolean; value: string }
  'og:image': { found: boolean; value: string }
  'og:url': { found: boolean; value: string }
  'og:type': { found: boolean; value: string }
  coverage: number
  missing: string[]
  // 索引签名支持动态访问
  [key: string]: { found?: boolean; value?: string } | number | string[] | undefined
}

export interface TwitterCardsResult {
  'twitter:card': { found: boolean; value: string }
  'twitter:title': { found: boolean; value: string }
  'twitter:description': { found: boolean; value: string }
  'twitter:image': { found: boolean; value: string }
  coverage: number
  missing: string[]
  // 索引签名支持动态访问
  [key: string]: { found?: boolean; value?: string } | number | string[] | undefined
}

export interface StructuredDataResult {
  found: boolean
  types: string[]
  count: number
  valid: boolean
  issues: string[]
}

export interface MobileFriendlyResult {
  viewport_configured: boolean
  viewport_found?: boolean  // viewport_configured 的别名，保持兼容
  has_touch_friendly: boolean
  font_readable: boolean
  no_horizontal_scroll: boolean
  responsive_images: boolean
  score: number
  issues: string[]
}

export interface PageSpeedHints {
  resource_count: number
  large_images: string[]
  render_blocking_css: boolean
  render_blocking_js: boolean
  score: number
  recommendations: string[]
}

export interface TechnicalSEOResult {
  url: string
  checked_at: string
  score: number
  grade: string
  meta_tags: MetaTagsResult
  open_graph: OpenGraphResult
  twitter_cards: TwitterCardsResult
  structured_data: StructuredDataResult
  mobile_friendly: MobileFriendlyResult
  page_speed_hints: PageSpeedHints
  canonical: { found: boolean; value?: string }
  robots: { found: boolean; content?: string }
  hreflang: { found: boolean; languages: string[] }
  issues: TechnicalIssue[]
}

// 批量分析请求
export interface BatchAnalyzeRequest {
  urls: string[]
  concurrency?: number
}

// 批量分析结果
export interface BatchAnalyzeResponse {
  total: number
  success: number
  failed: number
  results: TechnicalSEOResult[]
  summary: {
    avg_score: number
    avg_grade: string
    common_issues: { type: string; count: number }[]
  }
}

// 单个 URL 分析
export function analyzeUrl(url: string) {
  return service.post('/api/v1/technical-seo/analyze', { url })
}

// 批量分析
export function analyzeBatch(params: BatchAnalyzeRequest) {
  return service.post('/api/v1/technical-seo/batch-analyze', params)
}

// 获取技术 SEO 健康度概览
export function getHealthOverview(urls: string[]) {
  return service.post('/api/v1/technical-seo/health-overview', { urls })
}

// 获取检测项说明
export function getCheckItems() {
  return service.get('/api/v1/technical-seo/check-items')
}

// 导出报告
export function exportReport(urls: string[], format: 'json' | 'csv' = 'json') {
  return service.post(`/api/v1/technical-seo/export`, { urls, format }, {
    responseType: 'blob'
  })
}
