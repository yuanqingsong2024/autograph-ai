/**
 * B-S3：SEO 分析结果展示归一化（纯函数，无 Vue 依赖，便于单测）。
 *
 * 两个缺陷来源：
 * ① 建议直出原始 JSON —— SDK 的 `suggestions` 曾是结构化 dict 列表，后端原样透传，
 *    前端模板 `{{ s }}` 就把它渲染成 `{"type":...}` 串。BE-R2a 已让 `suggestions`
 *    变成纯文案字符串数组并新增 `suggestions_detail`，但前端**必须两种形态都能读**：
 *    遇到对象/JSON 串要拆成可读字段，⛔ 不能把 JSON 串原样显示给用户。
 * ④ 评分口径不可解释 —— 「综合 75 C」与「SEO 39 F」来自两套分析器，
 *    后端回传 `scoring`（scope / weights / formula / components）+ `score_note`。
 *    前端只展示后端给的口径；后端没给就如实说明「未返回口径」，
 *    ⛔ 不在前端自己编一套权重算式，也不把两个分数强行统一成一个数。
 */

export interface SuggestionItem {
  text: string;
  /** 结构化类型（keywords / title / structure / readability ...） */
  type?: string;
  /** 优先级：high / medium / low */
  priority?: string;
  /** 建议动作（后端 suggestions_detail.action） */
  action?: string;
}

export interface ScoreComponent {
  key: string;
  label: string;
  value: string;
}

export interface ScoreScope {
  /** 口径标识：SEO / CONTENT_OVERALL / GEO / GEO_Citability ... */
  scope: string;
  /** 权重算式里的各项权重（保持后端顺序） */
  weights: ScoreComponent[];
  /** 权重算式文案（后端回传，原样展示） */
  formula?: string;
  /** 分项得分 */
  components: ScoreComponent[];
}

export interface ScoreScopeBundle {
  overall: ScoreScope | null;
  seo: ScoreScope | null;
}

const SUGGESTION_TYPE_LABELS: Record<string, string> = {
  keywords: "关键词",
  keyword: "关键词",
  title: "标题",
  structure: "结构",
  content: "内容",
  readability: "可读性",
  sentiment: "情感",
  sensitive: "敏感词",
  meta: "Meta",
  links: "链接",
};

const PRIORITY_LABELS: Record<string, string> = {
  high: "高优先级",
  medium: "中优先级",
  low: "低优先级",
};

const SCOPE_LABELS: Record<string, string> = {
  SEO: "SEO 口径",
  CONTENT_OVERALL: "综合口径",
  GEO: "GEO 口径",
  GEO_Citability: "GEO 可引用性口径",
};

const COMPONENT_LABELS: Record<string, string> = {
  title: "标题优化",
  keywords: "关键词",
  content: "内容质量",
  structure: "内容结构",
  readability: "可读性",
  seo: "SEO 分",
  sensitive: "敏感词",
  entity: "实体覆盖",
  citation: "引用友好",
  seo_score: "SEO 分",
  overall_score: "综合分",
};

/** 看起来像 JSON 串（`{...}` / `[...]`）：这类文本绝不能直出 */
export function looksLikeJson(text: string): boolean {
  const trimmed = text.trim();
  if (!trimmed) return false;
  const first = trimmed[0];
  const last = trimmed[trimmed.length - 1];
  return (first === "{" && last === "}") || (first === "[" && last === "]");
}

