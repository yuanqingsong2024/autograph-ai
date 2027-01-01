/**
 * AI 引用追踪 API 模块
 */
import { service } from "@/api/client";

// 引用追踪任务
export interface CitationTrack {
  id: number;
  content_title: string;
  content_url?: string;
  platform: string;
  platform_name: string;
  citation_status:
    | "pending"
    | "scanned"
    | "cited"
    | "not_cited"
    | "error"
    | "user_verified"
    | "rejected";
  citation_count: number;
  citation_url?: string;
  citation_snippet?: string;
  citation_position?: number;
  citation_relevance?: number;
  first_cited_at?: string;
  last_cited_at?: string;
  last_scan_at?: string;
  created_at: string;
}

// 引用历史记录
export interface CitationHistory {
  id: number;
  was_cited: boolean;
  citation_url?: string;
  citation_snippet?: string;
  citation_position?: number;
  citation_relevance?: number;
  scanned_at: string;
  search_query?: string;
  error_message?: string;
}

// 引用检测结果
export interface CitationResult {
  platform: string;
  platform_name: string;
  was_cited: boolean;
  citation_url?: string;
  citation_snippet?: string;
  citation_position?: number;
  citation_relevance?: number;
  search_query?: string;
  scanned_at: string;
  error_message?: string;
  /** 后端方法学说明（单平台 data 与全平台 results 元素均会下发） */
  methodology?: {
    method: string;
    source: string;
    confidence: string;
    note?: string;
  };
}

// 引用汇总
export interface CitationSummary {
  total_tracked: number;
  platforms_cited: string[];
  total_citations: number;
  citation_rate: number;
}

// AI 平台配置
export interface AIPlatform {
  id: string;
  name: string;
  search_url: string;
}

// 引用统计
export interface CitationStats {
  total_tracks: number;
  cited_tracks: number;
  citation_rate: number;
  platform_stats: {
    platform: string;
    platform_name: string;
    total: number;
    cited: number;
    rate: number;
  }[];
  recent_citations: {
    id: number;
    content_title: string;
    platform: string;
    platform_name: string;
    last_cited_at?: string;
  }[];
}

// =============================================================================
// API 函数
// =============================================================================

// =============================================================================
// 引用检测（POST /citation/check）—— 设计文档 §4 契约
// =============================================================================

/** 档位标记：后端按 QuotaInfo.subject.plan 归一后回填 */
export type CitationTierApplied = "free" | "paid";

export interface CitationCheckRequest {
  content: string;
  title?: string;
  /** 兼容字段（单值），等价于 platforms=[platform]；platforms 优先 */
  platform?: string;
  /** 新增字段（设计文档 §4.1）：空数组等同不传（= 全平台） */
  platforms?: string[];
  keywords?: string[];
}

/** 单平台检测结果 data（platforms 长度为 1） */
export interface CitationCheckSingleData extends CitationResult {
  source_type?: string;
  verification_status?: "observed" | "unsupported";
  claim_level?: string;
  platform_capability?: { supports_citation_check: boolean };
  /** 后端实际检测的平台数（§4.2 新增） */
  total_platforms_checked?: number;
  /** 后端解析后的有效平台集（§4.2 新增） */
  effective_platforms?: string[];
  /** 后端最终应用的档位（§4.2 新增） */
  tier_applied?: CitationTierApplied;
}

/** 全平台 / 多平台检测结果 data（summary + results） */
export interface CitationCheckAllData {
  honesty_notice?: Record<string, unknown>;
  summary?: CitationSummary;
  results: CitationResult[];
  total_platforms_checked?: number;
  effective_platforms?: string[];
  tier_applied?: CitationTierApplied;
}

export type CitationCheckData = CitationCheckSingleData | CitationCheckAllData;

export interface CitationCheckResponse {
  success: boolean;
  message?: string;
  data: CitationCheckData;
}

/**
 * 引用检测 - 单平台或全平台
 *
 * 免费档：platforms 只允许 1 个（后端强制，≥2 个返回 400 FREE_TIER_SINGLE_PLATFORM）；
 * 付费档：platforms 为空 = 全平台，或传子集。
 */
export function checkCitation(
  data: CitationCheckRequest,
): Promise<CitationCheckResponse> {
  return service.post("/citation/check", data);
}

/**
 * 获取支持的 AI 平台列表
 */
export function getCitationPlatforms() {
  return service.get("/citation/platforms");
}

/**
 * 创建引用追踪任务
 */
export function createCitationTrack(data: {
  content_title: string;
  content_url?: string;
  content: string;
  keywords: string[];
  platforms: string[];
}) {
  return service.post("/citation/track", data);
}

/**
 * 获取追踪任务列表
 */
export function getCitationTracks(params?: {
  page?: number;
  page_size?: number;
  status?: string;
  platform?: string;
}) {
  return service.get("/citation/tracks", { params });
}

/**
 * 获取追踪任务详情
 */
export function getCitationTrackDetail(trackId: number) {
  return service.get(`/citation/tracks/${trackId}`);
}

/**
 * 重新扫描追踪任务
 */
export function rescanCitationTrack(trackId: number) {
  return service.post(`/citation/tracks/${trackId}/rescan`);
}

/**
 * 删除追踪任务
 */
export function deleteCitationTrack(trackId: number) {
  return service.delete(`/citation/tracks/${trackId}`);
}

/**
 * 获取引用统计信息
 */
export function getCitationStats() {
  return service.get("/citation/stats");
}

// =============================================================================
// F8: 引用观察 API
// =============================================================================

export interface CitationObserveRequest {
  content_title: string;
  content_url?: string;
  tracking_keywords: string[]; // 最多5个关键词
}

export interface ObservationResponse {
  method: string;
  provider: string;
  status: "observed" | "not_observed" | "error";
  matched_by?: "url" | "title_ngram";
  confidence?: "high" | "low";
  matched_url?: string;
  snippet?: string;
  observed_at?: string;
}

export interface VerificationResponse {
  status: "unverified" | "user_verified" | "rejected";
  platform_label?: string;
  evidence_url?: string;
  evidence_note?: string;
  verified_at?: string;
}

export interface CitationObserveData {
  track_id: number | null;
  observation: ObservationResponse;
  verification: VerificationResponse;
  disclaimer: string;
}

/**
 * 引用观察（F8 新接口）
 * 网页检索观察模式，不声称检测到 AI 引用
 */
export function observeCitation(data: CitationObserveRequest): Promise<{
  success: boolean;
  data: CitationObserveData;
}> {
  return service.post("/citation/observe", data);
}

/**
 * 人工验证引用（F8 新接口）
 */
export function verifyCitation(
  trackId: number,
  data: {
    status: "user_verified" | "rejected" | "unverified";
    platform_label?: string;
    evidence_url?: string;
    evidence_note?: string;
  },
): Promise<{
  success: boolean;
  data: { track_id: number };
}> {
  return service.post(`/citation/verify/${trackId}`, data);
}

/**
 * 获取观察平台信息
 */
export function getObservationPlatforms(): Promise<{
  success: boolean;
  data: {
    observation_method: string;
    provider_configured: boolean;
    verification_platform_labels: string[];
  };
}> {
  return service.get("/citation/platforms");
}
