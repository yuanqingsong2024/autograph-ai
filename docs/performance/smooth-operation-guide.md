# 流畅操作优化指南

## 概述

本文档描述了为确保所有功能操作流畅、无明显卡顿而实施的性能优化措施。

## 优化策略

### 1. 防抖和节流

#### 防抖 (Debounce)
用于延迟执行，避免频繁触发：
- 搜索输入框：300ms 延迟
- 表单验证：300ms 延迟
- 窗口大小调整：300ms 延迟

#### 节流 (Throttle)
用于限制执行频率：
- 滚动事件：16ms (60fps)
- 鼠标移动：16ms
- 窗口滚动：16ms

#### RAF 节流
使用 requestAnimationFrame 优化动画性能：
- 滚动动画
- 拖拽操作
- 视觉反馈

### 2. 批量更新

合并多个 DOM 更新操作，减少重排和重绘：
- 使用 `BatchUpdateManager` 管理批量更新
- 在 RAF 回调中执行所有更新
- 避免强制同步布局

### 3. 虚拟滚动

优化大列表渲染性能：
- 只渲染可见区域的项目
- 使用缓冲区预加载
- 动态计算可见范围

适用场景：
- 历史记录列表（>100 项）
- 数据采集列表（>100 项）
- 模板库（>50 项）

### 4. 图片懒加载

延迟加载非关键图片：
- 使用 IntersectionObserver API
- 设置合理的 rootMargin (50px)
- 提供占位符和加载动画

### 5. 数据缓存

减少重复的 API 请求：
- 缓存时间：5 分钟（可配置）
- 最大缓存数：100 项
- 自动清理过期缓存

缓存策略：
- 列表数据：5 分钟
- 详情数据：10 分钟
- 静态配置：30 分钟

### 6. 组件懒加载

按需加载组件，减少初始包大小：
- 路由级别懒加载
- 对话框组件懒加载
- 大型第三方库懒加载

### 7. 滚动优化

优化滚动性能：
- 使用 passive 事件监听器
- RAF 节流滚动处理
- 避免在滚动中执行复杂计算

### 8. 表单输入优化

优化表单输入体验：
- 输入防抖（300ms）
- 异步验证
- 渐进式验证

### 9. 内存优化

防止内存泄漏：
- 及时清理事件监听器
- 取消未完成的请求
- 清理定时器和动画
- 监控内存使用情况

## 使用示例

### 在 Vue 组件中使用

```vue
<script setup>
import { ref } from 'vue';
import { 
  useDebounce, 
  useThrottle, 
  useDataCache,
  useVirtualList,
  useLazyLoad
} from '@/composables/usePerformance';

// 1. 防抖搜索
const searchKeyword = ref('');
const handleSearch = useDebounce((keyword) => {
  console.log('Searching:', keyword);
  // 执行搜索逻辑
}, 300);

// 2. 节流滚动
const handleScroll = useThrottle((event) => {
  console.log('Scrolling:', event.target.scrollTop);
  // 处理滚动逻辑
}, 16);

// 3. 数据缓存
const { getCachedData, invalidateCache } = useDataCache();

const loadData = async () => {
  const data = await getCachedData(
    'user-list',
    () => api.users.getList(),
    5 * 60 * 1000 // 5分钟缓存
  );
  return data;
};

// 4. 虚拟列表
const items = ref([/* 大量数据 */]);
const {
  visibleItems,
  totalHeight,
  offsetY,
  handleScroll: handleVirtualScroll
} = useVirtualList(items, {
  itemHeight: 50,
  containerHeight: 600,
  buffer: 5
});

// 5. 懒加载
const { observe, unobserve } = useLazyLoad({
  rootMargin: '50px',
  threshold: 0.01
});
</script>

<template>
  <!-- 搜索输入 -->
  <el-input
    v-model="searchKeyword"
    @input="handleSearch(searchKeyword)"
    placeholder="搜索..."
  />

  <!-- 虚拟滚动列表 -->
  <div 
    class="virtual-list-container"
    :style="{ height: '600px', overflow: 'auto' }"
    @scroll="handleVirtualScroll"
  >
    <div :style="{ height: totalHeight + 'px', position: 'relative' }">
      <div :style="{ transform: `translateY(${offsetY}px)` }">
        <div
          v-for="item in visibleItems"
          :key="item.id"
          class="list-item"
        >
          {{ item.title }}
        </div>
      </div>
    </div>
  </div>

  <!-- 懒加载图片 -->
  <img
    v-for="image in images"
    :key="image.id"
    :data-src="image.url"
    :ref="(el) => el && observe(el)"
    alt="Lazy loaded image"
  />
</template>
```

### 直接使用工具函数

