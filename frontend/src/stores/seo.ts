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

// 错误类型定义
interface SeoError {
  code?: string;
  message: string;
  status?: number;
}

/**
 * 统一提取错误信息的辅助函数
 */
function extractErrorMessage(err: unknown, fallback: string): string {
  if (err instanceof Error) {
    return err.message || fallback;
  }
  if (typeof err === "string") {
    return err || fallback;
  }
  if (err && typeof err === "object") {
    // 处理 { message: string } 格式
    if ("message" in err && typeof (err as any).message === "string") {
      return (err as any).message || fallback;
    }
    // 处理 axios 错误格式
    if ("response" in err) {
      const axiosErr = err as { response?: { data?: { message?: string } } };
      return axiosErr.response?.data?.message || fallback;
    }
  }
  return fallback;
}

/**
 * 判断是否为 HTTP 状态码错误
 */
function getHttpStatus(err: unknown): number | undefined {
  if (err && typeof err === "object") {
    const errObj = err as { response?: { status?: number }; status?: number };
    return errObj?.response?.status || errObj?.status;
  }
  return undefined;
}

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
  // 追踪错误来源，用于 UI 显示
  const lastErrorSource = ref<string | null>(null);

  // ==================== Getters ====================
  const hasAnalyzeResult = computed(() => analyzeResult.value !== null);
  const hasOptimizeResult = computed(() => optimizeResult.value !== null);
  const dailyRemaining = computed(() => quota.value?.seo_quota?.daily?.remaining ?? null);
  const dailyLimit = computed(() => quota.value?.seo_quota?.daily?.limit ?? null);
  const monthlyRemaining = computed(() => quota.value?.seo_quota?.monthly?.remaining ?? null);
  const monthlyLimit = computed(() => quota.value?.seo_quota?.monthly?.limit ?? null);
  const planName = computed(() => quota.value?.seo_quota?.plan ?? "free");
  const hasError = computed(() => error.value !== null);

  // ==================== 辅助方法 ====================

  /**
   * 设置错误状态
   */
  function setError(message: string, source: string) {
    error.value = message;
    lastErrorSource.value = source;
    log.error(`[SeoStore] ${source} 错误:`, message);
  }

  /**
   * 清除错误状态
   */
  function clearError() {
    error.value = null;
    lastErrorSource.value = null;
  }

  // ==================== Actions ====================

  /**
   * 获取 SEO 配额 + token/cost 配额快照
   */
  async function fetchQuota(): Promise<void> {
    loadingQuota.value = true;
    clearError();
    try {
      const response = await api.seo.getQuota() as unknown as { success: boolean; data?: unknown; message?: string };
      if (response?.success) {
        quota.value = response.data;
      } else {
        throw new Error(response?.message || "获取配额失败");
      }
    } catch (err) {
      const message = extractErrorMessage(err, "获取配额失败");
      setError(message, "获取 SEO 配额");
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
    clearError();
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
      const message = extractErrorMessage(err, "内容分析失败");
      setError(message, "SEO 内容分析");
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
    clearError();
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
      const status = getHttpStatus(err);
      
      // 403 配额不足：axios 抛出的 error 带 response.status
      if (status === 403) {
        log.error("[SeoStore] 优化失败: 配额不足");
        // B-M3：失败 Toast 下移 80px，避开右侧「配额使用情况」卡片
        ElMessage({
          type: "warning",
          message: "SEO 优化配额不足，请升级套餐或等待配额重置",
          offset: 80,
          grouping: true,
        });
        fetchQuota();
      } else {
        const message = extractErrorMessage(err, "内容优化失败");
        setError(message, "SEO 内容优化");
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
    clearError();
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
      const message = extractErrorMessage(err, "获取优化历史失败");
      setError(message, "获取优化历史");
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
    clearError();
    try {
      const response = await api.seo.getHistoryDetail(String(id)) as unknown as { success: boolean; data?: unknown; message?: string };
      if (response?.success) {
        historyDetail.value = response.data;
        return response.data;
      }
      throw new Error(response?.message || "获取历史详情失败");
    } catch (err) {
      const message = extractErrorMessage(err, "获取历史详情失败");
      setError(message, "获取优化历史详情");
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
      const message = extractErrorMessage(err, "删除优化历史");
      setError(message, "删除优化历史");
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
    lastErrorSource,
    // getters
    hasAnalyzeResult,
    hasOptimizeResult,
    hasError,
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
    clearError,
  };
});

export default useSeoStore;
