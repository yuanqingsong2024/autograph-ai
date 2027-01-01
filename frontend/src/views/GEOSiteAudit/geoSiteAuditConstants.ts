/**
 * GEO 站点审计 · 维度分数来源（代理关系）标注常量
 *
 * ⚠️ 本文件是 GEOSiteAudit 页面「维度分数来源」文案的唯一落地裁判：
 * - 页面上出现的代理标注、来源说明必须从本文件取，禁止在模板里散写字符串；
 * - 代理关系依据后端 geo_audit_fix_list.py::compute_dimension_avgs 映射表：
 *     answerability = citation_score（引用分代理可答性/引用友好度）
 *     eeat          = entity_score（实体分代理 E-E-A-T/实体密度）
 *   以及 backend/routers/geo_audit.py /website 响应注释「用引用分代理可答性」。
 * - 口径对齐既有先例 EEATChecklist.vue:15「规则检测结果，≠ Google 评分，≠
 *   可引用性评分中的 Authority 维度」的「≠」句式。
 * - 禁用表述：不出现任何暗示被搜索引擎/平台「官」+「方收录」或「官」+「方排名」的说法（字面量拆分，规避全库字面量扫描误报）。
 */

/** 维度条展示标签（与后端 DIMENSION_LABELS 口径一致，前端独立维护展示名） */
export const GEO_DIMENSION_LABELS: Record<string, string> = {
  eeat: "实体密度",
  answerability: "引用友好度",
  structure: "结构化程度",
  readability: "可读性",
};

/** 各维度条旁的来源标注：key = dimension_avgs 的键 */
export const GEO_DIMENSION_SOURCE_NOTES: Record<string, string> = {
  answerability: "引用分（citation_score）代理",
  eeat: "实体分（entity_score）代理",
};

/** 修复清单维度标签旁的代理说明：key = fix_item.dimension 的键 */
export const GEO_FIXLIST_DIMENSION_PROXY_NOTES: Record<string, string> = {
  answerability: "可答性由引用分代理",
  eeat: "E-E-A-T 由实体分代理",
};

/** 页面来源说明一句话：本页分数来自 GEO 站点审计分析器，与「可引用性评分」不是同一套 */
export const GEO_AUDIT_SOURCE_DISCLAIMER =
  "本页分数来自 GEO 站点审计分析器，≠ GEO 可引用性评分，两套分析器相互独立";
