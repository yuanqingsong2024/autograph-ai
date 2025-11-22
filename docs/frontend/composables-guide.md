# Composable 使用指南

## 概述

Composable（组合式函数）是Vue 3 Composition API的核心概念，用于封装和复用有状态的逻辑。本指南详细说明如何创建、使用和测试Composable。

## 什么是Composable？

Composable是一个使用Vue Composition API的函数，用于封装可复用的状态逻辑。它可以：

- 管理响应式状态
- 处理副作用（API调用、事件监听等）
- 组合其他Composable
- 在多个组件间共享逻辑

## 命名规范

Composable函数必须遵循以下命名规范：

```javascript
// ✅ 正确：使用 "use" 前缀 + 驼峰命名
useUser
useDataCollection
useAIGeneration
useFormValidation

// ❌ 错误：没有 "use" 前缀
dataCollection
aiGeneration
formValidation
```

## 基本结构

### 标准Composable模板

```javascript
/**
 * useFeature - 功能描述
 * 
 * @param {Object} options - 配置选项
 * @returns {Object} 返回的状态和方法
 * 
 * @example
 * const { data, loading, load } = useFeature()
 */
export function useFeature(options = {}) {
  // 1. 响应式状态
  const data = ref(null)
  const loading = ref(false)
  const error = ref(null)
  
  // 2. 计算属性
  const hasData = computed(() => data.value !== null)
  
  // 3. 方法
  const load = async () => {
    try {
      loading.value = true
      error.value = null
      // 执行逻辑
      data.value = await fetchData()
    } catch (err) {
      error.value = err
      throw err
    } finally {
      loading.value = false
    }
  }
  
  // 4. 生命周期（如果需要）
  onMounted(() => {
    if (options.autoLoad) {
      load()
    }
  })
  
  // 5. 清理（如果需要）
  onBeforeUnmount(() => {
    // 清理定时器、取消订阅等
  })
  
  // 6. 返回公共API
  return {
    // 状态（考虑使用readonly保护）
    data: readonly(data),
    loading: readonly(loading),
    error: readonly(error),
    
    // 计算属性
    hasData,
    
    // 方法
    load
  }
}
```

## 常见模式

### 模式1: 数据获取

```javascript
import { ref, readonly } from 'vue'
import axios from 'axios'

/**
 * useDataFetch - 通用数据获取
 */
export function useDataFetch(url, options = {}) {
  const data = ref(null)
  const loading = ref(false)
  const error = ref(null)
  
  const fetch = async () => {
    try {
      loading.value = true
      error.value = null
      const response = await axios.get(url, options)
      data.value = response.data
    } catch (err) {
      error.value = err
      console.error('Fetch error:', err)
    } finally {
      loading.value = false
    }
  }
  
  const refresh = () => fetch()
  
  return {
    data: readonly(data),
    loading: readonly(loading),
    error: readonly(error),
    fetch,
    refresh
  }
}

// 使用
const { data, loading, fetch } = useDataFetch('/api/users')
await fetch()
```

### 模式2: 表单管理

```javascript
import { reactive, computed } from 'vue'

/**
 * useForm - 表单管理
 */
export function useForm(initialValues = {}, validationRules = {}) {
  const form = reactive({ ...initialValues })
  const errors = reactive({})
  const touched = reactive({})
  
  const validate = (field) => {
    const rule = validationRules[field]
    if (!rule) return true
    
    const value = form[field]
    const error = rule(value)
    
    if (error) {
      errors[field] = error
      return false
    } else {
      delete errors[field]
      return true
    }
  }
  
  const validateAll = () => {
    let isValid = true
    for (const field in validationRules) {
      if (!validate(field)) {
        isValid = false
      }
    }
    return isValid
  }
  
  const touch = (field) => {
    touched[field] = true
  }
  
  const reset = () => {
    Object.assign(form, initialValues)
    Object.keys(errors).forEach(key => delete errors[key])
    Object.keys(touched).forEach(key => delete touched[key])
  }
  
  const isValid = computed(() => Object.keys(errors).length === 0)
  
  return {
    form,
    errors: readonly(errors),
    touched: readonly(touched),
    isValid,
    validate,
    validateAll,
    touch,
    reset
  }
}

// 使用
const { form, errors, isValid, validateAll, reset } = useForm(
  { username: '', email: '' },
  {
    username: (value) => !value ? '用户名不能为空' : null,
    email: (value) => !value.includes('@') ? '邮箱格式不正确' : null
  }
)
```

### 模式3: 事件监听

