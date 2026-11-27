import { service } from "@/api/client";
import { createLogger } from "@/utils/logger";
const log = createLogger("dashboard-stats-service");

/**
 * Dashboard 统计服务 —— **只出真实数据**（A5）。
 *
 * 口径（改动前 vs 改动后）：
 * - 改动前：`getRealStats()` 发现三项计数全为 0 就返回 `getFallbackStats()` 的
 *   **模拟数字**（采集 800-1300 / 生成 300-500 / 发布 500-800），增长率与
 *   pendingPublish 还用 `Math.random()` 造；「最近活动」是 Dashboard 组合式函数里
 *   硬编码的 3 条成功记录。于是新账号首屏出现「计数是几百上千、最近活动 3 条成功」，
 *   与真实 0 完全对不上。
 * - 改动后：每个计数都来自**同一个列表接口的 total**，最近活动来自**同一个接口的
 *   items** —— 计数与活动天然同口径：计数 0 ⇒ 无活动（空态）；有活动 ⇒ 计数非 0。
 *
 * 为什么用列表接口而不是 /xxx/stats 作为计数源：
 * - `/data-collection/stats` 后端是**桩实现**（routers/data_collection.py 直接返回
 *   `{"total": 0, "today": 0, "growth": 0}`），永远为 0，无法反映真实采集量；
 * - 列表接口的 `total` 是真实 SQL 计数，且与「最近活动」同源，一致性最强。
 */

/** 最近活动类型（与 RecentActivity.vue 的图标/配色映射一致） */
const ACTIVITY_TYPES = {
  collection: "data_collection",
  generation: "ai_generation",
  publishing: "publishing",
};

/** 状态归一：把后端各表的 status 收敛成组件认识的 success/warning/error/pending */
function normalizeStatus(status, successValues) {
  const value = String(status || "").toLowerCase();
  if (successValues.includes(value)) return "success";
  if (["failed", "error", "rejected"].includes(value)) return "error";
  return "pending";
}

/**
 * 解析后端时间戳。
 *
 * 后端统一返回 UTC 的 `YYYY-MM-DD HH:MM:SS`（无时区标记）。直接 `new Date(str)`
 * 会被浏览器按**本地时区**解析，导致「刚刚发生的活动」显示成「8小时前」。
 * 这里显式补 Z 再解析；带时区标记的 ISO 串原样交给 Date。
 */
function toDate(value) {
  if (!value) return null;
  if (value instanceof Date) return value;
  const raw = String(value).trim();
  const naive = /^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(\.\d+)?$/;
  const normalized = naive.test(raw) ? `${raw.replace(" ", "T")}Z` : raw;
  const date = new Date(normalized);
  return Number.isNaN(date.getTime()) ? null : date;
}

/** 标题截断（活动列表是一行标题，过长会挤坏布局） */
function truncate(text, max = 24) {
  const value = String(text || "").trim();
  if (!value) return "";
  return value.length > max ? `${value.slice(0, max)}…` : value;
}

