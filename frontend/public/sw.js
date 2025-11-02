/**
 * Service Worker for Caching Strategy
 * 缓存策略 Service Worker
 */

const CACHE_NAME = 'autograph-ai-v1.0.0';
const STATIC_CACHE = 'static-v1.0.0';
const DYNAMIC_CACHE = 'dynamic-v1.0.0';
const API_CACHE = 'api-v1.0.0';

// 需要预缓存的静态资源
const STATIC_ASSETS = [
  '/',
  '/index.html',
  '/manifest.json',
  '/logo.svg',
  '/logo-mini.svg'
];

// 缓存策略配置
const CACHE_STRATEGIES = {
  // 静态资源 - 缓存优先
  static: {
    pattern: /\.(js|css|png|jpg|jpeg|gif|svg|webp|avif|woff|woff2|ttf|otf)$/,
    strategy: 'CacheFirst',
    maxAge: 365 * 24 * 60 * 60 * 1000, // 1 year
    maxEntries: 100
  },
  
  // HTML 页面 - 网络优先
  pages: {
    pattern: /\.html$|^\/$/,
    strategy: 'NetworkFirst',
    maxAge: 24 * 60 * 60 * 1000, // 1 day
    maxEntries: 50
  },
  
  // API 请求 - 网络优先，离线降级
  api: {
    pattern: /\/api\//,
    strategy: 'NetworkFirst',
    maxAge: 5 * 60 * 1000, // 5 minutes
    maxEntries: 100
  },
  
  // 图片资源 - 缓存优先
  images: {
    pattern: /\.(png|jpg|jpeg|gif|svg|webp|avif)$/,
    strategy: 'CacheFirst',
    maxAge: 30 * 24 * 60 * 60 * 1000, // 30 days
    maxEntries: 200
  },
  
  // 字体文件 - 缓存优先
  fonts: {
    pattern: /\.(woff|woff2|ttf|otf|eot)$/,
    strategy: 'CacheFirst',
    maxAge: 365 * 24 * 60 * 60 * 1000, // 1 year
    maxEntries: 30
  }
};

/**
 * Service Worker 安装事件
 */
self.addEventListener('install', (event) => {
  console.log('SW: Installing Service Worker');
  
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then((cache) => {
        console.log('SW: Precaching static assets');
        return cache.addAll(STATIC_ASSETS);
      })
      .then(() => {
        console.log('SW: Static assets cached');
        return self.skipWaiting();
      })
      .catch((error) => {
        console.error('SW: Failed to cache static assets:', error);
      })
  );
});

/**
 * Service Worker 激活事件
 */
self.addEventListener('activate', (event) => {
  console.log('SW: Activating Service Worker');
  
  event.waitUntil(
    caches.keys()
      .then((cacheNames) => {
        return Promise.all(
          cacheNames.map((cacheName) => {
            // 删除旧版本的缓存
            if (cacheName !== STATIC_CACHE && 
                cacheName !== DYNAMIC_CACHE && 
                cacheName !== API_CACHE) {
              console.log('SW: Deleting old cache:', cacheName);
              return caches.delete(cacheName);
            }
          })
        );
      })
      .then(() => {
        console.log('SW: Service Worker activated');
        return self.clients.claim();
      })
  );
});

/**
 * 网络请求拦截
 */
self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  
  // 跳过非 GET 请求
  if (request.method !== 'GET') {
    return;
  }
  
  // 跳过 Chrome 扩展请求
  if (url.protocol === 'chrome-extension:') {
    return;
  }
  
  // 根据请求类型选择缓存策略
  const strategy = getCacheStrategy(request);
  
  if (strategy) {
    event.respondWith(handleRequest(request, strategy));
  }
});

/**
 * 获取请求对应的缓存策略
 */