```javascript
import { onMounted, onBeforeUnmount } from 'vue'

/**
 * useEventListener - 事件监听
 */
export function useEventListener(target, event, handler) {
  onMounted(() => {
    target.addEventListener(event, handler)
  })
  
  onBeforeUnmount(() => {
    target.removeEventListener(event, handler)
  })
}

// 使用
const handleResize = () => {
  console.log('Window resized')
}

useEventListener(window, 'resize', handleResize)
```

### 模式4: 本地存储

```javascript
import { ref, watch } from 'vue'

/**
 * useLocalStorage - 本地存储
 */
export function useLocalStorage(key, defaultValue) {
  const data = ref(defaultValue)
  
  // 从localStorage读取
  const stored = localStorage.getItem(key)
  if (stored) {
    try {
      data.value = JSON.parse(stored)
    } catch (err) {
      console.error('Parse localStorage error:', err)
    }
  }
  
  // 监听变化并保存
  watch(
    data,
    (newValue) => {
      localStorage.setItem(key, JSON.stringify(newValue))
    },
    { deep: true }
  )
  
  return data
}

// 使用
const theme = useLocalStorage('theme', 'light')
theme.value = 'dark' // 自动保存到localStorage
```

### 模式5: 异步状态管理

```javascript
import { ref, readonly } from 'vue'

/**
 * useAsync - 异步操作管理
 */
export function useAsync(asyncFunction) {
  const data = ref(null)
  const loading = ref(false)
  const error = ref(null)
  
  const execute = async (...args) => {
    try {
      loading.value = true
      error.value = null
      data.value = await asyncFunction(...args)
      return data.value
    } catch (err) {
      error.value = err
      throw err
    } finally {
      loading.value = false
    }
  }
  
  return {
    data: readonly(data),
    loading: readonly(loading),
    error: readonly(error),
    execute
  }
}

// 使用
const { data, loading, error, execute } = useAsync(
  async (userId) => {
    const response = await axios.get(`/api/users/${userId}`)
    return response.data
  }
)

await execute(123)
```

### 模式6: 定时器

```javascript
import { ref, onBeforeUnmount } from 'vue'

/**
 * useInterval - 定时器
 */
export function useInterval(callback, delay) {
  const isActive = ref(false)
  let timerId = null
  
  const start = () => {
    if (isActive.value) return
    isActive.value = true
    timerId = setInterval(callback, delay)
  }
  
  const stop = () => {
    if (!isActive.value) return
    isActive.value = false
    if (timerId) {
      clearInterval(timerId)
      timerId = null
    }
  }
  
  const restart = () => {
    stop()
    start()
  }
  
  onBeforeUnmount(() => {
    stop()
  })
  
  return {
    isActive: readonly(isActive),
    start,
    stop,
    restart
  }
}

// 使用
const { isActive, start, stop } = useInterval(() => {
  console.log('Tick')
}, 1000)

start() // 开始定时器
stop()  // 停止定时器
```

## 组合Composable

Composable可以组合使用，构建更复杂的功能：

```javascript
import { useDataFetch } from './useDataFetch'
import { useLocalStorage } from './useLocalStorage'

/**
 * useUserProfile - 用户资料管理
 * 组合了数据获取和本地缓存
 */
export function useUserProfile(userId) {
  // 使用其他Composable
  const cache = useLocalStorage(`user-${userId}`, null)
  const { data, loading, error, fetch } = useDataFetch(`/api/users/${userId}`)
  
  const loadProfile = async () => {
    // 先尝试从缓存读取
    if (cache.value) {
      data.value = cache.value
    }
    
    // 然后从服务器获取最新数据
    await fetch()
    
    // 更新缓存
    if (data.value) {
      cache.value = data.value
    }
  }
  
  return {
    profile: data,
    loading,
    error,
    loadProfile
  }
}
```

## 项目中的Composable

### useDataCollection

数据采集逻辑管理。

**位置:** `frontend/src/composables/useDataCollection.js`

**功能:**
- 管理采集表单状态
- 执行采集任务
- 跟踪采集进度
- 管理采集历史

**使用示例:**
```javascript
import { useDataCollection } from '@/composables/useDataCollection'

const {
  collectionForm,
  collecting,
  progress,
  history,
  startCollection,
  stopCollection,
  loadHistory
} = useDataCollection()

// 配置采集参数
collectionForm.value.platforms = ['weibo', 'zhihu']
collectionForm.value.keywords = '人工智能'
collectionForm.value.count = 50

// 开始采集
await startCollection()

// 停止采集
stopCollection()

// 加载历史
await loadHistory()
```

### useAIGeneration

