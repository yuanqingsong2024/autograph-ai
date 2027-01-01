/**
 * GEO 审计 API 模块
 *
 * 提供网站级 GEO 批量审计、引用检测、竞品对比等功能。
 */
import { service } from "../client";

// ============================================================================
// 类型定义
// ============================================================================

/** 网站 GEO 审计请求 */
export interface WebsiteAuditRequest {
  url: string;
  max_pages?: number;
  content_type?: string;
  target_platforms?: string[];
}

/** 审计摘要（字段名以后端 /geo-audit/website 实际响应为准） */
export interface AuditSummary {
  pages_analyzed: number;
  total_pages: number;
  pages_failed: number;
  avg_geo_score: number;
  // 维度键以后端 compute_dimension_avgs 为准：
  // structure=结构化程度；answerability=引用友好度（citation_score 代理）；
  // eeat=实体密度（entity_score 代理）；readability=可读性
  dimension_avgs: {
    structure: number;
    answerability: number;
    eeat: number;
    readability: number;
  };
  // 严重问题数 = fix_list 中 priority === 'high' 的条目数
  issues_summary: {
    critical: number;
  };
}

/** 页面分析结果 */
export interface PageAnalysis {
  url: string;
  title: string;
  word_count: number;
  geo_score: number;
  grade: string;
  dimension_scores: {
    entity: number;
    citation: number;
    structure: number;
    readability: number;
  };
  issues: Issue[];
  suggestions: Suggestion[];
  platform_scores: Record<string, number>;
}

/** 问题 */
export interface Issue {
  type: string;
  severity: "critical" | "warning" | "suggestion";
  message: string;
  url?: string;
}

/** 建议 */
export interface Suggestion {
  priority: string;
  category: string;
  title: string;
  description: string;
  current_issue: string;
  recommended_action: string;
  example_before?: string;
  example_after?: string;
  estimated_impact?: string;
  effort?: string;
}

/** 竞品对比请求 */
export interface CompetitorCompareRequest {
  your_url: string;
  competitor_urls: string[];
  max_pages?: number;
}

/** 竞品对比结果 */
export interface CompetitorCompareResult {
  your_site: {
    url: string;
    domain: string;
    geo_score: number;
    top_pages: { url: string; title: string; geo_score: number }[];
  };
  competitors: {
    url: string;
    domain: string;
    geo_score: number;
    top_pages: { url: string; title: string; geo_score: number }[];
  }[];
  comparison_summary: {
    your_geo_score: number;
    competitor_count: number;
    average_competitor_score: number;
    best_competitor_score: number;
    rank: string;
    gap_to_average: number;
    gap_to_best: number;
  };
  content_gaps: {
    competitor: string;
    gap: number;
    reason: string;
  }[];
  opportunities: {
    competitor: string;
    competitor_page: string;
    opportunity_type: string;
    suggestion: string;
  }[];
  recommendations: {
    priority: string;
    type: string;
    title: string;
    description: string;
    action: string;
    estimated_impact: string;
  }[];
}

/** 引用检测结果 */
export interface CitationResult {
  platform: string;
  platform_name: string;
  is_cited: boolean;
  citation_count: number;
  snippets: string[];
  source_urls: string[];
  confidence: "high" | "medium" | "low";
  last_checked: string;
}

/** 引用检测报告 */
export interface CitationReport {
  summary: {
    total_platforms_checked: number;
    platforms_with_citations: number;
    total_citations: number;
    cited_platforms: string[];
    has_any_citation: boolean;
  };
  results: Record<string, CitationResult>;
  recommendations: {
    priority: string;
    title: string;
    suggestion: string;
  }[];
}

/** 证据页面：后端 /website 的 fix_list.evidence_pages 是 URL 字符串数组 */
export type EvidencePage = string;

/** 修复目标 */
export interface FixTarget {
  route: string;
  query?: Record<string, string>;
}

/** 修复清单项 */
export interface FixItem {
  issue_key: string;
  message: string;
  priority: "high" | "medium" | "low";
  dimension: string;
  dimension_label: string;
  affected_pages: number;
  pages_analyzed: number;
  // 后端给的是 URL 字符串数组（非 {url,title} 对象）
  evidence_pages: EvidencePage[];
  fix_target: FixTarget;
  rank_reason?: string[];
  ranking_rule?: string;
}

// ============================================================================
// API 函数
// ============================================================================

/**
 * 网站 GEO 批量审计
 */