function getCacheStrategy(request) {
  const url = new URL(request.url);
  const pathname = url.pathname;
  
  // API 请求
  if (CACHE_STRATEGIES.api.pattern.test(pathname)) {
    return { ...CACHE_STRATEGIES.api, cacheName: API_CACHE };
  }
  
  // 静态资源
  if (CACHE_STRATEGIES.static.pattern.test(pathname)) {
    return { ...CACHE_STRATEGIES.static, cacheName: STATIC_CACHE };
  }
  
  // 图片资源
  if (CACHE_STRATEGIES.images.pattern.test(pathname)) {
    return { ...CACHE_STRATEGIES.images, cacheName: DYNAMIC_CACHE };
  }
  
  // 字体文件
  if (CACHE_STRATEGIES.fonts.pattern.test(pathname)) {
    return { ...CACHE_STRATEGIES.fonts, cacheName: STATIC_CACHE };
  }
  
  // HTML 页面
  if (CACHE_STRATEGIES.pages.pattern.test(pathname) || pathname === '/') {
    return { ...CACHE_STRATEGIES.pages, cacheName: DYNAMIC_CACHE };
  }
  
  return null;
}

/**
 * 处理请求
 */
async function handleRequest(request, strategy) {
  const { cacheName, strategy: strategyName, maxAge, maxEntries } = strategy;
  
  try {
    switch (strategyName) {
      case 'CacheFirst':
        return await cacheFirst(request, cacheName, maxAge, maxEntries);
      case 'NetworkFirst':
        return await networkFirst(request, cacheName, maxAge, maxEntries);
      case 'StaleWhileRevalidate':
        return await staleWhileRevalidate(request, cacheName, maxAge, maxEntries);
      default:
        return await fetch(request);
    }
  } catch (error) {
    console.error('SW: Request handling failed:', error);
    return await handleOffline(request);
  }
}

/**
 * 缓存优先策略
 */
async function cacheFirst(request, cacheName, maxAge, maxEntries) {
  const cache = await caches.open(cacheName);
  const cachedResponse = await cache.match(request);
  
  if (cachedResponse) {
    // 检查缓存是否过期
    const cacheTime = new Date(cachedResponse.headers.get('sw-cache-time'));
    const now = new Date();
    
    if (now - cacheTime < maxAge) {
      console.log('SW: Serving from cache:', request.url);
      return cachedResponse;
    }
  }
  
  // 缓存未命中或已过期，从网络获取
  const networkResponse = await fetch(request);
  
  if (networkResponse.ok) {
    const responseClone = networkResponse.clone();
    
    // 添加缓存时间戳
    const headers = new Headers(responseClone.headers);
    headers.set('sw-cache-time', new Date().toISOString());
    
    const modifiedResponse = new Response(responseClone.body, {
      status: responseClone.status,
      statusText: responseClone.statusText,
      headers: headers
    });
    
    await cache.put(request, modifiedResponse);
    await cleanupCache(cache, maxEntries);
    
    console.log('SW: Cached network response:', request.url);
  }
  
  return networkResponse;
}

/**
 * 网络优先策略
 */
async function networkFirst(request, cacheName, maxAge, maxEntries) {
  const cache = await caches.open(cacheName);
  
  try {
    // 尝试从网络获取
    const networkResponse = await fetch(request);
    
    if (networkResponse.ok) {
      const responseClone = networkResponse.clone();
      
      // 添加缓存时间戳
      const headers = new Headers(responseClone.headers);
      headers.set('sw-cache-time', new Date().toISOString());
      
      const modifiedResponse = new Response(responseClone.body, {
        status: responseClone.status,
        statusText: responseClone.statusText,
        headers: headers
      });
      
      await cache.put(request, modifiedResponse);
      await cleanupCache(cache, maxEntries);
      
      console.log('SW: Network response cached:', request.url);
    }
    
    return networkResponse;
  } catch (error) {
    // 网络失败，尝试从缓存获取
    console.log('SW: Network failed, trying cache:', request.url);
    const cachedResponse = await cache.match(request);
    
    if (cachedResponse) {
      console.log('SW: Serving stale content from cache:', request.url);
      return cachedResponse;
    }
    
    throw error;
  }
}

