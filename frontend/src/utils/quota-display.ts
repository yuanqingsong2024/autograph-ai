/**
 * 配额展示工具
 *
 * 目的：把后端 data.reset_at 渲染成用户可读的「重置时间」，供各页在**按钮旁**
 * 给出 inline 禁用原因（B-S5「额度用尽时按钮旁明示重置时间」/ B-G4「禁用给原因」）。
 *
 * 与 utils/error-handler.ts 里私有的 formatResetAt 的区别：这里带年份。
 * 跨年时（如 2026-12 额度在 2027-01-01 重置）只写「1 月 1 日」会让用户以为是本月，
 * 所以这里输出「2027 年 1 月 1 日」。
 *
 * ⚠️ 本文件必须保持**纯函数、无网络依赖**：页面组件与单元测试都直接 import 它，
 *    一旦引入 @/api/client 就会把 axios/router 整条链路拖进测试环境。
 */

/** 单个功能的配额使用情况（结构对齐后端 QuotaFeatureUsage） */
export interface QuotaUsageItem {
  feature: string;
  label: string;
  used: number;
  limit: number;
  remaining: number;
  is_unlimited: boolean;
  /** ISO 日期串；后端未配置时可能为空串 */
  reset_at: string;
}

/** ISO 日期串 → 「YYYY 年 M 月 D 日」；空串/非法值返回 null（不展示） */
export function formatResetAt(resetAt?: string | null): string | null {
  if (!resetAt) return null;
  const date = new Date(resetAt);
  if (Number.isNaN(date.getTime())) return null;
  return `${date.getFullYear()} 年 ${date.getMonth() + 1} 月 ${date.getDate()} 日`;
}

/** 按 feature 键取单条配额；不存在返回 null */
export function pickFeatureUsage<T extends { feature: string }>(
  usage: { features?: T[] } | null | undefined,
  feature: string,
): T | null {
  if (!usage?.features) return null;
  return usage.features.find((item) => item.feature === feature) ?? null;
}

/**
 * 判断该功能额度是否已用尽。
 *
 * 判据与后端 require_quota 一致：limit 为「无限」时永不算用尽；
 * 否则 remaining <= 0 即用尽。limit 缺失/为 0 时视为「查不到额度」，
 * 返回 false —— 宁可放过也不要误禁用（误禁会把提示问题升级成不可用）。
 */
export function isQuotaExhausted(usage?: QuotaUsageItem | null): boolean {
  if (!usage) return false;
  if (usage.is_unlimited) return false;
  if (!usage.limit || usage.limit <= 0) return false;
  const remaining =
    typeof usage.remaining === "number"
      ? usage.remaining
      : usage.limit - (usage.used ?? 0);
  return remaining <= 0;
}

/**
 * 生成按钮旁的 inline 禁用原因文案（额度语境）。
 *
 * 例：「本月技术 SEO 分析额度已用尽（1/1），将于 2027 年 1 月 1 日重置」
 * 查不到 reset_at 时退化为「额度已用尽，请等待重置或升级套餐」——
 * 宁可不给具体日期，也不编一个日期（不得用假数据糊弄验收）。
 */
export function quotaExhaustedReason(
  usage: QuotaUsageItem | null,
  fallbackLabel: string,
): string | null {
  if (!isQuotaExhausted(usage)) return null;
  const label = usage?.label || fallbackLabel;
  const used = usage?.used ?? 0;
  const limit = usage?.limit ?? 0;
  const resetAt = formatResetAt(usage?.reset_at);
  const head = `本月${label}额度已用尽（${used}/${limit}）`;
  return resetAt
    ? `${head}，将于 ${resetAt}重置`
    : `${head}，请等待额度重置或升级套餐`;
}
