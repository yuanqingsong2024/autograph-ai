/**
 * AI 可见度追踪 · 共享文案与映射常量
 *
 * ⚠️ 本文件是 AI Visibility 两页（配置页 / 结果与趋势页）文案的落地裁判：
 * - 所有页面可见文案必须从本文件取，不得另写黑名单等效表述；
 * - 口径 = 「AI 答案观测」：被提及/被引用必须带来源才呈现实证结论；
 * - 指标展示名只用 提及率 / 引用率（白名单），英文指标名与 AI 引用类断言表述禁用。
 * 上游依据：workspace/t_5b4a548f/ui-design-ai-visibility-copy-rules.md
 */
import type { TrendComparison } from "@/api/modules/aiVisibility";

// ============================================================================
// 引擎
// ============================================================================

export const ENGINE_OWN_MODEL_API = "own_model_api";

/** P0 仅支持自有模型 API（后端 422 GEO_AI_VISIBILITY_UNSUPPORTED ⇒ 只暴露此一项） */
export const ENGINE_LABELS: Record<string, string> = {
  [ENGINE_OWN_MODEL_API]: "自有模型 API",
};

export const ENGINE_DESCRIPTIONS: Record<string, string> = {
  [ENGINE_OWN_MODEL_API]:
    "使用你已配置的模型供应商生成回答，答案统计为 AI 答案观测口径",
};

/** P1 预留置灰槽位（不展示为可选项） */
export const ENGINE_RESERVED_SLOTS: Array<{
  value: string;
  label: string;
  tooltip: string;
}> = [
  { value: "chatgpt", label: "ChatGPT", tooltip: "多引擎支持将在 P1 提供" },
  { value: "gemini", label: "Gemini", tooltip: "多引擎支持将在 P1 提供" },
  { value: "claude", label: "Claude", tooltip: "多引擎支持将在 P1 提供" },
  {
    value: "perplexity",
    label: "Perplexity",
    tooltip: "多引擎支持将在 P1 提供",
  },
  {
    value: "google_ai_overview",
    label: "Google AI Overview",
    tooltip: "多引擎支持将在 P1 提供",
  },
];

// ============================================================================
// 追踪周期
// ============================================================================

export type ScheduleInterval = "daily" | "weekly" | "monthly";

export const SCHEDULE_LABELS: Record<ScheduleInterval, string> = {
  daily: "每天",
  weekly: "每周",
  monthly: "每月",
};

export const SCHEDULE_HINTS: Record<ScheduleInterval, string> = {
  daily: "每天自动运行一次（频率较高，消耗配额较快）",
  weekly: "每周自动运行一次（推荐，兼顾趋势粒度与配额）",
  monthly: "每月自动运行一次（趋势粒度最粗）",
};

export const SCHEDULE_OPTIONS: Array<{
  value: ScheduleInterval;
  label: string;
  hint: string;
}> = [
  { value: "daily", label: SCHEDULE_LABELS.daily, hint: SCHEDULE_HINTS.daily },
  {
    value: "weekly",
    label: SCHEDULE_LABELS.weekly,
    hint: SCHEDULE_HINTS.weekly,
  },
  {
    value: "monthly",
    label: SCHEDULE_LABELS.monthly,
    hint: SCHEDULE_HINTS.monthly,
  },
];

// ============================================================================
// 启用状态（语义 = 调度开关，不暗示观测结果）
// ============================================================================

export const ENABLED_LABELS: Record<"true" | "false", string> = {
  true: "启用中",
  false: "已暂停",
};

export const ENABLED_HINTS: Record<"true" | "false", string> = {
  true: "按周期自动运行；下次运行：{nextRunAt}",
  false: "已暂停，不会自动运行；仍可手动运行一次",
};

// ============================================================================
// 运行 / 答案状态（白名单文案）
// ============================================================================

export const RUN_STATUS_LABELS: Record<string, string> = {
  queued: "排队中",
  running: "运行中",
  succeeded: "已完成",
  partial_failed: "部分完成",
  failed: "失败",
  cancelled: "已取消",
  needs_user_action: "需处理",
};

