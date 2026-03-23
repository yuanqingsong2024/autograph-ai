/**
 * 系统与运维 API 模块（配置 + 批量操作 + 排序 + 成本 + 统计 + 热门话题 + 文件）
 */
import { service } from "../client";
import { apiConfig } from "@/config/api";

export const config = {
  health: () => service.get("/api/configs/health"),
  getList: (params) => service.get("/api/configs", { params }),
  get: (configType) => service.get(`/api/configs/${configType}`),
  save: (params) => service.post("/api/configs", params),
  saveByType: (configType, params) =>
    service.post(`/api/configs/saveByType/${configType}`, params),
  test: (configType) => (params) =>
    service.post(`/api/configs/test/${configType}`, params),
  delete: (configType) => service.delete(`/api/configs/${configType}`),
  getSystemInfo: () => service.get("/api/configs/system-info"),
  getDbStats: () => service.get("/api/configs/db-stats"),
  getTypes: () => service.get("/api/configs/types"),
  backup: () => service.post("/api/configs/backup"),
  restore: (params) => service.post("/api/configs/restore", params),
  getVersion: () => service.get("/api/configs/version"),
};

export const batch = {
  health: () => service.get("/api/batch/health"),
  delete: (params) => service.post("/api/batch/delete", params),
  publish: (params) => service.post("/api/batch/publish", params),
  update: (params) => service.post("/api/batch/update", params),
  validate: (params) => service.post("/api/batch/validate", params),
  getOperations: () => service.get("/api/batch/operations"),
};

export const sort = {
  updateOrder: (module, items) =>
    service.put(`/api/${module}/order`, { items }),
  getOrder: (module) => service.get(`/api/${module}/order`),
  resetOrder: (module) => service.post(`/api/${module}/order/reset`),
};

export const cost = {
  getSummary: (params) => service.get("/api/cost-stats/summary", { params }),
  getTrend: (params) => service.get("/api/cost-stats/trend", { params }),
  getReport: (params) => service.get("/api/cost-stats/report", { params }),
  getAlerts: () => service.get("/api/cost-stats/alerts"),
  getAlertConfig: () => service.get("/api/cost-stats/alert-config"),
  updateAlertConfig: (params) =>
    service.post("/api/cost-stats/alert-config", params),
  estimateCost: (params) => service.get("/api/cost-stats/estimate", { params }),
  recordCost: (params) => service.post("/api/cost-stats/record", params),
  clearRecords: () => service.delete("/api/cost-stats/records"),
};

export const statistics = {
  getUserStats: () => service.get("/api/statistics/user"),
  getGrowthStats: () => service.get("/api/statistics/growth"),
};

export const trending = {
  getTopics: (params) => service.get("/api/trending/topics", { params }),
  getPlatforms: () => service.get("/api/trending/platforms"),
  refresh: (platform) =>
    service.post("/api/trending/refresh", null, { params: { platform } }),
};

// 文件操作
export const file = {
  upload: (fileObj, folder = null, onProgress) => {
    const formData = new FormData();
    formData.append("file", fileObj);
    if (folder) formData.append("folder", folder);
    return service.post(apiConfig.file.upload, formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          onProgress(
            Math.round((progressEvent.loaded * 100) / progressEvent.total),
          );
        }
      },
    });
  },
  uploadMultiple: (files, folder = null, onProgress) => {
    const formData = new FormData();
    files.forEach((f) => formData.append("files", f));
    if (folder) formData.append("folder", folder);
    return service.post(apiConfig.file.uploadMultiple, formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          onProgress(
            Math.round((progressEvent.loaded * 100) / progressEvent.total),
          );
        }
      },
    });
  },
  download: (objectName, filename) =>
    service
      .get(`${apiConfig.file.download}/${objectName}`, {
        responseType: "blob",
      })
      .then((response) => {
        const blob = new Blob([response.data]);
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = downloadUrl;
        link.download = filename || objectName.split("/").pop() || "download";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
      }),
  delete: (objectName) =>
    service.delete(`${apiConfig.file.delete}/${objectName}`),
  getList: (prefix = "", limit = 100, offset = 0) =>
    service.get(apiConfig.file.list, { params: { prefix, limit, offset } }),
  getInfo: (objectName) => service.get(`${apiConfig.file.info}/${objectName}`),
  getPresignedUrl: (objectName, expires = 3600) =>
    service.get(`${apiConfig.file.presignedUrl}/${objectName}`, {
      params: { expires },
    }),
};
