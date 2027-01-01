/**
 * 内容管理 API 模块（发布 + 模板 + 版本控制）
 */
import { service } from "../client";

interface ListParams {
  page?: number;
  size?: number;
  query?: string;
}
interface TemplateParams {
  page?: number;
  size?: number;
  category?: string;
}

/** 发布单平台参数（对应后端 /api/publishing/publish） */
export interface PublishParams {
  content_id: string;
  platform: string;
}

/** 批量发布参数（对应后端 /api/publishing/batch-publish） */
export interface BatchPublishParams {
  items: PublishParams[];
}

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
  health: () => service.get("/publishing/health"),

  publish: (params: PublishParams) =>
    service.post("/publishing/publish", params),

  batchPublish: (params: BatchPublishParams) =>
    service.post("/publishing/batch-publish", params),

  getList: (params: ListParams) => service.get("/publishing/list", { params }),

  getDetail: (id: string) =>
    service.get(`/publishing/record/${parseInt(id, 10)}`),

  delete: (id: string) =>
    service.delete(`/publishing/record/${parseInt(id, 10)}`),

  deleteRecord: (id: string) =>
    service.delete(`/publishing/record/${parseInt(id, 10)}`),

  getPlatforms: () => service.get("/publishing/platforms/list"),

  getStats: () => service.get("/publishing/stats/overview"),
};

export const templates = {
  getCategories: () => service.get("/templates/categories"),

  getList: (params?: TemplateParams) =>
    service.get("/templates/list", { params }),

  getDetail: (templateId: string) => service.get(`/templates/${templateId}`),

  create: (params: { name: string; content: string; category?: string }) =>
    service.post("/templates", params),

  update: (
    templateId: string,
    params: { name?: string; content?: string; category?: string },
  ) => service.put(`/templates/${templateId}`, params),

  delete: (templateId: string) => service.delete(`/templates/${templateId}`),
};

export const versions = {
  getHistory: (contentId: string, params?: { page?: number }) =>
    service.get(`/versions/history/${contentId}`, { params }),

  getDetail: (contentId: string, version: string) =>
    service.get(`/versions/detail/${contentId}/${version}`),

  compare: (contentId: string, params: { left: string; right: string }) =>
    service.get(`/versions/compare/${contentId}`, { params }),

  restore: (params: { contentId: string; version: string }) =>
    service.post("/versions/restore", params),

  create: (params: { contentId: string; content: string }) =>
    service.post("/versions/create", params),
};
