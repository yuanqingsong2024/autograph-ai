# Auto-Save and Data Persistence Quick Reference

## Overview

The auto-save system provides automatic saving, preference persistence, form recovery, cross-tab sync, and retry mechanisms.

## Core Components

### 1. AutoSaveManager
Handles automatic saving with debounce and retry.

```javascript
import { AutoSaveManager } from '@/utils/auto-save-manager'

const manager = new AutoSaveManager({
  debounceDelay: 2000,      // 2 seconds
  maxRetries: 3,
  retryDelay: 1000,
  backoffMultiplier: 2
})

// Register auto-save
const autoSaveFn = manager.registerAutoSave(
  'config_key',
  async (data) => {
    // Save function
    await api.saveConfig(data)
  },
  {
    onSaveStart: () => console.log('Saving...'),
    onSaveSuccess: () => console.log('Saved!'),
    onSaveError: (error) => console.error('Save failed:', error)
  }
)

// Trigger auto-save (debounced)
autoSaveFn({ key: 'value' })

// Save immediately
await manager.saveNow('config_key', { key: 'value' })

// Get status
const status = manager.getSaveStatus('config_key')
// { isSaving: false, lastSaveSuccess: true, errorCount: 0 }
```

### 2. PreferencePersistenceManager
Persists user preferences to localStorage.

```javascript
import { PreferencePersistenceManager } from '@/utils/auto-save-manager'

const manager = new PreferencePersistenceManager()

// Set preference
manager.setPreference('theme', 'dark')

// Get preference
const theme = manager.getPreference('theme', 'light')

// Watch changes
const unwatch = manager.onPreferenceChange('theme', (newValue) => {
  console.log('Theme changed to:', newValue)
})

// Delete preference
manager.deletePreference('theme')

// Clear all
manager.clearAllPreferences()
```

### 3. FormDataRecoveryManager
Recovers form data on page reload.

```javascript
import { FormDataRecoveryManager } from '@/utils/auto-save-manager'

const manager = new FormDataRecoveryManager()

// Save form data
manager.saveFormData('form1', { name: 'John', email: 'john@example.com' })

// Recover form data
const data = manager.recoverFormData('form1')

// Check for unsaved data
if (manager.hasUnsavedData('form1')) {
  console.log('Form has unsaved data')
}

// Setup before-unload save
const cleanup = manager.setupBeforeUnloadSave('form1', () => {
  return formData.value
})

// Register recovery callback
manager.onFormRecovery('form1', (data) => {
  console.log('Form recovered:', data)
})
```

### 4. CrossTabSyncManager
Synchronizes data across browser tabs.

```javascript
import { CrossTabSyncManager } from '@/utils/auto-save-manager'

const manager = new CrossTabSyncManager()

// Listen for sync
const unsubscribe = manager.onSync('config', (value, source) => {
  console.log('Config updated from:', source)
  updateConfig(value)
})

// Broadcast update
manager.broadcastUpdate('config', { theme: 'dark' })

// Set custom conflict resolver
manager.setConflictResolver((local, remote) => {
  // Return the value to use
  return remote.timestamp > local.timestamp ? remote.value : local.value
})
```

## Composables

### useAutoSave
Central composable for all persistence features.

```javascript
import { useAutoSave } from '@/composables/useAutoSave'

const {
  registerAutoSave,
  saveNow,
  getSaveStatus,
  setPreference,
  getPreference,
  saveFormData,
  recoverFormData,
  broadcastCrossTabUpdate,
  onCrossTabSync
} = useAutoSave()

// Register auto-save
const autoSaveFn = registerAutoSave('key', saveFunction)

// Use preferences
setPreference('theme', 'dark')
const theme = getPreference('theme')

// Use form recovery
saveFormData('form1', data)
const recovered = recoverFormData('form1')

// Use cross-tab sync
broadcastCrossTabUpdate('key', value)
onCrossTabSync('key', (value) => {
  console.log('Updated from other tab:', value)
})
```

### useCollectionPreferences
Manage collection-specific preferences.

```javascript
import { useCollectionPreferences } from '@/composables/useCollectionPreferences'

const {
  preferences,
  savePreference,
  getPreferenceValue,
  getFormDefaults,
  saveFormPreferences,
  toggleUIPreference
} = useCollectionPreferences()

// Get form defaults
const defaults = getFormDefaults()
// {
//   platforms: ['weibo'],
//   count: 20,
//   mode: 'trending',
//   ...
// }

// Save form preferences
saveFormPreferences({
  platforms: ['weibo', 'douyin'],
  count: 50,
  ...
})

// Toggle UI preference
const expanded = toggleUIPreference('advancedOptionsExpanded')
```

### useFormRecovery
Manage form data recovery.

