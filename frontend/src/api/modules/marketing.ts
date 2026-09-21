/**
 * 营销内容生成 API 客户端
 *
 * 对应后端 /api/v1/marketing 全部端点。
 * 生成类端点可能调用 LLM，使用 aiService（长超时）；质检为纯规则引擎，同样可走 aiService。
 * 响应经拦截器解包为 {success, message, data}，调用方取 .data。
 */
import { aiService } from "@/api/client";
import type { ApiResponse } from "@/api/types";

// ============================================================================
// 类型定义（与后端 DTO / SDK 返回契约对齐）
// ============================================================================

/** 标题矩阵生成请求 */
export interface HeadlinesRequest {
  topic: string;
  audience?: string;
  formula_ids?: string[];
  n_per_formula?: number;
}

/** 标题矩阵单项 */
export interface HeadlineItem {
  formula_id: string;
  formula: string;
  headline: string;
  rationale: string;
}

/** 标题矩阵响应 data */
export interface HeadlinesResult {
  success: boolean;
  fallback: boolean;
  model?: string;
  provider?: string;
  items: HeadlineItem[];
}

/** Hook 矩阵生成请求 */
export interface HooksRequest {
  topic: string;
  segment?: string;
  motivation?: string;
  format?: string;
  n?: number;
}

/** Hook 矩阵单项 */
export interface HookItem {
  move_id: string;
  move: string;
  headline: string;
  opening_line: string;
  golden_sentence: string;
  rationale: string;
}

/** Hook 矩阵响应 data */
export interface HooksResult {
  success: boolean;
  fallback: boolean;
  items: HookItem[];
}

/** 营销文章生成请求 */
export interface MarketingArticleRequest {
  topic: string;
  title_hint?: string;
  narrative?: string;
  psychology_tags?: string[];
}

/** 文章结构注解单项 */
export interface MarketingRationale {
  anchor: string;
  why: string;
  principle: string;
}

/** 转化质检建议单项（impact 为后端 Princeton 收益值，数字；example 为可选对象） */
export interface ConversionSuggestion {
  category: string;
  priority: "high" | "medium" | "low";
  impact?: number;
  title: string;
  description: string;
  example?: Record<string, unknown>;
}

/** 转化质检结果（quality-check 与文章自带 conversion 共用） */
export interface ConversionResult {
  score: number;
  grade: string;
  breakdown?: {
    rules?: unknown;
    narrative?: unknown;
    llm?: unknown;
  };
  suggestions?: ConversionSuggestion[];
  issues?: unknown[];
}

/** 营销文章响应 data */
export interface MarketingArticleResult {
  success: boolean;
  fallback: boolean;
  title: string;
  content: string;
  rationale: MarketingRationale[];
  conversion: ConversionResult;
}

/** 质检请求 */
export interface QualityCheckRequest {
  content: string;
  title?: string;
  use_llm?: boolean;
}

// ============================================================================
// API 函数
// ============================================================================

export const marketing = {
  /** 生成标题矩阵 */
  generateHeadlines: (data: HeadlinesRequest) =>
    aiService.post<ApiResponse<HeadlinesResult>>("/marketing/headlines", data),

  /** 生成 Hook 矩阵 */
  generateHooks: (data: HooksRequest) =>
    aiService.post<ApiResponse<HooksResult>>("/marketing/hooks", data),

  /** 生成营销文章（三拍叙事，生成后自动质检） */
  generateArticle: (data: MarketingArticleRequest) =>
    aiService.post<ApiResponse<MarketingArticleResult>>("/marketing/articles", data),

  /** 营销转化质检 */
  qualityCheck: (data: QualityCheckRequest) =>
    aiService.post<ApiResponse<ConversionResult>>("/marketing/quality-check", data),
};