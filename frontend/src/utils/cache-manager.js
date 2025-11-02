/**
 * Cache Manager
 * 缓存管理器
 */

/**
 * 内存缓存管理器
 */
export class MemoryCache {
  constructor(options = {}) {
    this.maxSize = options.maxSize || 100;
    this.ttl = options.ttl || 5 * 60 * 1000; // 5 minutes
    this.cache = new Map();
    this.timers = new Map();
  }

  /**
   * 设置缓存
   */
  set(key, value, customTTL) {
    const ttl = customTTL || this.ttl;
    
    // 如果缓存已满，删除最旧的条目
    if (this.cache.size >= this.maxSize) {
      const firstKey = this.cache.keys().next().value;
      this.delete(firstKey);
    }
    
    // 清除现有的定时器
    if (this.timers.has(key)) {
      clearTimeout(this.timers.get(key));
    }
    
    // 设置缓存值
    this.cache.set(key, {
      value,
      timestamp: Date.now(),
      ttl
    });
    
    // 设置过期定时器
    const timer = setTimeout(() => {
      this.delete(key);
    }, ttl);
    
    this.timers.set(key, timer);
  }

  /**
   * 获取缓存
   */
  get(key) {
    const item = this.cache.get(key);
    
    if (!item) {
      return null;
    }
    
    // 检查是否过期
    if (Date.now() - item.timestamp > item.ttl) {
      this.delete(key);
      return null;
    }
    
    return item.value;
  }

  /**
   * 删除缓存
   */
  delete(key) {
    this.cache.delete(key);
    
    if (this.timers.has(key)) {
      clearTimeout(this.timers.get(key));
      this.timers.delete(key);
    }
  }

  /**
   * 清空缓存
   */
  clear() {
    this.cache.clear();
    
    for (const timer of this.timers.values()) {
      clearTimeout(timer);
    }
    
    this.timers.clear();
  }

  /**
   * 获取缓存大小
   */
  size() {
    return this.cache.size;
  }

  /**
   * 获取所有键
   */
  keys() {
    return Array.from(this.cache.keys());
  }

  /**
   * 检查是否存在
   */
  has(key) {
    return this.cache.has(key) && this.get(key) !== null;
  }
}

/**
 * LocalStorage 缓存管理器
 */
export class LocalStorageCache {
  constructor(options = {}) {
    this.prefix = options.prefix || 'app_cache_';
    this.ttl = options.ttl || 24 * 60 * 60 * 1000; // 24 hours
    this.maxSize = options.maxSize || 50;
  }

  /**
   * 生成缓存键
   */
  _getKey(key) {
    return `${this.prefix}${key}`;
  }

  /**
   * 设置缓存
   */
  set(key, value, customTTL) {
    try {
      const ttl = customTTL || this.ttl;
      const item = {
        value,
        timestamp: Date.now(),
        ttl
      };
      
      const storageKey = this._getKey(key);
      localStorage.setItem(storageKey, JSON.stringify(item));
      
      // 清理过期缓存
      this._cleanup();
    } catch (error) {
      console.warn('LocalStorage cache set failed:', error);
      
      // 如果存储空间不足，清理缓存后重试
      if (error.name === 'QuotaExceededError') {
        this.clear();
        try {
          const item = {
            value,
            timestamp: Date.now(),
            ttl: customTTL || this.ttl
          };
          localStorage.setItem(this._getKey(key), JSON.stringify(item));
        } catch (retryError) {
          console.error('LocalStorage cache retry failed:', retryError);
        }
      }
    }
  }

  /**
   * 获取缓存
   */
  get(key) {
    try {
      const storageKey = this._getKey(key);
      const itemStr = localStorage.getItem(storageKey);
      
      if (!itemStr) {
        return null;
      }
      
      const item = JSON.parse(itemStr);
      
      // 检查是否过期
      if (Date.now() - item.timestamp > item.ttl) {
        this.delete(key);
        return null;
      }
      
      return item.value;
    } catch (error) {
      console.warn('LocalStorage cache get failed:', error);
      return null;
    }
  }

