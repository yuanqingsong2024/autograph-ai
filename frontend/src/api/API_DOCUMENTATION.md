# API Documentation and Centralization Guide

## Overview

This document outlines the centralized API structure and best practices for making API calls in the data collection module.

## API Structure

All API calls are centralized in `frontend/src/api/index.js` and organized by feature:

```
api
├── dataCollection
│   ├── health()
│   ├── collect(params)
│   ├── getList(params)
│   ├── getDetail(id)
│   ├── delete(id)
│   ├── batchDelete(ids)
│   ├── collectFromUrl(params)
│   ├── getPlatforms()
│   └── download(id)
├── aiGeneration
│   ├── health()
│   ├── generateTitle(params)
│   ├── generateContent(params)
│   ├── optimizeContent(params)
│   ├── generateSummary(params)
│   ├── getList(params)
│   ├── getDetail(id)
│   ├── delete(id)
│   ├── getStyles()
│   └── getTypes()
├── publishing
│   ├── health()
│   ├── publish(params)
│   ├── batchPublish(params)
│   ├── getList(params)
│   ├── getDetail(id)
│   ├── delete(id)
│   ├── deleteRecord(id)
│   ├── getPlatforms()
│   └── getStats()
├── config
│   ├── health()
│   ├── getList(params)
│   ├── get(configType)
│   ├── save(params)
│   ├── saveByType(configType, params)
│   ├── test(configType)(params)
│   ├── delete(configType)
│   ├── getSystemInfo()
│   ├── getDbStats()
│   ├── getTypes()
│   ├── backup()
│   ├── restore(params)
│   └── getVersion()
├── aiModels
│   ├── getModels()
│   ├── getModelInfo(modelName)
│   ├── createModel(params)
│   ├── updateModel(modelName, params)
│   ├── deleteModel(modelName)
│   ├── setDefaultModel(modelName)
│   ├── testModel(modelName)
│   ├── generateText(params)
│   ├── chatCompletion(params)
│   ├── getProviders()
│   ├── getUsageStats()
│   └── healthCheck()
├── user
│   ├── login(params)
│   ├── logout()
│   ├── getInfo()
│   ├── updateInfo(params)
│   ├── changePassword(params)
│   └── verifyToken()
├── batch
│   ├── health()
│   ├── delete(params)
│   ├── publish(params)
│   ├── update(params)
│   ├── validate(params)
│   └── getOperations()
├── sort
│   ├── updateOrder(module, items)
│   ├── getOrder(module)
│   └── resetOrder(module)
├── cost
│   ├── getSummary(params)
│   ├── getTrend(params)
│   ├── getReport(params)
│   ├── getAlerts()
│   ├── getAlertConfig()
│   ├── updateAlertConfig(params)
│   ├── estimateCost(params)
│   ├── recordCost(params)
│   └── clearRecords()
├── versions
│   ├── getHistory(contentId, params)
│   ├── getDetail(contentId, version)
│   ├── compare(contentId, params)
│   ├── restore(params)
│   └── create(params)
└── templates
    ├── getCategories()
    ├── getList(params)
    ├── getDetail(templateId)
    ├── create(params)
    ├── update(templateId, params)
    ├── delete(templateId)
    ├── apply(params)
    ├── rate(params)
    ├── toggleFavorite(templateId)
    ├── getFavorites(params)
    ├── getFeatured(limit)
    └── getPopular(limit)
```

## Request/Response Interceptors

### Request Interceptor

The request interceptor handles:

1. **Authentication**: Adds Bearer token to all requests
2. **Loading State**: Shows global loading indicator
3. **User Activity**: Updates last active time
4. **Error Handling**: Catches request errors

```javascript
service.interceptors.request.use(
  (config) => {
    const userStore = useUserStore()
    const appStore = useAppStore()

    // Add token
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }

    // Show loading
    if (config.showLoading !== false) {
      appStore.setGlobalLoading(true)
    }

    // Update activity
    userStore.updateLastActiveTime()

    return config
  },
  (error) => {
    const appStore = useAppStore()
    appStore.setGlobalLoading(false)
    return Promise.reject(error)
  }
)
```

### Response Interceptor

The response interceptor handles:

