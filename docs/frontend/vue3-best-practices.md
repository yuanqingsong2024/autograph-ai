# Vue 3 最佳实践

## 概述

本文档提供Vue 3开发的最佳实践指南，涵盖Composition API使用规范、性能优化技巧和常见模式。遵循这些实践可以编写出高质量、高性能、易维护的Vue 3应用。

## Composition API 使用规范

### 1. 使用 `<script setup>` 语法

`<script setup>` 是Vue 3推荐的语法，提供更简洁的代码和更好的性能。

```vue
<!-- ✅ 推荐：使用 <script setup> -->
<script setup>
import { ref, computed } from 'vue'

const count = ref(0)
const doubled = computed(() => count.value * 2)

const increment = () => {
  count.value++
}
</script>

<!-- ❌ 不推荐：使用传统 setup() -->
<script>
import { ref, computed } from 'vue'

export default {
  setup() {
    const count = ref(0)
    const doubled = computed(() => count.value * 2)
    
    return {
      count,
      doubled
    }
  }
}
</script>
```

**优势：**
- 更少的样板代码
- 更好的TypeScript支持
- 更好的运行时性能
- 自动暴露到模板

### 2. ref vs reactive

#### 优先使用 ref

```javascript
// ✅ 推荐：使用 ref
const count = ref(0)
const user = ref({ name: 'John', age: 30 })

// 访问值
console.log(count.value)
console.log(user.value.name)

// 更新值
count.value++
user.value = { name: 'Jane', age: 25 }
```

**为什么优先使用ref？**
- 类型更明确（总是通过.value访问）
- 可以重新赋值整个对象
- 在解构时不会失去响应性
- 更容易追踪数据流

#### 何时使用 reactive

```javascript
// ✅ 适合使用 reactive：表单数据
const form = reactive({
  username: '',
  password: '',
  email: ''
})

// ✅ 适合使用 reactive：配置对象
const config = reactive({
  theme: 'dark',
  language: 'zh-CN',
  notifications: true
})
```

**使用reactive的场景：**
- 需要保持对象结构的响应性
- 不需要替换整个对象
- 对象属性较多且经常一起使用

#### 避免解构reactive

```javascript
// ❌ 错误：解构会失去响应性
const state = reactive({ count: 0 })
let { count } = state
count++ // 不会触发更新

// ✅ 正确：使用 toRefs
import { toRefs } from 'vue'
const state = reactive({ count: 0 })
const { count } = toRefs(state)
count.value++ // 会触发更新

// ✅ 更好：直接使用 ref
const count = ref(0)
count.value++
```

### 3. computed 的正确使用

#### 使用computed缓存计算结果

```javascript
// ✅ 推荐：使用 computed
const fullName = computed(() => {
  return `${firstName.value} ${lastName.value}`
})

// ❌ 不推荐：使用方法
const getFullName = () => {
  return `${firstName.value} ${lastName.value}`
}
```

**computed的优势：**
- 自动缓存，只在依赖变化时重新计算
- 避免不必要的计算
- 提高渲染性能

#### computed vs method

```vue
<template>
  <!-- ✅ computed：会缓存 -->
  <div>{{ fullName }}</div>
  
  <!-- ❌ method：每次渲染都会执行 -->
  <div>{{ getFullName() }}</div>
</template>

<script setup>
import { ref, computed } from 'vue'

const firstName = ref('John')
const lastName = ref('Doe')

// 只在 firstName 或 lastName 变化时重新计算
const fullName = computed(() => {
  console.log('Computing full name')
  return `${firstName.value} ${lastName.value}`
})

// 每次渲染都会执行
const getFullName = () => {
  console.log('Getting full name')
  return `${firstName.value} ${lastName.value}`
}
</script>
```

#### 可写的computed

```javascript
const firstName = ref('John')
const lastName = ref('Doe')

const fullName = computed({
  get() {
    return `${firstName.value} ${lastName.value}`
  },
  set(value) {
    const parts = value.split(' ')
    firstName.value = parts[0]
    lastName.value = parts[1]
  }
})

// 使用
fullName.value = 'Jane Smith' // 会更新 firstName 和 lastName
```

### 4. watch 和 watchEffect

#### watch：监听特定数据源

