# 性能优化集成示例

## 概述

本文档提供了将性能优化工具集成到现有组件的具体示例。

## 1. AI 生成页面优化

### 搜索历史记录 - 防抖

```vue
<script setup>
import { ref } from 'vue';
import { useDebounce } from '@/composables/usePerformance';

const searchKeyword = ref('');

// 使用防抖优化搜索
const handleSearch = useDebounce((keyword) => {
  // 执行搜索逻辑
  console.log('Searching:', keyword);
  // 过滤历史记录
  filteredHistory.value = historyData.value.filter(item =>
    item.title.includes(keyword) || item.content.includes(keyword)
  );
}, 300);
</script>

<template>
  <el-input
    v-model="searchKeyword"
    @input="handleSearch(searchKeyword)"
    placeholder="搜索历史记录"
  >
    <template #prefix>
      <el-icon><Search /></el-icon>
    </template>
  </el-input>
</template>
```

### 历史记录列表 - 虚拟滚动

```vue
<script setup>
import { ref } from 'vue';
import { useVirtualList } from '@/composables/usePerformance';

const historyData = ref([/* 大量历史记录 */]);

// 使用虚拟滚动优化大列表
const {
  visibleItems,
  totalHeight,
  offsetY,
  handleScroll
} = useVirtualList(historyData, {
  itemHeight: 80,
  containerHeight: 600,
  buffer: 5
});
</script>

<template>
  <div 
    class="history-list-container"
    :style="{ height: '600px', overflow: 'auto' }"
    @scroll="handleScroll"
  >
    <div :style="{ height: totalHeight + 'px', position: 'relative' }">
      <div :style="{ transform: `translateY(${offsetY}px)` }">
        <el-card
          v-for="item in visibleItems"
          :key="item.id"
          class="history-item"
          :style="{ height: '80px' }"
        >
          <h4>{{ item.title }}</h4>
          <p>{{ item.content }}</p>
        </el-card>
      </div>
    </div>
  </div>
</template>
```

### 版本历史 - 数据缓存

```vue
<script setup>
import { ref } from 'vue';
import { useDataCache } from '@/composables/usePerformance';
import api from '@/api';

const { getCachedData, invalidateCache } = useDataCache();

// 使用缓存优化版本历史加载
const loadVersionHistory = async (contentId) => {
  const cacheKey = `version-history-${contentId}`;
  
  const data = await getCachedData(
    cacheKey,
    () => api.versions.getHistory(contentId),
    5 * 60 * 1000 // 5分钟缓存
  );
  
  return data;
};

// 创建新版本后清除缓存
const createVersion = async (contentId, versionData) => {
  await api.versions.create(contentId, versionData);
  invalidateCache(`version-history-${contentId}`);
};
</script>
```

## 2. 数据采集页面优化

### 搜索过滤 - 防抖

```vue
<script setup>
import { ref } from 'vue';
import { useDebounce } from '@/composables/usePerformance';

const filters = reactive({
  platform: '',
  status: '',
  dateRange: null
});

// 使用防抖优化筛选
const handleSearch = useDebounce(() => {
  pagination.currentPage = 1;
  refreshData();
}, 300);
</script>

<template>
  <el-row :gutter="16">
    <el-col :span="5">
      <el-select 
        v-model="filters.platform" 
        @change="handleSearch"
        placeholder="选择平台"
      >
        <!-- 选项 -->
      </el-select>
    </el-col>
    <el-col :span="5">
      <el-select 
        v-model="filters.status" 
        @change="handleSearch"
        placeholder="选择状态"
      >
        <!-- 选项 -->
      </el-select>
    </el-col>
  </el-row>
</template>
```

### 采集列表 - 虚拟滚动

```vue
<script setup>
import { ref, computed } from 'vue';
import { useVirtualList } from '@/composables/usePerformance';

const collectionData = ref([/* 大量采集数据 */]);

// 虚拟滚动优化
const {
  visibleItems,
  totalHeight,
  offsetY,
  handleScroll
} = useVirtualList(collectionData, {
  itemHeight: 100,
  containerHeight: 700,
  buffer: 3
});
</script>

<template>
  <div 
    class="collection-list"
    :style="{ height: '700px', overflow: 'auto' }"
    @scroll="handleScroll"
  >
    <div :style="{ height: totalHeight + 'px', position: 'relative' }">
      <div :style="{ transform: `translateY(${offsetY}px)` }">
        <el-card
          v-for="item in visibleItems"
          :key="item.id"
          class="collection-item"
        >
          <!-- 内容 -->
        </el-card>
      </div>
    </div>
  </div>
</template>
```

### 图片预览 - 懒加载