```javascript
import {
  debounce,
  throttle,
  rafThrottle,
  batchUpdateManager,
  dataCacheManager
} from '@/utils/performance-enhancer';

// 防抖函数
const debouncedSearch = debounce((keyword) => {
  console.log('Searching:', keyword);
}, 300);

// 节流函数
const throttledScroll = throttle((event) => {
  console.log('Scrolling:', event.target.scrollTop);
}, 16);

// RAF 节流
const rafThrottledUpdate = rafThrottle(() => {
  // 更新 UI
});

// 批量更新
batchUpdateManager.schedule('update-list', () => {
  // 更新列表
});

// 数据缓存
dataCacheManager.set('user-data', userData, 5 * 60 * 1000);
const cachedData = dataCacheManager.get('user-data');
```

## 性能指标

### 目标指标

- **FPS**: ≥ 55 fps（流畅动画）
- **首次内容绘制 (FCP)**: ≤ 1.8s
- **最大内容绘制 (LCP)**: ≤ 2.5s
- **首次输入延迟 (FID)**: ≤ 100ms
- **累积布局偏移 (CLS)**: ≤ 0.1
- **内存使用**: ≤ 90% 堆限制

### 监控方法

```javascript
import { usePerformanceMonitoring } from '@/composables/usePerformance';

const { metrics } = usePerformanceMonitoring();

// 实时监控
watch(metrics, (newMetrics) => {
  console.log('FPS:', newMetrics.fps);
  console.log('Memory:', newMetrics.memory);
  console.log('Load Time:', newMetrics.loadTime);
  
  // 性能警告
  if (newMetrics.fps < 30) {
    console.warn('Low FPS detected!');
  }
});
```

## 优化检查清单

### 组件级别

- [ ] 使用防抖处理搜索输入
- [ ] 使用节流处理滚动事件
- [ ] 实现虚拟滚动（列表 >100 项）
- [ ] 图片懒加载
- [ ] 组件懒加载（对话框、大型组件）
- [ ] 数据缓存（重复请求）
- [ ] 清理事件监听器（onUnmounted）
- [ ] 取消未完成的请求（onUnmounted）

### 页面级别

- [ ] 路由懒加载
- [ ] 代码分割
- [ ] 预加载关键资源
- [ ] 优化首屏加载
- [ ] 减少初始包大小
- [ ] 使用 CDN 加载第三方库

### 全局级别

- [ ] 启用 Gzip/Brotli 压缩
- [ ] 配置缓存策略
- [ ] 优化图片格式和大小
- [ ] 使用 Web Workers（CPU 密集任务）
- [ ] 实施性能监控
- [ ] 定期性能审计

## 常见性能问题及解决方案

### 1. 列表滚动卡顿

**问题**: 大列表滚动时出现明显卡顿

**解决方案**:
- 实现虚拟滚动
- 使用 RAF 节流滚动处理
- 减少列表项的 DOM 复杂度
- 避免在滚动中执行复杂计算

### 2. 搜索输入延迟

**问题**: 输入时页面响应缓慢

**解决方案**:
- 使用防抖（300ms）
- 异步执行搜索
- 显示加载状态
- 取消之前的请求

### 3. 图片加载慢

**问题**: 大量图片导致页面加载缓慢

**解决方案**:
- 实现图片懒加载
- 使用适当的图片格式（WebP）
- 压缩图片大小
- 提供占位符

### 4. 内存泄漏

**问题**: 长时间使用后内存持续增长

**解决方案**:
- 清理事件监听器
- 取消未完成的请求
- 清理定时器
- 使用 WeakMap/WeakSet
- 定期清理缓存

### 5. 动画卡顿

**问题**: 动画播放不流畅

**解决方案**:
- 使用 CSS 动画（GPU 加速）
- 使用 transform 和 opacity
- 避免触发重排
- 使用 RAF 控制动画
- 减少动画复杂度

## 性能测试

### 本地测试

```bash
# 1. 构建生产版本
npm run build

# 2. 启动本地服务器
npm run preview

# 3. 使用 Lighthouse 测试
# Chrome DevTools > Lighthouse > Generate report

# 4. 使用 WebPageTest
# https://www.webpagetest.org/
```

### 性能分析

```javascript
// 使用 Performance API
performance.mark('start-operation');

// 执行操作
await someOperation();

performance.mark('end-operation');
performance.measure('operation-duration', 'start-operation', 'end-operation');

const measure = performance.getEntriesByName('operation-duration')[0];
console.log('Operation took:', measure.duration, 'ms');
```

## 最佳实践

1. **优先优化关键路径**: 首屏加载和核心交互
2. **渐进式增强**: 基础功能优先，高级功能按需加载
3. **持续监控**: 定期检查性能指标
4. **用户反馈**: 收集真实用户的性能体验
5. **A/B 测试**: 验证优化效果
6. **文档化**: 记录优化措施和效果

## 参考资源

- [Web Vitals](https://web.dev/vitals/)
- [Performance API](https://developer.mozilla.org/en-US/docs/Web/API/Performance)
- [Intersection Observer API](https://developer.mozilla.org/en-US/docs/Web/API/Intersection_Observer_API)
- [Request Animation Frame](https://developer.mozilla.org/en-US/docs/Web/API/window/requestAnimationFrame)
- [Vue Performance](https://vuejs.org/guide/best-practices/performance.html)
