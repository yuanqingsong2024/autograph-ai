/**
 * 计费管理 API 模块
 *
 * 对应后端 /api/v1/billing/* 端点（套餐 / 结账 / 门户 / 取消订阅）
 *
 * 定价数据由后端 pricing.json 单一来源派生，前端不硬编码价格。
 */
import { service } from "../client";

/** 结构化权益项：对应后端 feature_items 字段（可选，前端优先使用） */
export interface BillingPlanFeatureItem {
  text: string;
  included: boolean;
  tip?: string;
}

/**
 * 不包含的权益项：对应后端 excluded_features 字段
 *
 * 独立数组方案（@backend 正在补）：[{key, text}]
 * 若后端最终改为合并进 feature_items(included=false)，前端也已兼容
 */
export interface BillingPlanExcludedFeature {
  key?: string;
  text: string;
  tip?: string;
}

/** 套餐限额：对应后端 limits 字段（-1 表示不限，0 表示未开放） */
export interface BillingPlanLimits {
  max_websites?: number;
  max_ai_generation_per_month?: number;
  max_keywords?: number;
  max_publish_per_month?: number;
  max_seats?: number;
  [key: string]: number | undefined;
}

export interface BillingPlan {
  id: string;
  name: string;
  /**
   * 价格（元/月）
   * - 普通套餐为数字
   * - enterprise 为定制价：后端可能返回 0，也可能返回 null（语义更准）
   * - null 统一按「定制」处理，不进免费分支
   */
  price: number | null;
  /** 后端格式化价格（如 "¥99" / "定制" / "免费"），仅用于定制价展示 */
  price_display?: string;
  /** 简版权益列表（字符串数组），向后兼容 */
  features: string[];
  /** 结构化权益列表，存在时前端优先使用；缺失时回退解析 features */
  feature_items?: BillingPlanFeatureItem[];
  /** 不包含的权益列表（独立数组方案），在卡片底部以灰字单独渲染 */
  excluded_features?: BillingPlanExcludedFeature[];
  /** 额度限制 */
  limits?: BillingPlanLimits;
  /** 计费周期，如 "月" / "定制" */
  period?: string;
  /** 套餐描述（后端 tagline） */
  description?: string;
  /** 是否推荐套餐（展示"最受欢迎"徽标） */
  featured?: boolean;
  /** 是否引导联系销售（enterprise） */
  contact_sales?: boolean;
  /**
   * 销售联系邮箱（后端部署配置 SALES_CONTACT_EMAIL 派生）
   * - 配置时为邮箱字符串
   * - 未配置时为 null / 缺省 —— 前端不得硬编码占位假地址，
   *   此时联系销售走「复制咨询内容」兜底路径
   */
  contact_email?: string | null;
}

export interface BillingState {
  organization_id: number | null
  plan: string | null
  requested_plan?: string
  status: string
  can_manage: boolean
  pilot_plans?: string[]
  pilot_reason?: string | null
  configured?: boolean
  subscribed?: boolean
  cancel_pending?: boolean
  paid_until?: number
  portal?: boolean
}

export const billing = {
  status: (): Promise<BillingState> => service.get("/billing/status"),
  /** 获取可用套餐列表 */
  plans: () => service.get<{ plans: BillingPlan[] }>("/billing/plans"),

  /** 创建结账会话 */
  checkout: (plan: string): Promise<{url: string; order_id: string; status: string}> =>
    service.post("/billing/checkout", { plan }),

  /** 创建客户门户会话（返回 url） */
  portal: () => service.post<{ url: string }>("/billing/portal"),

  /** 取消订阅 */
  cancel: () =>
    service.post<{ status?: string; paid_until?: number }>(
      "/billing/cancel",
    ),
};
