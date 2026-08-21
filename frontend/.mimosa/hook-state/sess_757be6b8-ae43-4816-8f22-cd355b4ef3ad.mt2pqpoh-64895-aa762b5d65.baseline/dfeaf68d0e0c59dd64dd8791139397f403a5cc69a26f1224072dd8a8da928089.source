/**
 * 内容管理 API 模块（发布 + 模板 + 版本控制）
 */
import { service } from "../client";

interface ListParams { page?: number; size?: number; query?: string }
interface TemplateParams { page?: number; size?: number; category?: string }

/** 发布单平台参数（对应后端 /api/publishing/publish） */
export interface PublishParams { content_id: string; platform: string }

/** 批量发布参数（对应后端 /api/publishing/batch-publish） */
export interface BatchPublishParams { items: PublishParams[] }

/** 发布记录详情 */
export interface PublishRecord {
  id: number;
  content_id: string;
  platform: string;
  title: string;
  status: string;
  url?: string;
  error_message?: string;
  published_at?: string;
  created_at: string;
}

/** 发布统计数据 */
export interface PublishStats {
  todayPublished: number;
  monthlyPublished: number;
  successRate: number;
  totalPublished: number;
}

export const publishing = {
  health: () => service.get("/api/publishing/health"),

  publish: (params: PublishParams) => service.post("/api/publishing/publish", params),

  batchPublish: (params: BatchPublishParams) =>
    service.post("/api/publishing/batch-publish", params),

  getList: (params: ListParams) => service.get("/api/publishing/list", { params }),

  getDetail: (id: string) => service.get(`/api/publishing/${parseInt(id, 10)}`),

  delete: (id: string) => service.delete(`/api/publishing/delete/${parseInt(id, 10)}`),

  deleteRecord: (id: string) =>
    service.delete(`/api/publishing/delete/${parseInt(id, 10)}`),

  getPlatforms: () => service.get("/api/publishing/platforms/list"),

  getStats: () => service.get("/api/publishing/stats/overview"),
};

export const templates = {
  getCategories: () => service.get("/api/templates/categories"),

  getList: (params: TemplateParams) => service.get("/api/templates/list", { params }),

  getDetail: (templateId: string) => service.get(`/api/templates/detail/${templateId}`),

  create: (params: { name: string; content: string; category?: string }) =>
    service.post("/api/templates/create", params),

  update: (templateId: string, params: { name?: string; content?: string; category?: string }) =>
    service.put(`/api/templates/${templateId}`, params),

  delete: (templateId: string) => service.delete(`/api/templates/${templateId}`),

  apply: (params: { templateId: string; variables: Record<string, string> }) =>
    service.post("/api/templates/apply", params),

  rate: (params: { templateId: string; score: number }) =>
    service.post("/api/templates/rate", params),

  toggleFavorite: (templateId: string) =>
    service.post(`/api/templates/favorite/${templateId}`),

  getFavorites: (params: ListParams) => service.get("/api/templates/favorites", { params }),

  getFeatured: (limit = 10) =>
    service.get("/api/templates/featured", { params: { limit } }),

  getPopular: (limit = 10) =>
    service.get("/api/templates/popular", { params: { limit } }),
};

export const versions = {
  getHistory: (contentId: string, params?: { page?: number }) =>
    service.get(`/api/versions/history/${contentId}`, { params }),

  getDetail: (contentId: string, version: string) =>
    service.get(`/api/versions/detail/${contentId}/${version}`),

  compare: (contentId: string, params: { left: string; right: string }) =>
    service.get(`/api/versions/compare/${contentId}`, { params }),

  restore: (params: { contentId: string; version: string }) =>
    service.post("/api/versions/restore", params),

  create: (params: { contentId: string; content: string }) =>
    service.post("/api/versions/create", params),
};
