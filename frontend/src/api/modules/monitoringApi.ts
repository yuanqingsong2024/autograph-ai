/**
 * 系统监控 API 模块
 *
 * 对应后端 /api/v1/monitoring/* 端点（服务指标 / 成本摘要 / 告警 / 系统信息）
 * 返回 { success, timestamp, <数据键> }（非 BaseResponse 信封）
 */
import { service } from "../client";

export interface MonitoringMetric {
  service_name: string;
  endpoint: string;
  total_calls: number;
  success_count: number;
  failure_count: number;
  success_rate: number;
  average_duration: number;
  total_cost: number;
  average_cost: number;
  last_call_time: string | null;
  recent_errors: string[];
}

export interface CostSummary {
  period: string;
  date?: string;
  month?: string;
  total_cost: number;
  budget?: number;
  limit?: number;
  percentage?: number;
  remaining?: number;
}

export interface MonitoringAlert {
  id?: string | number;
  level: string;
  message: string;
  created_at?: string;
  [key: string]: unknown;
}

export interface SystemInfo {
  cpu: { count: number; percent_total: number; percent_per_core: number[] };
  memory: {
    total_mb: number;
    available_mb: number;
    used_mb: number;
    percent: number;
  };
  disk: { total_gb: number; used_gb: number; free_gb: number; percent: number };
  process: {
    memory_rss_mb: number;
    memory_vms_mb: number;
    cpu_percent: number;
  };
}

export const monitoring = {
  /** 获取服务调用指标 */
  metrics: (serviceName?: string) =>
    service.get<{
      success: boolean;
      metrics: Record<string, MonitoringMetric>;
      timestamp?: string;
    }>("/monitoring/metrics", {
      params: serviceName ? { service: serviceName } : undefined,
    }),

  /** 获取成本摘要 */
  costSummary: (period = "month") =>
    service.get<{ success: boolean; summary: CostSummary; timestamp?: string }>(
      "/monitoring/cost-summary",
      {
        params: { period },
      },
    ),

  /** 获取告警列表 */
  alerts: (limit = 10) =>
    service.get<{
      success: boolean;
      alerts: MonitoringAlert[];
      count: number;
      timestamp?: string;
    }>("/monitoring/alerts", { params: { limit } }),

  /** 获取系统信息 */
  systemInfo: () =>
    service.get<{
      success: boolean;
      system: SystemInfo;
      environment?: Record<string, unknown>;
      timestamp?: string;
    }>("/monitoring/system-info"),
};
