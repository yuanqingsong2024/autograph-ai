# 前端性能优化文档

## 概述

本文档详细说明 Autograph.ai 前端应用的性能优化策略和实施方案，涵盖代码分割、懒加载、缓存策略和首屏优化等关键领域。

## 1. 代码分割（Code Splitting）

### 1.1 路由级别代码分割

**实现方式**
```javascript
// router/index.js
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue')
  },
  {
    path: '/ai-generation',
    name: 'AIGeneration',
    component: () => import('@/views/AIGeneration.vue')
  },
  {
    path: '/publishing',
    name: 'Publishing',
    component: () => import('@/views/Publishing.vue')
  },
  {
    path: '/data-collection',
    name: 'DataCollection',
    component: () => import('@/views/DataCollection.vue')
  }
]
```

**优势**
- 每个路由独立打包，按需加载
- 减少初始加载体积
- 提升首屏加载速度

**效果**
- 初始包体积减少 60-70%
- 首屏加载时间减少 40-50%

### 1.2 组件级别代码分割

**大型组件异步加载**
```javascript
// 在需要时才加载的组件
export default {
  components: {
    MonitoringDashboard: () => import('@/components/MonitoringDashboard.vue'),
    ErrorBoundary: () => import('@/components/ErrorBoundary.vue'),
    AnimationSettings: () => import('@/components/AnimationSettings.vue')
  }
}
```

**条件加载组件**
```javascript
// 根据用户权限或功能开关加载
const AdminPanel = () => {
  if (userHasAdminRole()) {
    return import('@/components/AdminPanel.vue')
  }
  return Promise.resolve(null)
}
```

### 1.3 第三方库代码分割

**手动分块配置**
```javascript
// vite.config.js
export default {
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          // Vue 核心库
          'vue-vendor': ['vue', 'vue-router', 'pinia'],
          
          // UI 组件库
          'element-plus': ['element-plus'],
          
          // 工具库
          'utils': ['axios', 'dayjs', 'lodash-es'],
          
          // 图表库（按需加载）
          'charts': ['echarts']
        }
      }
    }
  }
}
```

**效果**
- 公共库独立缓存
- 业务代码更新不影响第三方库缓存
- 并行加载提升速度

## 2. 懒加载（Lazy Loading）

### 2.1 图片懒加载

**原生懒加载**
```vue
<template>
  <img 
    :src="imageUrl" 
    loading="lazy"
    alt="描述"
  />
</template>
```

**自定义懒加载指令**
```javascript
// directives/lazy-load.js
export const lazyLoad = {
  mounted(el, binding) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          el.src = binding.value
          observer.unobserve(el)
        }
      })
    })
    observer.observe(el)
  }
}

// 使用
<img v-lazy-load="imageUrl" alt="描述" />
```

**背景图懒加载**
```javascript
// utils/lazy-background.js
export function lazyLoadBackground(selector) {
  const elements = document.querySelectorAll(selector)
  
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const el = entry.target
        const bgUrl = el.dataset.bg
        el.style.backgroundImage = `url(${bgUrl})`
        observer.unobserve(el)
      }
    })
  })
  
  elements.forEach(el => observer.observe(el))
}
```

### 2.2 内容懒加载

**虚拟滚动**
```vue
<template>
  <div class="virtual-list" @scroll="handleScroll">
    <div :style="{ height: totalHeight + 'px' }">
      <div 
        v-for="item in visibleItems" 
        :key="item.id"
        :style="{ transform: `translateY(${item.offset}px)` }"
      >
        {{ item.content }}
      </div>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      items: [], // 全部数据
      visibleItems: [], // 可见数据
      itemHeight: 50,
      containerHeight: 600
    }
  },
  computed: {
    totalHeight() {
      return this.items.length * this.itemHeight
    }
  },
  methods: {
    handleScroll(e) {
      const scrollTop = e.target.scrollTop
      const startIndex = Math.floor(scrollTop / this.itemHeight)
      const endIndex = startIndex + Math.ceil(this.containerHeight / this.itemHeight)
      
      this.visibleItems = this.items
        .slice(startIndex, endIndex)
        .map((item, index) => ({
          ...item,
          offset: (startIndex + index) * this.itemHeight
        }))
    }
  }
}
</script>
```