```javascript
import { watch } from 'vue'

// 监听单个 ref
watch(count, (newValue, oldValue) => {
  console.log(`Count changed from ${oldValue} to ${newValue}`)
})

// 监听多个数据源
watch([firstName, lastName], ([newFirst, newLast], [oldFirst, oldLast]) => {
  console.log('Name changed')
})

// 监听 reactive 对象的属性
watch(
  () => state.count,
  (newValue, oldValue) => {
    console.log('Count changed')
  }
)

// 深度监听
watch(
  user,
  (newValue, oldValue) => {
    console.log('User changed')
  },
  { deep: true }
)

// 立即执行
watch(
  count,
  (value) => {
    console.log('Count:', value)
  },
  { immediate: true }
)
```

#### watchEffect：自动追踪依赖

```javascript
import { watchEffect } from 'vue'

// 自动追踪所有响应式依赖
watchEffect(() => {
  console.log(`Count is ${count.value}`)
  console.log(`Name is ${firstName.value} ${lastName.value}`)
})

// 停止监听
const stop = watchEffect(() => {
  console.log(count.value)
})

// 稍后停止
stop()
```

#### watch vs watchEffect

| 特性 | watch | watchEffect |
|------|-------|-------------|
| 数据源 | 明确指定 | 自动追踪 |
| 访问旧值 | 支持 | 不支持 |
| 执行时机 | 数据变化时 | 立即执行 + 数据变化时 |
| 使用场景 | 需要旧值或精确控制 | 简单的副作用 |

### 5. 生命周期钩子

```javascript
import { 
  onMounted, 
  onUpdated, 
  onUnmounted,
  onBeforeMount,
  onBeforeUpdate,
  onBeforeUnmount
} from 'vue'

// 组件挂载后
onMounted(() => {
  console.log('Component mounted')
  // 初始化数据、设置事件监听等
})

// 组件更新后
onUpdated(() => {
  console.log('Component updated')
})

// 组件卸载前
onBeforeUnmount(() => {
  console.log('Component will unmount')
  // 清理定时器、取消订阅等
})

// 组件卸载后
onUnmounted(() => {
  console.log('Component unmounted')
})
```

**注意事项：**
- 生命周期钩子只能在`setup()`或`<script setup>`中同步调用
- 可以多次调用同一个钩子
- 钩子按注册顺序执行

### 6. 组件通信

#### Props 定义

```vue
<script setup>
// ✅ 推荐：使用 defineProps 并提供类型和默认值
const props = defineProps({
  title: {
    type: String,
    required: true
  },
  count: {
    type: Number,
    default: 0
  },
  items: {
    type: Array,
    default: () => []
  },
  config: {
    type: Object,
    default: () => ({})
  },
  onUpdate: {
    type: Function,
    default: null
  }
})

// ✅ TypeScript 方式
interface Props {
  title: string
  count?: number
  items?: string[]
}

const props = withDefaults(defineProps<Props>(), {
  count: 0,
  items: () => []
})
</script>
```

#### Emits 定义

```vue
<script setup>
// ✅ 推荐：定义 emits 并提供验证
const emit = defineEmits({
  // 无验证
  click: null,
  
  // 带验证
  submit: (payload) => {
    return payload.email && payload.password
  },
  
  // 多个参数
  update: (id, value) => {
    return typeof id === 'number' && value !== undefined
  }
})

// 使用
const handleClick = () => {
  emit('click')
}

const handleSubmit = () => {
  emit('submit', { email: 'test@example.com', password: '123456' })
}

// ✅ TypeScript 方式
const emit = defineEmits<{
  (e: 'click'): void
  (e: 'submit', payload: { email: string; password: string }): void
  (e: 'update', id: number, value: any): void
}>()
</script>
```

#### v-model

```vue
<!-- 父组件 -->
<template>
  <CustomInput v-model="text" />
  
  <!-- 多个 v-model -->
  <UserForm 
    v-model:firstName="firstName"
    v-model:lastName="lastName"
  />
</template>

<!-- 子组件：CustomInput -->
<script setup>
const props = defineProps({
  modelValue: String
})

const emit = defineEmits(['update:modelValue'])

const updateValue = (event) => {
  emit('update:modelValue', event.target.value)
}
</script>

<template>
  <input 
    :value="modelValue"
    @input="updateValue"
  />
</template>

<!-- 子组件：UserForm -->
<script setup>
const props = defineProps({
  firstName: String,
  lastName: String
})

const emit = defineEmits(['update:firstName', 'update:lastName'])
</script>

<template>
  <input 
    :value="firstName"
    @input="emit('update:firstName', $event.target.value)"
  />
  <input 
    :value="lastName"
    @input="emit('update:lastName', $event.target.value)"
  />
</template>
```

