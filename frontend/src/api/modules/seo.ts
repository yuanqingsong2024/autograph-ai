/**
 * SEO 相关 API 模块（内容分析 + 内容优化 + 历史 + 配额）
 *
 * 后端路由：/api/v1/content-optimization/*（经 APIVersionCompatMiddleware 将前端 /api/content-optimization/* 307 重定向到 /api/v1/...）
 */
import { service, aiService } from "../client";

// ============================================================================
// 原有 API
// ============================================================================

interface AnalyzeParams {
  text: string;
  targetKeywords?: string[];
  existingUrl?: string;
  competitionLevel?: "low" | "medium" | "high";
  readTime?: number;
}

interface OptimizeParams {
  originalText: string;
  targetKeywords?: string[];
  existingUrl?: string;
  competitionLevel?: "low" | "medium" | "high";
  tone?: string;
  length?: number;
  structure?: string;
}

interface HistoryQuery {
  page?: number;
  size?: number;
  keyword?: string;
}

export const seo = {
  // 综合分析（纯本地计算，不调用 AI，但文本可能较长，用 aiService 长超时更稳）
  analyze: (params: AnalyzeParams) =>
    aiService.post("/content-optimization/analyze", params),

  // AI 优化（调用大模型，长超时）
  optimize: (params: OptimizeParams) =>
    aiService.post("/content-optimization/optimize", params),

  // 优化历史列表
  getHistory: (params?: HistoryQuery) =>
    service.get("/content-optimization/history", { params }),

  // 优化历史详情
  getHistoryDetail: (id: string) =>
    service.get(`/content-optimization/history/${parseInt(id, 10)}`),

  // 删除历史
  deleteHistory: (id: string) =>
    service.delete(`/content-optimization/history/${parseInt(id, 10)}`),

  // SEO 按次配额 + token/cost 配额快照
  getQuota: () => service.get("/content-optimization/quota"),

  // ===== 管理员端点 =====
  // 列出所有用户及其 SEO 配额（分页）
  adminListUsers: (params?: { page?: number; size?: number; query?: string }) =>
    service.get("/content-optimization/admin/users", { params }),

  // 设置指定用户套餐
  adminSetUserPlan: (
    userId: string,
    params: { plan: string; expiry?: string },
  ) =>
    service.put(
      `/content-optimization/admin/users/${parseInt(userId, 10)}/plan`,
      params,
    ),
};

// ============================================================================
// SEO 仪表盘 API
// ============================================================================

export interface SEOOverview {
  total_content: number;
  avg_seo_score: number;
  high_quality_count: number;
  medium_quality_count: number;
  low_quality_count: number;
  improved_this_week: number;
  declined_this_week: number;
}

export interface SEOScoreTrend {
  date: string;
  avg_score: number;
  content_count: number;
}

export interface TopKeyword {
  keyword: string;
  count: number;
  avg_score: number;
}

export interface SEOAlert {
  id: number;
  type: string;
  severity: "high" | "medium" | "low";
  message: string;
  content_id?: number;
  content_title?: string;
}

export interface CompetitorOverview {
  total_competitors: number;
  analyzed_this_week: number;
  avg_domain_authority: number;
  top_competitor?: {
    name: string;
    url: string;
    domain_authority: number;
    backlinks: number;
  };
}

export interface ScoreDistribution {
  range: string;
  count: number;
  percentage: number;
}

export const seoDashboard = {
  // 获取 SEO 仪表盘概览
  getOverview: () => service.get("/seo/dashboard/overview"),

  // 获取 SEO 告警
  getAlerts: (limit: number = 10) =>
    service.get("/seo/dashboard/alerts", { params: { limit } }),

  // 获取竞品概览
  getCompetitorOverview: () =>
    service.get("/seo/dashboard/competitor-overview"),

  // 获取评分分布
  getScoreDistribution: () => service.get("/seo/dashboard/score-distribution"),
};

// ============================================================================
// 竞品分析 API
// ============================================================================