AI内容生成逻辑管理。

**位置:** `frontend/src/composables/useAIGeneration.js`

**功能:**
- 管理生成表单状态
- 执行AI生成
- 管理生成结果
- 管理生成历史

**使用示例:**
```javascript
import { useAIGeneration } from '@/composables/useAIGeneration'

const {
  generateForm,
  generating,
  result,
  history,
  generate,
  regenerate,
  saveResult
} = useAIGeneration()

// 配置生成参数
generateForm.value.model = 'gpt-4'
generateForm.value.prompt = '生成一篇文章'
generateForm.value.temperature = 0.7

// 生成内容
await generate()

// 保存结果
await saveResult()

// 重新生成
await regenerate()
```

### usePublishing

内容发布逻辑管理。

**位置:** `frontend/src/composables/usePublishing.js`

**功能:**
- 管理发布表单状态
- 执行内容发布
- 草稿保存
- 管理发布历史

**使用示例:**
```javascript
import { usePublishing } from '@/composables/usePublishing'

const {
  publishForm,
  publishing,
  history,
  publish,
  saveDraft,
  loadHistory
} = usePublishing()

// 配置发布内容
publishForm.value.platforms = ['weibo', 'zhihu']
publishForm.value.title = '文章标题'
publishForm.value.content = '文章内容'

// 保存草稿
await saveDraft()

// 发布内容
await publish()

// 加载历史
await loadHistory()
```

### useSettingsData

设置数据管理。

**位置:** `frontend/src/views/Settings/composables/useSettingsData.js`

**功能:**
- 加载和管理AI模型配置
- 加载和管理平台配置
- 加载和管理系统配置

**使用示例:**
```javascript
import { useSettingsData } from '@/views/Settings/composables/useSettingsData'

const {
  loading,
  aiModels,
  platforms,
  loadAIModels,
  updateAIModel,
  deleteAIModel
} = useSettingsData()

// 加载AI模型
await loadAIModels()

// 更新模型
await updateAIModel({
  id: 1,
  name: 'GPT-4',
  apiKey: 'sk-xxx'
})

// 删除模型
await deleteAIModel(1)
```

### useDashboardData

仪表板数据管理。

**位置:** `frontend/src/views/Dashboard/composables/useDashboardData.js`

**功能:**
- 加载统计数据
- 加载图表数据
- 加载最近活动
- 刷新所有数据

**使用示例:**
```javascript
import { useDashboardData } from '@/views/Dashboard/composables/useDashboardData'

const {
  loading,
  stats,
  chartData,
  recentActivity,
  refresh
} = useDashboardData()

// 刷新所有数据
await refresh()
```

## 测试Composable

### 基本测试

```javascript
import { describe, it, expect } from 'vitest'
import { useCounter } from '@/composables/useCounter'

describe('useCounter', () => {
  it('should initialize with default value', () => {
    const { count } = useCounter()
    expect(count.value).toBe(0)
  })
  
  it('should increment count', () => {
    const { count, increment } = useCounter()
    increment()
    expect(count.value).toBe(1)
  })
  
  it('should decrement count', () => {
    const { count, decrement } = useCounter(5)
    decrement()
    expect(count.value).toBe(4)
  })
})
```

### 测试异步Composable

```javascript
import { describe, it, expect, vi } from 'vitest'
import { useDataFetch } from '@/composables/useDataFetch'
import axios from 'axios'

// Mock axios
vi.mock('axios')

describe('useDataFetch', () => {
  it('should fetch data successfully', async () => {
    const mockData = { id: 1, name: 'Test' }
    axios.get.mockResolvedValue({ data: mockData })
    
    const { data, loading, fetch } = useDataFetch('/api/test')
    
    expect(loading.value).toBe(false)
    
    await fetch()
    
    expect(data.value).toEqual(mockData)
    expect(loading.value).toBe(false)
  })
  
  it('should handle fetch error', async () => {
    const mockError = new Error('Network error')
    axios.get.mockRejectedValue(mockError)
    
    const { error, fetch } = useDataFetch('/api/test')
    
    await fetch()
    
    expect(error.value).toBe(mockError)
  })
})
```

### 测试生命周期

```javascript
import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { useInterval } from '@/composables/useInterval'

describe('useInterval', () => {
  it('should call callback at interval', async () => {
    vi.useFakeTimers()
    
    const callback = vi.fn()
    const { start } = useInterval(callback, 1000)
    
    start()
    
    vi.advanceTimersByTime(3000)
    
    expect(callback).toHaveBeenCalledTimes(3)
    
    vi.useRealTimers()
  })
})
```

