/**
 * AI 相关 API 模块（AI 生成 + AI 模型管理）
 */
import { service, aiService } from "../client";

export const aiGeneration = {
  health: () => service.get("/api/ai-generation/health"),
  generateTitle: (params: any) =>
    aiService.post("/api/ai-generation/generate-title", params),
  generateContent: (params: any) =>
    aiService.post("/api/ai-generation/generate-content", params),
  optimizeContent: (params: any) =>
    aiService.post("/api/ai-generation/optimize-content", params),
  generateImage: (params: any) =>
    aiService.post("/api/ai-generation/generate-image", params),
  generateImageAsync: (params: any) =>
    aiService.post("/api/ai-generation/generate-image/async", params),
  getTaskStatus: (taskId: string) =>
    aiService.get(`/api/ai-generation/task/${taskId}`),
  optimizePrompt: (params: any) =>
    aiService.post("/api/ai-generation/prompt/optimize", params),
  generateSummary: (params: any) =>
    aiService.post("/api/ai-generation/generate-summary", params),
  saveVersion: (id: any, params: any) => 
    service.post(`/api/ai-generation/content/${id}/versions`, params),
  getVersions: (id: any) => 
    service.get(`/api/ai-generation/content/${id}/versions`),
  getList: (params: any) => service.get("/api/ai-generation/list", { params }),
  getDetail: (id: any) => service.get(`/api/ai-generation/${parseInt(id)}`),
  delete: (id: any) => service.delete(`/api/ai-generation/${parseInt(id)}`),
  getStyles: () => service.get("/api/ai-generation/config/styles"),
  getTypes: () => service.get("/api/ai-generation/config/types"),
};

export const aiModels = {
  getModels: () => service.get("/api/configs/ai/models"),
  getModelInfo: (modelName: any) =>
    service.get(`/api/configs/ai/models/${modelName}`),
  getModelApiKey: (modelName: any) =>
    service.get(`/api/configs/ai/models/${modelName}/api-key`),
  createModel: (params: any) => service.post("/api/configs/ai/models", params),
  updateModel: (modelName: any, params: any) =>
    service.put(`/api/configs/ai/models/${modelName}`, params),
  deleteModel: (modelName: any) =>
    service.delete(`/api/configs/ai/models/${modelName}`),
  setDefaultModel: (modelName: any) =>
    service.post(`/api/configs/ai/models/${modelName}/set-default`),
  testModel: (modelName: any) =>
    service.post(`/api/configs/ai/models/${modelName}/test`),
  generateText: (params: any) => aiService.post("/api/ai/generate", params),
  chatCompletion: (params: any) => aiService.post("/api/ai/chat", params),
  getProviders: () => service.get("/api/ai/providers"),
  getUsageStats: () => service.get("/api/ai/usage/stats"),
  healthCheck: () => service.get("/api/ai/health"),
};