  /**
   * 删除缓存
   */
  delete(key) {
    try {
      const storageKey = this._getKey(key);
      localStorage.removeItem(storageKey);
    } catch (error) {
      console.warn('LocalStorage cache delete failed:', error);
    }
  }

  /**
   * 清空缓存
   */
  clear() {
    try {
      const keys = this.keys();
      keys.forEach(key => {
        localStorage.removeItem(this._getKey(key));
      });
    } catch (error) {
      console.warn('LocalStorage cache clear failed:', error);
    }
  }

  /**
   * 获取所有键
   */
  keys() {
    const keys = [];
    
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith(this.prefix)) {
          keys.push(key.substring(this.prefix.length));
        }
      }
    } catch (error) {
      console.warn('LocalStorage keys enumeration failed:', error);
    }
    
    return keys;
  }

  /**
   * 检查是否存在
   */
  has(key) {
    return this.get(key) !== null;
  }

  /**
   * 清理过期缓存
   */
  _cleanup() {
    const keys = this.keys();
    
    // 如果超过最大数量，删除最旧的条目
    if (keys.length > this.maxSize) {
      const items = keys.map(key => {
        const item = this.get(key);
        return item ? { key, timestamp: item.timestamp || 0 } : null;
      }).filter(Boolean);
      
      // 按时间戳排序
      items.sort((a, b) => a.timestamp - b.timestamp);
      
      // 删除最旧的条目
      const toDelete = items.slice(0, items.length - this.maxSize);
      toDelete.forEach(item => this.delete(item.key));
    }
  }
}

/**
 * IndexedDB 缓存管理器
 */
export class IndexedDBCache {
  constructor(options = {}) {
    this.dbName = options.dbName || 'AppCache';
    this.version = options.version || 1;
    this.storeName = options.storeName || 'cache';
    this.ttl = options.ttl || 7 * 24 * 60 * 60 * 1000; // 7 days
    this.db = null;
  }

  /**
   * 初始化数据库
   */
  async init() {
    if (this.db) {
      return this.db;
    }

    return new Promise((resolve, reject) => {
      const request = indexedDB.open(this.dbName, this.version);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => {
        this.db = request.result;
        resolve(this.db);
      };
      
      request.onupgradeneeded = (event) => {
        const db = event.target.result;
        
        if (!db.objectStoreNames.contains(this.storeName)) {
          const store = db.createObjectStore(this.storeName, { keyPath: 'key' });
          store.createIndex('timestamp', 'timestamp', { unique: false });
        }
      };
    });
  }

  /**
   * 设置缓存
   */
  async set(key, value, customTTL) {
    try {
      await this.init();
      
      const ttl = customTTL || this.ttl;
      const item = {
        key,
        value,
        timestamp: Date.now(),
        ttl
      };
      
      const transaction = this.db.transaction([this.storeName], 'readwrite');
      const store = transaction.objectStore(this.storeName);
      
      return new Promise((resolve, reject) => {
        const request = store.put(item);
        request.onsuccess = () => resolve();
        request.onerror = () => reject(request.error);
      });
    } catch (error) {
      console.warn('IndexedDB cache set failed:', error);
    }
  }

  /**
   * 获取缓存
   */
  async get(key) {
    try {
      await this.init();
      
      const transaction = this.db.transaction([this.storeName], 'readonly');
      const store = transaction.objectStore(this.storeName);
      
      return new Promise((resolve, reject) => {
        const request = store.get(key);
        
        request.onsuccess = () => {
          const item = request.result;
          
          if (!item) {
            resolve(null);
            return;
          }
          
          // 检查是否过期
          if (Date.now() - item.timestamp > item.ttl) {
            this.delete(key);
            resolve(null);
            return;
          }
          
          resolve(item.value);
        };
        
        request.onerror = () => reject(request.error);
      });
    } catch (error) {
      console.warn('IndexedDB cache get failed:', error);
      return null;
    }
  }

  /**
   * 删除缓存
   */
  async delete(key) {
    try {
      await this.init();
      
      const transaction = this.db.transaction([this.storeName], 'readwrite');
      const store = transaction.objectStore(this.storeName);
      
      return new Promise((resolve, reject) => {
        const request = store.delete(key);
        request.onsuccess = () => resolve();
        request.onerror = () => reject(request.error);
      });
    } catch (error) {
      console.warn('IndexedDB cache delete failed:', error);
    }
  }

