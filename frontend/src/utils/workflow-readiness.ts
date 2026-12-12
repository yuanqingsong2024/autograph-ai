/**
 * A-G5：工作流就绪判定（单一真值源）
 *
 * 缺陷：创作中心右上角状态在「GEO 工作流就绪」与「待完成设置」间来回翻转，
 * 且与下方「AI 模型 0/0」矛盾。根因是判定把「工作流有推进」（填了关键词 / 选了平台）
 * 也算成就绪 —— 采集一开始就翻成「就绪」，而配置其实是空的。
 *
 * 契约：就绪 **只** 取决于真实配置是否齐全，工作流推进度不得抬高状态。
 *   - 必须已设置默认 AI 模型（否则生成/采样都跑不了）
 *   - 必须至少有一个可用 API 服务（否则采集/生成都跑不了）
 * 数据源/平台未连接时状态保持「待完成设置」，文案提示由页面负责。
 */

export interface WorkflowConfigStatsLike {
  aiModels?: { hasDefault?: boolean };
  apiServices?: { configured?: number };
}

/** 配置是否齐全 —— 唯一的就绪判据 */
export function isWorkflowReady(cfg?: WorkflowConfigStatsLike | null): boolean {
  const hasDefaultModel = !!cfg?.aiModels?.hasDefault;
  const apiConfigured = (cfg?.apiServices?.configured ?? 0) > 0;
  return hasDefaultModel && apiConfigured;
}

/** 状态文案：只有配置齐全才允许出现「就绪」 */
export function workflowStatusText(ready: boolean): string {
  return ready ? "GEO 工作流就绪" : "待完成设置";
}

/** 未就绪时说明缺什么（放在状态旁可见文字里，不只靠 tooltip） */
export function workflowMissingHint(
  cfg?: WorkflowConfigStatsLike | null,
): string {
  const missing: string[] = [];
  if (!cfg?.aiModels?.hasDefault) missing.push("默认 AI 模型");
  if ((cfg?.apiServices?.configured ?? 0) <= 0) missing.push("API 服务");
  return missing.length ? `缺少：${missing.join("、")}` : "";
}
