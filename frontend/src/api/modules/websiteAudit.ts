/**
 * 网站 SEO/GEO 审计 API 模块
 *
 * 后端路由：/website-audit/*
 */
import { service } from "../client";

// ==================== 类型定义 ====================

export interface AuditStartParams {
  url: string;
  max_pages?: number;
  target_keywords?: string[];
}

export interface AuditStatus {
  id: number;
  url: string;
  domain: string;
  status: "pending" | "running" | "completed" | "partial" | "failed";
  total_pages: number;
  analyzed_pages: number;
  seo_score_avg: number | null;
  geo_score_avg: number | null;
  issues: {
    critical: number;
    warning: number;
    suggestion: number;
  };
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
}

export interface AuditFixCategory {
  category: string;
  label: string;
  icon: string;
  path: string;
  issue_count: number;
  severity_max: "critical" | "warning" | "suggestion";
  affected_pages_count: number;
  deep_link: string;
}

export interface AuditReport {
  id: number;
  url: string;
  domain: string;
  status: string;
  total_pages: number;
  analyzed_pages: number;
  scores: {
    seo_avg: number;
    geo_avg: number;
  };
  issues_summary: {
    critical: number;
    warning: number;
    suggestion: number;
  };
  summary: {
    total_urls_discovered: number;
    urls_crawled: number;
    crawl_success_rate: number;
    avg_seo_score: number;
    avg_geo_score: number;
    overall_health: string;
  };
  issues_by_type: Record<string, number>;
  fix_categories?: AuditFixCategory[];
  top_issues: Array<{
    type: string;
    count: number;
    severity: string;
    affected_urls: string[];
    description: string;
    recommendation: string;
  }>;
  started_at: string | null;
  completed_at: string | null;
}

export interface PageAuditResult {
  id: number;
  url: string;
  title: string | null;
  status: string;
  http_status: string | null;
  seo_score: number | null;
  geo_score: number | null;
  word_count: number;
  issues: Array<{
    type: string;
    severity: string;
    message: string;
    element?: string;
    suggestion?: string;
  }>;
  analyzed_at: string | null;
}

export interface PageDetail extends PageAuditResult {
  seo_result: SEOAnalysisResult | null;
  geo_result: GEOAnalysisResult | null;
  crawled_at: string | null;
  error_message: string | null;
}

interface SEOAnalysisResult {
  score: number;
  title_score: number;
  meta_description_score: number;
  heading_structure_score: number;
  content_quality_score: number;
  keyword_score: number;
  readability_score: number;
  image_score: number;
  link_score: number;
  issues: Array<{
    type: string;
    severity: string;
    message: string;
  }>;
}

interface GEOAnalysisResult {
  score: number;
  entity_score: number;
  citation_score: number;
  structure_score: number;
  readability_score: number;
  platform_scores: Record<string, number>;
  suggestions: Array<{
    type: string;
    priority: string;
    message: string;
  }>;
}

export interface AuditHistoryItem {
  error_message?: string | null;
  id: number;
  url: string;
  domain: string;
  status: string;
  total_pages: number;
  analyzed_pages: number;
  seo_score_avg: number | null;
  geo_score_avg: number | null;
  issues_critical: number;
  issues_warning: number;
  issues_suggestion: number;
  created_at: string;
  completed_at: string | null;
}

export interface PaginationParams {
  page?: number;
  page_size?: number;
}

// ==================== API 函数 ====================

export const websiteAudit = {
  /**
   * 开始网站审计任务
   */
  startAudit: (params: AuditStartParams) =>
    service.post("/website-audit/start", params),

  /**
   * 获取审计任务状态
   */
  getStatus: (reportId: number) =>
    service.get(`/website-audit/${reportId}/status`),

  /**
   * 获取完整审计报告
   *
   * A-S4 / N-D：审计「从未跑过 / 跑失败」时后端返回 400（如「审计任务已失败，无可用报告」）。
   * 这属于**预期内的探测失败**（不是服务故障），调用方（如 useNextActions 的仪表盘信号探测）
   * 可传 `{ silent: true }` 让响应拦截器跳过全局错误提示，避免每次登录都弹一次 Toast。
   * ⛔ silent 只跳过**提示**，错误照常 reject —— 调用方仍能感知失败并自行给出如实呈现。
   */
  getReport: (reportId: number, config?: { silent?: boolean }) =>
    service.get(`/website-audit/${reportId}/report`, config),

  /**
   * 分页获取页面审计结果
   */
  getPages: (
    reportId: number,
    params: PaginationParams & {
      sort_by?: "seo_score" | "geo_score" | "word_count";
      order?: "asc" | "desc";
    } = {},
  ) => {
    const {
      page = 1,
      page_size = 20,
      sort_by = "seo_score",
      order = "asc",
    } = params;
    return service.get(`/website-audit/${reportId}/pages`, {
      params: { page, page_size, sort_by, order },
    });
  },

  /**
   * 获取单个页面详细审计结果
   */
  getPageDetail: (reportId: number, pageId: number) =>
    service.get(`/website-audit/${reportId}/pages/${pageId}`),

  /**
   * 删除审计报告
   */
  deleteReport: (reportId: number) =>
    service.delete(`/website-audit/${reportId}`),

  /**
   * 获取审计历史列表
   */
  getHistory: (params: PaginationParams & { status?: string } = {}) => {
    const { page = 1, page_size = 10, status } = params;
    return service.get("/website-audit/history", {
      params: { page, page_size, status },
    });
  },
};
