# 网络优化文档

## 概述

本文档详细说明 Autograph.ai 的网络性能优化策略，涵盖 HTTP/2、CDN、请求优化等关键领域。

## 1. HTTP/2 优化

### 1.1 启用 HTTP/2

**Nginx HTTP/2 配置**
```nginx
server {
    listen 443 ssl http2;
    server_name autograph.ai;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    # SSL 优化
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    
    root /var/www/autograph-ai/dist;
    index index.html;
    
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

### 1.2 HTTP/2 Server Push

**推送关键资源**
```nginx
location = /index.html {
    # 推送关键 CSS 和 JS
    http2_push /assets/main.css;
    http2_push /assets/main.js;
    http2_push /assets/vendor.js;
}
```

**动态推送配置**
```nginx
location / {
    # 根据 Link 头推送资源
    http2_push_preload on;
}
```

### 1.3 HTTP/2 优势

**多路复用**
- 单个连接处理多个请求
- 消除队头阻塞
- 减少连接开销

**头部压缩**
- HPACK 压缩算法
- 减少重复头部传输
- 降低带宽消耗

**服务器推送**
- 主动推送资源
- 减少往返时间
- 提升加载速度

## 2. CDN 配置

### 2.1 静态资源 CDN

**CDN 部署策略**
```javascript
// vite.config.js
export default {
  base: process.env.NODE_ENV === 'production' 
    ? 'https://cdn.autograph.ai/' 
    : '/',
  build: {
    assetsDir: 'assets',
    rollupOptions: {
      output: {
        assetFileNames: 'assets/[name].[hash].[ext]'
      }
    }
  }
}
```

**CDN 配置示例（Cloudflare）**
```nginx
# 源站配置
server {
    listen 80;
    server_name origin.autograph.ai;
    
    location /assets {
        root /var/www/autograph-ai/dist;
        expires 1y;
        add_header Cache-Control "public, immutable";
        add_header Access-Control-Allow-Origin "*";
    }
}
```

### 2.2 API 加速

**API 网关配置**
```nginx
# CDN 边缘节点
upstream backend {
    server backend1.autograph.ai:8888;
    server backend2.autograph.ai:8888;
    keepalive 32;
}

server {
    listen 80;
    server_name api.autograph.ai;
    
    location /api {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        
        # 缓存配置
        proxy_cache api_cache;
        proxy_cache_valid 200 5m;
        proxy_cache_key "$request_uri";
        add_header X-Cache-Status $upstream_cache_status;
    }
}
```

### 2.3 图片 CDN

**图片处理和分发**
```javascript
// utils/image-cdn.js
export function getImageUrl(path, options = {}) {
  const cdnBase = 'https://img.autograph.ai'
  const { width, height, quality = 80, format = 'webp' } = options
  
  let url = `${cdnBase}/${path}`
  const params = []
  
  if (width) params.push(`w=${width}`)
  if (height) params.push(`h=${height}`)
  params.push(`q=${quality}`)
  params.push(`f=${format}`)
  
  return `${url}?${params.join('&')}`
}

// 使用示例
const imageUrl = getImageUrl('user/avatar.jpg', {
  width: 200,
  height: 200,
  quality: 85,
  format: 'webp'
})
```

## 3. 请求优化

### 3.1 请求合并

**批量 API 请求**
```javascript
// utils/batch-request.js
class BatchRequestManager {
  constructor() {
    this.queue = []
    this.timer = null
    this.delay = 50 // 50ms 内的请求合并
  }
  
  add(request) {
    return new Promise((resolve, reject) => {
      this.queue.push({ request, resolve, reject })
      
      if (!this.timer) {
        this.timer = setTimeout(() => this.flush(), this.delay)
      }
    })
  }
  
  async flush() {
    if (this.queue.length === 0) return
    
    const batch = this.queue.splice(0)
    this.timer = null
    
    try {
      // 发送批量请求
      const requests = batch.map(item => item.request)
      const response = await axios.post('/api/batch', { requests })
      
      // 分发响应
      response.data.forEach((result, index) => {
        batch[index].resolve(result)
      })
    } catch (error) {
      batch.forEach(item => item.reject(error))
    }
  }
}

export const batchManager = new BatchRequestManager()

// 使用示例
async function getUser(userId) {
  return batchManager.add({
    method: 'GET',
    url: `/api/users/${userId}`
  })
}
```

### 3.2 请求去重

**防止重复请求**
```javascript
// utils/request-dedup.js
class RequestDeduplicator {
  constructor() {
    this.pending = new Map()
  }
  