#### Provide / Inject

```vue
<!-- 祖先组件 -->
<script setup>
import { provide, ref } from 'vue'

const theme = ref('dark')
const updateTheme = (newTheme) => {
  theme.value = newTheme
}

// 提供数据和方法
provide('theme', theme)
provide('updateTheme', updateTheme)

// 提供只读数据
import { readonly } from 'vue'
provide('config', readonly(config))
</script>

<!-- 后代组件 -->
<script setup>
import { inject } from 'vue'

// 注入数据
const theme = inject('theme')
const updateTheme = inject('updateTheme')

// 提供默认值
const config = inject('config', { mode: 'production' })

// 使用
const changeTheme = () => {
  updateTheme('light')
}
</script>
```

## 性能优化技巧

### 1. 使用 shallowRef 和 shallowReactive

对于大型不可变数据，使用shallow版本可以避免深层响应式转换：

```javascript
import { shallowRef, shallowReactive } from 'vue'

// ✅ 大型数据使用 shallowRef
const largeData = shallowRef({
  // 大量嵌套数据
  items: [...] // 1000+ items
})

// 更新时替换整个对象
largeData.value = newLargeData

// ✅ 配置对象使用 shallowReactive
const config = shallowReactive({
  theme: 'dark',
  settings: { /* 大量配置 */ }
})

// 只有第一层是响应式的
config.theme = 'light' // 触发更新
config.settings.fontSize = 14 // 不触发更新
```

### 2. 使用 v-memo 优化列表渲染

```vue
<template>
  <div 
    v-for="item in list" 
    :key="item.id"
    v-memo="[item.id, item.selected]"
  >
    <!-- 只有 id 或 selected 变化时才重新渲染 -->
    <span>{{ item.name }}</span>
    <span>{{ item.selected ? '✓' : '' }}</span>
  </div>
</template>
```

### 3. 使用 v-once 渲染静态内容

```vue
<template>
  <!-- 只渲染一次，后续不会更新 -->
  <div v-once>
    <h1>{{ title }}</h1>
    <p>{{ description }}</p>
  </div>
</template>
```

### 4. 组件懒加载

```javascript
// 路由懒加载
const routes = [
  {
    path: '/settings',
    component: () => import('./views/Settings/index.vue')
  }
]

// 组件懒加载
import { defineAsyncComponent } from 'vue'

const HeavyComponent = defineAsyncComponent(() =>
  import('./components/HeavyComponent.vue')
)

// 带加载状态的懒加载
const AsyncComponent = defineAsyncComponent({
  loader: () => import('./components/AsyncComponent.vue'),
  loadingComponent: LoadingSpinner,
  errorComponent: ErrorComponent,
  delay: 200,
  timeout: 3000
})
```

### 5. 虚拟滚动

对于大列表，使用虚拟滚动只渲染可见项：

```vue
<script setup>
import { useVirtualList } from '@vueuse/core'

const allItems = ref([...]) // 10000+ items

const { list, containerProps, wrapperProps } = useVirtualList(
  allItems,
  {
    itemHeight: 50,
    overscan: 10
  }
)
</script>

<template>
  <div v-bind="containerProps" style="height: 500px; overflow: auto;">
    <div v-bind="wrapperProps">
      <div 
        v-for="{ data, index } in list" 
        :key="index"
        style="height: 50px;"
      >
        {{ data.name }}
      </div>
    </div>
  </div>
</template>
```

### 6. 防抖和节流

```javascript
import { useDebounceFn, useThrottleFn } from '@vueuse/core'

// 防抖：延迟执行
const debouncedSearch = useDebounceFn((query) => {
  // 搜索逻辑
  console.log('Searching for:', query)
}, 300)

// 节流：限制执行频率
const throttledScroll = useThrottleFn(() => {
  // 滚动处理
  console.log('Scroll position:', window.scrollY)
}, 100)

// 使用
const handleInput = (event) => {
  debouncedSearch(event.target.value)
}

const handleScroll = () => {
  throttledScroll()
}
```

### 7. KeepAlive 缓存组件

