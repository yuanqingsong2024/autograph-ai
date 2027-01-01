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
 *
 * ⚠️ 本函数是**旧口径**（百分比），保留供历史/兼容调用。
 * N-A：后端已明确 `impact_unit = "score_points"`（impact 是「预估提分分数」，
 * 非百分比，impact_note 要求「+{impact} 分」）⇒ 新代码请改用
 * `formatImpactByUnit(impact, impact_unit)`，⛔ 不要把分数渲染成百分比。
 */
export function formatImpactPercent(
  impact: number | undefined | null,
): string | null {
  if (impact === undefined || impact === null || Number.isNaN(impact))
    return null;
  const capped = Math.max(0, Math.min(100, impact));
  return `${capped.toFixed(0)}%`;
}

/**
 * impact 单位（后端契约，backend/routers/geo_score.py）：
 * - `score_points`：impact 是「预估提升分数」，展示为「+N 分」
 * - 缺省 / 未知：回落旧口径（百分比），但**不再封顶 100**（未知单位时不做假设）
 */
export type ImpactUnit = "score_points" | "percent" | "unknown";

/** 把后端返回的 impact_unit 归一成受控类型 */
export function normalizeImpactUnit(
  unit: string | undefined | null,
): ImpactUnit {
  const key = String(unit ?? "")
    .trim()
    .toLowerCase();
  if (key === "score_points") return "score_points";
  if (key === "percent" || key === "percentage" || key === "%")
    return "percent";
  return "unknown";
}

/**
 * N-A：按后端 impact_unit 选择单位渲染影响度。
 *
 * 后端契约（geo_score.py）：
 *   impact_unit = "score_points"
 *   impact_note = "impact 为预估提升分数（0-10 分），非百分比；展示请用「+{impact} 分」"
 *
 * ⇒ score_points 必须渲染成「+5 分」；⛔ 绝不能渲染成「5%」。
 */
export function formatImpactByUnit(
  impact: number | undefined | null,
  unit: string | undefined | null,
): string | null {
  if (impact === undefined || impact === null || Number.isNaN(impact))
    return null;
  const numeric = Number(impact);
  if (!Number.isFinite(numeric)) return null;
  const normalized = normalizeImpactUnit(unit);
  if (normalized === "score_points") {
    // 「+N 分」：正数带 + 号，负数带 - 号，0 展示为「+0 分」保持同构
    const rounded = Math.round(numeric * 10) / 10;
    const sign = rounded > 0 ? "+" : "";
    return `${sign}${rounded} 分`;
  }
  if (normalized === "percent") {
    return `${numeric.toFixed(0)}%`;
  }
  // 未知单位：⛔ 不猜单位语义，直接回落「N 分」？——不，更保守：
  // 未知单位时只给裸数值 + 「分」也不对（后端说 0-10 分，但契约可能变）。
  // 采取最保守做法：不给单位，直接展示数值并由调用方决定是否展示该标签。
  return `${numeric}`;
}

/**
 * N-B：建议分类码 → 中文文案。
 *
 * 后端 analyzer（autograph_content_sdk/analyzers/geo_citability.py）产出的
 * category 取值：answer_block / structure / statistics / freshness。
 * ⛔ 页面不得把未映射的机器码直接丢给用户看。
 */
export const CITABILITY_SUGGESTION_CATEGORY_LABELS: Record<string, string> = {
  answer_block: "答案块",
  structure: "内容结构",
  statistics: "数据支撑",
  freshness: "时效性",
};

/**
 * N-B：建议分类码 → 中文文案（未知码回落「其它建议」，⛔ 绝不渲染原始机器码）。
 */
export function citabilitySuggestionCategoryLabel(
  category: string | undefined | null,
): string {
  const key = String(category ?? "")
    .trim()
    .toLowerCase();
  if (!key) return "其它建议";
  return CITABILITY_SUGGESTION_CATEGORY_LABELS[key] ?? "其它建议";
}

/** 总分 = 各维原始贡献分之和（后端口径），供页面直接展示算式 */
export function sumContributions(items: CitabilityBreakdownItem[]): number {
  return (
    Math.round(
      items.reduce(
        (acc, it) => acc + (Number.isFinite(it.score) ? it.score : 0),
        0,
      ) * 10,
    ) / 10
  );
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
  const tokens = text.match(/[A-Za-z0-9][A-Za-z0-9.-]*/g) || [];
  return cjk + tokens.length;
}

/** 是否含任何可判定的日期信号（无日期文本不得判「N 天未更新」） */
export function hasExplicitDateSignal(
  text: string | undefined | null,
): boolean {
  if (!text) return false;
  return /\d{4}[-/年]\d{1,2}[-/月]\d{1,2}|\d{1,2}\/\d{1,2}\/\d{4}|20\d{2}\s*年/.test(
    text,
  );
}
