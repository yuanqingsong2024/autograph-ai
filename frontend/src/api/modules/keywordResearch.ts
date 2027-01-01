/**
 * 关键词研究 API 模块
 *
 * 提供关键词挖掘、竞争度分析、分组等功能。
 */
import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

// ============================================================================
// 类型定义
// ============================================================================

/** 关键词扩展请求 */
export interface KeywordExpandRequest {
  seed_keyword: string;
  max_results?: number;
  language?: "zh" | "en";
}

/** 关键词难度分析请求 */
export interface KeywordDifficultyRequest {
  keyword: string;
  target_url?: string;
}

/** 关键词分组请求 */
export interface KeywordGroupRequest {
  keywords: string[];
  strategy?: "semantic" | "intent" | "topic";
}

/** 关键词报告生成请求 */
export interface KeywordReportRequest {
  seed_keyword: string;
  max_keywords?: number;
}

/** 关键词扩展结果 */
export interface KeywordExpansionResult {
  seed_keyword: string;
  keywords: string[];
  long_tail: string[];
  questions: string[];
  related: string[];
  total_count: number;
}

/** 关键词难度分析结果 */
export interface KeywordDifficultyResult {
  keyword: string;
  difficulty_score: number | null; // null = 无 SERP 数据（QA-1016 BUG-008）
  data_available?: boolean;
  difficulty_level: "easy" | "medium" | "hard";
  search_results_count: number;
  top_domains: string[];
  competition_indicators: {
    has_big_brands: boolean;
    ad_count: number;
    avg_domain_authority: number;
  };
  suggestions: string[];
}

/** 关键词分组结果 */
export interface KeywordGroupResult {
  groups: {
    name: string;
    keywords: string[];
    intent?: string;
  }[];
  uncategorized: string[];
}

/** 关键词研究报告结果 */
export interface KeywordReportResult {
  seed_keyword: string;
  expansion: KeywordExpansionResult;
  difficulty: KeywordDifficultyResult;
  groups: KeywordGroupResult;
  summary: {
    total_keywords: number;
    easy_keywords: number;
    medium_keywords: number;
    hard_keywords: number;
    top_opportunities: string[];
  };
}

/** 关键词对比结果 */
export interface KeywordCompareResult {
  keywords: KeywordDifficultyResult[];
  summary: {
    easiest: string | null;
    hardest: string | null;
    average_difficulty: number | null;
  };
}

// ============================================================================
// API 函数
// ============================================================================

/**
 * 关键词扩展
 */
export async function expandKeywords(
  request: KeywordExpandRequest,
): Promise<{ success: boolean; data: KeywordExpansionResult }> {
  const response = await axios.post(`${BASE_URL}/keywords/expand`, request);
  return response.data;
}

/**
 * 关键词难度分析
 */
export async function analyzeKeywordDifficulty(
  request: KeywordDifficultyRequest,
): Promise<{ success: boolean; data: KeywordDifficultyResult }> {
  const response = await axios.post(`${BASE_URL}/keywords/difficulty`, request);
  return response.data;
}

/**
 * 关键词分组
 */
export async function groupKeywords(
  request: KeywordGroupRequest,
): Promise<{ success: boolean; data: KeywordGroupResult }> {
  const response = await axios.post(`${BASE_URL}/keywords/group`, request);
  return response.data;
}

/**
 * 生成关键词研究报告
 */
export async function generateKeywordReport(
  request: KeywordReportRequest,
): Promise<{ success: boolean; data: KeywordReportResult }> {
  const response = await axios.post(`${BASE_URL}/keywords/report`, request);
  return response.data;
}

/**
 * 关键词联想建议
 */
export async function suggestKeywords(
  q: string,
  limit: number = 10,
): Promise<{
  success: boolean;
  data: { suggestions: string[]; count: number };
}> {
  const response = await axios.get(`${BASE_URL}/keywords/suggest`, {
    params: { q, limit },
  });
  return response.data;
}

/**
 * 关键词对比分析
 */
export async function compareKeywords(
  keywords: string[],
): Promise<{ success: boolean; data: KeywordCompareResult }> {
  const response = await axios.post(`${BASE_URL}/keywords/compare`, keywords);
  return response.data;
}

// ============================================================================
// 工具函数
// ============================================================================

/** 获取难度等级标签 */
export function getDifficultyLabel(level: "easy" | "medium" | "hard"): string {
  const labels = { easy: "容易", medium: "中等", hard: "困难" };
  return labels[level] || level;
}

/** 获取难度等级颜色 */
export function getDifficultyColor(level: "easy" | "medium" | "hard"): string {
  const colors = { easy: "#10B981", medium: "#F59E0B", hard: "#EF4444" };
  return colors[level] || "#9CA3AF";
}

/** 格式化关键词数量 */
export function formatKeywordCount(count: number): string {
  if (count >= 1000) return `${(count / 1000).toFixed(1)}k`;
  return count.toString();
}

// ============================================================================
// API 导出
// ============================================================================

export const keywordResearchApi = {
  expand: expandKeywords,
  analyzeDifficulty: analyzeKeywordDifficulty,
  group: groupKeywords,
  generateReport: generateKeywordReport,
  suggest: suggestKeywords,
  compare: compareKeywords,
};