## 最佳实践

### 1. 保持单一职责

```javascript
// ❌ 不好：一个Composable做太多事情
export function useEverything() {
  // 用户管理
  // 数据采集
  // AI生成
  // 内容发布
  // ...
}

// ✅ 好：每个Composable只负责一件事
export function useUser() { /* 用户管理 */ }
export function useDataCollection() { /* 数据采集 */ }
export function useAIGeneration() { /* AI生成 */ }
```

### 2. 使用readonly保护状态

```javascript
// ✅ 推荐：使用readonly防止外部直接修改
export function useCounter() {
  const count = ref(0)
  
  const increment = () => count.value++
  
  return {
    count: readonly(count), // 只读
    increment
  }
}
```

### 3. 提供清晰的API

```javascript
// ✅ 推荐：返回对象，便于解构和选择性使用
export function useFeature() {
  return {
    // 状态
    data,
    loading,
    error,
    
    // 计算属性
    hasData,
    
    // 方法
    load,
    refresh,
    reset
  }
}

// 使用时可以选择性解构
const { data, load } = useFeature()
```

### 4. 处理清理逻辑

```javascript
// ✅ 推荐：在onBeforeUnmount中清理资源
export function useWebSocket(url) {
  let ws = null
  
  const connect = () => {
    ws = new WebSocket(url)
  }
  
  onBeforeUnmount(() => {
    if (ws) {
      ws.close()
      ws = null
    }
  })
  
  return { connect }
}
```

### 5. 提供配置选项

```javascript
// ✅ 推荐：通过参数提供配置选项
export function useDataFetch(url, options = {}) {
  const {
    immediate = false,
    onSuccess = null,
    onError = null
  } = options
  
  // ...
  
  if (immediate) {
    onMounted(() => fetch())
  }
  
  return { /* ... */ }
}
```

### 6. 添加完整的文档

```javascript
/**
 * useFeature - 功能描述
 * 
 * @param {string} param1 - 参数1说明
 * @param {Object} options - 配置选项
 * @param {boolean} options.autoLoad - 是否自动加载
 * @returns {Object} 返回值说明
 * @returns {Ref<any>} data - 数据
 * @returns {Ref<boolean>} loading - 加载状态
 * @returns {Function} load - 加载方法
 * 
 * @example
 * const { data, loading, load } = useFeature('param', {
 *   autoLoad: true
 * })
 */
export function useFeature(param1, options = {}) {
  // ...
}
```

## 常见问题

### Q: Composable和工具函数有什么区别？

**A:** 
- **Composable**: 使用Vue的响应式API（ref、reactive、computed等），管理有状态的逻辑
- **工具函数**: 纯函数，不依赖Vue，处理无状态的逻辑

```javascript
// Composable - 有状态
export function useCounter() {
  const count = ref(0)
  const increment = () => count.value++
  return { count, increment }
}

// 工具函数 - 无状态
export function formatDate(date) {
  return date.toLocaleDateString()
}
```

### Q: 何时应该创建Composable？

**A:** 当满足以下条件时：
- 逻辑需要在多个组件间复用
- 逻辑涉及响应式状态
- 逻辑较复杂，需要独立测试
- 逻辑涉及生命周期钩子

### Q: Composable可以在Composable中使用吗？

**A:** 可以！这是组合的核心思想：

```javascript
export function useUserProfile() {
  const { data: user } = useDataFetch('/api/user')
  const theme = useLocalStorage('theme', 'light')
  
  return { user, theme }
}
```

### Q: 如何在Composable中访问组件实例？

**A:** 通常不需要访问组件实例。如果确实需要，可以使用`getCurrentInstance()`，但这不是推荐做法：

```javascript
import { getCurrentInstance } from 'vue'

export function useComponentInstance() {
  const instance = getCurrentInstance()
  // 谨慎使用
}
```

## 参考资源

- [Vue 3 Composition API文档](https://vuejs.org/guide/reusability/composables.html)
- [VueUse - Vue Composition Utilities](https://vueuse.org/)
- [项目组件文档](./components-documentation.md)
- [Vue 3最佳实践](./vue3-best-practices.md)
- [组件重构指南](./component-refactoring-guide.md)

## 总结

Composable是Vue 3中组织和复用逻辑的强大工具。遵循本指南的模式和最佳实践，可以创建出清晰、可维护、可测试的代码。

**关键要点:**
1. 使用`use`前缀命名
2. 保持单一职责
3. 使用readonly保护状态
4. 提供清晰的API
5. 处理清理逻辑
6. 编写完整的文档和测试
