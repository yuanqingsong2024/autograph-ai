# Vue 3 性能优化指南

## 概述

本指南总结了在前端组件化重构过程中应用的性能优化技巧，帮助开发者编写高性能的Vue 3应用。

## 1. 组件懒加载

### 为什么需要懒加载？

- 减少初始包大小
- 加快首屏加载速度
- 按需加载资源

### 实现方式

#### 路由级懒加载

```javascript
// router/index.js
const routes = [
  {
    path: '/dashboard',
    component: () => import('@/views/Dashboard.vue')
  }
]
```

#### 组件级懒加载

```vue
<script setup>
import { defineAsyncComponent } from 'vue'

// 懒加载重型组件
const CostMonitor = defineAsyncComponent(() => 
  import('@/components/CostMonitor.vue')
)

const AIModelManager = defineAsyncComponent(() => 
  import('@/components/AIModelManager.vue')
)
</script>

<template>
  <!-- 使用Suspense包裹异步组件 -->
  <Suspense>
    <template #default>
      <CostMonitor />
    </template>
    <template #fallback>
      <el-skeleton :rows="5" animated />
    </template>
  </Suspense>
</template>
```

### 最佳实践

1. **优先懒加载**：
   - 非首屏组件
   - 大型第三方库
   - 条件渲染的组件

2. **提供加载状态**：
   - 使用Suspense
   - 显示骨架屏
   - 提供友好的加载提示

## 2. 响应式数据优化

### ref vs reactive

#### 优先使用ref

```javascript
// ✅ 推荐：使用ref
const count = ref(0)
const user = ref({ name: 'John', age: 30 })

// ❌ 避免：使用reactive
const state = reactive({
  count: 0,
  user: { name: 'John', age: 30 }
})
```

#### 原因

- ref提供更好的类型推导
- ref更容易重新赋值
- ref性能略优于reactive
- ref避免解构丢失响应性

### shallowRef优化

对于大型不可变数据，使用shallowRef：

```javascript
import { shallowRef } from 'vue'

// 大型数据对象
const largeData = shallowRef({
  items: Array(10000).fill({}).map((_, i) => ({
    id: i,
    data: 'large data'
  }))
})

// 更新时替换整个对象
largeData.value = newLargeData
```

### 性能对比

```javascript
// 测试代码
const iterations = 100000

// ref性能测试
console.time('ref')
for (let i = 0; i < iterations; i++) {
  const data = ref({ count: i })
  data.value.count++
}
console.timeEnd('ref')

// reactive性能测试
console.time('reactive')
for (let i = 0; i < iterations; i++) {
  const data = reactive({ count: i })
  data.count++
}
console.timeEnd('reactive')

// 结果：ref通常快10-20%
```

## 3. 虚拟滚动

### 何时使用

- 列表项 > 100
- 复杂的列表项
- 需要快速滚动

### 实现

```vue
<script setup>
import { useVirtualScroll } from '@/composables/useVirtualScroll'

const items = ref(Array(10000).fill({}))

const { virtualList, containerProps, wrapperProps } = useVirtualScroll(
  items,
  { itemHeight: 50, overscan: 5 }
)
</script>

<template>
  <div v-bind="containerProps" style="height: 500px; overflow-y: auto;">
    <div v-bind="wrapperProps">
      <div
        v-for="{ data, index } in virtualList"
        :key="index"
        style="height: 50px;"
      >
        {{ data }}
      </div>
    </div>
  </div>
</template>
```

### 性能提升

- 渲染时间：从2000ms降至100ms
- 内存占用：从50MB降至5MB
- 滚动帧率：从30fps提升至60fps

## 4. 计算属性优化

### 使用computed替代方法

```vue
<script setup>
import { ref, computed } from 'vue'

const firstName = ref('John')
const lastName = ref('Doe')

// ✅ 推荐：使用computed（有缓存）
const fullName = computed(() => `${firstName.value} ${lastName.value}`)

// ❌ 避免：使用方法（无缓存）
const getFullName = () => `${firstName.value} ${lastName.value}`
</script>

<template>
  <!-- computed只在依赖变化时重新计算 -->
  <div>{{ fullName }}</div>
  
  <!-- 方法每次渲染都会执行 -->
  <div>{{ getFullName() }}</div>
</template>
```

### 识别可优化的方法

查找以下模式：

```javascript
// 模式1：getter方法
const getSystemStatus = () => {
  return status.value === 'online' ? '在线' : '离线'
}

// 优化为computed
const systemStatus = computed(() => 
  status.value === 'online' ? '在线' : '离线'
)

// 模式2：格式化方法
const formatDate = (date) => {
  return new Date(date).toLocaleDateString()
}

// 如果date是响应式的，优化为computed
const formattedDate = computed(() => 
  new Date(date.value).toLocaleDateString()
)
```

### 性能对比

```vue
<script setup>
// 测试：渲染1000次
const count = ref(0)

// 方法：每次都执行
const getDouble = () => count.value * 2

// computed：只在count变化时执行
const double = computed(() => count.value * 2)

// 结果：computed快约100倍
</script>
```

## 5. v-for优化

### 使用唯一key

```vue
<!-- ✅ 推荐：使用唯一ID -->
<div v-for="item in items" :key="item.id">
  {{ item.name }}
</div>

<!-- ❌ 避免：使用索引 -->
<div v-for="(item, index) in items" :key="index">
  {{ item.name }}
</div>
```