  /**
   * 清空缓存
   */
  async clear() {
    try {
      await this.init();
      
      const transaction = this.db.transaction([this.storeName], 'readwrite');
      const store = transaction.objectStore(this.storeName);
      
      return new Promise((resolve, reject) => {
        const request = store.clear();
        request.onsuccess = () => resolve();
        request.onerror = () => reject(request.error);
      });
    } catch (error) {
      console.warn('IndexedDB cache clear failed:', error);
    }
  }

  /**
   * 获取所有键
   */
  async keys() {
    try {
      await this.init();
      
      const transaction = this.db.transaction([this.storeName], 'readonly');
      const store = transaction.objectStore(this.storeName);
      
      return new Promise((resolve, reject) => {
        const request = store.getAllKeys();
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
    } catch (error) {
      console.warn('IndexedDB keys enumeration failed:', error);
      return [];
    }
  }

  /**
   * 检查是否存在
   */
  async has(key) {
    const value = await this.get(key);
    return value !== null;
  }

  /**
   * 获取缓存大小
   */
  async size() {
    const keys = await this.keys();
    return keys.length;
  }
}

/**
 * 统一缓存接口
 */
export class CacheManager {
  constructor(options = {}) {
    this.memory = new MemoryCache(options.memory);
    this.localStorage = new LocalStorageCache(options.localStorage);
    this.indexedDB = new IndexedDBCache(options.indexedDB);
    
    this.defaultStrategy = options.defaultStrategy || 'memory';
  }

  /**
   * 初始化所有缓存
   */
  async init() {
    await this.indexedDB.init();
  }

  /**
   * 根据策略设置缓存
   */
  async set(key, value, options = {}) {
    const { strategy = this.defaultStrategy, ttl } = options;
    
    switch (strategy) {
      case 'memory':
        this.memory.set(key, value, ttl);
        break;
      case 'localStorage':
        this.localStorage.set(key, value, ttl);
        break;
      case 'indexedDB':
        await this.indexedDB.set(key, value, ttl);
        break;
      case 'all':
        this.memory.set(key, value, ttl);
        this.localStorage.set(key, value, ttl);
        await this.indexedDB.set(key, value, ttl);
        break;
    }
  }

  /**
   * 根据策略获取缓存
   */
  async get(key, strategy = this.defaultStrategy) {
    switch (strategy) {
      case 'memory':
        return this.memory.get(key);
      case 'localStorage':
        return this.localStorage.get(key);
      case 'indexedDB':
        return await this.indexedDB.get(key);
      case 'fallback':
        // 按优先级尝试获取
        let value = this.memory.get(key);
        if (value !== null) return value;
        
        value = this.localStorage.get(key);
        if (value !== null) return value;
        
        return await this.indexedDB.get(key);
      default:
        return this.memory.get(key);
    }
  }

  /**
   * 删除缓存
   */
  async delete(key, strategy = 'all') {
    switch (strategy) {
      case 'memory':
        this.memory.delete(key);
        break;
      case 'localStorage':
        this.localStorage.delete(key);
        break;
      case 'indexedDB':
        await this.indexedDB.delete(key);
        break;
      case 'all':
        this.memory.delete(key);
        this.localStorage.delete(key);
        await this.indexedDB.delete(key);
        break;
    }
  }

  /**
   * 清空所有缓存
   */
  async clear() {
    this.memory.clear();
    this.localStorage.clear();
    await this.indexedDB.clear();
  }

  /**
   * 获取缓存统计信息
   */
  async getStats() {
    return {
      memory: {
        size: this.memory.size(),
        keys: this.memory.keys().length
      },
      localStorage: {
        size: this.localStorage.keys().length,
        keys: this.localStorage.keys().length
      },
      indexedDB: {
        size: await this.indexedDB.size(),
        keys: (await this.indexedDB.keys()).length
      }
    };
  }
}

export default CacheManager;