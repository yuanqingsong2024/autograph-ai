/**
 * B-G1：CPU 使用率的**唯一**格式化口径
 *
 * 缺陷：同一张卡上 CPU 使用率并列两种精度 —— 文字「1.1%」与进度条内「1%」
 * （Math.round），后面又出现「2.8% vs 3%」。同一指标同一卡片出现两个数字，
 * 用户无法判断哪个是真的。
 *
 * 契约：
 *  - 显示文字统一一位小数（1.1%），全站同一指标同口径
 *  - 进度条只表达长度，**不显示数字**（show-text=false），避免第二处精度
 */

export const CPU_PRECISION = 1;

/** 统一显示文案：一位小数；无值回落 '-'（不伪造 0%） */
export function formatCpuPercent(value: unknown): string {
  if (value === null || value === undefined || value === "") return "-";
  const n = Number(value);
  if (!Number.isFinite(n)) return "-";
  return `${n.toFixed(CPU_PRECISION)}%`;
}

/** 进度条宽度用的原值（不四舍五入，保证与文字同源） */
export function cpuBarPercent(value: unknown): number {
  if (value === null || value === undefined || value === "") return 0;
  const n = Number(value);
  if (!Number.isFinite(n)) return 0;
  return Math.min(100, Math.max(0, n));
}