  async request(key, requestFn) {
    // 如果请求正在进行，返回现有 Promise
    if (this.pending.has(key)) {
      return this.pending.get(key)
    }
    
    // 创建新请求
    const promise = requestFn()
      .finally(() => {
        this.pending.delete(key)
      })
    
    this.pending.set(key, promise)
    return promise
  }
}

export const deduplicator = new RequestDeduplicator()

// 使用示例
async function fetchUserData(userId) {
  return deduplicator.request(
    `user:${userId}`,
    () => axios.get(`/api/users/${userId}`)
  )
}
```

### 3.3 请求优先级

**优先级队列**
```javascript
// utils/priority-queue.js
class PriorityRequestQueue {
  constructor() {
    this.queues = {
      high: [],
      normal: [],
      low: []
    }
    this.processing = 0
    this.maxConcurrent = 6
  }
  
  add(request, priority = 'normal') {
    return new Promise((resolve, reject) => {
      this.queues[priority].push({ request, resolve, reject })
      this.process()
    })
  }
  
  async process() {
    if (this.processing >= this.maxConcurrent) return
    
    // 按优先级获取请求
    const item = this.queues.high.shift() ||
                 this.queues.normal.shift() ||
                 this.queues.low.shift()
    
    if (!item) return
    
    this.processing++
    
    try {
      const result = await item.request()
      item.resolve(result)
    } catch (error) {
      item.reject(error)
    } finally {
      this.processing--
      this.process()
    }
  }
}

export const priorityQueue = new PriorityRequestQueue()

// 使用示例
// 高优先级：用户交互相关
priorityQueue.add(() => axios.get('/api/user/profile'), 'high')

// 普通优先级：页面数据
priorityQueue.add(() => axios.get('/api/contents'), 'normal')

// 低优先级：统计数据
priorityQueue.add(() => axios.get('/api/analytics'), 'low')
```

### 3.4 请求取消

**取消不需要的请求**
```javascript
// utils/cancelable-request.js
import axios from 'axios'

class CancelableRequest {
  constructor() {
    this.pendingRequests = new Map()
  }
  
  request(config) {
    const key = `${config.method}:${config.url}`
    
    // 取消之前的相同请求
    if (this.pendingRequests.has(key)) {
      this.pendingRequests.get(key).cancel('Request canceled')
    }
    
    // 创建新的取消令牌
    const source = axios.CancelToken.source()
    config.cancelToken = source.token
    
    this.pendingRequests.set(key, source)
    
    return axios(config)
      .finally(() => {
        this.pendingRequests.delete(key)
      })
  }
  
  cancelAll() {
    this.pendingRequests.forEach(source => {
      source.cancel('All requests canceled')
    })
    this.pendingRequests.clear()
  }
}

export const cancelableRequest = new CancelableRequest()

// 使用示例
// 在路由切换时取消所有请求
router.beforeEach((to, from, next) => {
  cancelableRequest.cancelAll()
  next()
})
```

### 3.5 预加载和预连接

**资源预加载**
```javascript
// utils/preload.js
export function preloadResource(url, type = 'fetch') {
  const link = document.createElement('link')
  link.rel = 'preload'
  link.as = type
  link.href = url
  document.head.appendChild(link)
}

export function prefetchResource(url) {
  const link = document.createElement('link')
  link.rel = 'prefetch'
  link.href = url
  document.head.appendChild(link)
}

export function preconnect(url) {
  const link = document.createElement('link')
  link.rel = 'preconnect'
  link.href = url
  document.head.appendChild(link)
}

// 使用示例
// 预连接到 API 服务器
preconnect('https://api.autograph.ai')

// 预加载关键资源
preloadResource('/api/user/profile', 'fetch')

// 预取下一页资源
prefetchResource('/api/contents?page=2')
```

## 4. 数据传输优化

### 4.1 响应压缩

**Gzip/Brotli 压缩**
```nginx
# Nginx 配置
http {
    # Gzip 压缩
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types text/plain text/css text/xml text/javascript 
               application/json application/javascript application/xml+rss;
    
    # Brotli 压缩（更高压缩率）
    brotli on;
    brotli_comp_level 6;
    brotli_types text/plain text/css text/xml text/javascript 
                 application/json application/javascript application/xml+rss;
}
```

### 4.2 数据格式优化

**使用高效的数据格式**
```javascript
// 使用 JSON 的精简版本
export function minimizeJSON(data) {
  // 移除不必要的字段
  const { __v, _id, ...essential } = data
  
  // 简化日期格式
  if (essential.createdAt) {
    essential.createdAt = new Date(essential.createdAt).getTime()
  }
  
  return essential
}