export const RUN_STATUS_TONES: Record<
  string,
  "info" | "primary" | "success" | "warning" | "danger" | "grey"
> = {
  queued: "info",
  running: "primary",
  succeeded: "success",
  partial_failed: "warning",
  failed: "danger",
  cancelled: "grey",
  needs_user_action: "warning",
};

export const TRIGGER_LABELS: Record<string, string> = {
  manual: "手动",
  scheduled: "定时",
  baseline: "基线",
};

export const ANSWER_STATUS_LABELS: Record<string, string> = {
  answered: "有回答",
  no_answer: "无回答",
};

/** 无回答的说明（无回答 ≠ 未提及） */
export const NO_ANSWER_HINT = "模型未产出回答，计入覆盖率但不计为未提及";

// ============================================================================
// 来源归属（白名单）
// ============================================================================

export const OWNERSHIP_LABELS: Record<string, string> = {
  own: "自有",
  competitor: "竞品",
  other: "其他",
};

// ============================================================================
// 品牌提及状态呈现（copy-rules §5 呈现公式落地）
// ============================================================================

export interface BrandStatusView {
  /** 文案（唯一，直接渲染） */
  text: string;
  /** 语气：positive（品牌紫）/ pending（中性灰）/ muted（弱灰） */
  tone: "positive" | "pending" | "muted";
  /** 是否带来源链接 */
  withSource: boolean;
  /** tooltip 说明（conditional） */
  note?: string;
}

/**
 * 呈现规则：
 * - mentioned=true 且来源非空 → 被提及(N 处) + 来源×K（品牌紫）
 * - mentioned=true 但来源为空 → 提及待核实（中性灰，不呈现已提及结论）
 * - mentioned=false → 本期未提及（弱灰事实陈述）
 */
export function brandStatusView(
  brand: { mentioned: boolean; cited: boolean },
  mentionCount: number,
  sourceCount: number,
): BrandStatusView {
  if (brand.mentioned) {
    if (sourceCount > 0) {
      return {
        text: `被提及(${mentionCount} 处)`,
        tone: "positive",
        withSource: true,
      };
    }
    return {
      text: "提及待核实",
      tone: "pending",
      withSource: false,
      note: "该行暂无从 AI 答案提取的来源，不呈现「已提及」结论；可在答案回看中人工核实",
    };
  }
  return { text: "本期未提及", tone: "muted", withSource: false };
}

/** 被引用（cited 且来源非空才显示数字；否则灰化「引用待核实」） */
export function citationStatusView(
  cited: boolean,
  citationCount: number,
  sourceCount: number,
): { text: string; tone: "positive" | "pending"; withSource: boolean } | null {
  if (!cited) return null;
  if (sourceCount > 0) {
    return {
      text: `被引用(${citationCount})`,
      tone: "positive",
      withSource: true,
    };
  }
  return { text: "引用待核实", tone: "pending", withSource: false };
}

// ============================================================================
// 趋势五态（D-02 §8.2 硬编码对照表）
// ⚠️ 只有 comparable 允许显示变化数字；其余四态 change=null ⇒ 渲染 —
// ============================================================================

export interface TrendComparisonView {
  /** 状态条文案 */
  text: string;
  /** 状态条视觉：无 / 琥珀警示 / 中性提示 / 空态卡 */
  kind: "none" | "warn" | "info" | "empty";
  /** 是否允许显示变化数字（change） */
  showChange: boolean;
  /** 图呈现说明（tooltip / 图注） */
  chartNote: string;
}

export const TREND_COMPARISON_VIEWS: Record<
  TrendComparison,
  TrendComparisonView
