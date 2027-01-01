/**
 * 技术 SEO 六项评分拆解
 *
 * 背景（B-G3）：后端 `TechnicalSEOChecker._calculate_score()`
 * （backend/services/technical_seo_service.py）用**六个分量加权**算总分：
 *   meta 25% / og 15% / schema 15% / mobile 15% / speed 20% / canonical 10%
 * 但接口只返回总分 score，不返回各分量 ⇒ 页面只能摆色条，用户看不到「分数从哪来」，
 * 更无法判断「色条与文案是否矛盾」。
 *
 * 本模块在前端按**同一公式**从接口真实字段复算六个分量，保证：
 *   1. 六项各有数字分值（B-G3「六项评分只有色条无数字分值」）；
 *   2. 六项加权合计与后端返回的总分一致（同一口径，不是另编一套）；
 *   3. 页面加载速度的**数字**与**文案结论**由同一个分数派生
 *      （B-G3「加载速度条近满格却与『页面加载较慢』文字矛盾」）。
 *
 * ⚠️ 公式必须与后端逐行对齐，改动前先核对 `_calculate_score`。
 * 任何一处「顺手优化」（如给 og 加 clamp）都会让前端分数与总分对不上。
 */
import type { TechnicalSEOResult } from "@/api/modules/technicalSeo";

/** 单项权重（与后端 _calculate_score 的第三个元素一致） */
export const SCORE_WEIGHTS = {
  meta: 0.25,
  og: 0.15,
  schema: 0.15,
  mobile: 0.15,
  speed: 0.2,
  canonical: 0.1,
} as const;

/** 一个评分分量的展示数据 */
export interface ScoreItem {
  key: keyof typeof SCORE_WEIGHTS;
  label: string;
  /** 0–100 的分量分值 */
  score: number;
  /** 权重，用于展示「占比 xx%」 */
  weight: number;
  /** 该分量的补充说明（仅 speed 有：由分值派生的结论文案） */
  hint?: string;
}

function clampScore(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(100, Math.round(value)));
}

function issueCount(section: any): number {
  const issues = section?.issues;
  return Array.isArray(issues) ? issues.length : 0;
}

/** Meta 标签分量（后端 25%）：title/description 缺失各 -20，有 issues 每条 -5，无 viewport -10 */
function computeMetaScore(result: TechnicalSEOResult): number {
  const meta: any = result.meta_tags ?? {};
  let score = 100;
  if (!meta.title?.found) score -= 20;
  else score -= issueCount(meta.title) * 5;
  if (!meta.description?.found) score -= 20;
  else score -= issueCount(meta.description) * 5;
  if (!meta.viewport?.found) score -= 10;
  return clampScore(Math.max(0, score));
}

/** Open Graph 分量（后端 15%）：直接取 coverage，后端不加 clamp，此处保持一致 */
function computeOgScore(result: TechnicalSEOResult): number {
  const raw = Number((result.open_graph as any)?.coverage ?? 0);
  if (!Number.isFinite(raw)) return 0;
  return Math.max(0, Math.min(100, Math.round(raw)));
}

/** 结构化数据分量（后端 15%）：发现 50 + 有效 30 + 无问题 20 */
function computeSchemaScore(result: TechnicalSEOResult): number {
  const schema: any = result.structured_data ?? {};
  if (!schema.found) return 0;
  let score = 50;
  if (schema.valid) score += 30;
  if (issueCount(schema) === 0) score += 20;
  return clampScore(score);
}

/** 移动端分量（后端 15%）：无 viewport -30，每条 issue -10 */
function computeMobileScore(result: TechnicalSEOResult): number {
  const mobile: any = result.mobile_friendly ?? {};
  let score = 100;
  if (!mobile.viewport_found) score -= 30;
  score -= issueCount(mobile) * 10;
  return clampScore(Math.max(0, score));
}

/**
 * 页面加载速度分量（后端 20%）：100 减去三项子检查的失分。
 *
 * ⚠️ 接口的 page_speed_hints **没有顶层 score 字段**，只有
 * image_optimization / css_optimization / js_optimization / render_blocking
 * 四个子项各自带 score。此前页面读 `page_speed_hints.score`（恒为 undefined）
 * ⇒ 加载速度那一行永远不渲染。这里按后端公式从三个子项复算。
 * 注意后端只减前三个子项，render_blocking 不计入 —— 保持一致。
 */
function computeSpeedScore(result: TechnicalSEOResult): number {
  const hints: any = result.page_speed_hints ?? {};
  let score = 100;
  for (const key of [
    "image_optimization",
    "css_optimization",
    "js_optimization",
  ]) {
    const sub = Number(hints?.[key]?.score ?? 100);
    if (!Number.isFinite(sub)) continue;
    score -= 100 - sub;
  }
  return clampScore(Math.max(0, score));
}

/** Canonical 分量（后端 10%）：缺失 -30，指向错域名 -50 */
function computeCanonicalScore(result: TechnicalSEOResult): number {
  const canonical: any = result.canonical ?? {};
  let score = 100;
  if (!canonical.found) score -= 30;
  else if (canonical.correct === false) score -= 50;
  return clampScore(Math.max(0, score));
}

/**
 * 由分值派生速度结论文案。
 *
 * B-G3 的矛盾根源就是「色条（分数）」与「文字结论」来自两处独立判断，
 * 因此这里让两者共用同一个分数：文案只能是这个分数的函数。
 */
export function speedLabel(score: number): string {
  if (score >= 90) return "加载较快";
  if (score >= 70) return "加载一般";
  if (score >= 40) return "加载偏慢";
  return "加载较慢";
}

/** 复算六项分量（顺序与后端 _calculate_score 一致） */
export function computeScoreBreakdown(
  result: TechnicalSEOResult | null,
): ScoreItem[] {
  if (!result) return [];
  const speedScore = computeSpeedScore(result);
  return [
    {
      key: "meta",
      label: "Meta 标签",
      score: computeMetaScore(result),
      weight: SCORE_WEIGHTS.meta,
    },
    {
      key: "og",
      label: "Open Graph",
      score: computeOgScore(result),
      weight: SCORE_WEIGHTS.og,
    },
    {
      key: "schema",
      label: "结构化数据",
      score: computeSchemaScore(result),
      weight: SCORE_WEIGHTS.schema,
    },
    {
      key: "mobile",
      label: "移动端适配",
      score: computeMobileScore(result),
      weight: SCORE_WEIGHTS.mobile,
    },
    {
      key: "speed",
      label: "页面加载速度",
      score: speedScore,
      weight: SCORE_WEIGHTS.speed,
      // 数字与文案同源：文案是这个分数的函数，不可能互相矛盾
      hint: speedLabel(speedScore),
    },
    {
      key: "canonical",
      label: "Canonical",
      score: computeCanonicalScore(result),
      weight: SCORE_WEIGHTS.canonical,
    },
  ];
}

/** 六项加权合计（与后端 int(total) 一致：向零截断） */
export function weightedTotal(items: ScoreItem[]): number {
  const total = items.reduce((sum, item) => sum + item.score * item.weight, 0);
  return Math.trunc(total);
}

/** 权重百分比展示文案，如 0.25 → "25%" */
export function weightPercent(weight: number): string {
  return `${Math.round(weight * 100)}%`;
}
