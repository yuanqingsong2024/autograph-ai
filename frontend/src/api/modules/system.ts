/**
 * 系统与运维 API 模块（配置 + 批量操作 + 排序 + 成本 + 统计 + 热门话题 + 文件）
 */
import { service } from "../client";
import { apiConfig } from "@/config/api";

export const config = {
  health: () => service.get("/api/configs/health"),
  getList: (params: { page?: number; size?: number }) =>
    service.get("/api/configs", { params }),
  get: (configType: string) => service.get(`/api/configs/${configType}`),
  save: (params: { type: string; value: unknown }) =>
    service.post("/api/configs", params),
  saveByType: (
    configType: string,
    params: Record<string, unknown>
  ) => service.post(`/api/configs/saveByType/${configType}`, params),
  test:
    (configType: string) => (params: Record<string, unknown>) =>
      service.post(`/api/configs/test/${configType}`, params),
  delete: (configType: string) => service.delete(`/api/configs/${configType}`),
  getSystemInfo: () => service.get("/api/configs/system-info"),
  getDbStats: () => service.get("/api/configs/db-stats"),
  getTypes: () => service.get("/api/configs/types"),
  backup: () => service.post("/api/configs/backup"),
  restore: (params: { backup_id: string }) =>
    service.post("/api/configs/restore", params),
  getVersion: () => service.get("/api/configs/version"),
};

export const batch = {
  health: () => service.get("/api/batch/health"),
  delete: (params: { ids: Array<number | string> }) =>
    service.post("/api/batch/delete", params),
  publish: (params: { items: Array<Record<string, unknown>> }) =>
    service.post("/api/batch/publish", params),
  update: (params: { ids: Array<number | string>; updates: Record<string, unknown> }) =>
    service.post("/api/batch/update", params),
  validate: (params: { items: Array<Record<string, unknown>> }) =>
    service.post("/api/batch/validate", params),
  getOperations: () => service.get("/api/batch/operations"),
};

export const sort = {
  updateOrder: (module: string, items: Array<{ id: string | number; order: number }>) =>
    service.put(`/api/${module}/order`, { items }),
  getOrder: (module: string) => service.get(`/api/${module}/order`),
  resetOrder: (module: string) => service.post(`/api/${module}/order/reset`),
};

export const cost = {
  getSummary: (params: { start_date?: string; end_date?: string }) =>
    service.get("/api/cost-stats/summary", { params }),
  getTrend: (params: { start_date?: string; end_date?: string; granularity?: string }) =>
    service.get("/api/cost-stats/trend", { params }),
  getReport: (params: { start_date: string; end_date: string; format?: string }) =>
    service.get("/api/cost-stats/report", { params }),
  getAlerts: () => service.get("/api/cost-stats/alerts"),
  getAlertConfig: () => service.get("/api/cost-stats/alert-config"),
  updateAlertConfig: (params: { threshold?: number; emails?: string[] }) =>
    service.post("/api/cost-stats/alert-config", params),
  estimateCost: (params: { keywords?: number; days?: number; platforms?: string[] }) =>
    service.get("/api/cost-stats/estimate", { params }),
  recordCost: (params: { amount: number; type: string; description?: string }) =>
    service.post("/api/cost-stats/record", params),
  clearRecords: () => service.delete("/api/cost-stats/records"),
};

export const statistics = {
  getUserStats: () => service.get("/api/statistics/user"),
  getGrowthStats: () => service.get("/api/statistics/growth"),
};

export const trending = {
  getTopics: (params: { platform?: string; limit?: number }) =>
    service.get("/api/trending/topics", { params }),
  getPlatforms: () => service.get("/api/trending/platforms"),
  refresh: (platform: string) =>
    service.post("/api/trending/refresh", null, { params: { platform } }),
};

// 文件操作
export const file = {
  upload: (fileObj: File, folder?: string | null, onProgress?: (pct: number) => void) => {
    const formData = new FormData();
    formData.append("file", fileObj);
    if (folder) formData.append("folder", folder);
    return service.post(apiConfig.file.upload, formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          onProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total));
        }
      },
    });
  },
  uploadMultiple: (
    files: File[],
    folder?: string | null,
    onProgress?: (pct: number) => void
  ) => {
    const formData = new FormData();
    files.forEach((f) => formData.append("files", f));
    if (folder) formData.append("folder", folder);
    return service.post(apiConfig.file.uploadMultiple, formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          onProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total));
        }
      },
    });
  },
  download: (objectName: string, filename?: string) =>
    service
      .get(`${apiConfig.file.download}/${objectName}`, { responseType: "blob" as const })
      .then((response) => {
        const blob = new Blob([(response as unknown as { data: Blob }).data]);
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = downloadUrl;
        link.download = filename || objectName.split("/").pop() || "download";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
      }),
  delete: (objectName: string) =>
    service.delete(`${apiConfig.file.delete}/${objectName}`),
  getList: (prefix = "", limit = 100, offset = 0) =>
    service.get(apiConfig.file.list, { params: { prefix, limit, offset } }),
  getInfo: (objectName: string) =>
    service.get(`${apiConfig.file.info}/${objectName}`),
  getPresignedUrl: (objectName: string, expires = 3600) =>
    service.get(`${apiConfig.file.presignedUrl}/${objectName}`, {
      params: { expires },
    }),
};