```vue
<script setup>
import { ref, onMounted } from 'vue';
import { useLazyLoad } from '@/composables/usePerformance';

const { observe, unobserve } = useLazyLoad({
  rootMargin: '50px',
  threshold: 0.01
});

const imageRefs = ref([]);

onMounted(() => {
  // 观察所有图片
  imageRefs.value.forEach(img => {
    if (img) observe(img);
  });
});
</script>

<template>
  <div class="image-gallery">
    <img
      v-for="(image, index) in images"
      :key="image.id"
      :ref="el => imageRefs[index] = el"
      :data-src="image.url"
      :alt="image.title"
      class="lazy-image"
      src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 200'%3E%3C/svg%3E"
    />
  </div>
</template>

<style scoped>
.lazy-image {
  width: 100%;
  height: auto;
  background: #f5f5f5;
  transition: opacity 0.3s;
}

.lazy-image.loaded {
  opacity: 1;
}
</style>
```

## 3. 发布页面优化

### 发布历史 - 虚拟滚动 + 缓存

```vue
<script setup>
import { ref } from 'vue';
import { useVirtualList, useDataCache } from '@/composables/usePerformance';
import api from '@/api';

const { getCachedData, invalidateCache } = useDataCache();

// 加载发布历史（带缓存）
const loadHistory = async () => {
  const data = await getCachedData(
    'publish-history',
    () => api.publishing.getList({
      page: pagination.currentPage,
      size: pagination.pageSize
    }),
    5 * 60 * 1000 // 5分钟缓存
  );
  
  historyData.value = data.items;
  pagination.total = data.total;
};

// 虚拟滚动
const {
  visibleItems,
  totalHeight,
  offsetY,
  handleScroll
} = useVirtualList(historyData, {
  itemHeight: 60,
  containerHeight: 600
});

// 发布后清除缓存
const publishContent = async (data) => {
  await api.publishing.publish(data);
  invalidateCache('publish-history');
  await loadHistory();
};
</script>
```

### 批量操作 - 批量更新

```vue
<script setup>
import { ref } from 'vue';
import { useBatchUpdate } from '@/composables/usePerformance';

const { scheduleUpdate } = useBatchUpdate();
const selectedItems = ref([]);

// 批量选择
const handleSelectionChange = (selection) => {
  // 使用批量更新避免多次渲染
  scheduleUpdate('selection', () => {
    selectedItems.value = selection;
    updateBatchActions();
    updateSelectionCount();
  });
};

// 批量删除
const batchDelete = async () => {
  const ids = selectedItems.value.map(item => item.id);
  
  // 批量更新 UI
  scheduleUpdate('batch-delete', () => {
    // 从列表中移除已删除的项
    historyData.value = historyData.value.filter(
      item => !ids.includes(item.id)
    );
    selectedItems.value = [];
  });
  
  // 执行删除
  await api.publishing.batchDelete(ids);
};
</script>
```

## 4. 版本历史组件优化

### 版本列表 - 分页 + 缓存

```vue
<script setup>
import { ref } from 'vue';
import { useDataCache } from '@/composables/usePerformance';

const { getCachedData, invalidateCache } = useDataCache();

// 获取版本历史（带缓存）
const fetchVersionHistory = async () => {
  const cacheKey = `versions-${props.contentId}-${currentPage.value}`;
  
  const data = await getCachedData(
    cacheKey,
    async () => {
      const offset = (currentPage.value - 1) * limit.value;
      const response = await axios.get(
        `/api/versions/history/${props.contentId}`,
        { params: { limit: limit.value, offset } }
      );
      return response.data;
    },
    5 * 60 * 1000 // 5分钟缓存
  );
  
  if (data.success) {
    versions.value = data.data.versions;
    total.value = data.data.total;
  }
};

// 回滚版本后清除缓存
const restoreVersion = async (version) => {
  await axios.post('/api/versions/restore', {
    content_id: props.contentId,
    version: version.version
  });
  
  // 清除所有相关缓存
  for (let page = 1; page <= Math.ceil(total.value / limit.value); page++) {
    invalidateCache(`versions-${props.contentId}-${page}`);
  }
  
  await fetchVersionHistory();
};
</script>
```

## 5. 模板库组件优化

### 模板列表 - 虚拟滚动 + 搜索防抖

```vue
<script setup>
import { ref } from 'vue';
import { useDebounce, useVirtualList } from '@/composables/usePerformance';

const templates = ref([]);
const searchQuery = ref('');

// 搜索防抖
const handleSearch = useDebounce(() => {
  pagination.page = 1;
  loadTemplates();
}, 500);

// 虚拟滚动（网格视图）
const {
  visibleItems,
  totalHeight,
  offsetY,
  handleScroll
} = useVirtualList(templates, {
  itemHeight: 280, // 卡片高度
  containerHeight: 800,
  buffer: 2
});
</script>

<template>
  <!-- 搜索 -->
  <el-input
    v-model="searchQuery"
    @input="handleSearch"
    placeholder="搜索模板"
  />

  <!-- 虚拟滚动网格 -->
  <div 
    class="template-grid"
    @scroll="handleScroll"
  >
    <div :style="{ height: totalHeight + 'px' }">
      <div :style="{ transform: `translateY(${offsetY}px)` }">
        <el-row :gutter="16">
          <el-col
            v-for="template in visibleItems"
            :key="template.id"
            :span="6"
          >
            <el-card class="template-card">
              <!-- 模板内容 -->
            </el-card>
          </el-col>
        </el-row>
      </div>
    </div>
  </div>
</template>
```

