/**
 * SEO 内容优化 Store
 *
 * 管理 SEO 分析/优化/历史/配额的共享状态，供 SEOAnalyze 与 SEOOptimize 两个页面复用。
 * 对照 stores/hotTopics.ts 的 composition API setup 风格。
 *
 * 响应信封约定：client.ts 响应拦截器返回整个 {success, message, data}，
 * 这里读 response.data 取业务 payload，response.success 判状态。
 */
import { defineStore } from "pinia";
import { ref, computed } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import { createLogger } from "@/utils/logger";
import { handleApiError } from "@/utils/error-handler";

const log = createLogger("seo");

export const useSeoStore = defineStore("seo", () => {
  // ==================== State ====================
  const analyzeResult = ref<any>(null);
  const optimizeResult = ref<any>(null);
  const history = ref<any[]>([]);
  const historyTotal = ref(0);
  const quota = ref<any>(null);
  const historyDetail = ref<any>(null);

  const loadingAnalyze = ref(false);
  const loadingOptimize = ref(false);
  const loadingHistory = ref(false);
  const loadingQuota = ref(false);
  const loadingDetail = ref(false);

  const error = ref<string | null>(null);

  // ==================== Getters ====================
  const hasAnalyzeResult = computed(() => analyzeResult.value !== null);
  const hasOptimizeResult = computed(() => optimizeResult.value !== null);
  const dailyRemaining = computed(() => quota.value?.seo_quota?.daily?.remaining ?? null);
  const dailyLimit = computed(() => quota.value?.seo_quota?.daily?.limit ?? null);
  const monthlyRemaining = computed(() => quota.value?.seo_quota?.monthly?.remaining ?? null);
  const monthlyLimit = computed(() => quota.value?.seo_quota?.monthly?.limit ?? null);
  const planName = computed(() => quota.value?.seo_quota?.plan ?? "free");

  // ==================== Actions ====================

  /**
   * 获取 SEO 配额 + token/cost 配额快照
   */
  async function fetchQuota(): Promise<void> {
    loadingQuota.value = true;
    error.value = null;
    try {
      const response = await api.seo.getQuota() as unknown as { success: boolean; data?: unknown; message?: string };
      if (response?.success) {
        quota.value = response.data;
      } else {
        throw new Error(response?.message || "获取配额失败");
      }
    } catch (err) {
      log.error("[SeoStore] 获取配额失败:", err);
      error.value = (err as Error).message || "获取配额失败";
      handleApiError(err as Error, "获取 SEO 配额");
    } finally {
      loadingQuota.value = false;
    }
  }

  /**
   * 综合分析内容（不调用 AI，纯本地计算，不扣配额）
   */
  async function runAnalyze(params: {
    content: string;
    title?: string;
    keywords?: string[];
  }): Promise<boolean> {
    if (!params.content?.trim()) {
      ElMessage.warning("请输入要分析的内容");
      return false;
    }
    loadingAnalyze.value = true;
    error.value = null;
    try {
      const response = await api.seo.analyze({
        content: params.content,
        title: params.title || "",
        keywords: params.keywords || [],
      } as unknown as Parameters<typeof api.seo.analyze>[0]) as unknown as { success: boolean; data?: unknown; message?: string };
      if (response?.success) {
        analyzeResult.value = response.data;
        return true;
      }
      throw new Error(response?.message || "内容分析失败");
    } catch (err) {
      log.error("[SeoStore] 分析失败:", err);
      error.value = (err as Error).message || "内容分析失败";
      handleApiError(err as Error, "SEO 内容分析");
      return false;
    } finally {
      loadingAnalyze.value = false;
    }
  }

  /**
   * AI 优化内容（扣 SEO 按次配额）
   * 配额不足时后端返回 403，这里捕获并刷新配额。
   */
  async function runOptimize(params: {
    content: string;
    optimization_type?: string;
  }): Promise<boolean> {
    if (!params.content?.trim()) {
      ElMessage.warning("请输入要优化的内容");
      return false;
    }
    loadingOptimize.value = true;
    error.value = null;
    try {
      const response = await api.seo.optimize({
        content: params.content,
        optimization_type: params.optimization_type || "comprehensive",
      } as unknown as Parameters<typeof api.seo.optimize>[0]) as unknown as { success: boolean; data?: unknown; message?: string };
      if (response?.success && (response.data as { success?: boolean })?.success) {
        optimizeResult.value = response.data;
        // 优化成功后刷新配额显示（后端已扣减）
        fetchQuota();
        return true;
      }
      // 业务层失败但 HTTP 200
      throw new Error((response?.data as { error?: string })?.error || response?.message || "内容优化失败");
    } catch (err: unknown) {
      log.error("[SeoStore] 优化失败:", err);
      // 403 配额不足：axios 抛出的 error 带 response.status
      const errObj = err as { response?: { status?: number }; status?: number };
      const status = errObj?.response?.status || errObj?.status;
      if (status === 403) {
        ElMessage.warning("SEO 优化配额不足，请升级套餐或等待配额重置");
        fetchQuota();
      } else {
        error.value = (err as Error).message || "内容优化失败";
        handleApiError(err as Error, "SEO 内容优化");
      }
      return false;
    } finally {
      loadingOptimize.value = false;
    }
  }

  /**
   * 获取优化历史列表
   */
  async function fetchHistory(params?: { limit?: number; offset?: number }): Promise<void> {
    loadingHistory.value = true;
    error.value = null;
    try {
      const response = await api.seo.getHistory({
        limit: String(params?.limit ?? 20),
        offset: String(params?.offset ?? 0),
      } as unknown as Parameters<typeof api.seo.getHistory>[0]) as unknown as { success: boolean; data?: { histories?: unknown[]; total?: number }; message?: string };
      if (response?.success) {
        history.value = response.data?.histories || [];
        historyTotal.value = response.data?.total || 0;
      } else {
        throw new Error(response?.message || "获取优化历史失败");
      }
    } catch (err) {
      log.error("[SeoStore] 获取历史失败:", err);
      error.value = (err as Error).message || "获取优化历史失败";
      handleApiError(err as Error, "获取优化历史");
    } finally {
      loadingHistory.value = false;
    }
  }

  /**
   * 获取历史详情（用于弹窗展示）
   */
  async function fetchHistoryDetail(id: number): Promise<unknown | null> {
    loadingDetail.value = true;
    try {
      const response = await api.seo.getHistoryDetail(String(id)) as unknown as { success: boolean; data?: unknown; message?: string };
      if (response?.success) {
        historyDetail.value = response.data;
        return response.data;
      }
      throw new Error(response?.message || "获取历史详情失败");
    } catch (err) {
      log.error("[SeoStore] 获取详情失败:", err);
      handleApiError(err as Error, "获取优化历史详情");
      return null;
    } finally {
      loadingDetail.value = false;
    }
  }

  /**
   * 删除历史记录（带确认弹窗）
   */
  async function deleteHistoryById(id: number): Promise<boolean> {
    try {
      await ElMessageBox.confirm("确定删除这条优化历史记录吗？", "删除确认", {
        type: "warning",
        confirmButtonText: "删除",
        cancelButtonText: "取消",
      });
    } catch {
      // 用户取消
      return false;
    }
    try {
      const response = await api.seo.deleteHistory(String(id)) as unknown as { success: boolean; message?: string };
      if (response?.success) {
        ElMessage.success("删除成功");
        // 从本地列表中移除，避免重新请求
        history.value = history.value.filter((h) => (h as { id?: number }).id !== id);
        historyTotal.value = Math.max(0, historyTotal.value - 1);
        return true;
      }
      throw new Error(response?.message || "删除失败");
    } catch (err) {
      log.error("[SeoStore] 删除历史失败:", err);
      handleApiError(err as Error, "删除优化历史");
      return false;
    }
  }

  /**
   * 清空当前分析/优化结果（切换页面或手动重置时调用）
   */
  function clearResults(): void {
    analyzeResult.value = null;
    optimizeResult.value = null;
  }

  return {
    // state
    analyzeResult,
    optimizeResult,
    history,
    historyTotal,
    quota,
    historyDetail,
    loadingAnalyze,
    loadingOptimize,
    loadingHistory,
    loadingQuota,
    loadingDetail,
    error,
    // getters
    hasAnalyzeResult,
    hasOptimizeResult,
    dailyRemaining,
    dailyLimit,
    monthlyRemaining,
    monthlyLimit,
    planName,
    // actions
    fetchQuota,
    runAnalyze,
    runOptimize,
    fetchHistory,
    fetchHistoryDetail,
    deleteHistoryById,
    clearResults,
  };
});

export default useSeoStore;