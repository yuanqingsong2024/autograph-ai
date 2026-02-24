/**
 * Hot Topics Store - 热门话题全局状态管理
 *
 * 使用 Pinia 实现全局单例状态管理，解决以下问题：
 * 1. 多组件实例共享同一数据源
 * 2. 延长缓存 TTL 到 30 分钟
 * 3. 支持应用启动时预加载
 *
 * Requirements: 1.1, 1.2, 2.1, 2.2, 3.1, 3.2
 */

import { defineStore } from "pinia";
import { ref, computed } from "vue";
import api from "@/api";

// 缓存配置
const CACHE_KEY = "hot-topics-cache";
const CACHE_DURATION = 30 * 60 * 1000; // 30分钟缓存 (从5分钟延长)

/**
 * 热门话题 Store
 *
 * Property 5: Singleton state sharing
 * 所有使用 useHotTopicsStore 的组件共享同一状态实例
 */
export const useHotTopicsStore = defineStore("hotTopics", () => {
  // ==================== State ====================

  /** 话题列表 */
  const topics = ref([]);

  /** 加载状态 */
  const loading = ref(false);

  /** 错误信息 */
  const error = ref(null);

  /** 最后获取时间戳 */
  const lastFetchTime = ref(null);

  /** 数据来源: 'rsshub' | 'database' | 'cache' | 'mock' | null */
  const dataSource = ref(null);

  /** 是否已预加载 */
  const isPreloaded = ref(false);

  /** 是否正在后台刷新 */
  const isBackgroundRefreshing = ref(false);

  // ==================== Getters ====================

  /**
   * 是否有话题数据
   */
  const hasTopics = computed(() => topics.value.length > 0);

  /**
   * 缓存是否有效
   * Property 4: Cache TTL consistency - 30分钟有效期
   */
  const isCacheValid = computed(() => {
    if (!lastFetchTime.value) return false;
    return Date.now() - lastFetchTime.value < CACHE_DURATION;
  });

  /**
   * 缓存剩余时间（毫秒）
   */
  const cacheRemainingTime = computed(() => {
    if (!lastFetchTime.value) return 0;
    const remaining = CACHE_DURATION - (Date.now() - lastFetchTime.value);
    return Math.max(0, remaining);
  });

  // ==================== Actions ====================

  /**
   * 从 localStorage 加载缓存
   * Property 2: LocalStorage cache fallback
   *
   * @returns {boolean} 是否成功加载
   */
  function loadFromCache() {
    try {
      const cached = localStorage.getItem(CACHE_KEY);
      if (cached) {
        const { data, timestamp } = JSON.parse(cached);
        // 检查缓存是否在 30 分钟内
        if (Date.now() - timestamp < CACHE_DURATION) {
          topics.value = data;
          lastFetchTime.value = timestamp;
          dataSource.value = "cache";
          return true;
        }
      }
    } catch (e) {
      console.warn("[HotTopicsStore] 从缓存加载失败:", e);
    }
    return false;
  }

  /**
   * 保存到 localStorage 缓存
   *
   * @param {Array} data - 话题数据
   */
  function saveToCache(data) {
    try {
      const cacheData = {
        data,
        timestamp: Date.now(),
      };
      localStorage.setItem(CACHE_KEY, JSON.stringify(cacheData));
    } catch (e) {
      console.warn("[HotTopicsStore] 保存缓存失败:", e);
    }
  }

  /**
   * 获取热门话题
   * Property 1: Memory cache instant access - 内存缓存立即返回
   *
   * @param {boolean} forceRefresh - 是否强制刷新
   * @param {string} platform - 平台过滤
   * @param {number} limit - 数量限制
   */
  async function fetchTopics(
    forceRefresh = false,
    platform = null,
    limit = 20,
  ) {
    // 如果内存缓存有效且不强制刷新，直接返回
    if (!forceRefresh && isCacheValid.value && hasTopics.value) {
      return;
    }

    // 尝试从 localStorage 加载（非强制刷新时）
    if (!forceRefresh && loadFromCache()) {
      return;
    }

    // 如果已有数据，使用后台刷新模式
    const useBackgroundRefresh = hasTopics.value && !forceRefresh;

    if (useBackgroundRefresh) {
      isBackgroundRefreshing.value = true;
    } else {
      loading.value = true;
    }

    error.value = null;

    try {
      const response = await api.trending.getTopics({
        platform,
        limit,
        forceRefresh,
      });

      if (response?.status === "success" && response?.data?.topics) {
        topics.value = response.data.topics;
        lastFetchTime.value = Date.now();
        dataSource.value = response.data.source || "rsshub";

        // 保存到 localStorage
        saveToCache(topics.value);

        if (response.data.warning) {
          console.warn("[HotTopicsStore] 警告:", response.data.warning);
        }
      } else {
        throw new Error(response?.message || "获取热门话题失败");
      }
    } catch (err) {
      console.error("[HotTopicsStore] 获取失败:", err);
      error.value = err.message || "获取热门话题失败";

      // 尝试使用缓存数据（忽略 TTL）
      if (loadFromCacheIgnoreTTL()) {
        error.value = null;
        console.info("[HotTopicsStore] API 错误，使用缓存数据");
      } else if (!hasTopics.value) {
        // 无缓存时使用模拟数据
        topics.value = generateMockTopics();
        dataSource.value = "mock";
        lastFetchTime.value = Date.now();
      }
    } finally {
      loading.value = false;
      isBackgroundRefreshing.value = false;
    }
  }

  /**
   * 从缓存加载（忽略 TTL）
   * 用于 API 失败时的降级
   */
  function loadFromCacheIgnoreTTL() {
    try {
      const cached = localStorage.getItem(CACHE_KEY);
      if (cached) {
        const { data, timestamp } = JSON.parse(cached);
        if (data && data.length > 0) {
          topics.value = data;
          lastFetchTime.value = timestamp;
          dataSource.value = "cache";
          return true;
        }
      }
    } catch (e) {
      console.warn("[HotTopicsStore] 加载过期缓存失败:", e);
    }
    return false;
  }

  /**
   * 预加载热门话题
   * Property 3: Preload completes within timeout
   *
   * 应用启动后调用，静默加载数据
   */
  async function preload() {
    if (isPreloaded.value) {
      return;
    }

    console.info("[HotTopicsStore] 开始预加载热门话题");

    try {
      // 先尝试从缓存加载
      if (loadFromCache()) {
        isPreloaded.value = true;
        console.info("[HotTopicsStore] 预加载完成（从缓存）");
        return;
      }

      // 缓存无效，从 API 获取
      await fetchTopics(false, null, 20);
      isPreloaded.value = true;
      console.info("[HotTopicsStore] 预加载完成（从 API）");
    } catch (err) {
      // 预加载失败静默处理，不影响用户体验
      console.warn("[HotTopicsStore] 预加载失败:", err);
      isPreloaded.value = true; // 标记为已尝试预加载
    }
  }

  /**
   * 刷新热门话题（强制刷新）
   */
  async function refreshTopics() {
    await fetchTopics(true);
  }

  /**
   * 清除缓存
   */
  function clearCache() {
    try {
      localStorage.removeItem(CACHE_KEY);
      topics.value = [];
      lastFetchTime.value = null;
      dataSource.value = null;
      isPreloaded.value = false;
    } catch (e) {
      console.warn("[HotTopicsStore] 清除缓存失败:", e);
    }
  }

  /**
   * 按平台过滤话题
   * @param {string} platform - 平台标识
   */
  function filterByPlatform(platform) {
    if (!platform || platform === "all") return topics.value;
    return topics.value.filter((topic) => topic.platform === platform);
  }

  /**
   * 获取热门话题（前N个）
   * @param {number} count - 数量
   */
  function getTopTopics(count = 5) {
    return topics.value.slice(0, count);
  }

  /**
   * 生成模拟数据（降级使用）
   */
  function generateMockTopics() {
    const platforms = ["weibo", "zhihu", "baidu", "36kr", "ithome"];
    const trends = ["up", "down", "stable"];
    const mockTitles = [
      "年度热门话题盘点",
      "AI技术最新突破",
      "科技新品发布会",
      "热门影视剧推荐",
      "健康生活方式",
      "职场技能提升",
      "旅游攻略分享",
      "美食探店推荐",
      "时尚穿搭指南",
      "数码产品评测",
    ];

    return mockTitles
      .map((title, index) => ({
        id: `mock-topic-${index + 1}`,
        title,
        platform: platforms[index % platforms.length],
        heatIndex: Math.floor(Math.random() * 10000) + 1000,
        trend: trends[Math.floor(Math.random() * trends.length)],
        url: `https://example.com/topic/${index + 1}`,
        rank: index + 1,
        description: `这是关于"${title}"的详细描述内容。`,
        content: `这是关于"${title}"的详细描述内容。`,
      }))
      .sort((a, b) => b.heatIndex - a.heatIndex);
  }

  return {
    // State
    topics,
    loading,
    error,
    lastFetchTime,
    dataSource,
    isPreloaded,
    isBackgroundRefreshing,

    // Getters
    hasTopics,
    isCacheValid,
    cacheRemainingTime,

    // Actions
    fetchTopics,
    preload,
    refreshTopics,
    loadFromCache,
    saveToCache,
    clearCache,
    filterByPlatform,
    getTopTopics,
  };
});

export default useHotTopicsStore;
