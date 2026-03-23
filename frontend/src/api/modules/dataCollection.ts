/**
 * 数据采集 API 模块
 */
import { service } from "../client";

export const dataCollection = {
  health: () => service.get("/api/data-collection/health"),
  batchDelete: (ids) =>
    service.delete("/api/data-collection/batch-delete", { data: { ids } }),
  collect: (params) => {
    let keywordsArray = [];
    if (params.keywords) {
      if (Array.isArray(params.keywords)) {
        keywordsArray = params.keywords.filter((k) => k && k.trim());
      } else if (typeof params.keywords === "string") {
        keywordsArray = params.keywords
          .split(/[,，\s]+/)
          .map((k) => k.trim())
          .filter((k) => k);
      }
    }
    const backendParams = {
      platforms: params.platforms || ["weibo"],
      keywords: keywordsArray,
      max_count: params.max_count || params.count || 10,
      date_range: params.date_range || params.dateRange || null,
      source_type: params.source_type || "auto",
      use_ai_optimization: params.use_ai_optimization || false,
      strategy: params.strategy || "auto",
    };
    return service.post("/api/data-collection/collect", backendParams);
  },
  getList: (params) => service.get("/api/data-collection/list", { params }),
  getDetail: (id) => service.get(`/api/data-collection/${parseInt(id)}`),
  delete: (id) => service.delete(`/api/data-collection/${parseInt(id)}`),
  download: (id) =>
    service.get(`/api/data-collection/${parseInt(id)}/download`, {
      responseType: "blob",
    }),
  collectFromUrl: (params) =>
    service.post("/api/data-collection/custom-url", params),
  getPlatforms: () => service.get("/api/data-collection/platforms/list"),
  getServicesStatus: () => service.get("/api/data-collection/services/status"),
  estimateCost: (params) =>
    service.post("/api/data-collection/cost-estimate", params),
  getPreferences: () => service.get("/api/data-collection/preferences"),
  savePreferences: (params) =>
    service.post("/api/data-collection/preferences", params),
  retain: (params) =>
    service.post("/api/data-collection/retain", {
      session_id: params.sessionId || params.session_id,
      item_ids: params.itemIds || params.item_ids || null,
      retain_all: params.retainAll || params.retain_all || false,
    }),
  discardTemp: (sessionId) =>
    service.delete(`/api/data-collection/temp/${sessionId}`),
  getTempResults: (sessionId) =>
    service.get(`/api/data-collection/temp/${sessionId}`),
  updateTags: (id, tags) =>
    service.put(`/api/data-collection/${parseInt(id)}/tags`, { tags }),
};
