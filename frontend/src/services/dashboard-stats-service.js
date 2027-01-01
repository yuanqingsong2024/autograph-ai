import { service } from "@/api/client";
import { createLogger } from "@/utils/logger";
import { healthText, deriveOverallStatus } from "@/utils/healthStatus";
const log = createLogger("dashboard-stats-service");

/**
 * Dashboard 统计服务 —— **只出真实数据**（A5）。
 *
 * 口径（改动前 vs 改动后）：
 * - 改动前：`getRealStats()` 发现三项计数全为 0 就返回 `getFallbackStats()` 的
 *   **模拟数字**（采集 800-1300 / 生成 300-500 / 发布 500-800），增长率与
 *   pendingPublish 还用随机数造；「最近活动」是 Dashboard 组合式函数里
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

/** 时间周期 → 天数（仪表盘唯一周期口径；概览与深入分析共用同一个周期值） */
const PERIOD_DAYS = { "7d": 7, "30d": 30, "90d": 90 };

/** 默认周期（与改动前的 7d 默认值保持一致） */
const DEFAULT_PERIOD = "7d";

/**
 * 趋势序列聚合参数。
 *
 * 为什么从列表接口聚合而不是读「假趋势接口」：
 * - 改动前趋势由前端在每次渲染时随机造数，刷新两次数值必然不同（W3 现象 2）；
 * - 后端 `/statistics/growth-stats` 是硬编码示例（12.5/8.3/15.7 + 2024-01 假日期序列），
 *   同样不能作为图表数据；
 * - 三个列表接口是真实 SQL 查询，且 `created_at` 可解析 ⇒ 按日聚合得到真实每日计数，
 *   新账号无记录时天然为 0（图表走空态）。
 *
 * 上限存在的理由：列表接口分页上限 100 且返回完整正文，翻页过多会让首屏变重；
 * 因此按「覆盖窗口所需的最少页数」翻页，命中上限时标记 `truncated`，由 UI 明示。
 */
