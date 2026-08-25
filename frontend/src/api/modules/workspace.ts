/**
 * 工作台 API 模块
 */
import request from '@/utils/request'

export interface AuditRequest {
  content: string
  mode?: 'strict' | 'standard' | 'lenient'
  brand_id?: number
  forbidden_words?: string[]
}

export interface AuditIssue {
  id: number
  type: string
  priority: string
  message: string
  position?: number
  suggestion?: string
}

export interface AuditResult {
  mode: string
  score: number
  issues: AuditIssue[]
  keywords: string[]
  statistics: {
    ai_style_score?: number
    sensitive_word_count?: number
    readability?: {
      char_count?: number
      word_count?: number
      sentence_count?: number
    }
  }
}

export interface AdaptationResult {
  adapted: Record<string, string>
  fingerprints: Record<string, string>
}

export interface ProcessResult {
  audit: AuditResult
  adapted?: Record<string, string>
}

/**
 * 获取审核模式列表
 */
export function getAuditModes() {
  return request.get<{
    modes: { value: string; label: string; description: string }[]
  }>('/workspace/audit-modes')
}

/**
 * 获取支持的平台列表
 */
export function getPlatforms() {
  return request.get<{
    platforms: { value: string; label: string; max_length: number; emoji_allowed: boolean }[]
  }>('/workspace/platforms')
}

/**
 * 审核内容
 */
export function auditContent(data: AuditRequest) {
  return request.post<AuditResult>('/workspace/audit', data)
}

/**
 * 适配内容到多个平台
 */
export function adaptContent(data: {
  content: string
  platforms: string[]
  brand_id?: number
}) {
  return request.post<AdaptationResult>('/workspace/adapt', data)
}

/**
 * 一键处理：审核 + 适配
 */
export function processContent(data: {
  content: string
  title?: string
  brand_id?: number
  platforms: string[]
  audit_mode?: 'strict' | 'standard' | 'lenient'
  forbidden_words?: string[]
}) {
  return request.post<ProcessResult>('/workspace/process', data)
}