## 6. 推荐面板组件优化

### 推荐列表 - 缓存 + 滚动优化

```vue
<script setup>
import { ref } from 'vue';
import { useDataCache, useScrollOptimization } from '@/composables/usePerformance';

const { getCachedData, invalidateCache } = useDataCache();

// 加载推荐（带缓存）
const loadRecommendations = async (refresh = false) => {
  if (refresh) {
    invalidateCache('recommendations');
  }
  
  const data = await getCachedData(
    'recommendations',
    async () => {
      const params = {
        limit: props.limit,
        category: selectedCategory.value
      };
      
      if (props.type === 'trending') {
        return await recommendationApi.getTrendingTopics(params);
      } else {
        return await recommendationApi.getRecommendedTopics(params);
      }
    },
    2 * 60 * 1000 // 2分钟缓存（推荐数据更新较快）
  );
  
  if (data.success) {
    topics.value = data.data.topics;
    totalTopics.value = data.data.total;
  }
};

// 滚动优化
useScrollOptimization((event) => {
  const { scrollTop, scrollHeight, clientHeight } = event.target;
  
  // 接近底部时加载更多
  if (scrollHeight - scrollTop - clientHeight < 100) {
    loadMore();
  }
});
</script>
```

## 7. 全局优化

### 路由懒加载

```javascript
// router/index.js
const routes = [
  {
    path: '/ai-generation',
    name: 'AIGeneration',
    component: () => import('@/views/AIGeneration.vue'),
    meta: { title: 'AI生成' }
  },
  {
    path: '/data-collection',
    name: 'DataCollection',
    component: () => import('@/views/DataCollection.vue'),
    meta: { title: '数据采集' }
  },
  {
    path: '/publishing',
    name: 'Publishing',
    component: () => import('@/views/Publishing.vue'),
    meta: { title: '内容发布' }
  }
];
```

### 组件懒加载

```vue
<script setup>
import { defineAsyncComponent } from 'vue';

// 懒加载大型组件
const VersionHistory = defineAsyncComponent(() =>
  import('@/components/VersionHistory.vue')
);

const TemplateLibrary = defineAsyncComponent(() =>
  import('@/components/TemplateLibrary.vue')
);

const RecommendationPanel = defineAsyncComponent(() =>
  import('@/components/RecommendationPanel.vue')
);
</script>
```

### 性能监控

```vue
<script setup>
import { onMounted } from 'vue';
import { usePerformanceMonitoring } from '@/composables/usePerformance';

const { metrics } = usePerformanceMonitoring();

onMounted(() => {
  // 监控性能指标
  watch(metrics, (newMetrics) => {
    console.log('Performance Metrics:', {
      fps: newMetrics.fps,
      memory: newMetrics.memory,
      loadTime: newMetrics.loadTime
    });
    
    // 性能警告
    if (newMetrics.fps < 30) {
      console.warn('Low FPS detected:', newMetrics.fps);
    }
    
    if (newMetrics.memory?.usageRatio > 90) {
      console.warn('High memory usage:', newMetrics.memory.usageRatio);
    }
  });
});
</script>
```

## 8. 内存优化

### 清理事件监听器

```vue
<script setup>
import { onMounted, onUnmounted } from 'vue';
import { useMemoryOptimization } from '@/composables/usePerformance';

const { registerCleanup } = useMemoryOptimization();

onMounted(() => {
  // 添加事件监听器
  window.addEventListener('resize', handleResize);
  window.addEventListener('scroll', handleScroll);
  
  // 注册清理任务
  registerCleanup(() => {
    window.removeEventListener('resize', handleResize);
    window.removeEventListener('scroll', handleScroll);
  });
});

// onUnmounted 时自动执行清理
</script>
```

### 取消未完成的请求

```vue
<script setup>
import { ref, onUnmounted } from 'vue';
import { useMemoryOptimization } from '@/composables/usePerformance';

const { registerCleanup } = useMemoryOptimization();
const abortController = ref(null);

const loadData = async () => {
  // 取消之前的请求
  if (abortController.value) {
    abortController.value.abort();
  }
  
  // 创建新的 AbortController
  abortController.value = new AbortController();
  
  try {
    const response = await fetch('/api/data', {
      signal: abortController.value.signal
    });
    // 处理响应
  } catch (error) {
    if (error.name === 'AbortError') {
      console.log('Request cancelled');
    }
  }
};

// 注册清理任务
registerCleanup(() => {
  if (abortController.value) {
    abortController.value.abort();
  }
});
</script>
```

## 总结

这些示例展示了如何在实际组件中应用性能优化工具：

1. **防抖**: 搜索、筛选、表单验证
2. **节流**: 滚动、窗口调整
3. **虚拟滚动**: 大列表（>100 项）
4. **懒加载**: 图片、组件、路由
5. **数据缓存**: API 响应、计算结果
6. **批量更新**: 多个 DOM 操作
7. **内存优化**: 清理资源、取消请求

按照这些示例逐步应用到现有组件中，可以显著提升应用性能和用户体验。