export async function auditWebsiteGeo(request: WebsiteAuditRequest): Promise<{
  success: boolean;
  // 以下为后端 /geo-audit/website 的实际 data 载荷
  data: {
    summary: AuditSummary;
    fix_list: FixItem[];
    ranking_rule: string;
    prioritized_suggestions: Suggestion[];
    common_issues: any[];
    pages: PageAnalysis[];
  };
}> {
  return await service.post("/geo-audit/website", request);
}

/**
 * 生成 GEO 优化建议
 */
export async function generateOptimizationSuggestions(
  content: string,
  targetPlatforms?: string[],
): Promise<{
  success: boolean;
  data: {
    original_score: number;
    grade: string;
    dimension_scores: Record<string, number>;
    suggestions: Suggestion[];
    content_outline: any;
    suggestions_markdown: string;
  };
}> {
  return await service.post("/geo-audit/optimize", {
    content,
    target_platforms: targetPlatforms,
  });
}

/**
 * 检测 AI 平台引用
 */
/**
 * AI 引用检测（F8 已下线，返回 410）
 * 使用 /api/v1/citation/observe 代替
 */
export async function checkAICitations(
  _content: string,
  _url?: string,
  _platforms?: string[],
): Promise<{
  success: boolean;
  data: CitationReport;
}> {
  // F8: 引用检测已下线，返回 410 Gone
  throw {
    response: {
      status: 410,
      data: {
        success: false,
        detail:
          "AI_CITATION_GONE: 引用检测已下线，请使用「引用追踪」-「新建追踪」功能",
      },
    },
  };
}

/**
 * 竞品 GEO 对比
 */
export async function compareWithCompetitors(
  request: CompetitorCompareRequest,
): Promise<{
  success: boolean;
  data: CompetitorCompareResult;
}> {
  return await service.post("/geo-audit/competitor-compare", request);
}

/**
 * 快速竞品对比
 */
export async function quickCompetitorCompare(
  yourUrl: string,
  competitorUrl: string,
): Promise<{
  success: boolean;
  data: CompetitorCompareResult;
}> {
  return await service.get("/geo-audit/quick-compare", {
    params: { your_url: yourUrl, competitor_url: competitorUrl },
  });
}

/**
 * 获取支持的内容类型
 */
export async function getContentTypes(): Promise<{
  success: boolean;
  data: {
    content_types: { value: string; label: string; description: string }[];
    total: number;
  };
}> {
  return await service.get("/geo-audit/content-types");
}

// ============================================================================
// 工具函数
// ============================================================================

/** 获取等级颜色 */
export function getGradeColor(grade: string): string {
  const colors: Record<string, string> = {
    A: "#10B981",
    B: "#34D399",
    C: "#F59E0B",
    D: "#EF4444",
    F: "#9CA3AF",
  };
  return colors[grade] || "#9CA3AF";
}

/** 获取优先级标签 */
export function getPriorityLabel(priority: string): string {
  const labels: Record<string, string> = {
    critical: "紧急",
    high: "高",
    medium: "中",
    low: "低",
  };
  return labels[priority] || priority;
}

/** 获取优先级颜色 */
export function getPriorityColor(priority: string): string {
  const colors: Record<string, string> = {
    critical: "#EF4444",
    high: "#F59E0B",
    medium: "#3B82F6",
    low: "#10B981",
  };
  return colors[priority] || "#9CA3AF";
}

/** 格式化分数 */
export function formatScore(score: number): string {
  return score.toFixed(0);
}

/**
 * 导出审计报告 PDF
 *
 * 后端真实端点为 POST /geo-audit/report，接收 WebsiteAuditRequest 请求体
 * （与 /website 同参），返回 PDF 文件流。**不存在** audit id 概念，因此
 * 不再传 id，改为直接回传审计请求参数。
 * @param request 审计请求参数（url/max_pages/content_type/target_platforms）
 */
export async function exportAuditReport(
  request: WebsiteAuditRequest,
): Promise<Blob> {
  const response = await service.post("/geo-audit/report", request, {
    responseType: "blob",
  });
  return response as unknown as Blob;
}

// ============================================================================
// API 导出
// ============================================================================

export const geoAuditApi = {
  auditWebsite: auditWebsiteGeo,
  generateSuggestions: generateOptimizationSuggestions,
  checkCitations: checkAICitations,
  compareCompetitors: compareWithCompetitors,
  quickCompare: quickCompetitorCompare,
  getContentTypes,
  exportReport: exportAuditReport,
};
