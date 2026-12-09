/**
 * useDashboardData - 仪表盘**唯一**数据源（W3 口径统一）
 *
 * 为什么从「每个组件各拉一份」改成「模块级单例」：
 * 改动前仪表盘有四套互不相干的数据：
 *  1) 概览卡片      → DashboardStatsService（真实接口）
 *  2) 数据趋势图    → ChartsSection 内 `Math.random()` 现算（刷新两次数值必然不同）
 *  3) 平台分布饼图  → ChartsSection 硬编码 [35,30,25,10]，文案却取 stats.activePlatforms
 *  4) 深入分析      → AnalyticsTab 自己 axios `/statistics/growth-stats`（后端硬编码示例）
 *                     + 「系统状态 98.5%」「活跃 4 个平台」写死在模板里
 * 于是同一个页面四处数字互相矛盾。现在四处**共用同一份快照**（同一批真实接口，
 * 一次拉取、全局共享），任何一处都不可能再出现与别处不同的数字。
 *
 * 口径：只使用真实接口返回值。接口失败时保留 0 / 空数组 / 空态文案，
 * 不得回落到模拟数字，也不得用 Math.random 造数。
 *
 * @returns {Object} 仪表盘数据与操作
 */
import { ref, reactive, onMounted, onUnmounted } from "vue";
import { ElMessage } from "element-plus";
import { DashboardStatsService } from "@/services/dashboard-stats-service";
import { createLogger } from "@/utils/logger";

const log = createLogger("useDashboardData");

/** 最近活动展示条数上限（与改动前硬编码 3 条的视觉占位一致，卡片高度不变） */
const ACTIVITY_LIMIT = 5;

/** 自动刷新间隔（毫秒） */
const AUTO_REFRESH_MS = 30000;

/** 系统健康的「未知」缺省值（接口不可用时显示，绝不用假的「正常/45ms」顶替） */
const EMPTY_SYSTEM_HEALTH = {
  available: false,
  status: "unknown",
  label: "未知",
  responseTime: null,
  database: "unknown",
  minio: "unknown",
  cpuPercent: null,
  memoryPercent: null,
  diskPercent: null,
  diskFreeGb: null,
  checkedAt: null,
};

/** 计数初值全 0：A5 要求「真实为 0 就显示 0」，不得首帧先给一屏好看的假数字 */
const EMPTY_STATS = {
  totalCollectedData: 0,
  totalGeneratedContent: 0,
  totalPublishedContent: 0,
  totalGeneratedWords: 0,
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
};

/** 空趋势：dates 为空 ⇒ 四个图表一律走空态，不绘制任何曲线 */
const EMPTY_TREND = {
  dates: [],
  collection: [],
  generation: [],
  publishing: [],
  totals: { collection: 0, generation: 0, publishing: 0 },
  truncated: false,
};

// ====================================================================
// 模块级单例状态：概览 / 数据趋势 / 平台分布 / 深入分析 全部读这里
// ====================================================================
const loading = ref(false);
const loaded = ref(false);
const degraded = ref(false);
const trendPeriod = ref("7d");

const stats = reactive({ ...EMPTY_STATS });
const systemHealth = reactive({ ...EMPTY_SYSTEM_HEALTH });
const trend = ref({ ...EMPTY_TREND });
const platformDistribution = ref([]);
const qualityDistribution = reactive({ high: 0, medium: 0, low: 0, average: 0 });
const recentActivities = ref([]);

let refreshTimer = null;
let inflight = null;
let autoRefreshConsumers = 0;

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

/** 只接受有效数字，避免接口返回 null/字符串把卡片撑成 NaN */
const safeNumber = (value) => {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string") {
    const parsed = Number.parseFloat(value);
    return Number.isFinite(parsed) ? parsed : 0;
  }
  return 0;
};

/** 把快照里的统计逐个安全地写进单例 stats（未知键/无效值一律忽略） */
const applyStats = (source) => {
  if (!source || typeof source !== "object") return;
  for (const [key, value] of Object.entries(source)) {
    if (key in stats && value !== undefined && value !== null) {
      stats[key] = safeNumber(value);
    }
  }
};

/** 快照里的系统健康（接口不可用时回到「未知」，不保留上一次的假正常） */
const applySystemHealth = (source) => {
  Object.assign(systemHealth, EMPTY_SYSTEM_HEALTH, source || {});
};

/**
 * 拉取整份仪表盘快照并写入单例状态。
 *
 * 并发保护：概览与深入分析可能同时挂载，`inflight` 保证一次刷新只发一批请求，
 * 两处拿到的是**同一份**结果（这也是「四处口径一致」的结构保证）。
 */
