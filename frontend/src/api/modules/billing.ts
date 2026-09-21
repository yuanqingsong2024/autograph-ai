/**
 * 计费管理 API 模块
 *
 * 对应后端 /api/v1/billing/* 端点（套餐 / 结账 / 门户 / 取消订阅）
 */
import { service } from "../client";

export interface BillingPlan {
  id: string;
  name: string;
  price: number;
  features: string[];
}

export const billing = {
  /** 获取可用套餐列表 */
  plans: () => service.get<{ plans: BillingPlan[] }>("/billing/plans"),

  /** 创建结账会话 */
  checkout: (plan: string, paymentMethodId?: string) =>
    service.post<{ subscription_id?: string; client_secret?: string; status?: string }>(
      "/billing/checkout",
      { plan, payment_method_id: paymentMethodId },
    ),

  /** 创建客户门户会话（返回 url） */
  portal: () => service.post<{ url: string }>("/billing/portal"),

  /** 取消订阅 */
  cancel: () => service.post<{ status?: string; canceled_at?: number | null }>("/billing/cancel"),
};