// Dashboard实际统计数据服务
export class DashboardStatsService {
  /**
   * 一次拉齐 Dashboard 首屏需要的真实数据。
   *
   * 三个列表接口各取最新 `activityLimit` 条：
   * - `total` ⇒ 顶部三个计数
   * - `items` ⇒ 最近活动
   * 同一接口同一请求 ⇒ 「计数与活动同口径」在结构上成立，不靠事后对齐。
   *
   * @param {{ activityLimit?: number }} options
   * @returns {Promise<{ stats: object, activities: Array<object>, degraded: boolean }>}
   */
  static async getSnapshot(options = {}) {
    const activityLimit = options.activityLimit || 5;

    const [collection, generation, publishing] = await Promise.allSettled([
      service.get("/data-collection/list", {
        params: { page: 1, size: activityLimit },
      }),
      service.get("/ai-generation/list", {
        params: { page: 1, page_size: activityLimit },
      }),
      service.get("/publishing/list", {
        params: { page: 1, size: activityLimit },
      }),
    ]);

    // 「今日新增采集」：/data-collection/list 支持 start_date 过滤，
    // 用 **UTC 当日零点**作为起点（后端 created_at 为 UTC naive 串，按字符串比较）。
    // 之前这里硬编码 0，导致「今天明明采集了 2 条，卡片却显示今日新增 0」——
    // 同样是口径错误，只是方向相反。size=1 只为拿 total，不需要完整列表。
    const [collectionToday] = await Promise.allSettled([
      service.get("/data-collection/list", {
        params: { page: 1, size: 1, start_date: this.utcDayStart() },
      }),
    ]);

    // 成功率 / 增长率 / 活跃平台不是「条数」，单独取真实来源（失败就留 0，不造数）
    const [generationStats, publishingStats, platformStats, growthStats] =
      await Promise.allSettled([
        service.get("/ai-generation/stats"),
        service.get("/publishing/stats"),
        service.get("/configs/overview"),
        service.get("/statistics/growth"),
      ]);

    const collectionList = this.readList(collection, "data-collection/list");
    const generationList = this.readList(generation, "ai-generation/list");
    const publishingList = this.readList(publishing, "publishing/list");
    const collectionTodayList = this.readList(collectionToday, "data-collection/list(today)");

    const generationData = this.readPayload(generationStats);
    const publishingData = this.readPayload(publishingStats);
    const platformData = this.readPayload(platformStats);
    const growthData = this.readPayload(growthStats);

    const stats = {
      // 三个计数：与最近活动同一接口 —— 计数 0 ⇔ 无活动
      totalCollectedData: collectionList.total,
      totalGeneratedContent: generationList.total,
      totalPublishedContent: publishingList.total,

      // 真实成功率（无数据时为 0）
      successRate: this.toNumber(generationData?.success_rate),
      publishSuccessRate: this.toNumber(publishingData?.successRate),

      // 今日新增：采集来自 start_date 过滤的真实 total；生成来自 /ai-generation/stats 的 today
      todayDataCollection: collectionTodayList.total,
      todayGeneratedContent: this.toNumber(generationData?.today),

      // 真实活跃平台数（未配置即 0，不再用「兜底 3 个」把 0 显示成 3）
      activePlatforms: this.toNumber(platformData?.platforms?.enabled),

      // 周同比：仅在本周确实有新增时才有意义；新账号（week_count=0）显示 0，
      // 否则后端会给出 -100%（0/1-1），对「从没产生过数据」的账号是误导。
      dataGrowth: this.readGrowth(growthData?.data_collection),
      contentGrowth: this.readGrowth(growthData?.content_generation),
      publishGrowth: this.readGrowth(growthData?.publishing),

      // 待发布数：首屏卡片未展示该指标，保持 0（不再用 Math.random 造）
      pendingPublish: 0,
    };

    const activities = [
      ...collectionList.items.map((item) => this.toCollectionActivity(item)),
      ...generationList.items.map((item) => this.toGenerationActivity(item)),
      ...publishingList.items.map((item) => this.toPublishingActivity(item)),
    ]
      .filter(Boolean)
      .sort((a, b) => b.time.getTime() - a.time.getTime())
      .slice(0, activityLimit)
      .map((activity, index) => ({ ...activity, id: index + 1 }));

    const degraded = [collection, generation, publishing].some(
      (result) => result.status === "rejected",
    );

    return { stats, activities, degraded };
  }

  /**
   * 获取实际统计数据（兼容入口；等价于 getSnapshot().stats）
   * 只返回真实值：接口失败时对应字段为 0，**不再**回落到模拟数字。
   */
  static async getRealStats() {
    const { stats } = await this.getSnapshot();
    return this.validateStatsObject(stats);
  }

  /** 最近活动（真实数据；无记录时返回空数组，由组件渲染「暂无最近活动」空态） */
  static async getRecentActivities(limit = 5) {
    const { activities } = await this.getSnapshot({ activityLimit: limit });
    return activities;
  }

  /** 读取列表接口：`total` + `items`（兼容 success/data 与 status/data 两种外壳） */
  static readList(result, label) {
    const payload = this.readPayload(result);
    const total = this.toNumber(payload?.total);
    const items = Array.isArray(payload?.items) ? payload.items : [];
    if (result.status === "rejected") {
      log.warn(`列表接口失败，按 0 处理: ${label}`, result.reason);
    }
    return { total, items };
  }

  /** 统一取 data 载荷（拦截器已剥掉一层，这里再兜一层嵌套 data） */
  static readPayload(settled) {
    if (!settled || settled.status !== "fulfilled") return null;
    const body = settled.value;
    if (!body || typeof body !== "object") return null;
    const inner = body.data ?? body;
    return inner && typeof inner === "object" ? inner : null;
  }

  /** 安全转数字（null/undefined/NaN → 0） */
  static toNumber(value) {
    if (typeof value === "number" && !Number.isNaN(value)) return value;
    if (typeof value === "string") {
      const parsed = Number.parseFloat(value);
      return Number.isNaN(parsed) ? 0 : parsed;
    }
    return 0;
  }

  /**
   * UTC 当日零点的 `YYYY-MM-DD HH:MM:SS` 串（后端 created_at 为 UTC naive 格式）。
   *
   * 为什么不直接用本地时间：后端 `temp_collection_results.created_at` 存的是
   * UTC naive 时间戳（`core/db_timezone.py` 强制 UTC），而 `/data-collection/list`
   * 的 start_date 过滤是**字符串前缀比较**。若传本地（CST=UTC+8）日界，
   * 会把「昨天 16:00 UTC 之后」的数据算进今天，今日新增凭空多出一截。
   */
  static utcDayStart(now = new Date()) {
    const iso = now.toISOString(); // 已是 UTC
    return `${iso.slice(0, 10)} 00:00:00`;
  }

