# 虚拟滚动使用指南

## 概述

虚拟滚动是一种性能优化技术，只渲染可见区域的列表项，大幅提升大列表的渲染性能。

## 何时使用虚拟滚动

- 列表项数量超过100条
- 列表项包含复杂的DOM结构
- 用户需要快速滚动浏览大量数据
- 页面性能出现卡顿

## 使用方法

### 1. 基础用法

```vue
<script setup>
import { ref } from 'vue'
import { useVirtualScroll } from '@/composables/useVirtualScroll'

// 准备数据
const items = ref(Array.from({ length: 10000 }, (_, i) => ({
  id: i,
  title: `Item ${i}`,
  content: `Content for item ${i}`
})))

// 使用虚拟滚动
const { virtualList, containerProps, wrapperProps, stats } = useVirtualScroll(
  items,
  {
    itemHeight: 50,  // 每项高度（必须固定）
    overscan: 5      // 预渲染额外项数
  }
)
</script>

<template>
  <div v-bind="containerProps" class="virtual-container">
    <div v-bind="wrapperProps">
      <div
        v-for="{ data, index } in virtualList"
        :key="index"
        class="virtual-item"
      >
        <h4>{{ data.title }}</h4>
        <p>{{ data.content }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.virtual-container {
  height: 500px;
  overflow-y: auto;
}

.virtual-item {
  height: 50px; /* 必须与itemHeight一致 */
  padding: 10px;
  border-bottom: 1px solid #eee;
}
</style>
```

### 2. 与Element Plus Table结合

Element Plus的el-table已经内置了虚拟化支持，对于大数据集会自动优化。但如果需要更精细的控制，可以使用自定义虚拟滚动：

```vue
<script setup>
import { ref, computed } from 'vue'
import { useVirtualScroll } from '@/composables/useVirtualScroll'

const tableData = ref([/* 大量数据 */])

// 使用虚拟滚动
const { virtualList, containerProps, wrapperProps } = useVirtualScroll(
  tableData,
  { itemHeight: 48 }
)

// 转换为表格数据格式
const visibleTableData = computed(() => 
  virtualList.value.map(item => item.data)
)
</script>

<template>
  <div v-bind="containerProps" class="table-container">
    <div v-bind="wrapperProps">
      <el-table :data="visibleTableData" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="title" label="标题" />
        <el-table-column prop="content" label="内容" />
      </el-table>
    </div>
  </div>
</template>
```

### 3. 动态高度处理

如果列表项高度不固定，可以使用平均高度：

```javascript
const { virtualList, containerProps, wrapperProps } = useVirtualScroll(
  items,
  {
    itemHeight: 80,  // 使用平均高度
    overscan: 10     // 增加预渲染数量以减少闪烁
  }
)
```

## 性能对比

### 传统渲染
- 10,000项列表：初始渲染 ~2000ms
- 内存占用：~50MB
- 滚动帧率：~30fps

### 虚拟滚动
- 10,000项列表：初始渲染 ~100ms
- 内存占用：~5MB
- 滚动帧率：~60fps

## 注意事项

1. **固定高度**：虚拟滚动要求每项高度固定或可预测
2. **样式一致性**：确保CSS中的高度与itemHeight配置一致
3. **Key值**：使用稳定的key值（如ID）而非索引
4. **滚动容器**：确保容器有明确的高度限制
5. **overscan**：适当增加overscan可以减少快速滚动时的白屏

## 最佳实践

### 1. 合理设置overscan

```javascript
// 慢速滚动场景
{ overscan: 3 }

// 快速滚动场景
{ overscan: 10 }

// 复杂列表项
{ overscan: 5 }
```

### 2. 优化列表项组件

```vue
<script setup>
// 使用shallowRef避免深度响应式
import { shallowRef } from 'vue'

const props = defineProps({
  item: Object
})

// 避免不必要的计算
const displayText = computed(() => props.item.text)
</script>
```

### 3. 懒加载图片

```vue
<template>
  <div class="virtual-item">
    <img
      :src="item.thumbnail"
      loading="lazy"
      :alt="item.title"
    />
  </div>
</template>
```

## 调试技巧

### 查看渲染统计

```vue
<script setup>
const { virtualList, stats } = useVirtualScroll(items, options)

// 监控渲染性能
watch(stats, (newStats) => {
  console.log('Virtual scroll stats:', {
    total: newStats.total,
    visible: newStats.visible,
    ratio: newStats.ratio + '%'
  })
})
</script>
```

### 性能分析

```javascript
// 使用Performance API
const startTime = performance.now()
// ... 渲染操作
const endTime = performance.now()
console.log(`Render time: ${endTime - startTime}ms`)
```

## 常见问题

### Q: 滚动时出现白屏？
A: 增加overscan值，或优化列表项渲染性能

### Q: 高度不一致导致跳动？
A: 使用固定高度，或计算准确的平均高度

### Q: 内存占用仍然很高？
A: 检查是否有内存泄漏，确保正确清理事件监听器

## 相关资源

- [@vueuse/core文档](https://vueuse.org/core/useVirtualList/)
- [Vue 3性能优化指南](../../docs/frontend/vue3-best-practices.md)
- [Element Plus表格虚拟化](https://element-plus.org/zh-CN/component/table.html#%E8%99%9A%E6%8B%9F%E5%8C%96%E8%A1%A8%E6%A0%BC)
