/**
 * 存储管理 API 模块
 *
 * 对应后端 /api/v1/storage/* 端点（健康检查 / 统计 / 配置 / 缓存 / 文件）
 * 响应为 { success, timestamp, <数据键> }，非 BaseResponse 信封
 */
import { service } from "../client";

export interface StorageHealthStatus {
  overall_healthy: boolean;
  strategy: string;
  active_storage: string;
  storages: Record<string, Record<string, unknown>>;
}

export interface StorageBackendStats {
  storage_type: string;
  healthy?: boolean;
  endpoint?: string;
  bucket?: string;
  base_path?: string;
  total_files?: number;
  total_size_bytes?: number;
  total_size_mb?: number;
}

export interface StorageInfo {
  strategy: string;
  available_storages: string[];
  active_storage: string;
  minio_configured: boolean;
  local_configured: boolean;
  health_check_config?: Record<string, unknown>;
}

export const storage = {
  /** 存储健康状态 */
  health: () =>
    service.get<{
      success: boolean;
      health_status: StorageHealthStatus;
      timestamp: string;
    }>("/storage/health"),

  /** 存储使用统计 */
  stats: () =>
    service.get<{
      success: boolean;
      stats: {
        strategy: string;
        storages: Record<string, StorageBackendStats>;
      };
      timestamp: string;
    }>("/storage/stats"),

  /** 存储配置信息 */
  info: () =>
    service.get<{ success: boolean; info: StorageInfo; timestamp: string }>(
      "/storage/info",
    ),

  /** 缓存信息 */
  cacheInfo: () =>
    service.get<{
      success: boolean;
      cache: Record<string, unknown>;
      timestamp: string;
    }>("/storage/cache-info"),

  /** 文件列表 */
  files: () =>
    service.get<{
      success: boolean;
      files: Array<Record<string, unknown>>;
      timestamp: string;
    }>("/storage/files"),

  /** 强制刷新健康检查 */
  refreshHealth: () =>
    service.post<{
      success: boolean;
      health_status: StorageHealthStatus;
      timestamp: string;
    }>("/storage/health/refresh"),
};
