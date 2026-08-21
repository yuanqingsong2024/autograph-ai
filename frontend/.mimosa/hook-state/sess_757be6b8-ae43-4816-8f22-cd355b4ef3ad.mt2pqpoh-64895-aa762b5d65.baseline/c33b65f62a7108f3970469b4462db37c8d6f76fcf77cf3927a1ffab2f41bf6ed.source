/**
 * 排名追踪 API 模块
 * 
 * 提供关键词排名追踪相关的 API 调用。
 */
import { request, service } from '../client'

// Types
export interface RankTrackingConfig {
  id: number
  name?: string
  domain: string
  location_code?: string
  location_name?: string
  language_code: string
  devices: 'desktop' | 'mobile' | 'both'
  serp_depth: number
  schedule_interval: 'daily' | 'weekly' | 'monthly'
  is_active: boolean
  keyword_count: number
  last_run_at?: string
  next_run_at?: string
  latest_run?: {
    id: number
    status: string
    completed_at?: string
  }
  summary?: {
    total_keywords: number
    top3: number
    top4to10: number
    top11to20: number
    not_ranking: number
    avg_position?: number
    last_checked?: string
    run_status?: string
  }
  created_at?: string
}

export interface TrackedKeyword {
  id: number
  keyword: string
  tags: string[]
  last_position_desktop?: number
  last_position_mobile?: number
  last_checked_at?: string
  estimated_volume?: number
}

export interface ConfigDetail extends RankTrackingConfig {
  keywords: TrackedKeyword[]
  notes?: string
  updated_at?: string
}

export interface CreateConfigRequest {
  domain: string
  name?: string
  location_code?: string
  location_name?: string
  language_code?: string
  devices?: 'desktop' | 'mobile' | 'both'
  serp_depth?: number
  schedule_interval?: 'daily' | 'weekly' | 'monthly'
  notes?: string
}

export interface UpdateConfigRequest {
  name?: string
  location_code?: string
  location_name?: string
  language_code?: string
  devices?: 'desktop' | 'mobile' | 'both'
  serp_depth?: number
  schedule_interval?: 'daily' | 'weekly' | 'monthly'
  is_active?: boolean
  notes?: string
}

export interface RankPosition {
  keyword_id: number
  keyword: string
  position: number | null
  position_change: number
  found_url?: string
  is_new: boolean
  is_top3: boolean
  is_top10: boolean
  is_top20: boolean
  checked_at: string
}

export interface RankTrend {
  run_id: number
  checked_at: string
  top3: number
  top4to10: number
  top11to20: number
  total: number
  not_ranking: number
}

export interface PositionMatrix {
  keyword_id: number
  keyword: string
  positions: {
    run_id: number
    checked_at: string
    position: number | null
    found_url?: string
  }[]
}

export interface KeywordHistory {
  position: number | null
  position_change: number
  found_url?: string
  is_top3: boolean
  is_top10: boolean
  is_top20: boolean
  checked_at: string
}

export interface CostEstimate {
  service: string
  base_cost: number
  per_unit_cost?: number
  total_cost: number
  currency: string
  note?: string
}

// API Functions

/**
 * 获取排名追踪配置列表
 */
export function getRankTrackingConfigs(isActive?: boolean) {
  const params = isActive !== undefined ? { is_active: isActive } : {}
  return service.get('/rank-tracking/configs', { params })
}

/**
 * 获取配置详情
 */
export function getConfigDetail(configId: number) {
  return service.get(`/rank-tracking/configs/${configId}`)
}

/**
 * 创建排名追踪配置
 */
export function createConfig(data: CreateConfigRequest) {
  return service.post('/rank-tracking/configs', data)
}

/**
 * 更新排名追踪配置
 */
export function updateConfig(configId: number, data: UpdateConfigRequest) {
  return service.put(`/rank-tracking/configs/${configId}`, data)
}

/**
 * 删除排名追踪配置
 */
export function deleteConfig(configId: number) {
  return service.delete(`/rank-tracking/configs/${configId}`)
}

/**
 * 添加追踪关键词
 */
export function addKeywords(configId: number, keywords: string[], tags?: string[]) {
  return service.post('/rank-tracking/keywords/add', {
    config_id: configId,
    keywords,
    tags
  })
}

/**
 * 移除追踪关键词
 */
export function removeKeywords(configId: number, keywordIds: number[]) {
  return service.post('/rank-tracking/keywords/remove', {
    config_id: configId,
    keyword_ids: keywordIds
  })
}

/**
 * 更新关键词标签
 */
export function updateKeywordTags(keywordId: number, tags: string[]) {
  return service.put('/rank-tracking/keywords/tags', {
    keyword_id: keywordId,
    tags
  })
}

/**
 * 触发排名检查
 */
export function triggerRankCheck(configId: number, keywordIds?: number[]) {
  return service.post('/rank-tracking/check', {
    config_id: configId,
    keyword_ids: keywordIds
  })
}

/**
 * 获取最新排名结果
 */
export function getLatestResults(configId: number, device: 'desktop' | 'mobile' = 'desktop') {
  return service.post('/rank-tracking/results', {
    config_id: configId,
    device
  })
}

/**
 * 获取排名趋势数据
 */
export function getTrendData(
  configId: number,
  device: 'desktop' | 'mobile' = 'desktop',
  sinceDays: number = 30
) {
  return service.post('/rank-tracking/trend', {
    config_id: configId,
    device,
    since_days: sinceDays
  })
}

/**
 * 获取位置矩阵
 */
export function getPositionMatrix(
  configId: number,
  device: 'desktop' | 'mobile' = 'desktop',
  runLimit: number = 5
) {
  return service.post('/rank-tracking/matrix', {
    config_id: configId,
    device,
    run_limit: runLimit
  })
}

/**
 * 获取关键词排名历史
 */
export function getKeywordHistory(
  keywordId: number,
  device: 'desktop' | 'mobile' = 'desktop',
  sinceDays: number = 90
) {
  return service.post('/rank-tracking/keyword-history', {
    keyword_id: keywordId,
    device,
    since_days: sinceDays
  })
}

/**
 * 预估排名检查成本
 */
export function estimateCheckCost(configId: number) {
  return service.post('/rank-tracking/estimate-cost', {
    config_id: configId
  })
}

// 聚合 API 对象供 index.ts 导入
export const rankTracking = {
  getRankTrackingConfigs: getRankTrackingConfigs,
  getConfigDetail,
  createConfig,
  updateConfig,
  deleteConfig,
  addKeywords,
  removeKeywords,
  updateKeywordTags,
  triggerRankCheck,
  getLatestResults,
  getTrendData,
  getPositionMatrix,
  getKeywordHistory,
  estimateCheckCost,
};
