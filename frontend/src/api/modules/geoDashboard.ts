/**
 * GEO 仪表盘和监控 API 模块
 */
import { service } from "../client";

// ============================================================================
// GEO 仪表盘
// ============================================================================

export interface GEOOverview {
  total_content: number;
  avg_geo_score: number;
  brand_mentions_this_week: number;
  ai_citations: number;
}

export interface EEATScores {
  experience: number;
  expertise: number;
  authoritativeness: number;
  trustworthiness: number;
}

export interface PlatformMention {
  platform: string;
  provider: string;
  status: "active" | "inactive" | "coming_soon";
  last_checked?: string;
}

export interface BrandMention {
  id: number;
  platform: string;
  query: string;
  content_excerpt: string;
  cited: boolean;
  sentiment: "positive" | "negative" | "neutral";
  created_at: string;
}

export interface EEATAnalysis {
  content_id?: number;
  scores: {
    experience: { score: number; status: string; suggestions: string[] };
    expertise: { score: number; status: string; suggestions: string[] };
    authoritativeness: { score: number; status: string; suggestions: string[] };
    trustworthiness: { score: number; status: string; suggestions: string[] };
  };
  overall_score: number;
  recommendations: { type: string; priority: string; suggestion: string }[];
}

export const geoDashboard = {
  // 获取 GEO 概览
  getOverview: () => service.get("/geo/dashboard/overview"),

  // 获取品牌引用列表
  getMentions: (limit: number = 20) =>
    service.get("/geo/dashboard/brand-mentions", { params: { limit } }),

  // 获取支持的 AI 平台
  getPlatforms: () => service.get("/geo/dashboard/platforms"),

  // 获取 E-E-A-T 分析
  getEEAT: (contentId?: number) =>
    service.get("/geo/dashboard/eeat-analysis", {
      params: contentId ? { content_id: contentId } : undefined,
    }),

  // 检查品牌引用
  checkBrand: (brandName: string, platform: string) =>
    service.post("/geo/dashboard/check-brand", null, {
      params: { brand_name: brandName, platform },
    }),
};

// ============================================================================
// 品牌追踪
// ============================================================================

export interface BrandTrack {
  id: number;
  name: string;
  website?: string;
  mentions_count: number;
  last_checked?: string;
  status: string;
}

export interface BrandMentionTrend {
  date: string;
  mentions: number;
  positive: number;
  negative: number;
  neutral: number;
}

export const brandTracking = {
  // 获取追踪品牌列表
  getTracked: () =>
    service.get<{ brands: BrandTrack[] }>("/geo/tracked-brands"),

  // 添加追踪品牌
  add: (name: string, website?: string) =>
    service.post<{ id: number }>("/geo/tracked-brands", null, {
      params: { name, website },
    }),

  // 移除追踪
  remove: (id: number) => service.delete(`/geo/tracked-brands/${id}`),

  // 获取品牌趋势
  getTrend: (id: number, days: number = 30) =>
    service.get<{ trend: BrandMentionTrend[] }>(
      `/geo/tracked-brands/${id}/trend`,
      {
        params: { days },
      },
    ),

  // 获取品牌引用详情
  getMentions: (id: number, limit: number = 50) =>
    service.get<{ mentions: BrandMention[] }>(
      `/geo/tracked-brands/${id}/mentions`,
      {
        params: { limit },
      },
    ),
};

// ============================================================================
// AI 搜索监控
// ============================================================================

export interface AIMonitorConfig {
  id: string;
  name: string;
  provider: string;
  status: "active" | "inactive" | "coming_soon";
}

export const aiMonitoring = {
  // 获取监控配置
  getConfigs: () =>
    service.get<{ configs: AIMonitorConfig[] }>("/geo/monitor/configs"),

  // 更新配置
  updateConfig: (id: string, enabled: boolean) =>
    service.put(`/geo/monitor/configs/${id}`, { enabled }),

  // 手动检查
  checkNow: (brand: string) =>
    service.post<{ job_id: string }>("/geo/monitor/check", { brand }),
};
