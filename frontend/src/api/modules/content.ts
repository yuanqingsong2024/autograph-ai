/**
 * 内容管理 API 模块（发布 + 模板 + 版本控制）
 */
import { service } from "../client";

export const publishing = {
  health: () => service.get("/api/publishing/health"),
  publish: (params) => service.post("/api/publishing/publish", params),
  batchPublish: (params) =>
    service.post("/api/publishing/batch-publish", params),
  getList: (params) => service.get("/api/publishing/list", { params }),
  getDetail: (id) => service.get(`/api/publishing/${parseInt(id)}`),
  delete: (id) => service.delete(`/api/publishing/delete/${parseInt(id)}`),
  deleteRecord: (id) =>
    service.delete(`/api/publishing/delete/${parseInt(id)}`),
  getPlatforms: () => service.get("/api/publishing/platforms/list"),
  getStats: () => service.get("/api/publishing/stats/overview"),
};

export const templates = {
  getCategories: () => service.get("/api/templates/categories"),
  getList: (params) => service.get("/api/templates/list", { params }),
  getDetail: (templateId) => service.get(`/api/templates/detail/${templateId}`),
  create: (params) => service.post("/api/templates/create", params),
  update: (templateId, params) =>
    service.put(`/api/templates/${templateId}`, params),
  delete: (templateId) => service.delete(`/api/templates/${templateId}`),
  apply: (params) => service.post("/api/templates/apply", params),
  rate: (params) => service.post("/api/templates/rate", params),
  toggleFavorite: (templateId) =>
    service.post(`/api/templates/favorite/${templateId}`),
  getFavorites: (params) => service.get("/api/templates/favorites", { params }),
  getFeatured: (limit = 10) =>
    service.get("/api/templates/featured", { params: { limit } }),
  getPopular: (limit = 10) =>
    service.get("/api/templates/popular", { params: { limit } }),
};

export const versions = {
  getHistory: (contentId, params) =>
    service.get(`/api/versions/history/${contentId}`, { params }),
  getDetail: (contentId, version) =>
    service.get(`/api/versions/detail/${contentId}/${version}`),
  compare: (contentId, params) =>
    service.get(`/api/versions/compare/${contentId}`, { params }),
  restore: (params) => service.post("/api/versions/restore", params),
  create: (params) => service.post("/api/versions/create", params),
};
