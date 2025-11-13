# 性能优化快速参考

## 🚀 快速开始

### 导入

```javascript
// 组合式 API（推荐）
import { 
  useDebounce, 
  useThrottle,
  useDataCache,
  useVirtualList,
  useLazyLoad
} from '@/composables/usePerformance';

// 工具函数
import {
  debounce,
  throttle,
  rafThrottle,
  batchUpdateManager,
  dataCacheManager
} from '@/utils/performance-enhancer';
```

---

## 📝 常用场景

### 1. 搜索输入防抖

```vue
<script setup>
import { ref } from 'vue';
import { useDebounce } from '@/composables/usePerformance';

const keyword = ref('');
const search = useDebounce((value) => {
  // 执行搜索
  console.log('Searching:', value);
}, 300);
</script>

<template>
  <el-input v-model="keyword" @input="search(keyword)" />
</template>
```

### 2. 滚动事件节流

```vue
<script setup>
import { useThrottle } from '@/composables/usePerformance';

const handleScroll = useThrottle((event) => {
  console.log('Scrolling:', event.target.scrollTop);
}, 16); // 60fps
</script>

<template>
  <div @scroll="handleScroll">
    <!-- 内容 -->
  </div>
</template>
```

### 3. 虚拟滚动列表

```vue
<script setup>
import { ref } from 'vue';
import { useVirtualList } from '@/composables/usePerformance';

const items = ref([/* 大量数据 */]);
const { visibleItems, totalHeight, offsetY, handleScroll } = useVirtualList(items, {
  itemHeight: 80,
  containerHeight: 600,
  buffer: 5
});
</script>

<template>
  <div class="container" @scroll="handleScroll">
    <div :style="{ height: totalHeight + 'px' }">
      <div :style="{ transform: `translateY(${offsetY}px)` }">
        <div v-for="item in visibleItems" :key="item.id">
          {{ item.title }}
        </div>
      </div>
    </div>
  </div>
</template>
```

### 4. 图片懒加载

```vue
<script setup>
import { ref, onMounted } from 'vue';
import { useLazyLoad } from '@/composables/usePerformance';

const { observe } = useLazyLoad();
const imageRefs = ref([]);

onMounted(() => {
  imageRefs.value.forEach(img => img && observe(img));
});
</script>

<template>
  <img
    v-for="(img, i) in images"
    :key="img.id"
    :ref="el => imageRefs[i] = el"
    :data-src="img.url"
    alt=""
  />
</template>
```

### 5. 数据缓存

```vue
<script setup>
import { useDataCache } from '@/composables/usePerformance';
import api from '@/api';

const { getCachedData, invalidateCache } = useDataCache();

// 获取缓存数据
const loadData = async () => {
  return await getCachedData(
    'data-key',
    () => api.getData(),
    5 * 60 * 1000 // 5分钟缓存
  );
};

// 清除缓存
const refreshData = async () => {
  invalidateCache('data-key');
  return await loadData();
};
</script>
```

### 6. 批量更新

```vue
<script setup>
import { useBatchUpdate } from '@/composables/usePerformance';

const { scheduleUpdate } = useBatchUpdate();

const updateMultipleItems = () => {
  // 合并多个更新操作
  scheduleUpdate('update-1', () => {
    // 更新操作 1
  });
  
  scheduleUpdate('update-2', () => {
    // 更新操作 2
  });
  
  // 这些更新会在下一个 RAF 中批量执行
};
</script>
```

### 7. 组件懒加载

```vue
<script setup>
import { defineAsyncComponent } from 'vue';

const HeavyComponent = defineAsyncComponent(() =>
  import('@/components/HeavyComponent.vue')
);
</script>

<template>
  <HeavyComponent v-if="showComponent" />
</template>
```

### 8. 内存清理

```vue
<script setup>
import { onMounted } from 'vue';
import { useMemoryOptimization } from '@/composables/usePerformance';

const { registerCleanup } = useMemoryOptimization();

onMounted(() => {
  // 添加事件监听
  window.addEventListener('resize', handleResize);
  
  // 注册清理任务
  registerCleanup(() => {
    window.removeEventListener('resize', handleResize);
  });
});

// onUnmounted 时自动清理
</script>
```

---

## 🎯 性能指标

| 指标 | 目标 | 检查方法 |
|------|------|----------|
| FPS | ≥ 55 | Chrome DevTools > Performance |
| FCP | ≤ 1.8s | Lighthouse |
| LCP | ≤ 2.5s | Lighthouse |
| FID | ≤ 100ms | Lighthouse |
| CLS | ≤ 0.1 | Lighthouse |

---

## 🔧 工具函数速查

### 防抖和节流

```javascript
// 防抖 - 延迟执行
const debouncedFn = debounce(fn, 300);

// 节流 - 限制频率
const throttledFn = throttle(fn, 300);

// RAF 节流 - 动画优化
const rafThrottledFn = rafThrottle(fn);
```

### 批量更新

```javascript
// 调度更新
batchUpdateManager.schedule('key', updateFn);

// 立即执行
batchUpdateManager.flush();

// 取消所有
batchUpdateManager.cancel();
```

### 数据缓存

```javascript
// 设置缓存
dataCacheManager.set('key', data, maxAge);

// 获取缓存
const data = dataCacheManager.get('key');

// 检查缓存
const exists = dataCacheManager.has('key');

// 删除缓存
dataCacheManager.delete('key');

// 清空缓存
dataCacheManager.clear();

// 清理过期
dataCacheManager.cleanup();
```

---

## 📊 优化检查清单

### 组件级别
- [ ] 搜索输入使用防抖（300ms）
- [ ] 滚动事件使用节流（16ms）
- [ ] 大列表使用虚拟滚动（>100 项）
- [ ] 图片使用懒加载
- [ ] 对话框组件懒加载
- [ ] API 响应使用缓存
- [ ] 清理事件监听器
- [ ] 取消未完成请求

### 页面级别
- [ ] 路由懒加载
- [ ] 代码分割
- [ ] 预加载关键资源
- [ ] 优化首屏加载
- [ ] 减少初始包大小

### 全局级别
- [ ] 启用压缩（Gzip/Brotli）
- [ ] 配置缓存策略
- [ ] 优化图片
- [ ] 性能监控
- [ ] 定期审计

---

## 🐛 常见问题

### Q: 什么时候使用防抖？
**A**: 搜索输入、表单验证、窗口调整等需要延迟执行的场景。

### Q: 什么时候使用节流？
**A**: 滚动事件、鼠标移动、窗口滚动等需要限制频率的场景。

### Q: 什么时候使用虚拟滚动？
**A**: 列表项超过 100 个时。

### Q: 什么时候使用懒加载？
**A**: 图片、大型组件、非关键功能。

### Q: 什么时候使用缓存？
**A**: 重复请求相同数据时。

---

## 📚 更多资源

- [详细指南](./smooth-operation-guide.md)
- [集成示例](./integration-examples.md)
- [完成报告](../.kiro/specs/feature-integration/PERFORMANCE-OPTIMIZATION-SUMMARY.md)

---

## 💡 提示

1. **优先优化关键路径** - 首屏加载和核心交互
2. **渐进式增强** - 基础功能优先
3. **持续监控** - 定期检查性能
4. **用户反馈** - 收集真实体验
5. **文档化** - 记录优化措施

---

**快速参考 v1.0** | 更新日期: 2024-01-XX