/**
 * 过期重新验证策略
 */
async function staleWhileRevalidate(request, cacheName, maxAge, maxEntries) {
  const cache = await caches.open(cacheName);
  const cachedResponse = await cache.match(request);
  
  // 后台更新缓存
  const networkResponsePromise = fetch(request)
    .then(async (networkResponse) => {
      if (networkResponse.ok) {
        const responseClone = networkResponse.clone();
        
        const headers = new Headers(responseClone.headers);
        headers.set('sw-cache-time', new Date().toISOString());
        
        const modifiedResponse = new Response(responseClone.body, {
          status: responseClone.status,
          statusText: responseClone.statusText,
          headers: headers
        });
        
        await cache.put(request, modifiedResponse);
        await cleanupCache(cache, maxEntries);
        
        console.log('SW: Background cache update:', request.url);
      }
      return networkResponse;
    })
    .catch((error) => {
      console.warn('SW: Background update failed:', error);
    });
  
  // 如果有缓存，立即返回
  if (cachedResponse) {
    console.log('SW: Serving from cache, updating in background:', request.url);
    return cachedResponse;
  }
  
  // 没有缓存，等待网络响应
  return await networkResponsePromise;
}

/**
 * 清理缓存（LRU策略）
 */
async function cleanupCache(cache, maxEntries) {
  const keys = await cache.keys();
  
  if (keys.length > maxEntries) {
    const entriesToDelete = keys.length - maxEntries;
    
    for (let i = 0; i < entriesToDelete; i++) {
      await cache.delete(keys[i]);
    }
    
    console.log(`SW: Cleaned up ${entriesToDelete} cache entries`);
  }
}

/**
 * 离线处理
 */
async function handleOffline(request) {
  const url = new URL(request.url);
  
  // 对于页面请求，返回离线页面
  if (request.destination === 'document') {
    const cache = await caches.open(STATIC_CACHE);
    const offlinePage = await cache.match('/offline.html');
    
    if (offlinePage) {
      return offlinePage;
    }
  }
  
  // 对于图片请求，返回占位图片
  if (request.destination === 'image') {
    const cache = await caches.open(STATIC_CACHE);
    const placeholder = await cache.match('/placeholder.svg');
    
    if (placeholder) {
      return placeholder;
    }
  }
  
  // 返回网络错误
  return new Response('Network Error', {
    status: 408,
    headers: { 'Content-Type': 'text/plain' }
  });
}

/**
 * 消息处理
 */
self.addEventListener('message', (event) => {
  const { type, payload } = event.data;
  
  switch (type) {
    case 'SKIP_WAITING':
      self.skipWaiting();
      break;
      
    case 'GET_CACHE_STATS':
      getCacheStats().then((stats) => {
        event.ports[0].postMessage({ type: 'CACHE_STATS', payload: stats });
      });
      break;
      
    case 'CLEAR_CACHE':
      clearAllCaches().then(() => {
        event.ports[0].postMessage({ type: 'CACHE_CLEARED' });
      });
      break;
      
    default:
      console.warn('SW: Unknown message type:', type);
  }
});

/**
 * 获取缓存统计信息
 */
async function getCacheStats() {
  const cacheNames = await caches.keys();
  const stats = {};
  
  for (const cacheName of cacheNames) {
    const cache = await caches.open(cacheName);
    const keys = await cache.keys();
    
    stats[cacheName] = {
      entries: keys.length,
      urls: keys.map(key => key.url)
    };
  }
  
  return stats;
}

/**
 * 清除所有缓存
 */
async function clearAllCaches() {
  const cacheNames = await caches.keys();
  
  await Promise.all(
    cacheNames.map(cacheName => caches.delete(cacheName))
  );
  
  console.log('SW: All caches cleared');
}