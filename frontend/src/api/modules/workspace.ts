/**
 * 工作台 API 模块
 */
import { service as request } from "@/api/client";

export interface AuditRequest {
  content: string;
  mode?: "strict" | "standard" | "lenient";
  brand_id?: number;
  forbidden_words?: string[];
}

export interface AuditIssue {
  id: number;
  type: string;
  priority: string;
  message: string;
  position?: number;
  suggestion?: string;
}

export interface AuditResult {
  mode: string;
  score: number;
  issues: AuditIssue[];
  keywords: string[];
  statistics: {
    ai_style_score?: number;
    sensitive_word_count?: number;
    readability?: {
      char_count?: number;
      word_count?: number;
      sentence_count?: number;
    };
  };
}

export interface AdaptationResult {
  adapted: Record<string, string>;
  fingerprints: Record<string, string>;
}

export interface ProcessResult {
  audit: AuditResult;
  adapted?: Record<string, string>;
}

// SEO/GEO 导入相关接口
export interface SEOImportData {
  keywords: string[];
  seo_score?: number;
  suggestions: string[];
  optimized_content?: string;
  meta_description?: string;
  meta_keywords?: string[];
  title_tag?: string;
  headings?: Record<string, any>;
}

export interface GEOImportData {
  entities: { name: string; type: string; mentions: number }[];
  score?: number;
  citation_suggestions: string[];
  eeat_score?: {
    experience: number;
    expertise: number;
    authoritativeness: number;
    trustworthiness: number;
  };
  structure_score?: Record<string, number>;
  platform_recommendations?: Record<string, any>;
}

export interface ImportHistoryItem {
  id: number;
  type: "seo" | "geo";
  title: string;
  date: string;
  keywords_count?: number;
  entities_count?: number;
}

/**
 * 获取审核模式列表
 */
export function getAuditModes() {
  return request.get<{
    modes: { value: string; label: string; description: string }[];
  }>("/workspace/audit-modes");
}

/**
 * 获取支持的平台列表
 */
export function getPlatforms() {
  return request.get<{
    platforms: {
      value: string;
      label: string;
      max_length: number;
      emoji_allowed: boolean;
    }[];
  }>("/workspace/platforms");
}

/**
 * 审核内容
 */
export function auditContent(data: AuditRequest) {
  return request.post<AuditResult>("/workspace/audit", data);
}

/**
 * 适配内容到多个平台
 */
export function adaptContent(data: {
  content: string;
  platforms: string[];
  brand_id?: number;
}) {
  return request.post<AdaptationResult>("/workspace/adapt", data);
}

/**
 * 一键处理：审核 + 适配
 */
export function processContent(data: {
  content: string;
  title?: string;
  brand_id?: number;
  platforms: string[];
  audit_mode?: "strict" | "standard" | "lenient";
  forbidden_words?: string[];
}) {
  return request.post<ProcessResult>("/workspace/process", data);
}

// ============================================================================
// SEO/GEO 导入相关接口
// ============================================================================

/**
 * 获取最新的 SEO 分析结果
 */
export function getLatestSeoAnalysis() {
  return request.get<SEOImportData>("/workspace/import/seo/latest");
}

/**
 * 根据 ID 获取 SEO 分析结果
 */
export function getSeoAnalysisById(analysisId: number) {
  return request.get<SEOImportData>(`/workspace/import/seo/${analysisId}`);
}

/**
 * 获取最新的 GEO 分析结果
 */
export function getLatestGeoAnalysis() {
  return request.get<GEOImportData>("/workspace/import/geo/latest");
}

/**
 * 根据 ID 获取 GEO 分析结果
 */
export function getGeoAnalysisById(analysisId: number) {
  return request.get<GEOImportData>(`/workspace/import/geo/${analysisId}`);
}

/**
 * 合并 SEO 和 GEO 数据生成优化内容
 */
export function mergeSeoGeoContent(data: {
  seo_data?: SEOImportData;
  geo_data?: GEOImportData;
  original_content?: string;
}) {
  return request.post<{
    merged_content: string;
    title: string;
    keywords: string[];
    suggestions: string[];
    metadata: Record<string, any>;
  }>("/workspace/import/merge", data);
}

/**
 * 获取导入历史记录
 */
export function getImportHistory(limit: number = 10) {
  return request.get<{ history: ImportHistoryItem[] }>(
    "/workspace/import/history",
    { params: { limit } },
  );
}
