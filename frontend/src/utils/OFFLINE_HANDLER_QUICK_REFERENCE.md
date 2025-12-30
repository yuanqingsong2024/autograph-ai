# Offline Handler Quick Reference

## Overview

The Offline Handler provides automatic operation queuing and retry when network connectivity is lost.

## Basic Usage

### 1. Using the Composable in Components

```javascript
import { useOfflineHandler } from '@/utils/offline-handler'

export default {
  setup() {
    const {
      isOffline,
      isOnline,
      queueSize,
      hasQueuedOperations,
      queueOperation,
      retryQueuedOperations,
      clearQueue
    } = useOfflineHandler()

    return {
      isOffline,
      isOnline,
      queueSize,
      hasQueuedOperations,
      queueOperation,
      retryQueuedOperations,
      clearQueue
    }
  }
}
```

### 2. Queueing an Operation

```javascript
const operationId = queueOperation({
  type: OperationType.API_CALL,
  name: 'Save User Profile',
  fn: async () => {
    return await api.user.updateProfile(userData)
  },
  args: [],
  maxRetries: 3
})

if (operationId) {
  console.log('Operation queued:', operationId)
}
```

### 3. Handling Offline State

```javascript
if (isOffline.value) {
  // Show offline indicator
  // Queue operations instead of executing
  queueOperation({
    type: OperationType.DATA_SAVE,
    name: 'Save Data',
    fn: async () => saveData(),
    args: []
  })
} else {
  // Execute immediately
  await saveData()
}
```

### 4. Listening to Offline Events

```javascript
import { offlineHandler } from '@/utils/offline-handler'

// Listen to offline event
offlineHandler.on('offline', (data) => {
  console.log('Went offline at:', data.timestamp)
  console.log('Queue size:', data.queueSize)
})

// Listen to online event
offlineHandler.on('online', (data) => {
  console.log('Back online after:', data.offlineDuration, 'ms')
  console.log('Retrying', data.queueSize, 'operations')
})
```

## Operation Types

```javascript
import { OperationType } from '@/utils/offline-handler'

// Available types:
OperationType.API_CALL           // Generic API call
OperationType.DATA_SAVE          // Data persistence
OperationType.CONFIG_UPDATE      // Configuration update
OperationType.COLLECTION_START   // Data collection
```

## Operation Status

```javascript
import { OperationStatus } from '@/utils/offline-handler'

// Available statuses:
OperationStatus.PENDING          // Waiting to execute
OperationStatus.RETRYING         // Currently retrying
OperationStatus.SUCCESS          // Successfully completed
OperationStatus.FAILED           // Failed after max retries
OperationStatus.CANCELLED        // Manually cancelled
```

## Advanced Usage

### 1. Get Offline Statistics

```javascript
const stats = offlineHandler.getStats()
console.log(stats)
// {
//   totalQueued: 5,
//   totalSucceeded: 2,
//   totalFailed: 1,
//   totalRetried: 3,
//   queueSize: 2,
//   isOffline: true,
//   offlineDuration: 45000
// }
```

### 2. Filter Queued Operations

```javascript
const pendingOps = offlineHandler.getQueuedOperations({
  status: OperationStatus.PENDING
})

const apiCalls = offlineHandler.getQueuedOperations({
  type: OperationType.API_CALL
})
```

### 3. Cancel Specific Operation

```javascript
offlineHandler.cancelOperation(operationId)
```

### 4. Clear All Queued Operations

```javascript
offlineHandler.clearQueue()
```

### 5. Manually Retry Operations

```javascript
await offlineHandler.retryQueuedOperations()
```

## Integration with useDataCollection

The `useDataCollection` composable automatically handles offline operations:

```javascript
import { useDataCollection } from '@/composables/useDataCollection'

const {
  startCollection,
  deleteData,
  batchDelete
} = useDataCollection()

// These methods automatically queue operations when offline
await startCollection()  // Queued if offline
await deleteData(row)    // Queued if offline
await batchDelete(ids)   // Queued if offline
```

## Integration with useOfflineErrorHandling

For combined offline and error handling:

```javascript
import { useOfflineErrorHandling } from '@/composables/useOfflineErrorHandling'

const {
  isOffline,
  systemStatus,
  handleApiErrorWithOfflineSupport,
  checkNetworkStatus
} = useOfflineErrorHandling()

// Handle API errors with offline support
try {
  await api.call()
} catch (error) {
  handleApiErrorWithOfflineSupport(error, {
    context: 'API Call',
    queueIfOffline: true,
    operation: {
      type: OperationType.API_CALL,
      name: 'My Operation',
      fn: async () => api.call(),
      args: []
    }
  })
}

// Check network status
const status = checkNetworkStatus()
console.log(status.isOnline)
console.log(status.queueSize)
```

## Configuration

Customize offline handler behavior:

