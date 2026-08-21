/**
 * AI 引用追踪 API 模块
 */
import { service } from '@/api/client'

// 引用追踪任务
export interface CitationTrack {
  id: number
  content_title: string
  content_url?: string
  platform: string
  platform_name: string
  citation_status: 'pending' | 'scanned' | 'cited' | 'not_cited' | 'error'
  citation_count: number
  citation_url?: string
  citation_snippet?: string
  citation_position?: number
  citation_relevance?: number
  first_cited_at?: string
  last_cited_at?: string
  last_scan_at?: string
  created_at: string
}

// 引用历史记录
export interface CitationHistory {
  id: number
  was_cited: boolean
  citation_url?: string
  citation_snippet?: string
  citation_position?: number
  citation_relevance?: number
  scanned_at: string
  search_query?: string
  error_message?: string
}

// 引用检测结果
export interface CitationResult {
  platform: string
  platform_name: string
  was_cited: boolean
  citation_url?: string
  citation_snippet?: string
  citation_position?: number
  citation_relevance?: number
  search_query?: string
  scanned_at: string
  error_message?: string
}

// 引用汇总
export interface CitationSummary {
  total_tracked: number
  platforms_cited: string[]
  total_citations: number
  citation_rate: number
}

// AI 平台配置
export interface AIPlatform {
  id: string
  name: string
  search_url: string
}

// 引用统计
export interface CitationStats {
  total_tracks: number
  cited_tracks: number
  citation_rate: number
  platform_stats: {
    platform: string
    platform_name: string
    total: number
    cited: number
    rate: number
  }[]
  recent_citations: {
    id: number
    content_title: string
    platform: string
    platform_name: string
    last_cited_at?: string
  }[]
}

// =============================================================================
// API 函数
// =============================================================================

/**
 * 引用检测 - 单平台或全平台
 */
export function checkCitation(data: {
  content: string
  title?: string
  platform?: string
  keywords?: string[]
}) {
  return service.post('/citation/check', data)
}

/**
 * 获取支持的 AI 平台列表
 */
export function getCitationPlatforms() {
  return service.get('/citation/platforms')
}

/**
 * 创建引用追踪任务
 */
export function createCitationTrack(data: {
  content_title: string
  content_url?: string
  content: string
  keywords: string[]
  platforms: string[]
}) {
  return service.post('/citation/track', data)
}

/**
 * 获取追踪任务列表
 */
export function getCitationTracks(params?: {
  page?: number
  page_size?: number
  status?: string
  platform?: string
}) {
  return service.get('/citation/tracks', { params })
}

/**
 * 获取追踪任务详情
 */
export function getCitationTrackDetail(trackId: number) {
  return service.get(`/citation/tracks/${trackId}`)
}

/**
 * 重新扫描追踪任务
 */
export function rescanCitationTrack(trackId: number) {
  return service.post(`/citation/tracks/${trackId}/rescan`)
}

/**
 * 删除追踪任务
 */
export function deleteCitationTrack(trackId: number) {
  return service.delete(`/citation/tracks/${trackId}`)
}

/**
 * 获取引用统计信息
 */
export function getCitationStats() {
  return service.get('/citation/stats')
}
