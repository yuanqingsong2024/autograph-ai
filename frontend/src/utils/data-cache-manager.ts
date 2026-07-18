/**
 * DataCacheManager - 智能数据缓存管理器
 *
 * 为数据采集模块提供智能缓存功能:
 * - 缓存优先加载策略
 * - 后台数据刷新
 * - 自动过期管理
 * - 内存优化
 *
 * @example
 * const cacheManager = new DataCacheManager({ ttl: 5000 });
 * const data = await cacheManager.get('collection-list', fetchDataFn);
 */

interface CacheEntry<T = unknown> {
  data: T | null;
  timestamp: number;
  pending: Promise<T> | null;
}

interface DataCacheManagerOptions {
  ttl?: number;
  maxSize?: number;
  enableBackgroundRefresh?: boolean;
}

interface GetOptions {
  ttl?: number;
}

export class DataCacheManager {
  // 字段声明
  private cache: Map<string, CacheEntry>;
  private ttl: number;
  private maxSize: number;
  private enableBackgroundRefresh: boolean;
  private refreshCallbacks: Map<string, Promise<unknown>>;
  private stats: { hits: number; misses: number; refreshes: number; evictions: number };
  private cleanupTimer: ReturnType<typeof setInterval> | null;

  /**
   * 创建缓存管理器实例
   * @param {Object} options - 配置选项
   * @param {number} options.ttl - 缓存生存时间(ms)，默认5000ms
   * @param {number} options.maxSize - 最大缓存条目数，默认100
   * @param {boolean} options.enableBackgroundRefresh - 是否启用后台刷新，默认true
   */
  constructor(options: DataCacheManagerOptions = {}) {
    this.cache = new Map();
    this.ttl = options.ttl || 5000; // 默认5秒
    this.maxSize = options.maxSize || 100;
    this.enableBackgroundRefresh = options.enableBackgroundRefresh !== false;
    this.refreshCallbacks = new Map();

    // 统计信息
    this.stats = {
      hits: 0,
      misses: 0,
      refreshes: 0,
      evictions: 0,
    };

    this.cleanupTimer = null;
  }

  /**
   * 获取缓存数据
   * @param {string} key - 缓存键
   * @param {Function} fetchFn - 数据获取函数
   * @param {Object} options - 选项
   * @returns {Promise<any>} 缓存或新获取的数据
   */
  async get<T = unknown>(key: string, fetchFn: () => Promise<T>, options: GetOptions = {}): Promise<T> {
    const cached = this.cache.get(key);
    const now = Date.now();

    // 缓存命中且未过期
    if (cached && now - cached.timestamp < this.ttl) {
      this.stats.hits++;

      // 如果启用后台刷新且接近过期，触发后台刷新
      if (this.enableBackgroundRefresh) {
        const timeLeft = this.ttl - (now - cached.timestamp);
        if (timeLeft < this.ttl * 0.2) {
          // 剩余时间少于20%时刷新
          this._backgroundRefresh(key, fetchFn);
        }
      }

      return cached.data as T;
    }

    // 缓存未命中或已过期
    this.stats.misses++;

    // 如果有正在进行的请求，等待该请求
    if (cached && cached.pending) {
      return cached.pending as Promise<T>;
    }

    // 发起新请求
    const promise = this._fetchAndCache(key, fetchFn, options);

    // 存储pending状态
    this.cache.set(key, {
      data: cached?.data || null,
      timestamp: cached?.timestamp || 0,
      pending: promise,
    });

    return promise;
  }

  /**
   * 获取数据并缓存
   * @private
   */
  async _fetchAndCache<T = unknown>(key: string, fetchFn: () => Promise<T>, options: GetOptions = {}): Promise<T> {
    try {
      const data = await fetchFn();

      // 检查缓存大小，必要时清理
      if (this.cache.size >= this.maxSize) {
        this._evictOldest();
      }

      // 存储到缓存
      this.cache.set(key, {
        data,
        timestamp: Date.now(),
        pending: null,
      });

      return data;
    } catch (error) {
      // 请求失败，移除pending状态
      const cached = this.cache.get(key);
      if (cached) {
        cached.pending = null;
      }
      throw error;
    }
  }

  /**
   * 后台刷新缓存
   * @private
   */
  _backgroundRefresh<T = unknown>(key: string, fetchFn: () => Promise<T>) {
    // 避免重复刷新
    if (this.refreshCallbacks.has(key)) {
      return;
    }

    this.stats.refreshes++;

    const refreshPromise = this._fetchAndCache(key, fetchFn)
      .then(() => {
        this.refreshCallbacks.delete(key);
      })
      .catch((error) => {
        console.warn(
          `[DataCacheManager] Background refresh failed for ${key}:`,
          error,
        );
        this.refreshCallbacks.delete(key);
      });

    this.refreshCallbacks.set(key, refreshPromise);
  }

  /**
   * 清除最旧的缓存条目
   * @private
   */
  _evictOldest() {
    let oldestKey: string | null = null;
    let oldestTime = Infinity;

    for (const [key, value] of this.cache.entries()) {
      if (value.timestamp < oldestTime) {
        oldestTime = value.timestamp;
        oldestKey = key;
      }
    }

    if (oldestKey) {
      this.cache.delete(oldestKey);
      this.stats.evictions++;
    }
  }