```javascript
import { useFormRecovery } from '@/composables/useFormRecovery'

const {
  setupFormRecovery,
  saveFormData,
  recoverFormData,
  hasUnsavedData,
  acceptRecovery,
  rejectRecovery
} = useFormRecovery()

// Setup form recovery
const cleanup = setupFormRecovery('form1', formDataRef, {
  autoSaveDelay: 1000,
  onRecovery: (data) => {
    console.log('Form recovered:', data)
  },
  onSave: (data) => {
    console.log('Form saved:', data)
  }
})

// Check recovery status
if (hasUnsavedData('form1')) {
  const data = recoverFormData('form1')
  // Show recovery dialog
}

// Accept or reject recovery
acceptRecovery('form1')  // Keep recovered data
rejectRecovery('form1')  // Discard recovered data
```

### useCrossTabSync
Synchronize state across tabs.

```javascript
import { useCrossTabSync } from '@/composables/useCrossTabSync'

const {
  syncStateObject,
  broadcastUpdate,
  onSync,
  setConflictResolver
} = useCrossTabSync()

// Sync a state object
const cleanup = syncStateObject('config', configRef, {
  debounceDelay: 500,
  excludeKeys: ['password'],
  includeKeys: ['theme', 'language']
})

// Listen for sync
onSync('config', (value) => {
  Object.assign(configRef.value, value)
})

// Custom conflict resolution
setConflictResolver((local, remote) => {
  return remote.timestamp > local.timestamp ? remote.value : local.value
})
```

### useSaveRetry
Manage save retry logic.

```javascript
import { useSaveRetry } from '@/composables/useSaveRetry'

const {
  registerSaveWithRetry,
  manualRetry,
  getRetryStatus,
  hasPendingRetries
} = useSaveRetry()

// Register save with retry
const saveWithRetry = registerSaveWithRetry(
  'config',
  async (data) => {
    await api.saveConfig(data)
  },
  {
    maxRetries: 3,
    initialDelay: 1000,
    backoffMultiplier: 2,
    onRetryStart: (count, delay) => {
      console.log(`Retry ${count} in ${delay}ms`)
    },
    onMaxRetriesReached: (error) => {
      console.error('Max retries reached:', error)
    }
  }
)

// Use the save function
await saveWithRetry(data)

// Manual retry
await manualRetry('config', data)

// Check status
const status = getRetryStatus('config')
if (hasPendingRetries()) {
  console.log('There are pending retries')
}
```

## Common Patterns

### Auto-Save with Debounce
```javascript
const { registerAutoSave } = useAutoSave()

const autoSaveFn = registerAutoSave(
  'api_config',
  async (data) => {
    await api.saveConfig(data)
  }
)

// In component
watch(() => config.value, (newValue) => {
  autoSaveFn(newValue)
}, { deep: true })
```

### Form Recovery with Confirmation
```javascript
const { setupFormRecovery, recoverFormData, acceptRecovery, rejectRecovery } = useFormRecovery()

onMounted(() => {
  setupFormRecovery('form1', formDataRef, {
    onRecovery: (data) => {
      ElMessageBox.confirm(
        'Unsaved form data found. Recover?',
        'Warning',
        {
          confirmButtonText: 'Recover',
          cancelButtonText: 'Discard'
        }
      ).then(() => {
        acceptRecovery('form1')
      }).catch(() => {
        rejectRecovery('form1')
      })
    }
  })
})
```

### Cross-Tab Config Sync
```javascript
const { syncStateObject } = useCrossTabSync()

onMounted(() => {
  syncStateObject('api_config', configRef, {
    debounceDelay: 500,
    excludeKeys: ['api_key', 'api_secret']
  })
})
```

## Best Practices

1. **Use debounce for frequent changes**: Prevents excessive saves
2. **Handle errors gracefully**: Implement error callbacks
3. **Clean up on unmount**: Call cleanup functions
4. **Test recovery scenarios**: Verify data recovery works
5. **Monitor retry attempts**: Log retry events
6. **Use meaningful keys**: Make keys descriptive
7. **Validate recovered data**: Check data integrity
8. **Set appropriate timeouts**: Balance responsiveness and performance

## Troubleshooting

### Data not persisting
- Check localStorage is enabled
- Verify prefix doesn't conflict
- Check browser storage quota

### Cross-tab sync not working
- Verify BroadcastChannel support
- Check localStorage events are firing
- Ensure same origin policy

### Retry not working
- Check network connectivity
- Verify save function is async
- Check max retries limit

### Form recovery not triggering
- Verify beforeunload listener is set
- Check form data is being saved
- Verify localStorage has data

## Performance Tips

1. Use debounce delays appropriately (2-5 seconds)
2. Exclude sensitive data from sync
3. Limit retry attempts (3-5 max)
4. Use exponential backoff for retries
5. Monitor localStorage size
6. Clean up old data periodically
