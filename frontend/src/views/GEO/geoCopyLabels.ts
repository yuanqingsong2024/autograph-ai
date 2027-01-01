/**
 * GEO / SEO 域的「技术字段 → 中文文案」唯一映射表（C-M2）
 *
 * 背景：后端（SDK analyzers / geo_score / geo_trusted）返回的是**机器可读代码**
 * （poor / fair / brand_fact / model_api / authoritativeness …）。此前多个页面
 * 直接把代码当文案渲染，用户看到 `poor`、`Citability Score`、`brand_fact`、
 * `API 模型样本` 这类未翻译 token，且 E-E-A-T 与 Authority 两套叫法混用。
 *
 * 纪律：
 * - 页面**禁止**再写死这些代码的字面量，一律走本模块的函数；
 * - 未知值必须回落成可读文案（或原值），绝不渲染成对象 / `undefined`；
 * - 术语唯一化：E-E-A-T 概念统一叫「内容质量四维」，其维度分别是
 *   经验 / 专业 / 权威 / 可信；可引用性评分里的第 5 维（authority）叫
 *   「来源权威性」，与 E-E-A-T 的「权威」区分开，避免两套叫法混用。
 */

/** 可引用性评分等级：后端 grade = poor < 50 / fair 50-74 / good 75-84 / excellent >= 85 */
export const CITABILITY_GRADE_LABELS: Record<string, string> = {
  poor: "较差",
  fair: "一般",
  good: "良好",
  excellent: "优秀",
};

/** 可引用性评分等级 → 中文（未知值原样返回，不渲染成 undefined） */
export function citabilityGradeLabel(grade: string | undefined | null): string {
  if (!grade) return "—";
  const key = String(grade).trim().toLowerCase();
  return CITABILITY_GRADE_LABELS[key] ?? String(grade);
}

/**
 * GEO 分析评分等级：后端返回 A/B/C/D/F 字母等级（与可引用性的 poor/fair 不同源）。
 * 字母等级本身不是英文单词，保留字母并补中文说明，避免用户猜含义。
 */
export const GEO_GRADE_LABELS: Record<string, string> = {
  a: "A 优秀",
  b: "B 良好",
  c: "C 一般",
  d: "D 待改进",
  f: "F 不合格",
};

export function geoGradeLabel(grade: string | undefined | null): string {
  if (!grade) return "—";
  const key = String(grade).trim().toLowerCase();
  return GEO_GRADE_LABELS[key] ?? String(grade);
}

/** 问题意图（geo_trusted 问题集 intent） */
export const QUESTION_INTENT_LABELS: Record<string, string> = {
  brand_fact: "品牌事实",
  product_fact: "产品事实",
  comparison: "对比型",
  informational: "信息型",
  transactional: "交易型",
  navigational: "导航型",
  how_to: "操作方法",
  other: "其他",
};

export function questionIntentLabel(intent: string | undefined | null): string {
  if (!intent) return "—";
  const key = String(intent).trim().toLowerCase();
  return QUESTION_INTENT_LABELS[key] ?? String(intent);
}

/**
 * 采样来源（SourceType）。
 * 注意：`model_api` 此前映射成「API 模型样本」——含英文 token 且语序别扭，
 * 统一改为「模型接口采样」；其余三项同步对齐成「…采样」。
 */
export const SAMPLE_SOURCE_LABELS: Record<string, string> = {
  model_api: "模型接口采样",
  manual_import: "人工导入采样",
  browser_automation: "受控浏览器采样",
  generic_web_search: "通用网页搜索采样",
};

export function sampleSourceLabel(source: string | undefined | null): string {
  if (!source) return "—";
  const key = String(source).trim().toLowerCase();
  return SAMPLE_SOURCE_LABELS[key] ?? String(source);
}

/** E-E-A-T 维度（唯一中文名，禁止再出现 Experience / Authoritativeness 等英文前缀） */
export const EEAT_DIMENSION_LABELS: Record<string, string> = {
  experience: "经验",
  expertise: "专业",
  authoritativeness: "权威",
  trustworthiness: "可信",
};

export function eeatDimensionLabel(dim: string | undefined | null): string {
  if (!dim) return "—";
  const key = String(dim).trim().toLowerCase();
  return EEAT_DIMENSION_LABELS[key] ?? String(dim);
}

/** E-E-A-T 概念的唯一中文名（替代 E-E-A-T / EEAT / 真清单 等混用写法） */
export const EEAT_SECTION_NAME = "内容质量四维";
/** 概念说明：四维分别是哪四个 */
export const EEAT_SECTION_HINT = "经验 · 专业 · 权威 · 可信";

/**
 * 可引用性评分第 5 维（authority）的唯一中文名。
 * 与 E-E-A-T 的「权威」区分：这里是「来源权威性」。
 */
export const CITABILITY_AUTHORITY_NAME = "来源权威性";

/**
 * 把任意值安全转成可渲染字符串（C-S2 / N12）。
 * 持久化/接口里如果混进了对象或数组，直接渲染会抛
 * `text.replace is not a function` 让整个主区白屏，这里统一兜住。
 */
export function toDisplayText(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean")
    return String(value);
  try {
    return JSON.stringify(value);
  } catch {
    return String(value);
  }
}