  /**
   * 手动设置缓存
   * @param {string} key - 缓存键
   * @param {any} data - 数据
   */
  set<T = unknown>(key: string, data: T) {
    // 检查缓存大小
    if (this.cache.size >= this.maxSize && !this.cache.has(key)) {
      this._evictOldest();
    }

    this.cache.set(key, {
      data,
      timestamp: Date.now(),
      pending: null,
    });
  }

  /**
   * 检查缓存是否存在且有效
   * @param {string} key - 缓存键
   * @returns {boolean} 是否有效
   */
  has(key: string): boolean {
    const cached = this.cache.get(key);
    if (!cached) return false;

    const now = Date.now();
    return now - cached.timestamp < this.ttl;
  }

  /**
   * 使缓存失效
   * @param {string} key - 缓存键
   */
  invalidate(key: string) {
    this.cache.delete(key);
    this.refreshCallbacks.delete(key);
  }

  /**
   * 使所有缓存失效
   */
  invalidateAll() {
    this.cache.clear();
    this.refreshCallbacks.clear();
  }

  /**
   * 使匹配模式的缓存失效
   * @param {RegExp|string} pattern - 匹配模式
   */
  invalidatePattern(pattern: RegExp | string) {
    const regex = typeof pattern === "string" ? new RegExp(pattern) : pattern;

    for (const key of this.cache.keys()) {
      if (regex.test(key)) {
        this.invalidate(key);
      }
    }
  }

  /**
   * 预加载数据
   * @param {string} key - 缓存键
   * @param {Function} fetchFn - 数据获取函数
   */
  async prefetch<T = unknown>(key: string, fetchFn: () => Promise<T>) {
    // 如果已有有效缓存，跳过
    if (this.has(key)) {
      return;
    }

    // 后台预加载
    this._fetchAndCache(key, fetchFn).catch((error) => {
      console.warn(`[DataCacheManager] Prefetch failed for ${key}:`, error);
    });
  }

  /**
   * 批量预加载
   * @param {Array<{key: string, fetchFn: Function}>} items - 预加载项
   */
  async prefetchBatch(items: Array<{ key: string; fetchFn: () => Promise<unknown> }>) {
    const promises = items.map(({ key, fetchFn }) =>
      this.prefetch(key, fetchFn),
    );

    await Promise.allSettled(promises);
  }

  /**
   * 获取缓存统计信息
   * @returns {Object} 统计信息
   */
  getStats(): { hits: number; misses: number; refreshes: number; evictions: number; hitRate: string; size: number; maxSize: number } {
    const hitRate =
      this.stats.hits + this.stats.misses > 0
        ? (
            (this.stats.hits / (this.stats.hits + this.stats.misses)) *
            100
          ).toFixed(2)
        : "0.00";

    return {
      ...this.stats,
      hitRate: `${hitRate}%`,
      size: this.cache.size,
      maxSize: this.maxSize,
    };
  }

  /**
   * 重置统计信息
   */
  resetStats() {
    this.stats = {
      hits: 0,
      misses: 0,
      refreshes: 0,
      evictions: 0,
    };
  }

  /**
   * 清理过期缓存
   */
  cleanup(): number {
    const now = Date.now();
    const keysToDelete: string[] = [];

    for (const [key, value] of this.cache.entries()) {
      if (now - value.timestamp >= this.ttl) {
        keysToDelete.push(key);
      }
    }

    keysToDelete.forEach((key) => this.cache.delete(key));

    return keysToDelete.length;
  }

  /**
   * 启动自动清理
   * @param {number} interval - 清理间隔(ms)，默认60000ms (1分钟)
   */
  startAutoCleanup(interval: number = 60000) {
    if (this.cleanupTimer) {
      clearInterval(this.cleanupTimer);
    }

    this.cleanupTimer = setInterval(() => {
      const cleaned = this.cleanup();
      if (cleaned > 0) {
        console.log(
          `[DataCacheManager] Cleaned ${cleaned} expired cache entries`,
        );
      }
    }, interval);
  }

  /**
   * 停止自动清理
   */
  stopAutoCleanup() {
    if (this.cleanupTimer) {
      clearInterval(this.cleanupTimer);
      this.cleanupTimer = null;
    }
  }

  /**
   * 销毁缓存管理器
   */
  destroy() {
    this.stopAutoCleanup();
    this.invalidateAll();
    this.resetStats();
  }
}

/**
 * 创建全局缓存管理器实例
 */
export const globalCacheManager = new DataCacheManager({
  ttl: 5000, // 5秒
  maxSize: 100,
  enableBackgroundRefresh: true,
});

// 启动自动清理
globalCacheManager.startAutoCleanup();

/**
 * 为数据采集创建专用缓存管理器
 */
export const dataCollectionCache = new DataCacheManager({
  ttl: 10000, // 10秒 - 数据采集结果可以缓存更久
  maxSize: 50,
  enableBackgroundRefresh: true,
});

dataCollectionCache.startAutoCleanup();

/**
 * 为API配置创建专用缓存管理器
 */
export const apiConfigCache = new DataCacheManager({
  ttl: 30000, // 30秒 - 配置变化不频繁
  maxSize: 20,
  enableBackgroundRefresh: false, // 配置不需要后台刷新
});

apiConfigCache.startAutoCleanup();

export default DataCacheManager;
