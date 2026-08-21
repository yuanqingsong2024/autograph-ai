/**
 * AI 相关 API 模块（AI 生成 + AI 模型管理）
 */
import { service, aiService } from "../client";

interface ListParams { page?: number; size?: number; keyword?: string }

export const aiGeneration = {
  health: () => service.get("/api/ai-generation/health"),

  generateTitle: (params: Record<string, unknown>) =>
    aiService.post("/api/ai-generation/generate-title", params),

  generateContent: (params: Record<string, unknown>) =>
    aiService.post("/api/ai-generation/generate-content", params),

  optimizeContent: (params: Record<string, unknown>) =>
    aiService.post("/api/ai-generation/optimize-content", params),

  generateImage: (params: Record<string, unknown>) =>
    aiService.post("/api/ai-generation/generate-image", params),

  generateImageAsync: (params: Record<string, unknown>) =>
    aiService.post("/api/ai-generation/generate-image/async", params),

  getTaskStatus: (taskId: string) =>
    aiService.get(`/api/ai-generation/task/${taskId}`),

  optimizePrompt: (params: Record<string, unknown>) =>
    aiService.post("/api/ai-generation/prompt/optimize", params),

  generateSummary: (params: Record<string, unknown>) =>
    aiService.post("/api/ai-generation/generate-summary", params),

  saveVersion: (id: string, params: Record<string, unknown>) =>
    service.post(`/api/ai-generation/content/${id}/versions`, params),

  getVersions: (id: string) =>
    service.get(`/api/ai-generation/content/${id}/versions`),

  getList: (params: ListParams) => service.get("/api/ai-generation/list", { params }),

  getDetail: (id: string) =>
    service.get(`/api/ai-generation/${parseInt(id, 10)}`),

  delete: (id: string) =>
    service.delete(`/api/ai-generation/${parseInt(id, 10)}`),

  getStyles: () => service.get("/api/ai-generation/config/styles"),
  getTypes: () => service.get("/api/ai-generation/config/types"),
};

export const aiModels = {
  getModels: () => service.get("/api/configs/ai/models"),

  getModelInfo: (modelName: string) =>
    service.get(`/api/configs/ai/models/${modelName}`),

  getModelApiKey: (modelName: string) =>
    service.get(`/api/configs/ai/models/${modelName}/api-key`),

  createModel: (params: Record<string, unknown>) =>
    service.post("/api/configs/ai/models", params),

  updateModel: (modelName: string, params: Record<string, unknown>) =>
    service.put(`/api/configs/ai/models/${modelName}`, params),

  deleteModel: (modelName: string) =>
    service.delete(`/api/configs/ai/models/${modelName}`),

  setDefaultModel: (modelName: string) =>
    service.post(`/api/configs/ai/models/${modelName}/set-default`),

  testModel: (modelName: string) =>
    service.post(`/api/configs/ai/models/${modelName}/test`),

  generateText: (params: Record<string, unknown>) =>
    aiService.post("/api/ai/generate", params),

  chatCompletion: (params: Record<string, unknown>) =>
    aiService.post("/api/ai/chat", params),

  getProviders: () => service.get("/api/ai/providers"),
  getUsageStats: () => service.get("/api/ai/usage/stats"),
  healthCheck: () => service.get("/api/ai/health"),
};