```vue
<template>
  <!-- 缓存所有组件 -->
  <keep-alive>
    <component :is="currentComponent" />
  </keep-alive>
  
  <!-- 缓存特定组件 -->
  <keep-alive :include="['ComponentA', 'ComponentB']">
    <component :is="currentComponent" />
  </keep-alive>
  
  <!-- 排除特定组件 -->
  <keep-alive :exclude="['ComponentC']">
    <component :is="currentComponent" />
  </keep-alive>
  
  <!-- 限制缓存数量 -->
  <keep-alive :max="10">
    <component :is="currentComponent" />
  </keep-alive>
</template>

<script setup>
import { onActivated, onDeactivated } from 'vue'

// 组件被激活时
onActivated(() => {
  console.log('Component activated')
  // 刷新数据
})

// 组件被停用时
onDeactivated(() => {
  console.log('Component deactivated')
  // 保存状态
})
</script>
```

### 8. 优化响应式数据

```javascript
// ❌ 不好：过度响应式
const state = reactive({
  user: { /* 大量数据 */ },
  config: { /* 大量配置 */ },
  cache: { /* 缓存数据 */ }
})

// ✅ 好：按需响应式
const user = ref({ /* 用户数据 */ })
const config = shallowRef({ /* 配置 */ })
const cache = new Map() // 不需要响应式的数据

// ❌ 不好：在computed中创建新对象
const filteredItems = computed(() => {
  return items.value.map(item => ({
    ...item,
    formatted: formatItem(item)
  }))
})

// ✅ 好：缓存计算结果
const filteredItems = computed(() => {
  return items.value.filter(item => item.active)
})

const formattedItems = computed(() => {
  return filteredItems.value.map(formatItem)
})
```

### 9. 使用 v-show vs v-if

```vue
<template>
  <!-- ✅ 频繁切换使用 v-show -->
  <div v-show="isVisible">
    Content that toggles frequently
  </div>
  
  <!-- ✅ 条件很少改变使用 v-if -->
  <div v-if="isLoggedIn">
    User dashboard
  </div>
  
  <!-- ✅ 互斥条件使用 v-if/v-else -->
  <div v-if="type === 'A'">Type A</div>
  <div v-else-if="type === 'B'">Type B</div>
  <div v-else>Type C</div>
</template>
```

### 10. 优化 v-for

```vue
<template>
  <!-- ✅ 始终提供唯一的 key -->
  <div 
    v-for="item in items" 
    :key="item.id"
  >
    {{ item.name }}
  </div>
  
  <!-- ❌ 不要使用 index 作为 key（除非列表是静态的） -->
  <div 
    v-for="(item, index) in items" 
    :key="index"
  >
    {{ item.name }}
  </div>
  
  <!-- ✅ 避免 v-if 和 v-for 一起使用 -->
  <!-- 不好 -->
  <div 
    v-for="item in items" 
    v-if="item.active"
    :key="item.id"
  >
    {{ item.name }}
  </div>
  
  <!-- 好：使用 computed 过滤 -->
  <div 
    v-for="item in activeItems" 
    :key="item.id"
  >
    {{ item.name }}
  </div>
</template>

<script setup>
const activeItems = computed(() => 
  items.value.filter(item => item.active)
)
</script>
```

## 代码组织最佳实践

### 1. Composable 组织

```javascript
// composables/useUser.js

import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

/**
 * 用户管理 Composable
 * 
 * @returns {Object} 用户相关的状态和方法
 */
export function useUser() {
  // 1. 响应式状态
  const user = ref(null)
  const loading = ref(false)
  const error = ref(null)
  
  // 2. 计算属性
  const isLoggedIn = computed(() => !!user.value)
  const userName = computed(() => user.value?.name || 'Guest')
  
  // 3. 方法
  const login = async (credentials) => {
    try {
      loading.value = true
      error.value = null
      const response = await api.login(credentials)
      user.value = response.data
      ElMessage.success('登录成功')
    } catch (err) {
      error.value = err.message
      ElMessage.error('登录失败')
      throw err
    } finally {
      loading.value = false
    }
  }
  
  const logout = async () => {
    try {
      await api.logout()
      user.value = null
      ElMessage.success('已退出登录')
    } catch (err) {
      ElMessage.error('退出失败')
    }
  }
  
  // 4. 生命周期
  onMounted(() => {
    loadUser()
  })
  
  // 5. 返回公共API
  return {
    // 状态
    user: readonly(user),
    loading: readonly(loading),
    error: readonly(error),
    
    // 计算属性
    isLoggedIn,
    userName,
    
    // 方法
    login,
    logout
  }
}
```

### 2. 组件组织

