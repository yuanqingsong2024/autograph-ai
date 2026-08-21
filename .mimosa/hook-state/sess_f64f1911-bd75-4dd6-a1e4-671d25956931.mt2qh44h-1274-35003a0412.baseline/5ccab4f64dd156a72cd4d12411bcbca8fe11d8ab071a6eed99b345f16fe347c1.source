/**
 * LocalStorageCache - 基于 localStorage 的带前缀缓存封装
 *
 * 供 auto-save-manager 等模块使用，提供 JSON 序列化的键值存取。
 * 所有 key 自动加前缀，避免与其他模块的 localStorage 数据冲突。
 */

/** 缓存项的运行时结构（值为已反序列化对象或原始值） */
type CacheValue = unknown;

export class LocalStorageCache {
  /** key 前缀，所有操作自动拼接 */
  readonly prefix: string;

  constructor(options: { prefix?: string } = {}) {
    this.prefix = options.prefix || "cache_";
  }

  /** 拼接带前缀的真实存储键 */
  private storageKey(key: string): string {
    return `${this.prefix}${key}`;
  }

  /**
   * 写入缓存（自动 JSON 序列化）
   * @param key 业务键（不含前缀）
   * @param value 任意可序列化值
   * @param ttl 过期毫秒数（可选）；过期后 get 返回 null
   */
  set(key: string, value: CacheValue, ttl?: number): void {
    try {
      const record = {
        value,
        expire: ttl ? Date.now() + ttl : null,
      };
      localStorage.setItem(this.storageKey(key), JSON.stringify(record));
    } catch (error) {
      // 配额超限或 localStorage 不可用（隐私模式等），降级为静默失败
      console.warn(`LocalStorageCache.set failed for key "${key}":`, error);
    }
  }

  /**
   * 读取缓存（自动 JSON 反序列化，过期返回 null）
   * @returns 命中则返回值，未命中/过期/解析失败返回 null
   */
  get<T = CacheValue>(key: string): T | null {
    try {
      const raw = localStorage.getItem(this.storageKey(key));
      if (raw === null) return null;

      const record = JSON.parse(raw) as { value: T; expire: number | null };
      if (record.expire !== null && Date.now() > record.expire) {
        // 已过期，清理并视为未命中
        localStorage.removeItem(this.storageKey(key));
        return null;
      }
      return record.value;
    } catch (error) {
      console.warn(`LocalStorageCache.get failed for key "${key}":`, error);
      return null;
    }
  }

  /** 删除单个键 */
  delete(key: string): void {
    try {
      localStorage.removeItem(this.storageKey(key));
    } catch (error) {
      console.warn(`LocalStorageCache.delete failed for key "${key}":`, error);
    }
  }

  /** 是否存在（且未过期） */
  has(key: string): boolean {
    return this.get(key) !== null;
  }

  /** 清除本前缀下的所有键 */
  clear(): void {
    try {
      const keysToRemove: string[] = [];
      for (let i = 0; i < localStorage.length; i++) {
        const storageKey = localStorage.key(i);
        if (storageKey && storageKey.startsWith(this.prefix)) {
          keysToRemove.push(storageKey);
        }
      }
      keysToRemove.forEach((k) => localStorage.removeItem(k));
    } catch (error) {
      console.warn("LocalStorageCache.clear failed:", error);
    }
  }

  /** 列出本前缀下的所有业务键（已去除前缀） */
  keys(): string[] {
    const result: string[] = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const storageKey = localStorage.key(i);
        if (storageKey && storageKey.startsWith(this.prefix)) {
          result.push(storageKey.substring(this.prefix.length));
        }
      }
    } catch (error) {
      console.warn("LocalStorageCache.keys failed:", error);
    }
    return result;
  }
}

export default LocalStorageCache;