1. **Loading State**: Hides global loading indicator
2. **Error Handling**: Processes error responses
3. **Authentication**: Handles 401 errors
4. **User Feedback**: Shows error messages

```javascript
service.interceptors.response.use(
  (response) => {
    const appStore = useAppStore()
    appStore.setGlobalLoading(false)

    const { data } = response

    // Check response status
    if (data.success === false) {
      return Promise.reject(new Error(data.message || 'Request failed'))
    }

    return data
  },
  (error) => {
    const appStore = useAppStore()
    const userStore = useUserStore()
    appStore.setGlobalLoading(false)

    // Handle 401 authentication error
    if (error.response?.status === 401) {
      userStore.logout()
      router.push('/login')
      return Promise.reject(error)
    }

    // Show friendly error
    showFriendlyError(error, {
      context: 'Request',
      showActions: true
    })

    return Promise.reject(error)
  }
)
```

## Service Modules

Service modules provide a higher-level abstraction over the API:

### Data Collection Service

**File**: `frontend/src/services/data-collection-service.js`

```javascript
import DataCollectionService from '@/services/data-collection-service'

// Collect data
const result = await DataCollectionService.collect({
  platforms: ['weibo', 'zhihu'],
  keywords: 'AI',
  max_count: 50,
  strategy: 'auto',
  use_ai_optimization: true
})

// Get list
const list = await DataCollectionService.getList({
  page: 1,
  size: 20,
  source: 'weibo'
})

// Delete data
await DataCollectionService.delete(123)

// Batch delete
await DataCollectionService.batchDelete([1, 2, 3])

// Collect from URL
const result = await DataCollectionService.collectFromUrl({
  url: 'https://example.com/article',
  use_ai_optimization: true
})
```

### API Config Service

**File**: `frontend/src/services/api-config-service.js`

```javascript
import APIConfigService from '@/services/api-config-service'

// Load configs
const configs = await APIConfigService.loadConfigs()

// Get service config
const config = await APIConfigService.getServiceConfig('juhe')

// Save config
const result = await APIConfigService.saveConfig({
  service: 'juhe',
  api_key: 'your-api-key'
})

// Test connection
const result = await APIConfigService.testConnection('juhe')

// Get usage stats
const stats = await APIConfigService.getUsageStats('juhe')
```

## Error Handling

### Centralized Error Handler

**File**: `frontend/src/utils/error-handler.js`

```javascript
import { handleApiError, showFriendlyError } from '@/utils/error-handler'

try {
  const result = await api.dataCollection.collect(params)
} catch (error) {
  // Show friendly error message
  showFriendlyError(error, {
    context: 'Data Collection',
    showActions: true
  })

  // Handle error with retry option
  handleApiError(error, 'Data Collection', () => {
    // Retry function
    return api.dataCollection.collect(params)
  })
}
```

## Request Retry Logic

### Retry with Exponential Backoff

```javascript
async function retryWithBackoff(fn, maxRetries = 3, baseDelay = 1000) {
  for (let i = 0; i < maxRetries; i++) {
    try {
      return await fn()
    } catch (error) {
      if (i === maxRetries - 1) throw error
      const delay = baseDelay * Math.pow(2, i)
      await new Promise(resolve => setTimeout(resolve, delay))
    }
  }
}

// Usage
const result = await retryWithBackoff(
  () => api.dataCollection.collect(params),
  3,
  1000
)
```

## Offline Support

### Queue Operations When Offline

```javascript
import { offlineHandler, OperationType } from '@/utils/offline-handler'

if (!navigator.onLine) {
  const operationId = offlineHandler.queueOperation({
    type: OperationType.API_CALL,
    name: 'Save data',
    fn: async () => {
      await api.dataCollection.collect(params)
    },
    maxRetries: 3
  })

  if (operationId) {
    ElMessage.warning('Offline: Operation queued for later')
  }
}
```

## Best Practices

### 1. Use Service Modules

✅ Good:
```javascript
import DataCollectionService from '@/services/data-collection-service'

const result = await DataCollectionService.collect(params)
```

❌ Bad:
```javascript
import api from '@/api'

const result = await api.dataCollection.collect(params)
```

### 2. Handle Errors Properly

✅ Good:
```javascript
try {
  const result = await DataCollectionService.collect(params)
} catch (error) {
  handleApiError(error, 'Data Collection')
}
```

