/**
 * 定价套餐归一化工具（单一事实源）
 *
 * Pricing.vue 与单元测试共用这里的实现，
 * 保证「页面表现」与「测试断言」永远一致。
 *
 * 后端契约（backend/services/billing/pricing_service.py::to_api_dict）：
 *   {
 *     id, name, price, price_display, period, description, featured,
 *     contact_sales,
 *     features: string[],
 *     feature_items: [{text, included, tip?}],
 *     excluded_features: [{key, text}],   ← 独立数组方案
 *     limits: {...}
 *   }
 */

/** 结构化权益项 */
export interface BillingPlanFeatureItem {
  text: string;
  included: boolean;
  tip?: string;
}

/** 不包含的权益项 */
export interface BillingPlanExcludedFeature {
  key?: string;
  text: string;
  tip?: string;
}

/** 后端原始套餐 */
export interface RawPlan {
  id: string;
  name: string;
  price: number | null;
  price_display?: string;
  features?: string[];
  feature_items?: BillingPlanFeatureItem[];
  excluded_features?: BillingPlanExcludedFeature[];
  /** 资源额度，后端 pricing.json limits 派生 */
  limits?: Record<string, number>;
  period?: string;
  description?: string;
  featured?: boolean;
  contact_sales?: boolean;
  [key: string]: unknown;
}

/**
 * 是否为定制定价套餐（企业版等）
 *
 * 判定顺序：
 * 1. 后端 price_display 含"定制" → 命中
 * 2. plan.contact_sales === true → 命中
 * 3. id === 'enterprise' → 命中
 * 4. price 为 null → 命中（后端把定制价表达为 null）
 */
export function isCustomPricing(plan: RawPlan): boolean {
  if (plan.price_display && plan.price_display.includes("定制")) return true;
  if (plan.contact_sales === true) return true;
  if (plan.id === "enterprise") return true;
  // 后端若将 enterprise.price 置为 null，也必须走定制分支，不能落到免费分支
  return plan.price === null;
}

/**
 * 是否为免费套餐（price 严格等于 0 且不是定制价）
 * null 永远不算免费
 */
export function isFreePlan(plan: RawPlan): boolean {
  if (isCustomPricing(plan)) return false;
  return plan.price === 0;
}

/**
 * 归一化「包含」的权益
 *
 * 优先使用后端 feature_items；缺失时回退解析 features 字符串数组。
 * included=false 的项会被剔除，统一交给 normalizeExcludedFeatures 渲染。
 */
export function normalizeFeatures(plan: RawPlan): BillingPlanFeatureItem[] {
  if (plan.feature_items && plan.feature_items.length) {
    return plan.feature_items
      .filter((item) => item.included !== false)
      .map((item) => ({
        text: item.text,
        included: true,
        tip: item.tip,
      }));
  }

  // 回退：把 string[] 拆成结构化项
  return (plan.features || []).map((text) => ({
    text,
    included: true,
  }));
}

/**
 * 归一化「不包含」的权益
 *
 * 两种来源，按优先级：
 * 1. 后端独立数组 excluded_features: [{key, text}]  ← 当前主方案
 * 2. feature_items 中 included=false 的项            ← 兼容合并方案
 *
 * 两者都存在时以独立数组为准，避免重复渲染。
 */
export function normalizeExcludedFeatures(
  plan: RawPlan,
): BillingPlanExcludedFeature[] {
  if (plan.excluded_features && plan.excluded_features.length) {
    return plan.excluded_features
      .filter((item) => Boolean(item && item.text))
      .map((item) => ({
        key: item.key,
        text: item.text,
        tip: item.tip,
      }));
  }

  // 兼容：feature_items 里已含 included=false 项
  if (plan.feature_items && plan.feature_items.length) {
    return plan.feature_items
      .filter((item) => item.included === false)
      .map((item) => ({
        text: item.text,
        tip: item.tip,
      }));
  }

  return [];
}

/**
 * 资源额度项
 *
 * 文案规范见 docs/design/ui-design-pricing-p0.md §9A.1 / §9A.6：
 * 直接展示带数字的硬额度（如"最多 5 个网站"），企业版用"不限"，
 * 避免"无限"表述。数字与单位不得拆行。
 */
export interface PlanQuotaItem {
  /** 数值，-1 表示不限 */
  value: number;
  /** 展示文案 */
  text: string;
}

/**
 * 从后端 limits 派生资源额度列表
 *
 * 后端 limits 键（backend/services/billing/pricing_service.py::LIMIT_ALIASES）：
 *   max_websites / max_ai_generation_per_month / max_keywords /
 *   max_publish_per_month / max_seats / max_website_audit_per_month
 *
 * -1 → "不限"
 *  0 → 不展示（该档位未开放此维度）
 */
export function normalizeQuotas(plan: RawPlan): PlanQuotaItem[] {
  const limits: Record<string, number> = plan.limits || {};
  const pick = (...keys: string[]): number | undefined => {
    for (const k of keys) {
      const v = limits[k];
      if (typeof v === "number") return v;
    }
    return undefined;
  };

  const items: PlanQuotaItem[] = [];

  const websites = pick("max_websites");
  if (websites !== undefined && websites !== 0) {
    items.push({
      value: websites,
      text: websites < 0 ? "不限网站" : `最多 ${websites} 个网站`,
    });
  }

  const generations = pick(
    "max_ai_generation_per_month",
    "ai_generation_per_month",
  );
  if (generations !== undefined && generations !== 0) {
    items.push({
      value: generations,
      text:
        generations < 0
          ? "不限 AI 生成次数"
          : `每月最多 ${generations} 次 AI 生成`,
    });
  }

  const keywords = pick("max_keywords");
  if (keywords !== undefined && keywords !== 0) {
    items.push({
      value: keywords,
      text: keywords < 0 ? "不限关键词" : `最多 ${keywords} 个关键词`,
    });
  }

  const publish = pick("max_publish_per_month");
  if (publish !== undefined && publish !== 0) {
    items.push({
      value: publish,
      text: publish < 0 ? "不限发布篇数" : `每月最多 ${publish} 篇发布`,
    });
  }

  const seats = pick("max_seats");
  if (seats !== undefined && seats !== 0) {
    items.push({
      value: seats,
      text: seats < 0 ? "不限席位" : `最多 ${seats} 个席位`,
    });
  }

  const audit = pick("max_website_audit_per_month");
  if (audit !== undefined && audit !== 0) {
    items.push({
      value: audit,
      text: audit < 0 ? "不限网站审计" : `每月最多 ${audit} 次网站审计`,
    });
  }

  return items;
}
