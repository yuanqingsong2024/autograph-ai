/**
 * Dashboard API 模块
 */
import { service } from "../client";

export interface DashboardSummary {
  pending_publish: {
    value: number | null;
    available: boolean;
    source?: string;
    definition?: string;
    reason?: string;
  };
  keyword_opportunities: {
    value: number | null;
    available: boolean;
    source?: string;
    reason?: string;
    window?: {
      timezone: string;
      start: string;
      end: string;
    };
    property?: string;
    total_potential_clicks?: number;
  };
  geo_average_score: {
    value: number | null;
    available: boolean;
    unit?: string;
    source?: string;
    reason?: string;
    report_id?: number;
    audit_time?: string;
    analyzed_pages?: number;
  };
  refreshed_at: string;
}

export const dashboard = {
  /**
   * 获取 Dashboard 聚合数据
   * @param params 可选参数
   * @param params.timezone 时区，默认 Asia/Shanghai
   * @param params.week_start 本周开始日期 (YYYY-MM-DD)
   * @param params.force_refresh 是否强制刷新（跳过缓存）
   */
  getSummary: (params?: {
    timezone?: string;
    week_start?: string;
    force_refresh?: boolean;
  }) => service.get<{ data: DashboardSummary }>("/dashboard/summary", { params }),
};

export default dashboard;