```vue
<script setup>
// 1. 导入
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import ChildComponent from './ChildComponent.vue'
import { useUser } from '@/composables/useUser'

// 2. Props 和 Emits
const props = defineProps({
  title: String
})

const emit = defineEmits(['update', 'delete'])

// 3. Composables
const router = useRouter()
const { user, login, logout } = useUser()

// 4. 响应式状态
const count = ref(0)
const form = reactive({
  name: '',
  email: ''
})

// 5. 计算属性
const doubled = computed(() => count.value * 2)

// 6. 监听器
watch(count, (newValue) => {
  console.log('Count changed:', newValue)
})

// 7. 方法
const increment = () => {
  count.value++
}

const handleSubmit = () => {
  emit('update', form)
}

// 8. 生命周期
onMounted(() => {
  console.log('Component mounted')
})
</script>

<template>
  <!-- 模板 -->
</template>

<style scoped>
/* 样式 */
</style>
```

## 常见陷阱和解决方案

### 1. 响应式丢失

```javascript
// ❌ 错误：解构会失去响应性
const state = reactive({ count: 0 })
let { count } = state
count++ // 不会触发更新

// ✅ 解决方案1：使用 toRefs
const { count } = toRefs(state)
count.value++

// ✅ 解决方案2：使用 ref
const count = ref(0)
count.value++
```

### 2. 异步操作中的响应式

```javascript
// ❌ 错误：异步操作后可能组件已卸载
const loadData = async () => {
  const data = await fetchData()
  items.value = data // 组件可能已卸载
}

// ✅ 解决方案：检查组件是否已卸载
import { onBeforeUnmount } from 'vue'

let isMounted = true

onBeforeUnmount(() => {
  isMounted = false
})

const loadData = async () => {
  const data = await fetchData()
  if (isMounted) {
    items.value = data
  }
}
```

### 3. 内存泄漏

```javascript
// ❌ 错误：未清理定时器
onMounted(() => {
  setInterval(() => {
    count.value++
  }, 1000)
})

// ✅ 解决方案：清理定时器
onMounted(() => {
  const timer = setInterval(() => {
    count.value++
  }, 1000)
  
  onBeforeUnmount(() => {
    clearInterval(timer)
  })
})

// ✅ 更好：使用 VueUse
import { useIntervalFn } from '@vueuse/core'

const { pause, resume } = useIntervalFn(() => {
  count.value++
}, 1000)
```

### 4. 过度使用 watch

```javascript
// ❌ 不好：使用 watch 同步状态
const firstName = ref('John')
const lastName = ref('Doe')
const fullName = ref('')

watch([firstName, lastName], ([first, last]) => {
  fullName.value = `${first} ${last}`
})

// ✅ 好：使用 computed
const fullName = computed(() => 
  `${firstName.value} ${lastName.value}`
)
```

## 测试最佳实践

### 1. 测试 Composable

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
  
  it('should initialize with custom value', () => {
    const { count } = useCounter(10)
    expect(count.value).toBe(10)
  })
})
```

### 2. 测试组件

```javascript
import { mount } from '@vue/test-utils'
import { describe, it, expect } from 'vitest'
import Counter from '@/components/Counter.vue'

describe('Counter', () => {
  it('should render count', () => {
    const wrapper = mount(Counter, {
      props: { initialCount: 5 }
    })
    expect(wrapper.text()).toContain('5')
  })
  
  it('should increment on button click', async () => {
    const wrapper = mount(Counter)
    await wrapper.find('button').trigger('click')
    expect(wrapper.text()).toContain('1')
  })
  
  it('should emit update event', async () => {
    const wrapper = mount(Counter)
    await wrapper.find('button').trigger('click')
    expect(wrapper.emitted('update')).toBeTruthy()
    expect(wrapper.emitted('update')[0]).toEqual([1])
  })
})
```

## 总结

遵循这些Vue 3最佳实践可以：

1. **提高代码质量**: 更清晰、更易维护的代码
2. **提升性能**: 更快的渲染和更少的内存占用
3. **增强可测试性**: 更容易编写和维护测试
4. **改善开发体验**: 更好的TypeScript支持和IDE提示
5. **促进团队协作**: 统一的代码风格和模式

## 参考资源

- [Vue 3 官方文档](https://vuejs.org/)
- [Vue 3 Composition API RFC](https://github.com/vuejs/rfcs/blob/master/active-rfcs/0013-composition-api.md)
- [VueUse - Vue Composition Utilities](https://vueuse.org/)
- [Vue 3 性能优化指南](https://vuejs.org/guide/best-practices/performance.html)
- [项目组件重构指南](./component-refactoring-guide.md)
- [项目Composable使用指南](./composables-guide.md)