export interface Competitor {
  id: number;
  name: string;
  url: string;
  favicon?: string;
  domain_authority: number;
  page_authority: number;
  backlinks: number;
  referring_domains: number;
  added_at: string;
  last_analyzed?: string;
  status: "active" | "analyzing" | "error";
}

export interface CompetitorMetrics {
  url: string;
  title: string;
  meta_description: string;
  h1_tags: string[];
  keywords: { word: string; density: number; count: number }[];
  word_count: number;
  image_count: number;
  image_alt_ratio: number;
  internal_links: number;
  external_links: number;
  readability_score: number;
}

export interface ComparisonResult {
  advantages: string[];
  disadvantages: string[];
  opportunities: string[];
  recommendations: { type: string; title: string; description: string }[];
}

export const seoCompetitors = {
  // 获取竞品列表
  list: () => service.get("/seo/competitors/list"),

  // 添加竞品
  // B-S4 / N9 契约（BE-R2b）：新建 → 201 + data.created；
  // 同 URL 未确认覆盖 → 409 + error_code=COMPETITOR_ALREADY_EXISTS（不写库）；
  // overwrite=true → 200 + data.updated。前端据状态标分支提示，不无条件报成功。
  add: (name: string, url: string, overwrite = false) =>
    service.post("/seo/competitors/add", null, {
      params: { name, url, overwrite },
    }),

  // 删除竞品
  delete: (id: number) => service.delete(`/seo/competitors/${id}`),

  // 分析竞品
  analyze: (id: number) => service.post(`/seo/competitors/${id}/analyze`),

  // 获取竞品指标
  getMetrics: (id: number, url?: string) =>
    service.get(`/seo/competitors/${id}/metrics`, { params: { url } }),

  // 与竞品对比
  compare: (competitorId: number, url: string) =>
    service.post("/seo/competitors/compare", {
      competitor_id: competitorId,
      url,
    }),

  // 发现竞品
  discover: (domain: string, limit: number = 10) =>
    service.get("/seo/competitors/discover", { params: { domain, limit } }),
};

// ============================================================================
// 关键词研究 API
// ============================================================================

export interface KeywordInfo {
  keyword: string;
  search_volume: number;
  competition: "low" | "medium" | "high";
  competition_score: number;
  intent: string;
  trend: "rising" | "stable" | "declining";
  cpc: number;
}

export interface TrackedKeyword {
  id: number;
  keyword: string;
  current_rank: number;
  previous_rank: number;
  search_volume: number;
  change: string;
  last_updated: string;
}

export const seoKeywords = {
  // 发现关键词
  discover: (seedKeyword: string, limit: number = 20) =>
    service.get("/seo/keywords/discover", {
      params: { seed_keyword: seedKeyword, limit },
    }),

  // 深度关键词研究
  research: (keyword: string) =>
    service.get("/seo/keywords/research", { params: { keyword } }),

  // 获取追踪关键词
  getTracked: () => service.get("/seo/keywords/track"),

  // 添加追踪关键词
  addTracked: (keyword: string, targetUrl?: string) =>
    service.post("/seo/keywords/track", null, {
      params: { keyword, target_url: targetUrl },
    }),

  // 移除追踪关键词
  removeTracked: (id: number) => service.delete(`/seo/keywords/track/${id}`),

  // 基于内容获取关键词建议
  suggest: (content: string, limit: number = 10) =>
    service.get("/seo/keywords/suggestions", { params: { content, limit } }),

  // 关键词扩展（问题地图）
  expand: (
    seedKeyword: string,
    maxResults = 50,
    language: "zh" | "en" = "zh",
  ) =>
    service.post("/keywords/expand", {
      seed_keyword: seedKeyword,
      max_results: maxResults,
      language,
    }),

  // F10: AI 推测追问（后端 POST /api/v1/keywords/questions/fanout）
  // 走 service（client.ts 拦截器）：成功返回后端响应体 {success, data}，
  // 失败 reject axios error —— 后端 detail 须读 error.response?.data?.detail。
  fanoutQuestions: (params: {
    seed_keyword: string;
    clusters: string[];
    existing_questions: string[];
    max_per_cluster?: number;
  }) => service.post("/keywords/questions/fanout", params),
};
