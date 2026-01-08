# Design Document: Hot Topics First Load Optimization

## Overview

本设计文档描述热门话题首次加载优化的技术方案，解决两个核心问题：
1. 首次点击热门话题按钮时的加载延迟
2. "查看详情"按钮不显示（因为 description 字段为空）

## Architecture

### 当前架构问题

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend                                  │
├─────────────────────────────────────────────────────────────────┤
│  HotTopicsContent.vue                                           │
│       │                                                          │
│       ▼                                                          │
│  useHotTopics() ← 每次组件挂载创建新实例                          │
│       │                                                          │
│       ▼                                                          │
│  localStorage (5分钟 TTL) ← TTL 太短                             │
│       │                                                          │
│       ▼                                                          │
│  API 请求 /api/trending/topics                                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Backend                                   │
├─────────────────────────────────────────────────────────────────┤
│  TrendingService.get_trending_topics()                          │
│       │                                                          │
│       ▼                                                          │
│  TrendingRepository (数据库读取 <100ms)                          │
│       │                                                          │
│       ▼                                                          │
│  返回数据 (description 字段可能为空)                              │
└─────────────────────────────────────────────────────────────────┘
```

### 优化后架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend                                  │
├─────────────────────────────────────────────────────────────────┤
│  App.vue (应用启动)                                              │
│       │                                                          │
│       ▼                                                          │
│  hotTopicsStore (Pinia 全局单例)  ← 新增：全局状态管理            │
│       │                                                          │
│       ├──► 预加载数据 (启动后 3 秒内)                            │
│       │                                                          │
│       ▼                                                          │
│  localStorage (30分钟 TTL) ← 延长缓存时间                        │
│                                                                  │
│  HotTopicsContent.vue                                           │
│       │                                                          │
│       ▼                                                          │
│  useHotTopics() ← 从 store 读取，不再独立管理状态                 │
└─────────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### 1. hotTopicsStore (新增 Pinia Store)

```javascript
// frontend/src/stores/hotTopics.js
export const useHotTopicsStore = defineStore('hotTopics', {
  state: () => ({
    topics: [],
    loading: false,
    error: null,
    lastFetchTime: null,
    dataSource: null,
    isPreloaded: false
  }),
  
  getters: {
    hasTopics: (state) => state.topics.length > 0,
    isCacheValid: (state) => {
      if (!state.lastFetchTime) return false
      return Date.now() - state.lastFetchTime < CACHE_DURATION
    }
  },
  
  actions: {
    async fetchTopics(forceRefresh = false),
    async preload(),
    loadFromCache(),
    saveToCache(data),
    clearCache()
  }
})
```

### 2. useHotTopics (重构为 Store 包装器)

```javascript
// frontend/src/views/CreationCenter/composables/useHotTopics.js
export function useHotTopics() {
  const store = useHotTopicsStore()
  
  return {
    // 从 store 暴露响应式状态
    topics: computed(() => store.topics),
    loading: computed(() => store.loading),
    error: computed(() => store.error),
    hasTopics: computed(() => store.hasTopics),
    
    // 方法代理到 store
    fetchTopics: store.fetchTopics,
    refreshTopics: () => store.fetchTopics(true),
    // ...
  }
}
```

### 3. 预加载初始化

```javascript
// frontend/src/main.js 或 App.vue
import { useHotTopicsStore } from '@/stores/hotTopics'

// 应用启动后延迟预加载
setTimeout(() => {
  const store = useHotTopicsStore()
  store.preload()
}, 3000)
```

### 4. 后端 description 字段修复

修改 `TrendingService._convert_to_topic()` 确保 description 字段正确传递：

```python
def _convert_to_topic(self, item, platform, rank):
    # 从 RSSHub 数据中获取 content/description
    content = item.get('content', '') or item.get('description', '')
    
    return {
        # ...
        'description': content,  # 确保有值
        'content': content
    }
```

## Data Models

### 前端 Topic 数据结构

```typescript
interface Topic {
  id: string
  title: string
  platform: string
  heatIndex: number | null
  trend: 'up' | 'down' | 'stable'
  url: string
  rank: number
  description?: string  // 话题详细描述
  content?: string      // 完整内容
}
```

### 缓存数据结构

```typescript
interface CacheData {
  data: Topic[]
  timestamp: number
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Memory cache instant access
*For any* valid memory cache state, accessing topics from the store SHALL return data within 50 milliseconds without triggering any network request.
**Validates: Requirements 1.1**

### Property 2: LocalStorage cache fallback
*For any* expired memory cache but valid localStorage cache, loading topics SHALL return data within 100 milliseconds.
**Validates: Requirements 1.2**

### Property 3: Preload completes within timeout
*For any* application startup, the preload operation SHALL complete (success or failure) within 10 seconds and store results in both memory and localStorage.
**Validates: Requirements 1.3, 1.4**

### Property 4: Cache TTL consistency
*For any* cached data, the cache SHALL remain valid for exactly 30 minutes from the time it was stored.
**Validates: Requirements 2.1, 2.2**

### Property 5: Singleton state sharing
*For any* number of components using useHotTopics, they SHALL all reference the same underlying store state.
**Validates: Requirements 3.1, 3.2**

### Property 6: Description field preservation
*For any* topic with non-empty description from RSSHub, the description field SHALL be preserved through database storage and API response.
**Validates: Requirements 5.3, 5.4**

## Error Handling

1. **预加载失败**: 静默失败，不影响用户体验，后续点击时再尝试获取
2. **缓存读取失败**: 降级到 API 请求
3. **API 请求失败**: 显示错误信息，保留已有缓存数据
4. **localStorage 不可用**: 仅使用内存缓存

## Testing Strategy

### 单元测试
- Store actions 的正确性
- 缓存 TTL 计算
- 数据转换逻辑

### 属性测试 (使用 fast-check)
- Property 1-6 的验证
- 缓存一致性测试
- 并发访问测试

