/**
 * 平台归属规范化（N15）
 *
 * 缺陷现象：监控页把「Claude」并列成两条——「Claude / Anthropic / 可用」与
 * 「Claude / 字节跳动 / 即将上线」。后者来自后端 `backend/routers/geo.py` 的
 * `hailuoai` 条目（id=hailuoai，name="Claude"，provider="字节跳动"），
 * 它是海螺 AI（MiniMax）的错标，与 `claude`（Anthropic）是同一名字的重复项。
 *
 * 前端职责：**展示层归属不得把 Claude 挂到字节跳动**。字节跳动在监控页的
 * 平台是豆包（`doubao`），Claude 只归 Anthropic。
 *
 * 本模块是纯函数，幂等：后端修正数据后调用结果不变（不会引入第二处真值）。
 * ⛔ 不在这里丢弃「豆包」条目，也不臆造后端未下发的平台。
 */

/** 平台名 → 唯一归属方（canonical）。key 为归一化后的平台名。 */
const CANONICAL_PROVIDER: Record<string, string> = {
  claude: "Anthropic",
  chatgpt: "OpenAI",
  gemini: "Google",
  perplexity: "Perplexity AI",
  "you.com": "You.com",
  youcom: "You.com",
  kimi: "月之暗面",
  deepseek: "深度求索",
  doubao: "字节跳动",
  豆包: "字节跳动",
  wenxin: "百度",
  文心一言: "百度",
  qwen: "阿里",
  通义千问: "阿里",
  yuanbao: "腾讯",
  腾讯元宝: "腾讯",
  spark: "科大讯飞",
  讯飞星火: "科大讯飞",
  tiangong: "昆仑万维",
  "天工 ai": "昆仑万维",
  metaso: "秘塔科技",
  秘塔搜索: "秘塔科技",
};

/** 名字归一化：去空白、转小写，用于匹配 canonical 表。 */
export function normalizePlatformName(name: string): string {
  return (name ?? "").replace(/\s+/g, " ").trim().toLowerCase();
}

/** 查询某个平台名应有的归属方；未收录返回 undefined（不臆测）。 */
export function canonicalProviderOf(name: string): string | undefined {
  return CANONICAL_PROVIDER[normalizePlatformName(name)];
}

export interface PlatformLike {
  id: string;
  name: string;
  provider?: string;
  status?: string;
  [key: string]: unknown;
}

/**
 * 规范化平台清单，返回「可展示」的平台列表。
 *
 * 规则（全部可被用例逐条打红）：
 * 1. 同一 canonical 平台名只保留一条——若存在归属正确的条目，则丢弃归属错误者；
 *    若全部归属都错，则保留第一条并改用 canonical 归属方（不删平台，只纠正归属）。
 * 2. 归属错误但名字唯一（无同名正确项）的条目同样改用 canonical 归属方，
 *    保证「Claude 只挂 Anthropic」。
 * 3. 未收录的平台名原样透传（不臆造归属）。
 * 4. 保持原有顺序。
 */
export function normalizePlatformAttribution<T extends PlatformLike>(
  list: T[],
): T[] {
  const items = Array.isArray(list) ? list.filter((p) => p && p.id) : [];

  // 第一遍：按 canonical 名字分组，判断每组是否存在「归属正确」的条目
  const correctNameSet = new Set<string>();
  for (const p of items) {
    const canonical = canonicalProviderOf(p.name);
    if (canonical !== undefined && canonical === (p.provider ?? "").trim()) {
      correctNameSet.add(normalizePlatformName(p.name));
    }
  }

  const out: T[] = [];
  const emitted = new Set<string>();
  for (const p of items) {
    const key = normalizePlatformName(p.name);
    const canonical = canonicalProviderOf(p.name);

    // 未收录：原样透传
    if (canonical === undefined) {
      out.push(p);
      continue;
    }

    // 已收录：纠正归属
    const providerCorrect = canonical === (p.provider ?? "").trim();

    if (!providerCorrect) {
      // 存在同名且归属正确的条目 ⇒ 本条是重复错标项，丢弃
      if (correctNameSet.has(key)) continue;
      // 无同名正确项 ⇒ 保留该平台但把归属改对
      out.push({ ...p, provider: canonical });
      emitted.add(key);
      continue;
    }

    // 归属正确：同名只留第一条
    if (emitted.has(key)) continue;
    emitted.add(key);
    out.push(p);
  }

  return out;
}

/**
 * 平台状态计数（用于页眉统计）。基于规范化后的列表，避免「即将上线」把
 * 错标重复项也算进去。
 */
export function countPlatformStatus(list: PlatformLike[]): {
  active: number;
  comingSoon: number;
} {
  const normalized = normalizePlatformAttribution(list);
  return {
    active: normalized.filter((p) => p.status === "active").length,
    comingSoon: normalized.filter((p) => p.status === "coming_soon").length,
  };
}