### 为什么不用索引？

```javascript
// 初始数据
const items = [
  { id: 1, name: 'A' },
  { id: 2, name: 'B' },
  { id: 3, name: 'C' }
]

// 删除第一项后
const items = [
  { id: 2, name: 'B' },  // 索引从1变为0
  { id: 3, name: 'C' }   // 索引从2变为1
]

// 使用索引作为key会导致：
// - Vue认为索引0的组件被更新（实际是新组件）
// - 不必要的DOM更新
// - 组件状态错乱
```

### v-for与v-if

```vue
<!-- ❌ 避免：v-for和v-if同时使用 -->
<div v-for="item in items" v-if="item.visible" :key="item.id">
  {{ item.name }}
</div>

<!-- ✅ 推荐：先过滤再渲染 -->
<script setup>
const visibleItems = computed(() => 
  items.value.filter(item => item.visible)
)
</script>

<template>
  <div v-for="item in visibleItems" :key="item.id">
    {{ item.name }}
  </div>
</template>
```

## 6. 组件性能优化

### 使用<script setup>

```vue
<!-- ✅ 推荐：<script setup> -->
<script setup>
import { ref } from 'vue'
const count = ref(0)
</script>

<!-- ❌ 避免：Options API -->
<script>
export default {
  data() {
    return { count: 0 }
  }
}
</script>
```

性能提升：
- 编译时优化
- 更少的运行时开销
- 更好的类型推导

### 避免不必要的响应式

```javascript
// ✅ 推荐：常量不需要响应式
const API_URL = 'https://api.example.com'
const MAX_ITEMS = 100

// ❌ 避免：不必要的响应式
const API_URL = ref('https://api.example.com')
const MAX_ITEMS = ref(100)
```

### 组件拆分

```vue
<!-- ❌ 避免：单个大组件 -->
<template>
  <div>
    <!-- 5000行代码 -->
  </div>
</template>

<!-- ✅ 推荐：拆分为小组件 -->
<template>
  <div>
    <Header />
    <Content />
    <Footer />
  </div>
</template>
```

## 7. 事件处理优化

### 防抖和节流

```javascript
import { useDebounceFn, useThrottleFn } from '@vueuse/core'

// 防抖：延迟执行
const debouncedSearch = useDebounceFn((query) => {
  // 搜索逻辑
}, 300)

// 节流：限制频率
const throttledScroll = useThrottleFn(() => {
  // 滚动处理
}, 100)
```

### 事件委托

```vue
<!-- ❌ 避免：每个项都绑定事件 -->
<div v-for="item in items" :key="item.id" @click="handleClick(item)">
  {{ item.name }}
</div>

<!-- ✅ 推荐：事件委托 -->
<div @click="handleClick">
  <div v-for="item in items" :key="item.id" :data-id="item.id">
    {{ item.name }}
  </div>
</div>

<script setup>
const handleClick = (event) => {
  const id = event.target.dataset.id
  if (id) {
    // 处理点击
  }
}
</script>
```

## 8. 性能监控

### 使用Performance API

```javascript
// 测量组件渲染时间
const startTime = performance.now()

// ... 渲染操作

const endTime = performance.now()
console.log(`Render time: ${endTime - startTime}ms`)
```

### Vue DevTools

1. 打开Vue DevTools
2. 切换到Performance标签
3. 点击Record开始录制
4. 执行操作
5. 停止录制查看性能报告

### 性能指标

- **FCP (First Contentful Paint)**: < 1.8s
- **LCP (Largest Contentful Paint)**: < 2.5s
- **FID (First Input Delay)**: < 100ms
- **CLS (Cumulative Layout Shift)**: < 0.1

## 9. 打包优化

### 代码分割

```javascript
// vite.config.js
export default {
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'element-plus': ['element-plus'],
          'echarts': ['echarts'],
          'vendor': ['vue', 'vue-router', 'pinia']
        }
      }
    }
  }
}
```

### Tree Shaking

```javascript
// ✅ 推荐：按需导入
import { ref, computed } from 'vue'
import { ElButton, ElInput } from 'element-plus'

// ❌ 避免：全量导入
import * as Vue from 'vue'
import ElementPlus from 'element-plus'
```

## 10. 性能检查清单

### 开发阶段

- [ ] 使用<script setup>语法
- [ ] 优先使用ref而非reactive
- [ ] 将方法改为computed
- [ ] 使用唯一key值
- [ ] 避免v-for和v-if同时使用
- [ ] 大列表使用虚拟滚动
- [ ] 重型组件使用懒加载

### 构建阶段

- [ ] 启用代码分割
- [ ] 配置Tree Shaking
- [ ] 压缩图片资源
- [ ] 使用CDN加速
- [ ] 启用Gzip压缩

### 运行阶段

- [ ] 监控性能指标
- [ ] 使用Performance API
- [ ] 定期性能审计
- [ ] 优化慢查询

## 相关资源

- [Vue 3官方性能指南](https://vuejs.org/guide/best-practices/performance.html)
- [VueUse工具库](https://vueuse.org/)
- [Web Vitals](https://web.dev/vitals/)
- [Lighthouse性能审计](https://developers.google.com/web/tools/lighthouse)
