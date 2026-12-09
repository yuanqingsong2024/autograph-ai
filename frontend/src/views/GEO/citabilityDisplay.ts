/**
 * GEO 可引用性评分（/geo/citability）展示层工具
 *
 * 修复 C-S7：让「总分」与页面自列权重算式可直接互证，并修正三处展示口径。
 *
 * 后端契约（backend/routers/geo_score.py + SDK geo_citability.py）：
 * - result.score = answerBlock.score + selfContainment.score + structure.score
 *                  + statistics.score + authority.score（各维【原始贡献分】之和）
 * - answerBlock 满分 30、selfContainment 满分 25、structure 满分 20、
 *   statistics 满分 15、authority 满分 10
 * - breakdown 维度键为 camelCase：answerBlock/selfContainment/structure/statistics/authority
 * - suggestions[].impact 是【该建议的预估提分（贡献分，0-30 区间）】，不是百分比
 *
 * 因此前端绝不能把 total 当成「权重(30/25/20/15/10)% × 维度百分比」去复算，
 * 也不能把 impact × 100 渲染成 500%/1000%。本模块给出唯一展示口径。
 */

export const CITABILITY_MAX_CONTRIBUTION: Record<string, number> = {
  answerBlock: 30,
  selfContainment: 25,
  structure: 20,
  statistics: 15,
  authority: 10,
};

export interface CitabilityBreakdownItem {
  key: string;
  weight: number;
  score: number;
}

/** 某维度是否为其满分量程（用于把「权重%」与「贡献分」区分清楚） */
export function isContributionAtCap(item: CitabilityBreakdownItem): boolean {
  const cap = CITABILITY_MAX_CONTRIBUTION[item.key];
  return cap !== undefined && Math.abs(item.score - cap) < 1e-9;
}

/**
 * 建议影响度展示：impact 为「预估提分（贡献分）」，封顶 100%。
 * 修复 C-S7「影响 500%/1000%/300% 超 100%」——根因是把贡献分当比例 × 100。
 */
export function formatImpactPercent(impact: number | undefined | null): string | null {
  if (impact === undefined || impact === null || Number.isNaN(impact)) return null;
  const capped = Math.max(0, Math.min(100, impact));
  return `${capped.toFixed(0)}%`;
}

/** 总分 = 各维原始贡献分之和（后端口径），供页面直接展示算式 */
export function sumContributions(items: CitabilityBreakdownItem[]): number {
  return Math.round(
    items.reduce((acc, it) => acc + (Number.isFinite(it.score) ? it.score : 0), 0) * 10
  ) / 10;
}

/**
 * 中文字符计数（通用要求 #6：中文按字符计，不按空格分词）。
 * 仅在前端【额外回显】真实字符数，用于暴露后端 word_count（空格分词）与
 * 用户直觉的偏差；后端口径以 BE-4 共享统计工具为准，前端不改写后端值。
 */
export function countChineseChars(text: string | undefined | null): number {
  if (!text) return 0;
  const cjk = (text.match(/[\u3400-\u9fff]/g) || []).length;
  // 中英数混排：把连续的英文/数字串按 1 个词元计
  const tokens = text.match(/[A-Za-z0-9][A-Za-z0-9.\-]*/g) || [];
  return cjk + tokens.length;
}

/** 是否含任何可判定的日期信号（无日期文本不得判「N 天未更新」） */
export function hasExplicitDateSignal(text: string | undefined | null): boolean {
  if (!text) return false;
  return /\d{4}[-/年]\d{1,2}[-/月]\d{1,2}|\d{1,2}\/\d{1,2}\/\d{4}|20\d{2}\s*年/.test(text);
}
