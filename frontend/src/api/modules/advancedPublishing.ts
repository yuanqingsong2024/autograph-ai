/**
 * 高级发布 API 模块
 * 包含查封规避、调度发布、发布历史等功能
 */
import { service as request } from "@/api/client";

// ============================================================================
// 查封规避相关
// ============================================================================

export interface RiskCheckResult {
  risk_level: "low" | "medium" | "high" | "critical";
  score: number;
  issues: string[];
  suggestions: string[];
}

export interface AvoidanceResult {
  modified_content: string;
  applied_strategies: string[];
}

export interface PlatformLimits {
  value: string;
  label: string;
  daily_limit: number;
  hourly_limit: number;
  min_interval_minutes: number;
}

/**
 * 获取平台限制信息
 */
export function getPlatformLimits() {
  return request.get<{ platforms: PlatformLimits[] }>("/publishing/limits");
}

/**
 * 检测内容风险
 */
export function checkContentRisk(data: { content: string; platform: string }) {
  return request.post<RiskCheckResult>("/publishing/risk-check", data);
}

/**
 * 应用规避策略
 */
export function applyAvoidance(data: { content: string; platform: string }) {
  return request.post<AvoidanceResult>("/publishing/apply-avoidance", data);
}

/**
 * 获取发布排期建议
 */
export function getScheduleRecommendation(platform: string, count: number = 5) {
  return request.get<{ schedule: string[]; platform: string; count: number }>(
    "/publishing/schedule-recommendation",
    { params: { platform, count } },
  );
}

// ============================================================================
// 调度发布相关
// ============================================================================

export interface PublishTask {
  id: string;
  platform: string;
  content: string;
  title?: string;
  scheduled_time?: string;
  status: "pending" | "success" | "failed" | "partial" | "cancelled";
  result?: any;
  error?: string;
  retry_count: number;
  created_at: string;
}

export interface ScheduleJob {
  id: string;
  name: string;
  status: "pending" | "running" | "completed" | "failed" | "cancelled";
  total_tasks: number;
  completed_tasks: number;
  progress: number;
  tasks: PublishTask[];
}

/**
 * 调度单个发布任务
 */
export function schedulePublish(data: {
  platform: string;
  content: string;
  title?: string;
  scheduled_time?: string;
}) {
  return request.post<{ task_id: string }>("/publishing/schedule", data);
}

/**
 * 批量调度发布任务
 */
export function scheduleBatchPublish(data: {
  name?: string;
  tasks: {
    platform: string;
    content: string;
    title?: string;
    scheduled_time?: string;
  }[];
}) {
  return request.post<{ job_id: string; task_count: number }>(
    "/publishing/schedule-batch",
    data,
  );
}

/**
 * 获取任务状态
 */
export function getTaskStatus(taskId: string) {
  return request.get<PublishTask>(`/publishing/status/${taskId}`);
}

/**
 * 获取任务组状态
 */
export function getJobStatus(jobId: string) {
  return request.get<ScheduleJob>(`/publishing/job/${jobId}`);
}

/**
 * 取消发布任务
 */
export function cancelTask(taskId: string) {
  return request.delete<void>(`/publishing/cancel/${taskId}`);
}

/**
 * 取消任务组
 */
export function cancelJob(jobId: string) {
  return request.delete<void>(`/publishing/cancel-job/${jobId}`);
}

// ============================================================================
// 发布历史相关
// ============================================================================

/**
 * 获取发布历史
 */
export function getPublishHistory(limit: number = 50) {
  return request.get<{ history: PublishTask[] }>("/publishing/history", {
    params: { limit },
  });
}

/**
 * 获取待执行任务列表
 */
export function getPendingTasks() {
  return request.get<{ pending: PublishTask[] }>("/publishing/pending");
}