function safeParseJson(text: string): unknown {
  if (!looksLikeJson(text)) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function toStringOrEmpty(value: unknown): string {
  if (typeof value === "string") return value.trim();
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  return "";
}

function itemFromObject(raw: Record<string, unknown>): SuggestionItem | null {
  const text =
    toStringOrEmpty(raw.message) ||
    toStringOrEmpty(raw.text) ||
    toStringOrEmpty(raw.suggestion) ||
    toStringOrEmpty(raw.title);
  if (!text) return null;
  const item: SuggestionItem = { text };
  const type = toStringOrEmpty(raw.type);
  if (type) item.type = type;
  const priority = toStringOrEmpty(raw.priority);
  if (priority) item.priority = priority;
  const action = toStringOrEmpty(raw.action);
  if (action) item.action = action;
  return item;
}

/** 单条建议归一化：字符串 / JSON 串 / 对象 三种形态都收敛成可读结构 */
export function normalizeSuggestion(raw: unknown): SuggestionItem[] {
  if (typeof raw === "string") {
    const parsed = safeParseJson(raw);
    if (parsed === null) {
      const text = raw.trim();
      return text ? [{ text }] : [];
    }
    return normalizeSuggestion(parsed);
  }
  if (Array.isArray(raw)) {
    return raw.flatMap((item) => normalizeSuggestion(item));
  }
  if (raw && typeof raw === "object") {
    const item = itemFromObject(raw as Record<string, unknown>);
    return item ? [item] : [];
  }
  return [];
}

export function normalizeSuggestions(raw: unknown): SuggestionItem[] {
  if (raw === null || raw === undefined) return [];
  return normalizeSuggestion(raw);
}

/**
 * 组合建议列表：优先用结构化 `suggestions_detail`（带 type/priority/action），
 * 没有时回落到 `suggestions`。两者都不含 JSON 串直出。
 */
export function buildSuggestionItems(result: unknown): SuggestionItem[] {
  if (!result || typeof result !== "object") return [];
  const payload = result as Record<string, unknown>;
  const detailed = normalizeSuggestions(payload.suggestions_detail);
  if (detailed.length) return detailed;
  return normalizeSuggestions(payload.suggestions);
}

function toComponentList(raw: unknown): ScoreComponent[] {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return [];
  const out: ScoreComponent[] = [];
  for (const [key, value] of Object.entries(raw as Record<string, unknown>)) {
    const display =
      typeof value === "number" && Number.isFinite(value)
        ? value.toFixed(2)
        : toStringOrEmpty(value);
    if (!display) continue;
    out.push({ key, label: COMPONENT_LABELS[key] || key, value: display });
  }
  return out;
}

/** 单个口径块归一化：必须带 scope，否则视为「后端未给口径」 */
export function normalizeScoreScope(raw: unknown): ScoreScope | null {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
  const block = raw as Record<string, unknown>;
  const scope = toStringOrEmpty(block.scope);
  if (!scope) return null;
  return {
    scope,
    weights: toComponentList(block.weights),
    formula: toStringOrEmpty(block.formula) || undefined,
    components: toComponentList(block.components),
  };
}

/**
 * 从分析结果里取两套口径。
 * 兼容三种后端形态：
 *  - `scoring = { overall: {...}, seo: {...} }`（嵌套）
 *  - `scoring = { scope, weights, formula, components }`（单块，按 scope 归类）
 *  - 缺失
 */
export function buildScoreScopes(result: unknown): ScoreScopeBundle {
  const empty: ScoreScopeBundle = { overall: null, seo: null };
  if (!result || typeof result !== "object") return empty;
  const payload = result as Record<string, unknown>;
  const scoring = payload.scoring;
  if (!scoring || typeof scoring !== "object") return empty;
  const block = scoring as Record<string, unknown>;

  const nestedOverall = normalizeScoreScope(block.overall);
  const nestedSeo = normalizeScoreScope(block.seo);
  if (nestedOverall || nestedSeo) {
    return { overall: nestedOverall, seo: nestedSeo };
  }

  const flat = normalizeScoreScope(block);
  if (!flat) return empty;
  if (flat.scope === "SEO") return { overall: null, seo: flat };
  return { overall: flat, seo: null };
}

export function getSuggestionTypeLabel(type?: string): string {
  if (!type) return "";
  return SUGGESTION_TYPE_LABELS[type] || type;
}

export function getPriorityLabel(priority?: string): string {
  if (!priority) return "";
  return PRIORITY_LABELS[priority] || priority;
}

export function getScopeLabel(scope: string): string {
  return SCOPE_LABELS[scope] || scope;
}

/** 口径对应的分数说明（页面把分数与口径并排展示，使两处分数可解释） */
export function getScopeScoreHint(scope: string): string {
  if (scope === "SEO") {
    return "仅衡量搜索引擎优化度（关键词密度 / 标题 / 结构）";
  }
  if (scope === "CONTENT_OVERALL") {
    return "综合分 = SEO 分与可读性、敏感词等分项按下方权重加权，口径与 SEO 分不同";
  }
  return "该分数由对应分析器独立计算";
}