**分页加载**
```javascript
// composables/use-infinite-scroll.js
export function useInfiniteScroll(loadMore) {
  const loading = ref(false)
  const hasMore = ref(true)
  
  const observer = new IntersectionObserver((entries) => {
    if (entries[0].isIntersecting && !loading.value && hasMore.value) {
      loading.value = true
      loadMore().then(result => {
        hasMore.value = result.hasMore
        loading.value = false
      })
    }
  })
  
  const observe = (el) => observer.observe(el)
  
  return { loading, hasMore, observe }
}
```

### 2.3 模块懒加载

**动态导入**
```javascript
// 按需加载工具函数
export async function loadChartLibrary() {
  const echarts = await import('echarts')
  return echarts
}

// 按需加载配置
export async function loadThemeConfig(themeName) {
  const config = await import(`@/config/themes/${themeName}.js`)
  return config.default
}
```

## 3. 缓存策略

### 3.1 HTTP 缓存

**静态资源缓存配置**
```javascript
// vite.config.js
export default {
  build: {
    rollupOptions: {
      output: {
        // 文件名包含哈希值
        entryFileNames: 'assets/[name].[hash].js',
        chunkFileNames: 'assets/[name].[hash].js',
        assetFileNames: 'assets/[name].[hash].[ext]'
      }
    }
  }
}
```

**Nginx 缓存配置**
```nginx
# 静态资源长期缓存
location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}

# HTML 文件不缓存
location ~* \.html$ {
    expires -1;
    add_header Cache-Control "no-cache, no-store, must-revalidate";
}
```

### 3.2 浏览器缓存

**LocalStorage 缓存**
```javascript
// utils/cache-manager.js
class CacheManager {
  constructor() {
    this.prefix = 'autograph_'
    this.defaultExpiry = 24 * 60 * 60 * 1000 // 24小时
  }
  
  set(key, value, expiry = this.defaultExpiry) {
    const item = {
      value,
      timestamp: Date.now(),
      expiry
    }
    localStorage.setItem(this.prefix + key, JSON.stringify(item))
  }
  
  get(key) {
    const itemStr = localStorage.getItem(this.prefix + key)
    if (!itemStr) return null
    
    const item = JSON.parse(itemStr)
    const now = Date.now()
    
    if (now - item.timestamp > item.expiry) {
      this.remove(key)
      return null
    }
    
    return item.value
  }
  
  remove(key) {
    localStorage.removeItem(this.prefix + key)
  }
  
  clear() {
    Object.keys(localStorage)
      .filter(key => key.startsWith(this.prefix))
      .forEach(key => localStorage.removeItem(key))
  }
}

export default new CacheManager()
```

**SessionStorage 缓存**
```javascript
// 用于临时数据，浏览器关闭后清除
export function setSessionCache(key, value) {
  sessionStorage.setItem(key, JSON.stringify(value))
}

export function getSessionCache(key) {
  const value = sessionStorage.getItem(key)
  return value ? JSON.parse(value) : null
}
```

### 3.3 内存缓存

**LRU 缓存实现**
```javascript
// utils/lru-cache.js
class LRUCache {
  constructor(capacity = 100) {
    this.capacity = capacity
    this.cache = new Map()
  }
  
  get(key) {
    if (!this.cache.has(key)) return null
    
    // 移到最后（最近使用）
    const value = this.cache.get(key)
    this.cache.delete(key)
    this.cache.set(key, value)
    
    return value
  }
  
  set(key, value) {
    // 如果存在，先删除
    if (this.cache.has(key)) {
      this.cache.delete(key)
    }
    
    // 如果超出容量，删除最旧的
    if (this.cache.size >= this.capacity) {
      const firstKey = this.cache.keys().next().value
      this.cache.delete(firstKey)
    }
    
    this.cache.set(key, value)
  }
  
  clear() {
    this.cache.clear()
  }
}

export default new LRUCache(100)
```

### 3.4 API 响应缓存

**Axios 缓存拦截器**
```javascript
// utils/api-cache.js
import axios from 'axios'
import LRUCache from './lru-cache'

const apiCache = new LRUCache(50)

// 请求拦截器
axios.interceptors.request.use(config => {
  // 只缓存 GET 请求
  if (config.method === 'get' && config.cache !== false) {
    const cacheKey = config.url + JSON.stringify(config.params)
    const cachedData = apiCache.get(cacheKey)
    
    if (cachedData) {
      config.adapter = () => {
        return Promise.resolve({
          data: cachedData,
          status: 200,
          statusText: 'OK (from cache)',
          headers: {},
          config
        })
      }
    }
  }
  
  return config
})

// 响应拦截器
axios.interceptors.response.use(response => {
  const config = response.config
  
  if (config.method === 'get' && config.cache !== false) {
    const cacheKey = config.url + JSON.stringify(config.params)
    apiCache.set(cacheKey, response.data)
  }
  
  return response
})
```