const TREND_PAGE_SIZE = 50;
const TREND_MAX_PAGES = 4;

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
    const period = PERIOD_DAYS[options.period]
      ? options.period
      : DEFAULT_PERIOD;
    const days = PERIOD_DAYS[period];
    // 第一页同时服务「最近活动」与「趋势序列」：一次请求两个用途，不重复拉取。
    const pageSize = Math.max(TREND_PAGE_SIZE, activityLimit);

    const [collection, generation, publishing] = await Promise.allSettled([
      service.get("/data-collection/list", {
        params: { page: 1, size: pageSize },
      }),
      service.get("/ai-generation/list", {
        params: { page: 1, page_size: pageSize },
      }),
      service.get("/publishing/list", {
        params: { page: 1, size: pageSize },
      }),
    ]);

    // 言行一致的「同一批真实接口」：
    // - 今日新增采集：/data-collection/list + start_date（UTC 当日零点，后端 naive UTC 字符串比较）
    // - 成功率 / 今日生成：/ai-generation/stats
    // - 发布成功率 + **平台分布**：/publishing/stats（platforms 分组计数，真实 SQL GROUP BY）
    // - 质量分布：/statistics/content（quality 分组计数）
    // - 增长率：/statistics/growth（真实 SQL 计算，不用硬编码示例的 /statistics/growth-stats）
    // - 系统健康：/monitoring/health（真实探针；响应时间由前端实测本次请求耗时）
    const healthStartedAt = Date.now();
    const [
      collectionToday,
      generationStats,
      publishingStats,
      contentStats,
      growthStats,
      health,
    ] = await Promise.allSettled([
      service.get("/data-collection/list", {
        params: { page: 1, size: 1, start_date: this.utcDayStart() },
      }),
      service.get("/ai-generation/stats"),
      service.get("/publishing/stats"),
      service.get("/statistics/content"),
      service.get("/statistics/growth"),
      service.get("/monitoring/health"),
    ]);
    const healthResponseTime = Date.now() - healthStartedAt;

    const collectionList = this.readList(collection, "data-collection/list");
    const generationList = this.readList(generation, "ai-generation/list");
    const publishingList = this.readList(publishing, "publishing/list");
    const collectionTodayList = this.readList(
      collectionToday,
      "data-collection/list(today)",
    );

    const generationData = this.readPayload(generationStats);
    const publishingData = this.readPayload(publishingStats);
    const contentData = this.readPayload(contentStats);
    const growthData = this.readPayload(growthStats);

    // 平台分布：与「N 个平台」文案、概览卡「活跃平台数」共用同一个数组 ⇒ 天然同源
    const platformDistribution = this.readPlatformDistribution(publishingData);
    const qualityDistribution = this.readQualityDistribution(contentData);
    const systemHealth = this.readSystemHealth(health, healthResponseTime);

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

      // 活跃平台数 = **有发布记录的平台个数**（与平台分布饼图同一数组长度）。
      // 改动前取自 /configs/overview 的「已启用配置数」，与饼图（另一套硬编码数据）
      // 语义不同源：于是出现「0 个平台却有四段饼图」「概览 0 个 / 深入分析 4 个」。
      activePlatforms: platformDistribution.length,

      // 周同比：仅在本周确实有新增时才有意义；新账号（week_count=0）显示 0，
      // 否则后端会给出 -100%（0/1-1），对「从没产生过数据」的账号是误导。
      dataGrowth: this.readGrowth(growthData?.data_collection),
      contentGrowth: this.readGrowth(growthData?.content_generation),
      publishGrowth: this.readGrowth(growthData?.publishing),

      // 总字数：与「AI生成篇数 / 成功率」同一接口（/ai-generation/stats）
      totalGeneratedWords: this.toNumber(generationData?.totalWords),

      // 待发布数：首屏卡片未展示该指标，保持 0（不再用随机数造）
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

    // 趋势序列：与上面三个计数/活动**同一批列表接口**（同一批数据再按日聚合）
    const trend = await this.buildTrend({
      days,
      sources: [
        {
          key: "collection",
          total: collectionList.total,
          items: collectionList.items,
          url: "/data-collection/list",
          sizeParam: "size",
          dateFields: ["created_at", "collected_at"],
        },
        {
          key: "generation",
          total: generationList.total,
          items: generationList.items,
          url: "/ai-generation/list",
          sizeParam: "page_size",
          dateFields: ["created_at", "updated_at"],
        },
        {
          key: "publishing",
          total: publishingList.total,
          items: publishingList.items,
          url: "/publishing/list",
          sizeParam: "size",
          dateFields: ["publish_time", "published_time", "created_at"],
        },
      ],
    });

    const degraded = [collection, generation, publishing].some(
      (result) => result.status === "rejected",
    );

    return {
      stats,
      activities,
      trend,
      platformDistribution,
      qualityDistribution,
      systemHealth,
      period,
      degraded,
    };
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

  /**
   * 按日聚合真实趋势序列（无任何随机数/示例值）。
   *
   * 口径：一条记录只属于**一个** UTC 日期桶；桶口径与 `/data-collection/list` 的
   * `start_date`（UTC naive 字符串比较）一致，因此「今日新增」卡片与趋势最后一个点
   * 指的是同一个日界，不会互相打架。
   *
   * @param {{ days: number, sources: Array<object>, now?: Date }} options
   * @returns {Promise<{ dates: string[], collection: number[], generation: number[], publishing: number[], totals: object, truncated: boolean }>}
   */
  static async buildTrend({ days, sources, now = new Date() }) {
    const dates = this.utcDateKeys(days, now);
    const windowStart = Date.parse(`${dates[0]}T00:00:00Z`);
    const result = {
      dates,
      collection: [],
      generation: [],
      publishing: [],
      totals: { collection: 0, generation: 0, publishing: 0 },
      truncated: false,
    };

    const sum = (list) => list.reduce((total, value) => total + value, 0);

    for (const source of sources) {
      const rows = [];
      let items = Array.isArray(source.items) ? source.items : [];
      let total = this.toNumber(source.total);
      let page = 1;

      // 第一页来自 getSnapshot 的首批请求；只有当窗口还没覆盖完才继续翻页
      for (;;) {
        rows.push(...items);
        if (rows.length >= total || items.length === 0) break;

        const oldest = this.rowTime(items[items.length - 1], source.dateFields);
        // 列表按创建时间倒序 ⇒ 最旧一条已早于窗口起点，再翻页也没有窗口内数据
        if (oldest !== null && oldest < windowStart) break;
        if (page >= TREND_MAX_PAGES) {
          result.truncated = true;
          break;
        }

        page += 1;
        const next = await this.fetchListPage(source, page);
        if (!next) break;
        items = next.items;
        total = next.total || total;
        if (items.length === 0) break;
      }

      const counts = new Map(dates.map((date) => [date, 0]));
      for (const item of rows) {
        const time = this.rowTime(item, source.dateFields);
        if (time === null || time < windowStart) continue;
        const key = new Date(time).toISOString().slice(0, 10);
        if (counts.has(key)) counts.set(key, (counts.get(key) || 0) + 1);
      }

      const series = dates.map((date) => counts.get(date) || 0);
      result[source.key] = series;
      result.totals[source.key] = sum(series);
    }

    return result;
  }

  /** 趋势翻页（失败只丢当前页，已聚合的数据仍是真实值，不造数补齐） */
  static async fetchListPage(source, page) {
    try {
      const body = await service.get(source.url, {
        params: { page, [source.sizeParam]: TREND_PAGE_SIZE },
      });
      const payload = this.readBodyObject(body);
      return {
        items: Array.isArray(payload?.items) ? payload.items : [],
        total: this.toNumber(payload?.total),
      };
    } catch (error) {
      log.warn(
        `趋势分页失败（${source.url} page=${page}），保留已聚合的真实部分`,
        error,
      );
      return null;
    }
  }

  /** 最近的 N 个 UTC 日期键（升序，最后一个是今天），与趋势桶口径一致 */
  static utcDateKeys(days, now = new Date()) {
    const dayMs = 24 * 60 * 60 * 1000;
    const todayUtc = Date.parse(`${now.toISOString().slice(0, 10)}T00:00:00Z`);
    const keys = [];
    for (let i = days - 1; i >= 0; i -= 1) {
      keys.push(new Date(todayUtc - i * dayMs).toISOString().slice(0, 10));
    }
    return keys;
  }

  /** 取记录时间戳（毫秒）；多个候选字段按顺序尝试 */
  static rowTime(item, dateFields = ["created_at"]) {
    if (!item || typeof item !== "object") return null;
    for (const field of dateFields) {
      const date = toDate(item[field]);
      if (date) return date.getTime();
    }
    return null;
  }

  /** 原始响应体取 data 载荷（非 Promise.allSettled 包装版本） */
  static readBodyObject(body) {
    if (!body || typeof body !== "object") return null;
    const inner = body.data ?? body;
    return inner && typeof inner === "object" ? inner : null;
  }

  /** 平台分布：来自 /publishing/stats 的 platforms 分组计数（真实 SQL GROUP BY） */
  static readPlatformDistribution(publishingData) {
    const rows = Array.isArray(publishingData?.platforms)
      ? publishingData.platforms
      : [];
    return rows
      .map((row) => ({
        name: String(row?.name ?? "").trim() || "未知平台",
        value: this.toNumber(row?.published),
      }))
      .filter((row) => row.value > 0)
      .sort((a, b) => b.value - a.value);
  }

  /** 内容质量分布：来自 /statistics/content 的 quality 分组计数 */
  static readQualityDistribution(contentData) {
    const quality = contentData?.quality || {};
    return {
      high: this.toNumber(quality.high_quality),
      medium: this.toNumber(quality.medium_quality),
      low: this.toNumber(quality.low_quality),
      average: this.toNumber(quality.avg_quality),
    };
  }

  /** 系统健康：来自 /monitoring/health 的真实探针；不可用时全部置空（不伪造「正常/45ms」） */
  static readSystemHealth(settled, responseTime) {
    const payload = this.readPayload(settled);
    const unavailable = {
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
    if (!payload) return unavailable;

    // 服务项状态四态归一：disabled（未启用）必须与 unhealthy（故障）分开，
    // 否则「未启用 MinIO」会被前端显示成「异常」，把未启用伪装成故障（R3）。
    const serviceStatus = (value) =>
      ["healthy", "degraded", "unhealthy", "disabled"].includes(value)
        ? value
        : "unknown";
    const rawDatabase = payload.services?.database;
    const rawMinio = payload.services?.minio;
    const database = serviceStatus(
      typeof rawDatabase === "string" ? rawDatabase : rawDatabase?.status,
    );
    const minio = serviceStatus(
      typeof rawMinio === "string" ? rawMinio : rawMinio?.status,
    );

    // 整体结论：探针已给出 status 就用探针的；缺失时由各服务项统一推导
    // （deriveOverallStatus：unhealthy⇒degraded，disabled 不降级）。顶/底共用同一判定。
    const probeStatus = String(payload.status || "").toLowerCase();
    const status = ["healthy", "degraded", "unhealthy"].includes(probeStatus)
      ? probeStatus
      : deriveOverallStatus({ database, minio });

    return {
      available: true,
      status,
      // label 与底部卡片同源（healthText），杜绝一词两译
      label: healthText(status),
      responseTime: Number.isFinite(responseTime) ? responseTime : null,
      database,
      minio,
      cpuPercent: this.optionalNumber(payload.system?.cpu_percent),
      memoryPercent: this.optionalNumber(payload.system?.memory_percent),
      diskPercent: this.optionalNumber(payload.system?.disk_percent),
      diskFreeGb: this.optionalNumber(payload.system?.disk_free_gb),
      checkedAt: payload.timestamp || null,
    };
  }

  /** 可空数字：缺失时返回 null（UI 显示「—」），不用 0 冒充真实读数 */
  static optionalNumber(value) {
    if (typeof value === "number" && Number.isFinite(value)) return value;
    if (typeof value === "string") {
      const parsed = Number.parseFloat(value);
      return Number.isFinite(parsed) ? parsed : null;
    }
    return null;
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
      description:
        words > 0 ? `${typeText} · ${words} 字` : `${typeText} · 已生成`,
      time: time || new Date(),
      status: normalizeStatus(item.status, [
        "completed",
        "published",
        "success",
      ]),
    };
  }

  /** 发布记录 → 活动视图模型 */
  static toPublishingActivity(item) {
    if (!item) return null;
    const time = toDate(
      item.publish_time || item.published_time || item.created_at,
    );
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