❌ Bad:
```javascript
const result = await api.dataCollection.collect(params)
// No error handling
```

### 3. Use Composables for State Management

✅ Good:
```javascript
const { collecting, startCollection } = useDataCollection()

await startCollection()
```

❌ Bad:
```javascript
const collecting = ref(false)

const startCollection = async () => {
  collecting.value = true
  try {
    await api.dataCollection.collect(params)
  } finally {
    collecting.value = false
  }
}
```

### 4. Implement Offline Support

✅ Good:
```javascript
if (!navigator.onLine) {
  offlineHandler.queueOperation({
    type: OperationType.API_CALL,
    name: 'Save data',
    fn: async () => {
      await api.dataCollection.collect(params)
    }
  })
} else {
  await api.dataCollection.collect(params)
}
```

❌ Bad:
```javascript
// No offline handling
await api.dataCollection.collect(params)
```

### 5. Use Caching

✅ Good:
```javascript
import { dataCollectionCache } from '@/utils/data-cache-manager'

const cacheKey = `collection-list-${JSON.stringify(params)}`
const response = await dataCollectionCache.get(
  cacheKey,
  () => api.dataCollection.getList(params)
)
```

❌ Bad:
```javascript
// No caching
const response = await api.dataCollection.getList(params)
```

## API Response Format

All API responses follow a standard format:

```javascript
{
  status: 'success' | 'error' | 'warning',
  message: 'Human-readable message',
  data: {
    // Response data
  },
  timestamp: '2024-01-01T00:00:00Z',
  requestId: 'unique-request-id'
}
```

## Common API Patterns

### Pagination

```javascript
const response = await api.dataCollection.getList({
  page: 1,
  size: 20
})

// Response
{
  items: [...],
  total: 100,
  page: 1,
  size: 20,
  pages: 5
}
```

### Filtering

```javascript
const response = await api.dataCollection.getList({
  page: 1,
  size: 20,
  source: 'weibo',
  status: 'active',
  start_date: '2024-01-01',
  end_date: '2024-01-31'
})
```

### Batch Operations

```javascript
const response = await api.dataCollection.batchDelete([1, 2, 3])

// Response
{
  success_count: 3,
  failed_count: 0,
  failed_ids: []
}
```

## Testing API Calls

### Mock API Calls

```javascript
import { vi } from 'vitest'
import api from '@/api'

vi.mock('@/api', () => ({
  dataCollection: {
    collect: vi.fn().mockResolvedValue({
      status: 'success',
      data: { collected_count: 10 }
    })
  }
}))
```

### Test Error Handling

```javascript
vi.mock('@/api', () => ({
  dataCollection: {
    collect: vi.fn().mockRejectedValue(
      new Error('Collection failed')
    )
  }
}))
```

## Performance Optimization

### 1. Request Debouncing

```javascript
import { useDebounceFn } from '@vueuse/core'

const debouncedSearch = useDebounceFn(
  (query) => api.dataCollection.getList({ search: query }),
  300
)
```

### 2. Request Throttling

```javascript
import { useThrottleFn } from '@vueuse/core'

const throttledScroll = useThrottleFn(
  () => api.dataCollection.getList({ page: currentPage.value }),
  1000
)
```

### 3. Concurrent Requests

```javascript
const [collections, stats, platforms] = await Promise.all([
  api.dataCollection.getList(),
  api.dataCollection.health(),
  api.dataCollection.getPlatforms()
])
```

## Monitoring and Logging

### Request Logging

```javascript
service.interceptors.request.use((config) => {
  console.log(`[API] ${config.method.toUpperCase()} ${config.url}`)
  return config
})
```

### Response Logging

```javascript
service.interceptors.response.use((response) => {
  console.log(`[API] Response:`, response)
  return response
})
```

### Error Logging

```javascript
service.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error(`[API] Error:`, error)
    return Promise.reject(error)
  }
)
```

## References

- [Axios Documentation](https://axios-http.com/)
- [Vue 3 Composables](https://vue3.dev/guide/reusability/composables.html)
- [Error Handling Best Practices](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Error_Handling_and_Debugging)
- [Offline-First Architecture](https://offlinefirst.org/)
