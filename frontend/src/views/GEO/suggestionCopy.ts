/**
 * GEO 分析建议文案规范化（C-G5）
 *
 * 缺陷现象：GEO 分析页 11 条建议中有 6 条以 `[ARTICLE]` 这类占位符开头，
 * 形如「[ARTICLE] 建议增加 FAQ 结构」——用户看到的是后端把内容类型 token
 * 直接拼进了消息，而不是一条可读建议。
 *
 * 根因：`autograph-content-sdk/.../geo_analyzer.py` 用
 * `f"[{content_type.upper()}] {action}"` 组装 message，content_type 是
 * `article` / `faq` / `product` 等内部枚举值，前端原样渲染就成了 `[ARTICLE]`。
 *
 * 前端职责：**不得原样透传该占位符**。这里做文案映射——
 * 把 `[ARTICLE]` 这类 token 换成中文内容类型名并前置成自然的定语，
 * 同时把同一占位符产生的重复建议按语义签名去重。
 * ⛔ 不是简单删掉该条建议（那样会丢建议），也不是删掉标记后留个空开头。
 */

/** 内容类型 token → 中文名（与后端 ContentTypeConfig 的 name 对应） */
const CONTENT_TYPE_LABELS: Record<string, string> = {
  ARTICLE: "文章",
  FAQ: "FAQ",
  PRODUCT: "产品页",
  PRODUCT_PAGE: "产品页",
  BLOG: "博客",
  BLOG_POST: "博客",
  NEWS: "新闻稿",
  LANDING_PAGE: "落地页",
  GUIDE: "指南",
  TUTORIAL: "教程",
  VIDEO: "视频",
  DOC: "文档",
  DOCUMENTATION: "文档",
  GENERIC: "通用",
};

/** 占位符匹配：`[ARTICLE]` / `[PRODUCT_PAGE]` 这类全大写枚举 */
const PLACEHOLDER_PATTERN = /\[([A-Z][A-Z0-9_]*)\]/g;
/** 开头的连续占位符（允许 `[ARTICLE][FAQ] ...`） */
const LEAD_PLACEHOLDER_PATTERN = /^\[([A-Z][A-Z0-9_]*)\]\s*/;

export interface SuggestionLike {
  category?: string;
  priority?: string;
  message?: string;
  action?: string;
  impact?: string;
  [key: string]: unknown;
}

/** 把单个 token 转成中文标签；未收录的 token 返回 undefined（不臆造）。 */
export function contentTypeLabelOf(token: string): string | undefined {
  return CONTENT_TYPE_LABELS[String(token).toUpperCase()];
}

/**
 * 将建议正文里的 `[XXX]` 占位符映射为可读文案。
 *
 * 规则：
 * 1. `[ARTICLE] 建议增加 FAQ 结构` → `文章类内容建议：建议增加 FAQ 结构`
 * 2. 多个占位符合并成一个定语，不重复堆叠
 * 3. 未收录的 token（如 `[FOO]`）直接剥离该标记，**不把英文枚举透传给用户**
 * 4. 剥离后若开头是空白/标点，整理成自然句子；不产生空串
 */
export function humanizeSuggestionText(raw: string | undefined | null): string {
  const text = String(raw ?? "").trim();
  if (!text) return "";

  const tokens: string[] = [];
  let rest = text;
  let match: RegExpExecArray | null;
  while ((match = LEAD_PLACEHOLDER_PATTERN.exec(rest)) !== null) {
    tokens.push(match[1]);
    rest = rest.slice(match[0].length);
  }
  // 中间出现的占位符也一并剥离（避免 `建议增加 [ARTICLE] 结构` 漏网）
  rest = rest
    .replace(PLACEHOLDER_PATTERN, "")
    .replace(/\s{2,}/g, " ")
    .trim();
  // 剥离后可能残留前置标点
  rest = rest.replace(/^[，,、：:；;。.\-—\s]+/, "").trim();

  if (!tokens.length) return rest || text;

  const labels = tokens
    .map((t) => contentTypeLabelOf(t))
    .filter((label): label is string => Boolean(label));

  // 全部 token 都未收录 ⇒ 只保留剥离后的正文，不输出英文枚举
  if (!labels.length) return rest || text;

  const uniqueLabels = Array.from(new Set(labels));
  const prefix = `${uniqueLabels.join("、")}类内容建议`;
  if (!rest) return prefix;
  // rest 本身若以「建议」开头，避免出现「内容建议：建议…」的重复
  const body = rest.startsWith("建议") ? rest : `建议${rest}`;
  return `${prefix}：${body}`;
}

/** 归一化签名：去掉全部占位符、空白与标点后小写，用于判重。 */
export function suggestionSignature(s: SuggestionLike): string {
  const raw = `${s.category ?? ""}|${s.message ?? ""}|${s.action ?? ""}`;
  return raw
    .replace(PLACEHOLDER_PATTERN, "")
    .replace(/[\s，,。.、：:；;！!？?（）()【】[\]]+/g, "")
    .toLowerCase();
}

/**
 * 建议列表规范化：映射占位符 + 语义去重 + 保留原顺序与原始优先级。
 *
 * 去重判据用「类别 + 映射后的消息 + 映射后的 action」的归一化签名：
 * 同一个占位符产生的两条表述会被合并，但**不同建议不会被误合并**。
 */
export function normalizeSuggestions<T extends SuggestionLike>(list: T[]): T[] {
  const items = Array.isArray(list) ? list.filter(Boolean) : [];
  const seen = new Set<string>();
  const out: T[] = [];

  for (const item of items) {
    const normalized: T = {
      ...item,
      message: humanizeSuggestionText(item.message),
      action: item.action ? humanizeSuggestionText(item.action) : item.action,
    };
    const signature = suggestionSignature(normalized);
    if (seen.has(signature)) continue;
    seen.add(signature);
    out.push(normalized);
  }

  return out;
}
