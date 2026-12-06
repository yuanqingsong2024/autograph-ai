/**
 * 健康状态统一口径（R3）
 *
 * 为什么抽这个模块：仪表盘顶部「系统状态」卡片和底部「系统健康」卡片原先各写一套
 * 判定与文案 —— 顶部把「正常」硬编码进模板，底部自己映射 degraded→降级，于是
 * 同一份探针结果被两处翻译成不同结论（一处正常、一处降级）。
 *
 * 现在两处都从这里取：同一个 status→文案 映射、同一个 style 类、同一个
 * 「由各服务项推导整体结论」的函数，保证同一 fixture 下顶/底必然同真同假。
 *
 * 四态口径（必须区分「未启用」与「故障」）：
 * - healthy  正常    —— 探测通过
 * - degraded 降级    —— 有服务项真实故障（unhealthy），整体仍可用
 * - unhealthy 异常   —— 整体不可用
 * - disabled 未启用  —— 该服务项为可选组件、当前未启用（环境未配置），不是故障，
 *                       不伪装成正常，也不报成异常；不计入降级判定。
 *                       措辞用「未启用」而非「未配置」（OBS-3b，PM 裁决 P3）：
 *                       「未配置」易被误读成「漏配了必须项」，而对象存储是可选组件，
 *                       未启用是预期状态。
 * - unknown  未知    —— 探针不可用 / 字段缺失（绝不伪造「正常」顶替）
 */

/** 单个服务项/整体状态 → 中文文案（顶部与底部共用，杜绝一词两译） */
export const HEALTH_LABELS = {
  healthy: "正常",
  degraded: "降级",
  unhealthy: "异常",
  disabled: "未启用",
  unknown: "未知",
};

/** 单个服务项/整体状态 → 样式类（顶部与底部共用） */
export const HEALTH_CLASSES = {
  healthy: "status-normal",
  degraded: "status-warning",
  unhealthy: "status-error",
  disabled: "status-unknown",
  unknown: "status-unknown",
};

/** 文案；缺省「未知」，不用「正常」顶替缺失值 */
export function healthText(status) {
  return HEALTH_LABELS[status] || "未知";
}

/** 样式类；缺省 unknown */
export function healthClass(status) {
  return HEALTH_CLASSES[status] || HEALTH_CLASSES.unknown;
}

/**
 * 由各服务项状态推导整体健康结论。
 *
 * 这是顶部与底部**共用的唯一判定**：传入 { database, minio }（值取自探针的
 * services.*.status），返回整体 status。规则：
 * - 任一服务项 unhealthy ⇒ degraded（有真实故障，整体降级但不至于全挂）；
 * - 否则 disabled / healthy 混合 ⇒ healthy（未启用不算故障）；
 * - 无任何已知状态（全 unknown）⇒ unknown。
 *
 * 关键不变量：`disabled`（未启用）**不参与**降级判定 —— 只有真实故障才降级。
 */
export function deriveOverallStatus(services = {}) {
  const values = Object.values(services || {}).map((s) =>
    typeof s === "string" ? s : s?.status,
  );
  if (values.includes("unhealthy")) return "degraded";
  const known = values.filter((v) => v === "healthy" || v === "disabled");
  if (known.length === 0) return "unknown";
  return "healthy";
}

/**
 * 从探针载荷抽取各服务项状态归一表（供 deriveOverallStatus 消费）。
 * 只认 healthy / degraded / unhealthy / disabled / unknown，其余归 unknown。
 */
export function normalizeServiceStatuses(payload) {
  const services = payload?.services || {};
  const pick = (v) => {
    const s = typeof v === "string" ? v : v?.status;
    return ["healthy", "degraded", "unhealthy", "disabled"].includes(s) ? s : "unknown";
  };
  return {
    database: pick(services.database),
    minio: pick(services.minio),
  };
}
