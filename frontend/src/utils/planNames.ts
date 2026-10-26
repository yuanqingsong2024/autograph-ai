/**
 * 套餐 ID ↔ 中文名映射（单一事实源）
 *
 * 权威口径：backend/tests/test_pricing_consistency.py
 *   free=免费版 / pro=专业版 / agency=代理版 / enterprise=企业版
 *
 * ⚠️ 旧 id（personal / team）已废弃，新体系只有上面 4 个。
 * 旧 id 映射仅作历史数据兼容兜底，不再作为正式口径。
 */

/** 新体系套餐 id */
export type PlanId = "free" | "pro" | "agency" | "enterprise";

/** 新体系套餐中文名 */
export const PLAN_NAME_MAP: Record<PlanId, string> = {
  free: "免费版",
  pro: "专业版",
  agency: "代理版",
  enterprise: "企业版",
};

/**
 * 历史 id → 新 id 映射（仅用于兼容存量脏数据）
 * personal → pro（旧个人档并入新专业档）
 * team    → agency（旧团队档即新代理档）
 */
export const LEGACY_PLAN_ID_MAP: Record<string, PlanId> = {
  personal: "pro",
  team: "agency",
};

/** 全部合法的新体系套餐 id */
export const PLAN_IDS: PlanId[] = ["free", "pro", "agency", "enterprise"];

/**
 * 判断字符串是否为新体系合法套餐 id
 */
export function isValidPlanId(plan: string | null | undefined): plan is PlanId {
  return !!plan && (PLAN_IDS as string[]).includes(plan);
}

/**
 * 把任意（含历史旧 id）套餐 id 归一化为新体系 id
 *
 * 未知 id 一律降级为 'free'，避免展示成"免费版"以外的错误文案。
 */
export function normalizePlanId(plan: string | null | undefined): PlanId {
  if (!plan) return "free";
  if (isValidPlanId(plan)) return plan;
  const legacy = LEGACY_PLAN_ID_MAP[plan];
  return legacy ?? "free";
}

/**
 * 取套餐中文名
 *
 * @param plan 套餐 id（新体系或历史旧 id 均可）
 * @param fallback 未知 id 时的兜底文案，默认"免费版"
 */
export function getPlanName(
  plan: string | null | undefined,
  fallback = "免费版",
): string {
  if (!plan) return fallback;
  if (isValidPlanId(plan)) return PLAN_NAME_MAP[plan];
  const legacy = LEGACY_PLAN_ID_MAP[plan];
  return legacy ? PLAN_NAME_MAP[legacy] : fallback;
}