// API 响应优化
@router.get("/contents")
async def get_contents(minimal: bool = False):
    contents = db.query(Content).all()
    
    if minimal:
        # 只返回必要字段
        return [
            {
                "id": c.id,
                "title": c.title,
                "status": c.status
            }
            for c in contents
        ]
    
    return contents
```

### 4.3 增量更新

**差异传输**
```javascript
// utils/delta-sync.js
export class DeltaSync {
  constructor() {
    this.lastData = null
    this.version = 0
  }
  
  async fetchWithDelta(url) {
    const response = await axios.get(url, {
      params: {
        version: this.version,
        delta: true
      }
    })
    
    if (response.data.isDelta) {
      // 应用增量更新
      this.lastData = this.applyDelta(this.lastData, response.data.delta)
    } else {
      // 完整数据
      this.lastData = response.data.data
    }
    
    this.version = response.data.version
    return this.lastData
  }
  
  applyDelta(base, delta) {
    // 应用差异更新
    return {
      ...base,
      ...delta.updated,
      // 移除删除的项
      items: base.items.filter(item => !delta.deleted.includes(item.id))
    }
  }
}
```

### 4.4 WebSocket 优化

**实时数据传输**
```javascript
// utils/websocket-manager.js
class WebSocketManager {
  constructor(url) {
    this.url = url
    this.ws = null
    this.reconnectDelay = 1000
    this.maxReconnectDelay = 30000
    this.listeners = new Map()
  }
  
  connect() {
    this.ws = new WebSocket(this.url)
    
    this.ws.onopen = () => {
      console.log('WebSocket connected')
      this.reconnectDelay = 1000
    }
    
    this.ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      this.emit(data.type, data.payload)
    }
    
    this.ws.onclose = () => {
      console.log('WebSocket disconnected')
      this.reconnect()
    }
    
    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
  }
  
  reconnect() {
    setTimeout(() => {
      this.connect()
      this.reconnectDelay = Math.min(
        this.reconnectDelay * 2,
        this.maxReconnectDelay
      )
    }, this.reconnectDelay)
  }
  
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, [])
    }
    this.listeners.get(event).push(callback)
  }
  
  emit(event, data) {
    const callbacks = this.listeners.get(event) || []
    callbacks.forEach(callback => callback(data))
  }
  
  send(type, payload) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type, payload }))
    }
  }
}

export const wsManager = new WebSocketManager('wss://api.autograph.ai/ws')
```

## 5. 连接优化

### 5.1 Keep-Alive

**HTTP Keep-Alive 配置**
```nginx
http {
    keepalive_timeout 65;
    keepalive_requests 100;
    
    upstream backend {
        server backend1:8888;
        server backend2:8888;
        keepalive 32;  # 保持的空闲连接数
    }
}
```

**Axios Keep-Alive**
```javascript
// utils/http-client.js
import axios from 'axios'
import http from 'http'
import https from 'https'

const httpAgent = new http.Agent({
  keepAlive: true,
  keepAliveMsecs: 1000,
  maxSockets: 50,
  maxFreeSockets: 10
})

const httpsAgent = new https.Agent({
  keepAlive: true,
  keepAliveMsecs: 1000,
  maxSockets: 50,
  maxFreeSockets: 10
})

export const httpClient = axios.create({
  httpAgent,
  httpsAgent,
  timeout: 10000
})
```

### 5.2 DNS 优化

**DNS 预解析**
```html
<!-- index.html -->
<head>
  <!-- DNS 预解析 -->
  <link rel="dns-prefetch" href="//api.autograph.ai">
  <link rel="dns-prefetch" href="//cdn.autograph.ai">
  <link rel="dns-prefetch" href="//img.autograph.ai">
  
  <!-- 预连接 -->
  <link rel="preconnect" href="https://api.autograph.ai">
  <link rel="preconnect" href="https://cdn.autograph.ai">
</head>
```

### 5.3 连接复用

**HTTP/2 连接复用**
```javascript
// 使用同一域名减少连接数
const API_BASE = 'https://api.autograph.ai'

// 所有 API 请求使用同一连接
export const api = {
  users: `${API_BASE}/users`,
  contents: `${API_BASE}/contents`,
  publishing: `${API_BASE}/publishing`
}
```

## 6. 性能监控

### 6.1 网络性能指标

**监控关键指标**
```javascript
// utils/network-monitor.js
export class NetworkMonitor {
  measureRequest(url) {
    const startTime = performance.now()
    
    return fetch(url)
      .then(response => {
        const endTime = performance.now()
        const duration = endTime - startTime
        
        this.recordMetrics({
          url,
          duration,
          size: response.headers.get('content-length'),
          status: response.status,
          cached: response.headers.get('x-cache') === 'HIT'
        })
        
        return response
      })
  }
  