```javascript
import { OfflineHandler } from '@/utils/offline-handler'

const customHandler = new OfflineHandler({
  maxQueueSize: 100,        // Increase queue size
  autoRetry: true,          // Enable auto-retry
  maxRetries: 5,            // More retry attempts
  retryDelay: 1000,         // Faster initial retry
  maxRetryDelay: 60000      // Longer max delay
})
```

## Best Practices

### 1. Always Check Network Status Before Critical Operations

```javascript
if (!navigator.onLine) {
  // Queue or show warning
  queueOperation(...)
} else {
  // Execute immediately
  await executeOperation()
}
```

### 2. Provide User Feedback

```javascript
const operationId = queueOperation({...})
if (operationId) {
  ElMessage.info('Operation queued. Will retry when online.')
}
```

### 3. Handle Queue Overflow

```javascript
const operationId = queueOperation({...})
if (!operationId) {
  ElMessage.error('Queue is full. Please try again later.')
}
```

### 4. Clean Up Event Listeners

```javascript
onMounted(() => {
  offlineHandler.on('offline', handleOffline)
  offlineHandler.on('online', handleOnline)
})

onUnmounted(() => {
  offlineHandler.off('offline', handleOffline)
  offlineHandler.off('online', handleOnline)
})
```

### 5. Monitor Statistics

```javascript
const stats = offlineHandler.getStats()
if (stats.totalFailed > 0) {
  console.warn('Some operations failed:', stats.totalFailed)
}
```

## Troubleshooting

### Operations Not Retrying

1. Check if `autoRetry` is enabled
2. Verify network connection is actually restored
3. Check browser console for errors
4. Verify operation function doesn't have syntax errors

### Queue Growing Too Large

1. Increase `maxQueueSize` if needed
2. Check if operations are completing successfully
3. Monitor `totalFailed` statistics
4. Consider clearing failed operations

### Offline Indicator Not Showing

1. Verify `OfflineIndicator.vue` is mounted in your layout
2. Check if `isOffline` is true
3. Verify CSS is loaded correctly
4. Check browser console for errors

## Examples

### Example 1: Save Form Data Offline

```javascript
const saveFormData = async () => {
  const operationId = queueOperation({
    type: OperationType.DATA_SAVE,
    name: 'Save Form Data',
    fn: async () => {
      return await api.form.save(formData.value)
    },
    args: [],
    maxRetries: 3
  })

  if (operationId) {
    ElMessage.success('Form data will be saved when online')
  }
}
```

### Example 2: Batch Delete with Offline Support

```javascript
const handleBatchDelete = async (ids) => {
  if (isOffline.value) {
    queueOperation({
      type: OperationType.API_CALL,
      name: `Delete ${ids.length} items`,
      fn: async () => {
        return await api.items.batchDelete(ids)
      },
      args: [],
      maxRetries: 3
    })
    ElMessage.info('Delete operation queued')
  } else {
    await api.items.batchDelete(ids)
    ElMessage.success('Items deleted')
  }
}
```

### Example 3: Monitor Offline Status

```javascript
const { isOffline, offlineStats } = useOfflineHandler()

watch(isOffline, (newValue) => {
  if (newValue) {
    console.log('Went offline')
    showOfflineNotification()
  } else {
    console.log('Back online')
    console.log('Queued operations:', offlineStats.value.queueSize)
  }
})
```

## API Reference

### OfflineHandler Class

#### Properties
- `isOffline: Ref<boolean>` - Current offline state
- `offlineStartTime: Ref<number|null>` - When offline started
- `offlineDuration: Ref<number>` - How long offline
- `operationQueue: Ref<Array>` - Queued operations
- `stats: Ref<Object>` - Statistics

#### Methods
- `queueOperation(operation): string|null` - Queue operation
- `executeOperation(operationId): Promise<void>` - Execute operation
- `retryQueuedOperations(): Promise<void>` - Retry all pending
- `cancelOperation(operationId): void` - Cancel operation
- `clearQueue(): void` - Clear all operations
- `getQueuedOperations(filters): Array` - Get filtered operations
- `getStats(): Object` - Get statistics
- `resetStats(): void` - Reset statistics
- `on(event, callback): void` - Listen to event
- `off(event, callback): void` - Remove listener
- `emit(event, data): void` - Emit event

### useOfflineHandler Composable

Returns all OfflineHandler methods and properties as reactive refs/functions.

### useOfflineErrorHandling Composable

Additional methods for error handling integration:
- `handleApiErrorWithOfflineSupport(error, options): Object`
- `checkNetworkStatus(): Object`
- `getOfflineStats(): Object`

## Support

For issues or questions, refer to:
- `frontend/src/utils/offline-handler.js` - Implementation
- `frontend/src/components/OfflineIndicator.vue` - UI Component
- `frontend/src/utils/__tests__/offline-handler.test.js` - Tests