const loadStats = async ({ silent = false } = {}) => {
  if (inflight) return inflight;

  if (!silent) loading.value = true;

  inflight = (async () => {
    try {
      const snapshot = await DashboardStatsService.getSnapshot({
        activityLimit: ACTIVITY_LIMIT,
        period: trendPeriod.value,
      });

      applyStats(snapshot.stats);
      recentActivities.value = Array.isArray(snapshot.activities)
        ? snapshot.activities
        : [];
      trend.value = snapshot.trend ? { ...EMPTY_TREND, ...snapshot.trend } : { ...EMPTY_TREND };
      platformDistribution.value = Array.isArray(snapshot.platformDistribution)
        ? snapshot.platformDistribution
        : [];
      Object.assign(qualityDistribution, {
        high: 0,
        medium: 0,
        low: 0,
        average: 0,
        ...(snapshot.qualityDistribution || {}),
      });
      applySystemHealth(snapshot.systemHealth);
      degraded.value = Boolean(snapshot.degraded);
      loaded.value = true;

      if (snapshot.degraded) {
        log.warn("部分统计接口失败，相关计数按 0 展示（不使用模拟数据兜底）");
      }
    } catch (error) {
      // 整体失败：保持 0 / 空态。宁可显示 0，也不显示编造的数字。
      log.error("加载 dashboard 数据失败（保持真实空态）:", error);
    } finally {
      loading.value = false;
    }
  })();

  try {
    await inflight;
  } finally {
    inflight = null;
  }
};

/**
 * 切换时间周期。
 *
 * 概览的趋势下拉与深入分析的周期单选共用**同一个** trendPeriod，
 * 因此同一时刻页面只存在一个周期口径（不会出现「概览 7 天、深入分析 30 天」）。
 */
const setPeriod = async (period) => {
  const next = ["7d", "30d", "90d"].includes(period) ? period : "7d";
  if (next === trendPeriod.value && loaded.value) return;
  trendPeriod.value = next;
  await loadStats({ silent: true });
};

/**
 * 刷新活动列表
 *
 * 改动前只弹一句「活动数据已刷新」，并没有刷新任何数据（假刷新）。
 * 现在真的重新拉一遍：计数、趋势、平台分布、质量分布同源刷新。
 * A-G3：补 activitiesRefreshing —— 之前 refreshActivities 用 silent:true，
 * loading 不会置位，点「刷新」按钮既不转圈也不置灰、也无进行中反馈。
 */
const activitiesRefreshing = ref(false);
const refreshActivities = async () => {
  activitiesRefreshing.value = true;
  try {
    await loadStats({ silent: true });
    safeShowMessage("success", "活动数据已刷新", 3000);
  } catch (error) {
    log.error("刷新活动失败:", error);
    safeShowMessage("error", "刷新活动失败", 5000);
  } finally {
    activitiesRefreshing.value = false;
  }
};

/** 开始自动刷新（多处消费只挂一个定时器） */
const startAutoRefresh = (interval = AUTO_REFRESH_MS) => {
  if (refreshTimer) return;
  refreshTimer = setInterval(() => {
    loadStats({ silent: true });
  }, interval);
};

/** 停止自动刷新 */
const stopAutoRefresh = () => {
  if (refreshTimer) {
    clearInterval(refreshTimer);
    refreshTimer = null;
  }
};

/** 测试专用：清空单例状态与定时器，避免用例之间互相污染 */
export function __resetDashboardDataForTests() {
  stopAutoRefresh();
  inflight = null;
  autoRefreshConsumers = 0;
  loading.value = false;
  loaded.value = false;
  degraded.value = false;
  trendPeriod.value = "7d";
  Object.assign(stats, EMPTY_STATS);
  applySystemHealth(null);
  trend.value = { ...EMPTY_TREND };
  platformDistribution.value = [];
  Object.assign(qualityDistribution, { high: 0, medium: 0, low: 0, average: 0 });
  recentActivities.value = [];
}

export function useDashboardData() {
  // 挂载时加载数据（单例已加载过则不重复拉取）
  onMounted(() => {
    if (!loaded.value) {
      loadStats();
    }
    autoRefreshConsumers += 1;
    startAutoRefresh();
  });

  // 组件卸载时清理定时器（最后一个消费者卸载才真正停止）
  onUnmounted(() => {
    autoRefreshConsumers = Math.max(0, autoRefreshConsumers - 1);
    if (autoRefreshConsumers === 0) {
      stopAutoRefresh();
    }
  });

  return {
    stats,
    systemHealth,
    // 兼容旧调用方：`systemStatus` 语义已被 systemHealth 取代
    systemStatus: systemHealth,
    trend,
    platformDistribution,
    qualityDistribution,
    recentActivities,
    loading,
    activitiesRefreshing,
    loaded,
    degraded,
    trendPeriod,
    loadStats,
    setPeriod,
    refreshActivities,
    startAutoRefresh,
    stopAutoRefresh,
  };
}
