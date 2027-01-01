/**
 * 数据采集 API 模块
 */
import { service } from "../client";

/** collect API 响应 */
interface CollectResponse {
  collected_count?: number;
  items?: unknown[];
  is_temp?: boolean;
  session_id?: string;
  method_used?: {
    primary?: string;
    fallback_used?: boolean;
    per_platform?: Record<string, string>;
  };
  cost?: number;
  search_keywords?: string[];
  is_keyword_search?: boolean;
  keyword_search_supported?: boolean;
  fallback_warning?: string;
  platform?: string;
  [key: string]: unknown;
}

export const dataCollection = {
  health: () => service.get("/data-collection/health"),

  discardItems: (ids: string[]) =>
    service.delete("/data-collection/temp/items/batch-delete", {
      data: { ids },
    }),

  batchDelete: (ids: Array<number | string>) =>
    service.delete("/data-collection/batch-delete", { data: { ids } }),

  collect: (params: {
    keywords?: string | string[];
    platforms?: string[];
    max_count?: number;
    count?: number;
    date_range?: string | string[] | null;
    dateRange?: string | string[] | null;
    source_type?: string;
    use_ai_optimization?: boolean;
    strategy?: string;
  }): Promise<CollectResponse> => {
    let keywordsArray: string[] = [];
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
    return service.post(
      "/data-collection/collect",
      backendParams,
    ) as Promise<CollectResponse>;
  },

  getList: (params: { page?: number; size?: number; query?: string }) =>
    service.get("/data-collection/list", { params }),

  getDetail: (id: string) =>
    service.get(`/data-collection/${parseInt(id, 10)}`),
  delete: (id: string) =>
    service.delete(`/data-collection/${parseInt(id, 10)}`),
  download: (id: string) =>
    service.get(`/data-collection/${parseInt(id, 10)}/download`, {
      responseType: "blob" as const,
    }),

  collectFromUrl: (params: {
    url: string;
    source_type?: string;
    use_ai_optimization?: boolean;
  }) => service.post("/data-collection/collect-url", params),

  getPlatforms: () => service.get("/data-collection/platforms/list"),
  getServicesStatus: () => service.get("/data-collection/services/status"),

  estimateCost: (params: {
    num_keywords?: number;
    days?: number;
    source_type?: string;
  }) => service.post("/data-collection/cost-estimate", params),

  getPreferences: () => service.get("/data-collection/preferences"),
  savePreferences: (params: {
    autoCollect?: string[];
    alarmEmails?: string[];
  }) => service.post("/data-collection/preferences", params),

  retain: (params: {
    sessionId?: string;
    session_id?: string;
    item_ids?: number[] | null;
    retainAll?: boolean;
    retain_all?: boolean;
  }): Promise<{
    status?: string;
    data?: { retained_count?: number };
    message?: string;
  }> =>
    service.post("/data-collection/retain", {
      session_id: params.sessionId || params.session_id,
      item_ids: params.item_ids || null,
      retain_all: params.retainAll || params.retain_all || false,
    }),

  discardTemp: (
    sessionId: string,
  ): Promise<{
    status?: string;
    data?: { discarded_count?: number };
    message?: string;
  }> => service.delete(`/data-collection/temp/${sessionId}`),

  getTempResults: (
    sessionId: string,
  ): Promise<{ items?: unknown[]; status?: string; message?: string }> =>
    service.get(`/data-collection/temp/${sessionId}`),

  updateTags: (id: string, tags: string[] | string) =>
    service.put(`/data-collection/${parseInt(id, 10)}/tags`, {
      tags: Array.isArray(tags) ? tags : [tags],
    }),
};