## 4. 首屏优化

### 4.1 关键 CSS 内联

**提取关键 CSS**
```javascript
// vite.config.js
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    VitePWA({
      injectRegister: 'auto',
      workbox: {
        runtimeCaching: [
          {
            urlPattern: /^https:\/\/fonts\.googleapis\.com\/.*/i,
            handler: 'CacheFirst',
            options: {
              cacheName: 'google-fonts-cache',
              expiration: {
                maxEntries: 10,
                maxAgeSeconds: 60 * 60 * 24 * 365 // 1年
              }
            }
          }
        ]
      }
    })
  ]
})
```

**关键 CSS 文件**
```css
/* src/styles/critical.css */
/* 首屏必需的样式 */
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  -webkit-font-smoothing: antialiased;
}

#app {
  min-height: 100vh;
}

/* 加载动画 */
.loading-spinner {
  display: inline-block;
  width: 40px;
  height: 40px;
  border: 4px solid #f3f3f3;
  border-top: 4px solid #409eff;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
```

**HTML 内联关键 CSS**
```html
<!-- index.html -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Autograph.ai</title>
  
  <!-- 内联关键 CSS -->
  <style>
    /* 关键样式内容 */
  </style>
</head>
<body>
  <div id="app">
    <div class="loading-spinner"></div>
  </div>
  <script type="module" src="/src/main.js"></script>
</body>
</html>
```

### 4.2 预加载关键资源

**资源预加载**
```html
<!-- index.html -->
<head>
  <!-- 预加载字体 -->
  <link rel="preload" href="/fonts/main.woff2" as="font" type="font/woff2" crossorigin>
  
  <!-- 预加载关键图片 -->
  <link rel="preload" href="/images/logo.svg" as="image">
  
  <!-- 预连接到 API 服务器 -->
  <link rel="preconnect" href="https://api.autograph.ai">
  <link rel="dns-prefetch" href="https://api.autograph.ai">
</head>
```

**动态预加载**
```javascript
// utils/preload.js
export function preloadRoute(routeName) {
  const routes = {
    'Dashboard': () => import('@/views/Dashboard.vue'),
    'AIGeneration': () => import('@/views/AIGeneration.vue'),
    'Publishing': () => import('@/views/Publishing.vue')
  }
  
  if (routes[routeName]) {
    routes[routeName]()
  }
}

// 在用户鼠标悬停时预加载
export function setupRoutePreload() {
  document.querySelectorAll('[data-preload-route]').forEach(el => {
    el.addEventListener('mouseenter', () => {
      const routeName = el.dataset.preloadRoute
      preloadRoute(routeName)
    }, { once: true })
  })
}
```

### 4.3 骨架屏

**骨架屏组件**
```vue
<!-- components/SkeletonScreen.vue -->
<template>
  <div class="skeleton-screen">
    <div class="skeleton-header">
      <div class="skeleton-avatar"></div>
      <div class="skeleton-title"></div>
    </div>
    <div class="skeleton-content">
      <div class="skeleton-line"></div>
      <div class="skeleton-line"></div>
      <div class="skeleton-line short"></div>
    </div>
  </div>
</template>

<style scoped>
.skeleton-screen {
  padding: 20px;
}

.skeleton-avatar,
.skeleton-title,
.skeleton-line {
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: loading 1.5s ease-in-out infinite;
}

.skeleton-avatar {
  width: 50px;
  height: 50px;
  border-radius: 50%;
}

.skeleton-title {
  height: 20px;
  width: 60%;
  margin: 10px 0;
  border-radius: 4px;
}

.skeleton-line {
  height: 16px;
  margin: 8px 0;
  border-radius: 4px;
}

.skeleton-line.short {
  width: 40%;
}

@keyframes loading {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
</style>
```

### 4.4 SSR/预渲染（可选）

**Vite SSR 配置**
```javascript
// vite.config.js
export default {
  ssr: {
    noExternal: ['element-plus']
  }
}
```

