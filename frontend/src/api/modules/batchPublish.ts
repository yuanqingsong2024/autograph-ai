/**
 * 批量发布 API 模块
 *
 * 封装内容批量发布到多平台的能力。
 * 对应后端 backend/routers/batch_publish.py。
 */
import { service } from "../client";

// ============================================================================
// 类型定义（与后端 Pydantic 模型保持一致）
// ============================================================================

/** 发布选项 */
export interface BatchPublishOptions {
  /** 发布为草稿（默认 true） */
  publish_draft?: boolean;
  /** 定时发布时间（ISO 字符串） */
  scheduled_time?: string | null;
  /** 按平台自动适配内容（默认 true） */
  adaptive_content?: boolean;
}

/** 批量发布请求 */
export interface BatchPublishRequest {
  /** 关联内容 ID（可选） */
  content_id?: number | null;
  title: string;
  content: string;
  summary?: string | null;
  tags?: string[];
  image_urls?: string[];
  platforms: string[];
  options?: BatchPublishOptions;
}

/** 单平台发布结果 */
export interface PlatformPublishResult {
  platform: string;
  success: boolean;
  post_id?: string | null;
  url?: string | null;
  error?: string | null;
}

/** 批量发布结果 */
export interface BatchPublishResult {
  batch_id: string;
  status: string;
  total: number;
  success_count: number;
  failed_count: number;
  results: PlatformPublishResult[];
  started_at?: string | null;
  completed_at?: string | null;
  errors: string[];
}

/** 支持的发布平台 */
export interface PlatformInfo {
  id: string;
  name: string;
  configured: boolean;
  limits?: Record<string, unknown>;
}

/** 单平台适配后的内容预览 */
export interface ContentPreview {
  platform: string;
  title: string;
  content: string;
  warnings: string[];
}

// ============================================================================
// API 函数
// ============================================================================

/** 获取支持的发布平台及配置状态 */
export function getPublishPlatforms() {
  return service.get("/batch-publish/platforms");
}

/** 批量发布内容到多个平台 */
export function publishBatch(params: BatchPublishRequest) {
  return service.post("/batch-publish/publish", params);
}

/** 预览各平台适配后的内容 */
export function previewBatch(params: {
  title: string;
  content: string;
  summary?: string | null;
  platforms: string[];
}) {
  return service.post("/batch-publish/preview", params);
}

// ============================================================================
// 聚合导出
// ============================================================================

export const batchPublish = {
  getPlatforms: getPublishPlatforms,
  publish: publishBatch,
  preview: previewBatch,
};