  recordMetrics(metrics) {
    console.log('Network Metrics:', metrics)
    
    // 发送到监控系统
    if (metrics.duration > 1000) {
      console.warn('Slow request detected:', metrics)
    }
  }
  
  getResourceTiming() {
    const resources = performance.getEntriesByType('resource')
    
    return resources.map(resource => ({
      name: resource.name,
      duration: resource.duration,
      size: resource.transferSize,
      protocol: resource.nextHopProtocol,
      cached: resource.transferSize === 0
    }))
  }
}

export const networkMonitor = new NetworkMonitor()
```

### 6.2 网络质量检测

**检测网络状况**
```javascript
// utils/network-quality.js
export class NetworkQuality {
  constructor() {
    this.quality = 'unknown'
    this.effectiveType = '4g'
    this.downlink = 10
    
    this.detectQuality()
  }
  
  detectQuality() {
    // 使用 Network Information API
    if ('connection' in navigator) {
      const connection = navigator.connection
      
      this.effectiveType = connection.effectiveType
      this.downlink = connection.downlink
      
      // 根据网络类型调整策略
      switch (connection.effectiveType) {
        case 'slow-2g':
        case '2g':
          this.quality = 'poor'
          break
        case '3g':
          this.quality = 'moderate'
          break
        case '4g':
          this.quality = 'good'
          break
        default:
          this.quality = 'unknown'
      }
      
      // 监听网络变化
      connection.addEventListener('change', () => {
        this.detectQuality()
        this.adjustStrategy()
      })
    }
  }
  
  adjustStrategy() {
    // 根据网络质量调整策略
    if (this.quality === 'poor') {
      // 降低图片质量
      // 减少并发请求
      // 禁用自动播放
      console.log('Network quality is poor, adjusting strategy')
    }
  }
  
  shouldLoadImage() {
    return this.quality !== 'poor'
  }
  
  getImageQuality() {
    switch (this.quality) {
      case 'poor':
        return 50
      case 'moderate':
        return 70
      case 'good':
        return 90
      default:
        return 80
    }
  }
}

export const networkQuality = new NetworkQuality()
```

## 7. 最佳实践

### 7.1 减少请求数量

**合并资源**
- 使用 CSS Sprites
- 合并小图标为 SVG Sprite
- 使用 Data URLs（小图片）
- 合并 API 请求

**按需加载**
- 路由懒加载
- 组件懒加载
- 图片懒加载
- 第三方库按需引入

### 7.2 减少传输大小

**压缩资源**
- 启用 Gzip/Brotli
- 压缩图片
- 压缩 JavaScript/CSS
- 使用 WebP 格式

**优化资源**
- Tree Shaking
- 代码分割
- 移除未使用的代码
- 使用生产环境构建

### 7.3 优化缓存策略

**静态资源**
- 长期缓存（1年）
- 文件名包含哈希
- 使用 CDN

**动态内容**
- 短期缓存（5-10分钟）
- 使用 ETag
- 条件请求

**API 响应**
- 缓存 GET 请求
- 使用 Redis 缓存
- 设置合理的过期时间

## 8. 性能基准

### 8.1 当前指标

**网络性能**
- DNS 查询: < 50ms
- TCP 连接: < 100ms
- SSL 握手: < 200ms
- 首字节时间 (TTFB): < 300ms
- 资源加载: < 1s

**请求优化**
- 并发请求数: 6-8
- 请求复用率: > 80%
- 缓存命中率: > 60%

### 8.2 优化目标

**性能目标**
- DNS 查询: < 30ms
- TCP 连接: < 80ms
- SSL 握手: < 150ms
- TTFB: < 200ms
- 资源加载: < 800ms

**优化目标**
- 并发请求数: 10+
- 请求复用率: > 90%
- 缓存命中率: > 75%

## 9. 总结

通过实施以上网络优化策略，Autograph.ai 可以实现：

- **加载速度提升 50%+**：通过 HTTP/2 和 CDN
- **带宽消耗降低 40%+**：通过压缩和缓存
- **请求数量减少 30%+**：通过合并和复用
- **用户体验显著改善**：通过预加载和优先级控制

持续监控网络性能指标，根据实际情况调整优化策略，确保应用在各种网络环境下都能保持良好性能。