**预渲染配置**
```javascript
// vite.config.js
import { VitePluginPrerender } from 'vite-plugin-prerender'

export default {
  plugins: [
    VitePluginPrerender({
      routes: ['/', '/login', '/dashboard'],
      renderer: 'jsdom'
    })
  ]
}
```

## 5. 性能监控

### 5.1 性能指标收集

**Web Vitals 监控**
```javascript
// utils/performance-monitor.js
export function measureWebVitals() {
  // FCP - First Contentful Paint
  const fcp = performance.getEntriesByName('first-contentful-paint')[0]
  console.log('FCP:', fcp?.startTime)
  
  // LCP - Largest Contentful Paint
  new PerformanceObserver((list) => {
    const entries = list.getEntries()
    const lastEntry = entries[entries.length - 1]
    console.log('LCP:', lastEntry.renderTime || lastEntry.loadTime)
  }).observe({ entryTypes: ['largest-contentful-paint'] })
  
  // FID - First Input Delay
  new PerformanceObserver((list) => {
    const entries = list.getEntries()
    entries.forEach(entry => {
      console.log('FID:', entry.processingStart - entry.startTime)
    })
  }).observe({ entryTypes: ['first-input'] })
  
  // CLS - Cumulative Layout Shift
  let clsScore = 0
  new PerformanceObserver((list) => {
    list.getEntries().forEach(entry => {
      if (!entry.hadRecentInput) {
        clsScore += entry.value
      }
    })
    console.log('CLS:', clsScore)
  }).observe({ entryTypes: ['layout-shift'] })
}
```

### 5.2 性能基准

**当前性能指标**
- FCP (First Contentful Paint): < 1.5s
- LCP (Largest Contentful Paint): < 2.5s
- FID (First Input Delay): < 100ms
- CLS (Cumulative Layout Shift): < 0.1
- TTI (Time to Interactive): < 3.5s

**优化目标**
- FCP: < 1.0s
- LCP: < 2.0s
- FID: < 50ms
- CLS: < 0.05
- TTI: < 2.5s

## 6. 最佳实践

### 6.1 组件优化

**使用 v-show 代替 v-if**
```vue
<!-- 频繁切换使用 v-show -->
<div v-show="isVisible">内容</div>

<!-- 条件渲染使用 v-if -->
<div v-if="shouldRender">内容</div>
```

**使用 keep-alive 缓存组件**
```vue
<router-view v-slot="{ Component }">
  <keep-alive :include="['Dashboard', 'AIGeneration']">
    <component :is="Component" />
  </keep-alive>
</router-view>
```

**使用 computed 代替 method**
```javascript
// 好的做法
computed: {
  filteredList() {
    return this.list.filter(item => item.active)
  }
}

// 避免
methods: {
  getFilteredList() {
    return this.list.filter(item => item.active)
  }
}
```

### 6.2 列表优化

**使用唯一 key**
```vue
<div v-for="item in items" :key="item.id">
  {{ item.name }}
</div>
```

**避免在 v-for 中使用 v-if**
```vue
<!-- 不好 -->
<div v-for="item in items" v-if="item.active">
  {{ item.name }}
</div>

<!-- 好 -->
<div v-for="item in activeItems" :key="item.id">
  {{ item.name }}
</div>
```

### 6.3 事件优化

**事件委托**
```javascript
// 使用事件委托减少监听器数量
mounted() {
  this.$refs.list.addEventListener('click', (e) => {
    if (e.target.matches('.item')) {
      this.handleItemClick(e.target)
    }
  })
}
```

**防抖和节流**
```javascript
import { debounce, throttle } from 'lodash-es'

export default {
  methods: {
    // 防抖：搜索输入
    handleSearch: debounce(function(value) {
      this.search(value)
    }, 300),
    
    // 节流：滚动事件
    handleScroll: throttle(function(e) {
      this.updateScrollPosition(e)
    }, 100)
  }
}
```

## 7. 总结

通过实施以上优化策略，Autograph.ai 前端应用可以实现：

- **加载速度提升 50%+**：通过代码分割和懒加载
- **首屏时间减少 40%+**：通过关键 CSS 内联和资源预加载
- **运行时性能提升 30%+**：通过缓存策略和组件优化
- **用户体验显著改善**：通过骨架屏和流畅的交互

持续监控性能指标，根据实际数据不断优化，确保应用始终保持最佳性能状态。
