# Composables Guide

This document provides comprehensive documentation for all composables used in the data collection module.

## Table of Contents

1. [useDataCollection](#usedatacollection)
2. [useAPIConfig](#useapiconfig)
3. [useAutoSave](#useautosave)
4. [useCrossTabSync](#usecrosstabsync)
5. [useFormRecovery](#useformrecovery)
6. [useSaveRetry](#usesaveretry)
7. [useOfflineErrorHandling](#useofflineerrorhandling)

## useDataCollection

Manages the complete lifecycle of data collection, including form management, collection execution, progress tracking, and data management.

### State

- `collecting` (Ref<boolean>) - Whether collection is in progress
- `loading` (Ref<boolean>) - Whether data list is loading
- `collectingUrl` (Ref<boolean>) - Whether URL collection is in progress
- `error` (Ref<Error|null>) - Last error that occurred
- `collectionForm` (Ref<Object>) - Collection form data
- `collectionProgress` (Ref<Object>) - Collection progress information
- `collectionMetadata` (Ref<Object>) - Collection metadata (start time, duration, etc.)
- `platformProgress` (Ref<Array>) - Per-platform progress tracking
- `filters` (Ref<Object>) - Filter conditions
- `pagination` (Ref<Object>) - Pagination information
- `collectionData` (Ref<Array>) - Collection data list
- `selectedData` (Ref<Array>) - Selected data IDs

### Methods

#### startCollection()
Starts data collection based on form configuration. Supports offline queue.

```javascript
const { startCollection } = useDataCollection()

try {
  await startCollection()
} catch (error) {
  console.error('Collection failed:', error)
}
```

#### stopCollection()
Stops the current collection immediately.

```javascript
const { stopCollection } = useDataCollection()

stopCollection()
```

#### loadCollectionData()
Loads collection data list based on filters and pagination. Supports caching.

```javascript
const { loadCollectionData } = useDataCollection()

await loadCollectionData()
```

#### deleteData(row)
Deletes a single data item.

```javascript
const { deleteData } = useDataCollection()

await deleteData(row)
```

#### batchDelete(ids)
Batch deletes multiple data items.

```javascript
const { batchDelete } = useDataCollection()

await batchDelete([1, 2, 3])
```

#### collectFromUrl(urls)
Collects content from custom URLs using Jina Reader.

```javascript
const { collectFromUrl } = useDataCollection()

await collectFromUrl(['https://example.com/article1', 'https://example.com/article2'])
```

### Usage Example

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
      deleteData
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
      deleteData
    }
  }
}
```

## useAPIConfig

Manages API service configuration, testing, and auto-save functionality.

### State

- `services` (Ref<Array>) - List of available services
- `configs` (Reactive<Object>) - Configuration data for each service
- `testing` (Reactive<Object>) - Testing state for each service
- `expandedServices` (Reactive<Object>) - Expanded state (accordion mode)
- `saving` (Ref<boolean>) - Save state
- `configuredServicesCount` (Computed<number>) - Number of configured services
- `autoSaveStatus` (Reactive<Object>) - Auto-save status for each service

### Methods

#### loadConfigs()
Loads all API configurations from the server.

```javascript
const { loadConfigs } = useAPIConfig()

await loadConfigs()
```

#### saveConfig(serviceId)
Saves configuration for a specific service.

```javascript
const { saveConfig } = useAPIConfig()

await saveConfig('juhe')
```

#### saveAllConfigs()
Saves all configured services.

```javascript
const { saveAllConfigs } = useAPIConfig()

await saveAllConfigs()
```

#### testConnection(serviceId)
Tests API connection for a specific service.

```javascript
const { testConnection } = useAPIConfig()

const result = await testConnection('juhe')
if (result.success) {
  console.log('Connection successful')
}
```

#### toggleServiceExpand(serviceId)
Toggles service expansion (accordion mode).

```javascript
const { toggleServiceExpand } = useAPIConfig()

toggleServiceExpand('juhe')
```

#### isServiceConfigured(serviceId)
Checks if a service is configured.

```javascript
const { isServiceConfigured } = useAPIConfig()

if (isServiceConfigured('juhe')) {
  console.log('Juhe is configured')
}
```

#### setupAutoSave()
Sets up auto-save for all services.

```javascript
const { setupAutoSave } = useAPIConfig()

setupAutoSave()
```

### Usage Example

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

    onMounted(async () => {
      await loadConfigs()
      setupAutoSave()
    })

    const handleSave = async (serviceId) => {
      await saveConfig(serviceId)
    }

    const handleTest = async (serviceId) => {
      const result = await testConnection(serviceId)
      if (result.success) {
        console.log('Test passed')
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

## useAutoSave

Manages automatic saving of form data with debouncing and cross-tab synchronization.

### Methods

#### registerAutoSave(key, saveFn, options)
Registers an auto-save handler for a specific key.

```javascript
const { registerAutoSave } = useAutoSave()

const trigger = registerAutoSave(
  'form_data',
  async (data) => {
    await api.save(data)
  },
  {
    debounceDelay: 2000,
    onSaveStart: () => console.log('Saving...'),
    onSaveSuccess: () => console.log('Saved'),
    onSaveError: (error) => console.error('Save failed:', error)
  }
)
```

#### saveNow()
Saves immediately without waiting for debounce.

```javascript
const { saveNow } = useAutoSave()

await saveNow()
```

#### getSaveStatus(key)
Gets the save status for a specific key.

```javascript
const { getSaveStatus } = useAutoSave()

const status = getSaveStatus('form_data')
console.log(status.isSaving, status.error)
```

#### onCrossTabSync(key, callback)
Listens for cross-tab synchronization events.

```javascript
const { onCrossTabSync } = useAutoSave()

onCrossTabSync('form_data', (value, source) => {
  console.log('Data updated from another tab:', value)
})
```

## useFormRecovery

Recovers unsaved form data from browser storage.

### Methods

#### saveFormData(key, data)
Saves form data to browser storage.

```javascript
const { saveFormData } = useFormRecovery()

saveFormData('collection_form', formData)
```

#### recoverFormData(key)
Recovers form data from browser storage.

```javascript
const { recoverFormData } = useFormRecovery()

const formData = recoverFormData('collection_form')
```

#### clearFormData(key)
Clears saved form data.

```javascript
const { clearFormData } = useFormRecovery()

clearFormData('collection_form')
```

## useCrossTabSync

Synchronizes data across multiple browser tabs.

### Methods

#### broadcastUpdate(key, value)
Broadcasts an update to other tabs.

```javascript
const { broadcastUpdate } = useCrossTabSync()

broadcastUpdate('api_config', newConfig)
```

#### onUpdate(key, callback)
Listens for updates from other tabs.

```javascript
const { onUpdate } = useCrossTabSync()

onUpdate('api_config', (value, source) => {
  console.log('Config updated from another tab:', value)
})
```

## useSaveRetry

Implements retry logic for failed save operations.

### Methods

#### retryWithBackoff(fn, maxRetries, baseDelay)
Retries a function with exponential backoff.

```javascript
const { retryWithBackoff } = useSaveRetry()

const result = await retryWithBackoff(
  () => api.save(data),
  3,
  1000
)
```

## useOfflineErrorHandling

Handles errors and operations when offline.

### Methods

#### queueOperation(operation)
Queues an operation to be executed when online.

```javascript
const { queueOperation } = useOfflineErrorHandling()

const operationId = queueOperation({
  type: 'API_CALL',
  name: 'Save data',
  fn: async () => {
    await api.save(data)
  },
  maxRetries: 3
})
```

#### getQueuedOperations()
Gets all queued operations.

```javascript
const { getQueuedOperations } = useOfflineErrorHandling()

const operations = getQueuedOperations()
```

## Best Practices

1. **Always use composables for shared logic** - Don't duplicate logic across components
2. **Handle errors properly** - Always wrap async operations in try-catch
3. **Use auto-save for forms** - Prevent data loss with automatic saving
4. **Monitor loading states** - Show loading indicators while data is being fetched
5. **Implement offline support** - Queue operations when offline
6. **Clean up on unmount** - Remove listeners and cancel pending requests
7. **Use computed properties** - For derived state like `configuredServicesCount`
8. **Document your composables** - Add JSDoc comments for all functions

## Performance Tips

1. **Use debouncing for frequent updates** - Avoid excessive API calls
2. **Implement caching** - Cache frequently accessed data
3. **Use lazy loading** - Load components only when needed
4. **Optimize re-renders** - Use `ref` and `reactive` appropriately
5. **Monitor memory usage** - Clean up large data structures
6. **Use virtual scrolling** - For large lists
7. **Implement pagination** - Load data in chunks

## Testing

When testing composables:

1. Mock API calls
2. Test state changes
3. Test error handling
4. Test async operations
5. Test cleanup on unmount
6. Test cross-tab communication
7. Test offline scenarios

Example:

```javascript
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { useDataCollection } from '@/composables/useDataCollection'

describe('useDataCollection', () => {
  it('should start collection', async () => {
    const { startCollection, collecting } = useDataCollection()
    
    expect(collecting.value).toBe(false)
    
    // Mock API call
    vi.mock('@/api', () => ({
      dataCollection: {
        collect: vi.fn().mockResolvedValue({ data: { collected_count: 10 } })
      }
    }))
    
    await startCollection()
    
    expect(collecting.value).toBe(false) // Should be false after completion
  })
})
```