  /**
   * 周同比增长率：本周有新增才采用后端数值，否则 0。
   * 后端 `routers/statistics.py` 对「本周 0 条」的账号返回 -100%（0/1-1），
   * 对全新账号是误导性数字，这里收敛为 0（趋势徽章显示 0.0% 中性态）。
   */
  static readGrowth(block) {
    if (!block || typeof block !== "object") return 0;
    const weekCount = this.toNumber(block.week_count);
    if (weekCount <= 0) return 0;
    return Math.round(this.toNumber(block.week_growth) * 10) / 10;
  }

  /** 采集记录 → 活动视图模型 */
  static toCollectionActivity(item) {
    if (!item) return null;
    const time = toDate(item.created_at || item.collected_at);
    return {
      id: 0,
      type: ACTIVITY_TYPES.collection,
      title: `采集：${truncate(item.title) || "数据采集"}`,
      description: item.source ? `来源 ${item.source}` : "已完成一次数据采集",
      time: time || new Date(),
      // 采集列表里**存在**的记录就是已完成的一次采集，状态恒为成功。
      // `temp_collection_results` 表本来就没有 status 列（见后端 schema），
      // 用 `normalizeStatus(item.status, ...)` 读不到值 ⇒ normalizeStatus 落到
      // "pending"，界面上会把成功的采集显示成「处理中」，与「最近活动」的成功语义矛盾。
      status: item.status
        ? normalizeStatus(item.status, ["completed", "success", "done"])
        : "success",
    };
  }

  /** AI 生成记录 → 活动视图模型 */
  static toGenerationActivity(item) {
    if (!item) return null;
    const time = toDate(item.created_at || item.updated_at);
    const words = this.toNumber(item.word_count);
    const typeText = item.content_type ? `${item.content_type}` : "内容";
    return {
      id: 0,
      type: ACTIVITY_TYPES.generation,
      title: `生成：${truncate(item.title) || "AI 内容"}`,
      description: words > 0 ? `${typeText} · ${words} 字` : `${typeText} · 已生成`,
      time: time || new Date(),
      status: normalizeStatus(item.status, ["completed", "published", "success"]),
    };
  }

  /** 发布记录 → 活动视图模型 */
  static toPublishingActivity(item) {
    if (!item) return null;
    const time = toDate(item.publish_time || item.published_time || item.created_at);
    return {
      id: 0,
      type: ACTIVITY_TYPES.publishing,
      title: `发布：${truncate(item.title) || "内容发布"}`,
      description: item.platform ? `发布到 ${item.platform}` : "已提交发布",
      time: time || new Date(),
      status: normalizeStatus(item.status, ["success", "published"]),
    };
  }

  // 验证统计数据对象的完整性
  static validateStatsObject(stats) {
    const defaultStats = {
      totalCollectedData: 0,
      todayDataCollection: 0,
      totalGeneratedContent: 0,
      totalPublishedContent: 0,
      publishSuccessRate: 0,
      activePlatforms: 0,
      dataGrowth: 0,
      contentGrowth: 0,
      publishGrowth: 0,
    };

    // 确保所有字段都存在且为有效数值
    const validatedStats = {};
    for (const [key, defaultValue] of Object.entries(defaultStats)) {
      const value = stats[key];
      if (typeof value === "number" && !isNaN(value)) {
        validatedStats[key] = value;
      } else if (typeof value === "string" && !isNaN(parseFloat(value))) {
        validatedStats[key] = parseFloat(value);
      } else {
        validatedStats[key] = defaultValue;
      }
    }

    return validatedStats;
  }

  // 格式化数字显示
  static formatNumber(num) {
    try {
      const number = typeof num === "string" ? parseFloat(num) : num;
      if (isNaN(number)) return "0";

      if (number >= 1000000) {
        return (number / 1000000).toFixed(1) + "M";
      } else if (number >= 1000) {
        return (number / 1000).toFixed(1) + "K";
      }
      return number.toString();
    } catch (error) {
      log.warn("格式化数字失败:", error);
      return "0";
    }
  }

  // 格式化百分比
  static formatPercentage(num) {
    try {
      const number = typeof num === "string" ? parseFloat(num) : num;
      if (isNaN(number)) return "0.0%";
      return number.toFixed(1) + "%";
    } catch (error) {
      log.warn("格式化百分比失败:", error);
      return "0.0%";
    }
  }

  // 获取今日统计摘要
  static async getTodaySummary() {
    const { stats } = await this.getSnapshot();
    return {
      newData: stats.todayDataCollection || 0,
      // 真实来源只有 AI 生成提供了「今日」计数；内容/发布没有今日口径，
      // 不再用「总量 × 0.1」这种估算冒充真实值。
      newContent: stats.todayGeneratedContent || 0,
      newPublish: 0,
      avgSuccessRate: stats.publishSuccessRate || 0,
    };
  }
}
