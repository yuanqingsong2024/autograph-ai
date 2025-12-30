# Data Collection Module - Code Documentation

## Overview

This document provides comprehensive documentation for the Data Collection module, including component usage, composable APIs, service methods, and best practices.

## Table of Contents

1. [Components](#components)
2. [Composables](#composables)
3. [Services](#services)
4. [Utilities](#utilities)
5. [Best Practices](#best-practices)
6. [Examples](#examples)

## Components

### DataCollection (Main Page)

**File**: `frontend/src/views/DataCollection/index.vue`

Main page component for data collection functionality. Uses lazy-loaded sub-components for optimal performance.

#### Props

None (uses composables for state management)

#### Emits

None (uses composables for event handling)

#### Usage

```vue
<template>
  <DataCollection />
</template>

<script setup>
import DataCollection from '@/views/DataCollection/index.vue'
</script>
```

#### Key Features

- Lazy-loaded sub-components for performance
- Floating toolbar for quick actions
- Real-time progress tracking
- Multi-platform support
- Offline operation queuing

---

### CollectionForm

**File**: `frontend/src/views/DataCollection/components/CollectionForm.vue`

Form component for configuring data collection parameters.

#### Props

```typescript
{
  modelValue: Object,           // Form data (v-model)
  collecting: Boolean,          // Whether collection is in progress
  availablePlatforms: Array     // List of available platforms
}
```

#### Emits

```typescript
{
  'update:modelValue': (value) => void,    // Form data update
  'start-collection': () => void,          // Start collection
  'stop-collection': () => void,           // Stop collection
  'collect-from-url': (urls) => void       // Collect from URLs
}
```

#### Usage

```vue
<template>
  <CollectionForm
    v-model="collectionForm"
    :collecting="collecting"
    :available-platforms="availablePlatforms"
    @start-collection="handleStartCollection"
    @stop-collection="stopCollection"
    @collect-from-url="handleCollectFromUrl"
  />
</template>

<script setup>
import { ref } from 'vue'
import CollectionForm from './components/CollectionForm.vue'

const collectionForm = ref({
  platforms: ['weibo'],
  count: 20,
  keywords: '',
  customUrl: '',
  mode: 'trending',
  formats: ['title', 'content', 'author'],
  strategy: 'auto',
  useAIOptimization: false,
  dateRange: null,
  contentTypes: ['article'],
  sortBy: 'hot',
  qualityThreshold: 0
})

const collecting = ref(false)
const availablePlatforms = ref([
  { label: '微博', value: 'weibo', color: '#ff8200' },
  { label: '知乎', value: 'zhihu', color: '#0084ff' }
])

const handleStartCollection = async () => {
  collecting.value = true
  try {
    // Start collection logic
  } finally {
    collecting.value = false
  }
}

const handleCollectFromUrl = async (urls) => {
  // URL collection logic
}
</script>
```

#### Advanced Options

The form includes collapsible advanced options:

- **Date Range**: Filter content by date
- **Collection Mode**: Choose between trending, latest, or custom
- **Content Types**: Select article, video, image, or audio
- **Data Fields**: Choose which fields to save
- **Sorting**: Sort by hot, time, relevance, or quality
- **Quality Filter**: Filter by quality threshold

---

### CollectionProgress

**File**: `frontend/src/views/DataCollection/components/CollectionProgress.vue`

Component for displaying real-time collection progress.

#### Props

```typescript
{
  visible: Boolean,              // Whether to show progress
  progress: Object,              // Progress information
  platformLabel: String,         // Current platform label
  duration: Number,              // Collection duration (ms)
  errorMessage: String,          // Error message if failed
  successMessage: String,        // Success message if completed
  completedAt: Date|null,        // Completion time
  platformProgress: Array        // Per-platform progress
}
```

#### Emits

```typescript
{
  'retry': () => void,           // Retry collection
  'cancel': () => void           // Cancel collection
}
```

---

### CollectionHistory

**File**: `frontend/src/views/DataCollection/components/CollectionHistory.vue`

Component for displaying and managing collection history.

#### Props

```typescript
{
  data: Array,                   // Collection data
  loading: Boolean,              // Loading state
  total: Number,                 // Total records
  filters: Object,               // Filter conditions
  pagination: Object,            // Pagination info
  availablePlatforms: Array      // Available platforms
}
```

#### Emits

```typescript
{
  'refresh': () => void,         // Refresh data
  'search': (keyword) => void,   // Search
  'view': (row) => void,         // View details
  'delete': (row) => void,       // Delete record
  'batch-delete': (ids) => void, // Batch delete
  'filter-change': (filters) => void,  // Filter changed
  'page-change': (pagination) => void  // Page changed
}
```

#### Sub-Components

- **CollectionHistoryFilters**: Filter and search controls
- **CollectionHistoryTable**: Data table with actions
- **CollectionHistoryEmpty**: Empty state display

---

### CollectionHistoryFilters

**File**: `frontend/src/views/DataCollection/components/CollectionHistoryFilters.vue`

Filter and search component for collection history.

#### Props

```typescript
{
  modelValue: Object,            // Filter conditions (v-model)
  availablePlatforms: Array,     // Available platforms
  loading: Boolean               // Loading state
}
```

#### Emits

```typescript
{
  'update:modelValue': (value) => void,  // Filter update
  'filter-change': (filters) => void,    // Filter applied
  'search': (keyword) => void,           // Search performed
  'refresh': () => void                  // Refresh requested
}
```

#### Features

- Platform filtering with icons
- Status filtering (success, failed, running)
- Date range selection with shortcuts
- Keyword search
- Instant filter application

---

### CollectionHistoryTable

**File**: `frontend/src/views/DataCollection/components/CollectionHistoryTable.vue`

Data table component for displaying collection records.

#### Props

```typescript
{
  data: Array,                   // Table data
  loading: Boolean,              // Loading state
  total: Number,                 // Total records
  pagination: Object             // Pagination info
}
```

#### Emits

```typescript
{
  'view': (row) => void,         // View record
  'delete': (row) => void,       // Delete record
  'batch-delete': (ids) => void, // Batch delete
  'page-change': (pagination) => void,  // Page changed
  'selection-change': (rows) => void    // Selection changed
}
```

#### Features

- Multi-select with batch operations
- Platform tag display
- Image preview indicator
- Pagination controls
- Row click handling

---

### CollectionHistoryEmpty

**File**: `frontend/src/views/DataCollection/components/CollectionHistoryEmpty.vue`

Empty state component for collection history.

#### Props

```typescript
{
  hasFilters: Boolean            // Whether filters are applied
}
```

#### Emits

```typescript
{
  'clear-filters': () => void,   // Clear filters
  'start-collection': () => void // Start collection
}
```

---

## Composables

### useDataCollection

**File**: `frontend/src/composables/useDataCollection.js`

Main composable for data collection logic.

#### State

```typescript
// Collection state
collecting: Ref<boolean>
loading: Ref<boolean>
collectingUrl: Ref<boolean>
error: Ref<Error|null>

// Form and progress
collectionForm: Ref<Object>
collectionProgress: Ref<Object>
collectionMetadata: Ref<Object>
platformProgress: Ref<Array>

// Data management
filters: Ref<Object>
pagination: Ref<Object>
collectionData: Ref<Array>
selectedData: Ref<Array>
```

#### Methods

```typescript
// Collection operations
startCollection(): Promise<void>
stopCollection(): void
collectFromUrl(urls: Array<string>): Promise<void>

// Data management
loadCollectionData(): Promise<void>
deleteData(row: Object): Promise<void>
batchDelete(ids: Array<number>): Promise<void>
```

#### Usage

```javascript
import { useDataCollection } from '@/composables/useDataCollection'

export default {
  setup() {
    const {
      collecting,
      collectionForm,
      collectionProgress,
      collectionData,
      startCollection,
      loadCollectionData,
      deleteData,
      batchDelete
    } = useDataCollection()

    onMounted(() => {
      loadCollectionData()
    })

    const handleStartCollection = async () => {
      try {
        await startCollection()
      } catch (error) {
        console.error('Collection failed:', error)
      }
    }

    return {
      collecting,
      collectionForm,
      collectionProgress,
      collectionData,
      handleStartCollection,
      loadCollectionData,
      deleteData,
      batchDelete
    }
  }
}
```

---

### useAPIConfig

**File**: `frontend/src/composables/useAPIConfig.js`

Composable for API configuration management.

#### State

```typescript
services: Ref<Array>
configs: Reactive<Object>
testing: Reactive<Object>
expandedServices: Reactive<Object>
saving: Ref<boolean>
configuredServicesCount: Computed<number>
autoSaveStatus: Reactive<Object>
```

#### Methods

```typescript
loadConfigs(): Promise<void>
saveConfig(serviceId: string): Promise<void>
saveAllConfigs(): Promise<void>
testConnection(serviceId: string): Promise<{success: boolean, message: string}>
toggleServiceExpand(serviceId: string): void
isServiceConfigured(serviceId: string): boolean
updateServiceStatus(serviceId: string): void
setupAutoSave(): void
getSaveStatus(serviceId: string): Object
saveNow(): Promise<void>
```

---

## Services

### DataCollectionService

**File**: `frontend/src/services/data-collection-service.js`

Service for data collection API operations.

#### Methods

```typescript
// Collection operations
collect(params: Object): Promise<Object>
collectFromUrl(params: Object): Promise<Object>

// Data management
getList(params: Object): Promise<Object>
getDetail(id: number): Promise<Object>
delete(id: number): Promise<Object>
batchDelete(ids: Array<number>): Promise<Object>
download(id: number): Promise<Blob>

// Platform operations
getPlatforms(): Promise<Array>
health(): Promise<Object>
```

#### Usage

```javascript
import DataCollectionService from '@/services/data-collection-service'

// Collect data
const result = await DataCollectionService.collect({
  platforms: ['weibo', 'zhihu'],
  keywords: '人工智能',
  max_count: 50,
  strategy: 'auto',
  use_ai_optimization: true
})

// Get collection list
const list = await DataCollectionService.getList({
  page: 1,
  size: 20,
  source: 'weibo'
})

// Delete data
await DataCollectionService.delete(123)

// Batch delete
await DataCollectionService.batchDelete([1, 2, 3])
```

---

### APIConfigService

**File**: `frontend/src/services/api-config-service.js`

Service for API configuration operations.

#### Methods

```typescript
loadConfigs(): Promise<Array>
getServiceConfig(serviceId: string): Promise<Object>
saveConfig(params: Object): Promise<Object>
testConnection(serviceId: string): Promise<Object>
deleteConfig(serviceId: string): Promise<Object>
validateConfig(serviceId: string, config: Object): Promise<Object>
getConfigHistory(serviceId: string, params?: Object): Promise<Array>
restoreConfig(serviceId: string, version: string): Promise<Object>
getUsageStats(serviceId: string): Promise<Object>
testAllConfigs(): Promise<Object>
```

---

## Utilities

### data-cache-manager

**File**: `frontend/src/utils/data-cache-manager.js`

Cache management for collection data.

#### Methods

```typescript
get(key: string, fetchFn?: Function): Promise<any>
set(key: string, data: any): void
invalidate(key: string): void
invalidatePattern(pattern: RegExp): void
clear(): void
clearExpired(): void
```

---

### error-handler

**File**: `frontend/src/utils/error-handler.js`

Unified error handling utilities.

#### Methods

```typescript
showSuccess(title: string, messages?: Array<string>): void
showWarning(title: string, messages?: Array<string>): void
handleApiError(error: Error, context: string, retryFn?: Function): void
```

---

### offline-handler

**File**: `frontend/src/utils/offline-handler.js`

Offline operation queuing and handling.

#### Methods

```typescript
queueOperation(operation: Object): string
getQueuedOperations(): Array
executeQueue(): Promise<void>
clearQueue(): void
```

---

## Best Practices

### 1. Component Organization

- Keep components under 300 lines
- Extract sub-components for complex logic
- Use lazy loading for heavy components
- Implement scoped styles

### 2. Composable Usage

- Use composables for shared logic
- Provide clear interfaces
- Document all exported functions
- Handle errors properly

### 3. Service Layer

- Centralize API calls in services
- Implement unified error handling
- Add request logging
- Support offline operations

### 4. State Management

- Use `ref` for simple state
- Use `reactive` for complex objects
- Use `computed` for derived state
- Avoid prop drilling with composables

### 5. Error Handling

- Always wrap async operations in try-catch
- Provide user-friendly error messages
- Log errors for debugging
- Implement retry mechanisms

### 6. Performance

- Use lazy loading for components
- Implement caching for API responses
- Use virtual scrolling for large lists
- Debounce frequent operations

### 7. Documentation

- Add JSDoc comments to all functions
- Provide usage examples
- Document component props and emits
- Keep documentation up-to-date

---

## Examples

### Complete Collection Flow

```javascript
import { useDataCollection } from '@/composables/useDataCollection'
import DataCollectionService from '@/services/data-collection-service'

export default {
  setup() {
    const {
      collecting,
      collectionForm,
      collectionProgress,
      collectionData,
      startCollection,
      loadCollectionData,
      deleteData,
      batchDelete
    } = useDataCollection()

    // Load initial data
    onMounted(() => {
      loadCollectionData()
    })

    // Start collection
    const handleStartCollection = async () => {
      try {
        await startCollection()
        ElMessage.success('Collection completed')
      } catch (error) {
        ElMessage.error('Collection failed: ' + error.message)
      }
    }

    // Delete single record
    const handleDelete = async (row) => {
      try {
        await deleteData(row)
        ElMessage.success('Record deleted')
      } catch (error) {
        ElMessage.error('Delete failed: ' + error.message)
      }
    }

    // Batch delete
    const handleBatchDelete = async (ids) => {
      try {
        await batchDelete(ids)
        ElMessage.success('Records deleted')
      } catch (error) {
        ElMessage.error('Batch delete failed: ' + error.message)
      }
    }

    return {
      collecting,
      collectionForm,
      collectionProgress,
      collectionData,
      handleStartCollection,
      handleDelete,
      handleBatchDelete,
      loadCollectionData
    }
  }
}
```

### API Configuration Flow

```javascript
import { useAPIConfig } from '@/composables/useAPIConfig'

export default {
  setup() {
    const {
      services,
      configs,
      testing,
      expandedServices,
      loadConfigs,
      saveConfig,
      testConnection,
      toggleServiceExpand,
      setupAutoSave
    } = useAPIConfig()

    // Initialize
    onMounted(async () => {
      await loadConfigs()
      setupAutoSave()
    })

    // Save configuration
    const handleSave = async (serviceId) => {
      try {
        await saveConfig(serviceId)
        ElMessage.success('Configuration saved')
      } catch (error) {
        ElMessage.error('Save failed: ' + error.message)
      }
    }

    // Test connection
    const handleTest = async (serviceId) => {
      try {
        const result = await testConnection(serviceId)
        if (result.success) {
          ElMessage.success('Connection successful')
        } else {
          ElMessage.error('Connection failed: ' + result.message)
        }
      } catch (error) {
        ElMessage.error('Test failed: ' + error.message)
      }
    }

    return {
      services,
      configs,
      testing,
      expandedServices,
      handleSave,
      handleTest,
      toggleServiceExpand
    }
  }
}
```

---

## Troubleshooting

### Collection Not Starting

1. Check if platforms are selected
2. Verify API configuration is complete
3. Check network connectivity
4. Review browser console for errors

### Data Not Loading

1. Check if filters are too restrictive
2. Verify pagination settings
3. Check cache status
4. Review API response

### Performance Issues

1. Enable virtual scrolling for large lists
2. Implement pagination
3. Use caching for API responses
4. Lazy load components

---

## References

- [Vue 3 Composition API](https://vuejs.org/guide/extras/composition-api-faq.html)
- [Element Plus Documentation](https://element-plus.org/)
- [JavaScript Async/Await](https://developer.mozilla.org/en-US/docs/Learn/JavaScript/Asynchronous/Promises)
- [REST API Best Practices](https://restfulapi.net/)

