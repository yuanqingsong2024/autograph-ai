/**
 * SEO 套餐管理（管理员）Composable
 *
 * 供 Settings 页「SEO 套餐管理」tab 使用，调用 admin 端点列出所有用户配额
 * 并支持升级/降级用户套餐。
 *
 * 对照 useAIProviders.ts 的组合式写法，但走共享 api 层（自动认证 + 信封处理）。
 */
import { ref } from "vue";
import { ElMessage } from "element-plus";
import api from "@/api";
import { createLogger } from "@/utils/logger";

const log = createLogger("seoQuotaAdmin");

export interface UserQuotaRow {
  id: number;
  username: string;
  email: string;
  is_admin: boolean;
  is_active: boolean;
  created_at: string | null;
  seo_quota: {
    plan: string;
    is_active: boolean;
    within_limit: boolean;
    daily: { used: number; limit: number; remaining: number };
    monthly: { used: number; limit: number; remaining: number };
    last_daily_reset_at: string | null;
    last_monthly_reset_at: string | null;
  } | null;
}

export function useSEOQuotaAdmin() {
  const users = ref<UserQuotaRow[]>([]);
  const total = ref(0);
  const loading = ref(false);
  const saving = ref(false);
  const savingUserId = ref<number | null>(null);

  /**
   * 拉取用户配额列表
   */
  async function fetchUsers(params?: { limit?: number; offset?: number }): Promise<void> {
    loading.value = true;
    try {
      const response = await api.seo.adminListUsers({
        page: Math.floor((params?.offset ?? 0) / (params?.limit ?? 20)) + 1,
        size: params?.limit ?? 20,
      } as unknown as Parameters<typeof api.seo.adminListUsers>[0]);
      const res = response as unknown as { success: boolean; data?: { users?: UserQuotaRow[]; total?: number }; message?: string };
      if (res?.success) {
        users.value = res.data?.users || [];
        total.value = res.data?.total || 0;
      } else {
        throw new Error(res?.message || "获取用户配额列表失败");
      }
    } catch (err) {
      log.error("[useSEOQuotaAdmin] 获取列表失败:", err);
      ElMessage.error((err as Error).message || "获取用户配额列表失败");
    } finally {
      loading.value = false;
    }
  }

  /**
   * 设置用户套餐
   */
  async function setUserPlan(
    userId: number,
    plan: string,
    isActive = true,
  ): Promise<boolean> {
    saving.value = true;
    savingUserId.value = userId;
    try {
      const response = await api.seo.adminSetUserPlan(String(userId), {
        plan,
      } as unknown as Parameters<typeof api.seo.adminSetUserPlan>[1]);
      const res = response as unknown as { success: boolean; data?: { seo_quota: UserQuotaRow["seo_quota"] }; message?: string };
      if (res?.success) {
        ElMessage.success(`已将用户 #${userId} 套餐更新为 ${plan}`);
        // 本地刷新该行的配额状态
        const newQuota = res.data?.seo_quota;
        const idx = users.value.findIndex((u) => u.id === userId);
        if (idx !== -1 && newQuota) {
          users.value[idx].seo_quota = newQuota;
        }
        return true;
      }
      throw new Error(res?.message || "套餐更新失败");
    } catch (err) {
      log.error("[useSEOQuotaAdmin] 更新套餐失败:", err);
      ElMessage.error((err as Error).message || "套餐更新失败");
      return false;
    } finally {
      saving.value = false;
      savingUserId.value = null;
    }
  }

  return {
    users,
    total,
    loading,
    saving,
    savingUserId,
    fetchUsers,
    setUserPlan,
  };
}