> = {
  comparable: {
    text: "与上一期可比",
    kind: "none",
    showChange: true,
    chartNote: "双序列正常呈现",
  },
  incomplete: {
    text: "近期运行完成率不足 90%，暂无法与上一期对比",
    kind: "warn",
    showChange: false,
    chartNote: "仅呈现本期序列；变化数字不显示",
  },
  scope_changed: {
    text: "本期追踪范围与上期不同（问题集/引擎/品牌型问题有变更），趋势不可直接对比",
    kind: "info",
    showChange: false,
    chartNote: "仅呈现本期序列",
  },
  no_previous: {
    text: "暂无上一期数据，趋势对比尚未形成",
    kind: "info",
    showChange: false,
    chartNote: "仅呈现本期单序列",
  },
  no_data: {
    text: "暂无趋势数据",
    kind: "empty",
    showChange: false,
    chartNote: "空态图：坐标轴 + 居中提示",
  },
};

/** 变化数字展示（仅 comparable 且 change 非 null 时使用；符号 + 绝对值，避免 ↓- 重复） */
export function trendChangeText(
  comparison: TrendComparison,
  change: number | null,
): string | null {
  if (comparison !== "comparable" || change === null) return null;
  const arrow = change > 0 ? "↑" : "↓";
  return `${arrow}${Math.abs(change)} 个百分点`;
}

// ============================================================================
// 趋势「采集模型变化」标注（P1-5）
// ⚠️ 这是图上额外的可见提示，不是第 6 个 comparison 状态；不改上方五态语义。
//    判定 = 相邻两次采样的 model 均存在且不等；任一缺 model ⇒ 不标注。
// ============================================================================

/** 模型变化标注文案（趋势图相邻 run 换模型时呈现） */
export const TREND_MODEL_CHANGE_NOTE =
  "采集模型变化，前后不可直接比较";

/** data-testid，供单测定位标注条 */
export const TREND_MODEL_CHANGE_TESTID = "trend-model-change";

/**
 * 判定 runs 是否存在「相邻采样模型变化」。
 * 仅当相邻两次采样的 model 均为非空且不相等时返回 true；任一缺 model ⇒ false。
 */
export function hasTrendModelChange(
  runs: Array<{ model?: string | null }>,
): boolean {
  for (let i = 1; i < runs.length; i += 1) {
    const prev = runs[i - 1]?.model;
    const curr = runs[i]?.model;
    if (prev && curr && prev !== curr) return true;
  }
  return false;
}

/** 完成率门禁（趋势与覆盖率共用；与 backend MIN_COVERAGE=0.9 对齐） */
export const COVERAGE_MIN = 0.9;

/** 数据来源标记（不编造数值的固定模板，copy-rules §7） */
export const SOURCE_MARK_AI_ANSWER = "数据源：AI 答案观测（自有模型 API 采样）";

// ============================================================================
// 口径说明卡（P1-5）：结果页固定呈现的三点口径
// ⚠️ 文案落地裁判——页面不得散写，必须从本文件取。
//    措辞已避开 BANNED_PHRASES（不用「官方收录/排名/已被引用」类表述）。
// ============================================================================

/** 口径说明卡标题 */
export const CALIBER_CARD_TITLE = "数据口径说明";

/** 口径说明卡固定三条（顺序与验收 A 一致） */
export const CALIBER_CARD_POINTS: string[] = [
  "这里采到的是模型接口返回的结果，不等同于用户在某个消费端界面里看到的内容。",
  "数据用于观察变化方向，不代表任何榜单或名次。",
  "每题样本数：每个问题按追踪器配置被重复采样，下列样本量即为口径分母（含失败与无回答）。",
];

/** 每题样本数取值标签（真实数据 = coverage.expected，不编造） */
export const CALIBER_SAMPLE_SIZE_LABEL = "本次运行每题期望样本数";

/** 每题样本数未加载 / 无数据时的占位（不编造数字） */
export const CALIBER_SAMPLE_SIZE_EMPTY = "暂无";

// ============================================================================
// 时间格式化
// ============================================================================

export function formatShortTime(value: string | null | undefined): string {
  if (!value) return "";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "";
  return `${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

export function formatFullTime(value: string | null | undefined): string {
  if (!value) return "";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString();
}
