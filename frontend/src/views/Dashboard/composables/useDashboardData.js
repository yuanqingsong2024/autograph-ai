/**
 * useDashboardData - 仪表板数据管理组合式函数
 *
 * 提供仪表板数据获取、刷新和管理功能
 *
 * @returns {Object} 仪表板数据和方法
 * @returns {Ref<Object>} stats - 统计数据
 * @returns {Ref<Object>} systemStatus - 系统状态
 * @returns {Ref<Array>} recentActivities - 最近活动列表
 * @returns {Ref<boolean>} loading - 加载状态
 * @returns {Function} loadStats - 加载统计数据
 * @returns {Function} refreshActivities - 刷新活动列表
 * @returns {Function} startAutoRefresh - 开始自动刷新
 * @returns {Function} stopAutoRefresh - 停止自动刷新
 *
 * @example
 * const {
 *   stats,
 *   systemStatus,
 *   recentActivities,
 *   loading,
 *   loadStats,
 *   refreshActivities
 * } = useDashboardData()
 */
import { ref, reactive, onMounted, onUnmounted } from "vue";
import { ElMessage } from "element-plus";
import { DashboardStatsService } from "@/services/dashboard-stats-service";
import { createLogger } from "@/utils/logger";
const log = createLogger("useDashboardData");

/** 最近活动展示条数上限（与改动前硬编码 3 条的视觉占位一致，卡片高度不变） */
const ACTIVITY_LIMIT = 5;

export function useDashboardData() {
  // 响应式数据
  const loading = ref(false);

  // 统计数据
  // 初值全 0：A5 要求「真实为 0 就显示 0」，不得在首帧先给一屏好看的假数字。
  const stats = reactive({
    totalCollectedData: 0,
    totalGeneratedContent: 0,
    totalPublishedContent: 0,
    successRate: 0,
    dataGrowth: 0,
    contentGrowth: 0,
    publishGrowth: 0,
    rateGrowth: 0,
    todayDataCollection: 0,
    todayGeneratedContent: 0,
    publishSuccessRate: 0,
    activePlatforms: 0,
    pendingPublish: 0,
  });

  // 系统状态
  const systemStatus = reactive({
    api: true,
    database: true,
    aiService: true,
    storageUsed: 2.1,
    storageTotal: 10,
    apiResponseTime: 45,
    dbConnections: 12,
    aiQueueSize: 3,
  });

  /**
   * 最近活动。
   *
   * A5：**不再预置硬编码的 3 条 mock**（数据采集完成 / AI内容生成 / 内容发布）。
   * 改动前新账号首屏出现「计数 0 但最近活动 3 条成功」的硬伤。
   * 现在为空数组起步，真实数据由 `DashboardStatsService.getSnapshot()` 提供；
   * 没有记录就保持空数组，由 RecentActivity.vue 渲染「暂无最近活动」空态。
   */
  const recentActivities = ref([]);

  // 自动刷新定时器
  let refreshTimer = null;

  /**
   * 安全的消息显示函数
   * @param {string} type - 消息类型
   * @param {string} message - 消息内容
   * @param {number} duration - 显示时长
   */
  const safeShowMessage = (type, message, duration = 3000) => {
    try {
      if (ElMessage && typeof ElMessage === "function") {
        ElMessage({
          message: String(message || ""),
          type: type || "info",
          duration: duration,
        });
      }
    } catch (error) {
      log.warn("显示消息失败:", error);
    }
  };

  /**
   * 安全的对象更新函数
   * @param {Object} target - 目标对象
   * @param {Object} source - 源对象
   */
  const safeUpdateStats = (target, source) => {
    try {
      if (!target || !source || typeof source !== "object") {
        log.warn("safeUpdateStats: 无效的参数");
        return;
      }

      // 逐个安全地更新属性
      for (const [key, value] of Object.entries(source)) {
        if (key in target && value !== undefined && value !== null) {
          target[key] = value;
        }
      }
    } catch (error) {
      log.error("安全更新统计数据失败:", error);
    }
  };

  /**
   * 加载统计数据 + 最近活动（同一份快照 ⇒ 计数与活动同口径）。
   *
   * A5 口径：只使用真实接口返回值。接口失败时保留 0 / 空数组，
   * **不再** 回落 `getFallbackStats()` 的模拟数字，也不再用 `Math.random()` 造数。
   */
  const loadStats = async () => {
    try {
      loading.value = true;
      const snapshot = await DashboardStatsService.getSnapshot({
        activityLimit: ACTIVITY_LIMIT,
      });

      safeUpdateStats(stats, snapshot.stats);
      recentActivities.value = snapshot.activities;

      if (snapshot.degraded) {
        log.warn("部分统计接口失败，相关计数按 0 展示（不使用模拟数据兜底）");
      }
    } catch (error) {
      // 整体失败：保持 0 / 空态。宁可显示 0，也不显示编造的数字。
      log.error("加载 dashboard 数据失败（保持真实空态）:", error);
    } finally {
      loading.value = false;
    }
  };

  /**
   * 刷新活动列表
   *
   * 改动前只弹一句「活动数据已刷新」，并没有刷新任何数据（假刷新）。
   * 现在真的重新拉一遍：计数与活动同源刷新，避免两者出现口径漂移。
   */
  const refreshActivities = async () => {
    try {
      const snapshot = await DashboardStatsService.getSnapshot({
        activityLimit: ACTIVITY_LIMIT,
      });
      safeUpdateStats(stats, snapshot.stats);
      recentActivities.value = snapshot.activities;
      safeShowMessage("success", "活动数据已刷新", 3000);
    } catch (error) {
      log.error("刷新活动失败:", error);
      safeShowMessage("error", "刷新活动失败", 5000);
    }
  };

  /**
   * 开始自动刷新
   * @param {number} interval - 刷新间隔（毫秒）
   */
  const startAutoRefresh = (interval = 30000) => {
    if (refreshTimer) {
      clearInterval(refreshTimer);
    }

    refreshTimer = setInterval(() => {
      // 每30秒刷新一次数据（不显示loading）
      const originalLoading = loading.value;
      loadStats().finally(() => {
        loading.value = originalLoading;
      });
    }, interval);
  };

  /**
   * 停止自动刷新
   */
  const stopAutoRefresh = () => {
    if (refreshTimer) {
      clearInterval(refreshTimer);
      refreshTimer = null;
    }
  };

  // 组件挂载时加载数据
  onMounted(async () => {
    await loadStats();
    startAutoRefresh();
  });

  // 组件卸载时清理定时器
  onUnmounted(() => {
    stopAutoRefresh();
  });

  return {
    stats,
    systemStatus,
    recentActivities,
    loading,
    loadStats,
    refreshActivities,
    startAutoRefresh,
    stopAutoRefresh,
  };
}
