/**
 * 免费档 citation_check 平台白名单（5 选 1）
 *
 * 与后端契约严格一致（设计文档 architecture-citation-check-single-platform-2026-11-04.md
 * §3.2 / ADR-001：后端新增独立常量 FREE_TIER_PLATFORMS，不改 AI_PLATFORMS）：
 *   FREE_TIER_PLATFORMS = { perplexity, youcom, phind, kimi, metaso }
 *   FREE_TIER_DEFAULT_PLATFORM = "perplexity"
 *
 * ⚠️ 平台 id 不得自行增改：youcom/phind 不在后端活路径 AI_PLATFORMS（14 个）里，
 * 由 FREE_TIER_PLATFORMS 白名单承载，仅作「结果标签 + 名字映射」（Jina 检索不区分平台）。
 *
 * TODO(P-05)：后端 ACP-02 在 GET /citation/platforms 响应下发 tier.allowed_platforms 后，
 * 应改为消费后端字段（当前 ACP-02 未落地，先用本地白名单，见实现报告）。
 */
export interface FreeTierPlatform {
  id: string;
  name: string;
}

export const FREE_TIER_DEFAULT_PLATFORM = "perplexity";

export const FREE_TIER_PLATFORMS: FreeTierPlatform[] = [
  { id: "perplexity", name: "Perplexity" },
  { id: "youcom", name: "You.com" },
  { id: "phind", name: "Phind" },
  { id: "kimi", name: "Kimi" },
  { id: "metaso", name: "秘塔搜索" },
];

/** 免费档「升级可全平台」提示文案（产品口径，设计文档 §9.2 F-5） */
export const FREE_TIER_UPGRADE_HINT = "免费档每次仅检测 1 个平台，升级可全平台";
