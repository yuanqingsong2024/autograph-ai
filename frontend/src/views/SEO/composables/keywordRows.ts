/**
 * B-S2 / N7：关键词发现行归一化（纯函数，无 Vue 依赖，便于单测）。
 *
 * 为什么需要：旧后端把 `data.keywords` 直接透传成**字符串数组**，前端按
 * `row.search_volume / row.competition / row.intent / row.cpc` 取值全为
 * undefined ⇒ 渲染成「关键词为空 / 搜索量仅『/月』/ CPC 仅『¥』」的空壳行。
 * 后端已改为对象行契约（BE-R1：keyword / search_volume / search_volume_unit /
 * competition / intent / cpc / cpc_currency），但前端**不能假设后端一定守约**：
 * 任一字段缺失就渲染半空行，等于把后端缺陷直接搬到界面上。
 *
 * 因此本模块的规则是「五项不全 ⇒ 整行不渲染」：
 * 丢掉的行计入 dropped，由页面给出可读空态（不是假装没有结果）。
 * ⛔ 不补 0、不补占位符、不猜单位 —— 缺什么就不渲染什么。
 */

export type CompetitionLevel = "low" | "medium" | "high";

export type KeywordIntent =
  | "navigational"
  | "informational"
  | "transactional"
  | "commercial";

export interface KeywordRow {
  keyword: string;
  search_volume: number;
  search_volume_unit: string;
  competition: CompetitionLevel;
  intent: KeywordIntent;
  cpc: number;
  cpc_currency: string;
  /** 趋势非后端必给字段：缺失时页面显示「—」，不臆造「→稳定」 */
  trend?: "rising" | "stable" | "declining";
}

export interface KeywordRowsResult {
  rows: KeywordRow[];
  /** 因字段不全（或结构不是对象）被剔除的行数 */
  dropped: number;
}

const COMPETITION_LEVELS: readonly CompetitionLevel[] = [
  "low",
  "medium",
  "high",
];

const INTENT_VALUES: readonly KeywordIntent[] = [
  "navigational",
  "informational",
  "transactional",
  "commercial",
];

const INTENT_LABELS: Record<string, string> = {
  navigational: "导航型",
  informational: "信息型",
  transactional: "交易型",
  commercial: "商业型",
};

const CURRENCY_SYMBOLS: Record<string, string> = {
  USD: "$",
  CNY: "¥",
  RMB: "¥",
  EUR: "€",
  GBP: "£",
  JPY: "JP¥",
};

const TREND_LABELS: Record<string, string> = {
  rising: "↑上升",
  declining: "↓下降",
  stable: "→稳定",
};

function isNonEmptyString(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0;
}

function isFiniteNonNegativeNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value) && value >= 0;
}

/** 字符串行的判定：旧契约透传的裸关键词（无任何指标） */
function isBareKeyword(value: unknown): boolean {
  return typeof value === "string";
}

/**
 * 归一化单行。返回 null 表示该行**不可渲染**（字段缺失/结构不对）。
 * ⛔ 这里绝不做「缺字段补默认值」——那正是空壳行的来源。
 */
export function normalizeKeywordRow(raw: unknown): KeywordRow | null {
  if (isBareKeyword(raw)) return null;
  if (!raw || typeof raw !== "object") return null;

  const row = raw as Record<string, unknown>;

  if (!isNonEmptyString(row.keyword)) return null;
  if (!isFiniteNonNegativeNumber(row.search_volume)) return null;
  if (!isNonEmptyString(row.search_volume_unit)) return null;

  const competition =
    typeof row.competition === "string"
      ? row.competition.trim().toLowerCase()
      : "";
  if (!COMPETITION_LEVELS.includes(competition as CompetitionLevel))
    return null;

  const intent =
    typeof row.intent === "string" ? row.intent.trim().toLowerCase() : "";
  if (!INTENT_VALUES.includes(intent as KeywordIntent)) return null;

  if (!isFiniteNonNegativeNumber(row.cpc)) return null;
  if (!isNonEmptyString(row.cpc_currency)) return null;

  const trend =
    typeof row.trend === "string" ? row.trend.trim().toLowerCase() : "";
  const normalized: KeywordRow = {
    keyword: row.keyword.trim(),
    search_volume: row.search_volume,
    search_volume_unit: row.search_volume_unit.trim(),
    competition: competition as CompetitionLevel,
    intent: intent as KeywordIntent,
    cpc: row.cpc,
    cpc_currency: row.cpc_currency.trim().toUpperCase(),
  };
  if (trend === "rising" || trend === "stable" || trend === "declining") {
    normalized.trend = trend;
  }
  return normalized;
}

/** 归一化整批结果：rows 为可渲染行，dropped 为被剔除的行数 */
export function normalizeKeywordRows(raw: unknown): KeywordRowsResult {
  if (!Array.isArray(raw)) return { rows: [], dropped: 0 };
  const rows: KeywordRow[] = [];
  let dropped = 0;
  for (const item of raw) {
    const normalized = normalizeKeywordRow(item);
    if (normalized) rows.push(normalized);
    else dropped += 1;
  }
  return { rows, dropped };
}

/** 搜索量：带千分位与单位（如 1,200/月）；单位缺失时只显示数值，不补造单位 */
export function formatSearchVolume(
  row: Pick<KeywordRow, "search_volume"> & { search_volume_unit?: string },
): string {
  const unit =
    typeof row.search_volume_unit === "string"
      ? row.search_volume_unit.trim()
      : "";
  return `${row.search_volume.toLocaleString("en-US")}${unit}`;
}

/** CPC：按后端回传的币种给符号（不写死 ¥） */
export function formatCpc(
  row: Pick<KeywordRow, "cpc" | "cpc_currency">,
): string {
  const symbol = CURRENCY_SYMBOLS[row.cpc_currency.toUpperCase()];
  const amount = row.cpc.toFixed(2);
  return symbol
    ? `${symbol}${amount}`
    : `${row.cpc_currency.toUpperCase()} ${amount}`;
}

/** 意图标签：已知四类给中文，未知原样返回（后端契约外值不隐藏） */
export function getIntentLabel(intent: string): string {
  return INTENT_LABELS[intent] || intent;
}

/** 竞争度标签 */
export function getCompetitionLabel(competition: string): string {
  const labels: Record<string, string> = {
    low: "低",
    medium: "中",
    high: "高",
  };
  return labels[competition] || competition;
}

/** 趋势：无该字段时显示「—」，⛔ 不臆造「→稳定」 */
export function getTrendLabel(trend?: string): string {
  if (!trend) return "—";
  return TREND_LABELS[trend] || trend;
}
