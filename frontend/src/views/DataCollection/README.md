# DataCollection 组件

## 概述

DataCollection是数据采集页面，支持从微博、知乎、抖音等多个平台采集内容数据。

## 组件结构

```
DataCollection/
├── index.vue                    # 主容器组件
├── components/
│   ├── CollectionForm.vue      # 采集配置表单
│   ├── CollectionProgress.vue  # 采集进度显示
│   ├── CollectionHistory.vue   # 采集历史记录
│   └── PlatformSelector.vue    # 平台选择器
└── composables/
    └── useDataCollection.js    # 采集逻辑（已移至全局）
```

## 使用示例

```vue
<template>
  <DataCollection />
</template>

<script setup>
import DataCollection from '@/views/DataCollection/index.vue'
</script>
```

## 子组件

### CollectionForm

采集配置表单组件。

**Props:**
```typescript
interface CollectionFormProps {
  modelValue: {
    platforms: Array<string>
    keywords: string
    count: number
    dateRange?: [Date, Date]
  }
}
```

**Events:**
- `update:modelValue` - 更新表单数据
- `submit` - 提交表单

**使用示例:**
```vue
<CollectionForm 
  v-model="collectionForm"
  @submit="handleSubmit"
/>
```

### CollectionProgress

采集进度显示组件。

**Props:**
```typescript
interface CollectionProgressProps {
  collecting: boolean
  progress: number
  currentPlatform?: string
  collectedCount: number
  totalCount: number
}
```

**Events:**
- `stop` - 停止采集

**使用示例:**
```vue
<CollectionProgress 
  :collecting="collecting"
  :progress="progress"
  :collected-count="collectedCount"
  :total-count="totalCount"
  @stop="handleStop"
/>
```

### CollectionHistory

采集历史记录组件。

**Props:**
```typescript
interface CollectionHistoryProps {
  items: Array<{
    id: number
    platform: string
    keywords: string
    count: number
    status: 'success' | 'failed' | 'partial'
    createdAt: string
  }>
  loading?: boolean
}
```

**Events:**
- `view` - 查看详情
- `delete` - 删除记录
- `retry` - 重试采集

**使用示例:**
```vue
<CollectionHistory 
  :items="history"
  :loading="loading"
  @view="handleView"
  @delete="handleDelete"
  @retry="handleRetry"
/>
```

### PlatformSelector

平台选择器组件。

**Props:**
```typescript
interface PlatformSelectorProps {
  modelValue: Array<string>
  platforms: Array<{
    id: string
    name: string
    icon: string
    enabled: boolean
  }>
}
```

**Events:**
- `update:modelValue` - 更新选中的平台

**使用示例:**
```vue
<PlatformSelector 
  v-model="selectedPlatforms"
  :platforms="availablePlatforms"
/>
```

## Composable

### useDataCollection

管理数据采集的状态和逻辑。

**位置:** `frontend/src/composables/useDataCollection.js`

**返回值:**
```typescript
{
  collectionForm: Ref<CollectionForm>
  collecting: Ref<boolean>
  progress: Ref<number>
  history: Ref<Array<CollectionRecord>>
  error: Ref<Error | null>
  
  startCollection: () => Promise<void>
  stopCollection: () => void
  loadHistory: () => Promise<void>
  deleteRecord: (id: number) => Promise<void>
  retryCollection: (id: number) => Promise<void>
}
```

**使用示例:**
```javascript
import { useDataCollection } from '@/composables/useDataCollection'

const {
  collectionForm,
  collecting,
  progress,
  history,
  startCollection,
  stopCollection
} = useDataCollection()

// 开始采集
const handleStart = async () => {
  try {
    await startCollection()
  } catch (error) {
    console.error('Collection failed:', error)
  }
}

// 停止采集
const handleStop = () => {
  stopCollection()
}
```

## API

### 数据接口

- `POST /api/data-collection/start` - 开始采集
- `POST /api/data-collection/stop` - 停止采集
- `GET /api/data-collection/progress` - 获取采集进度
- `GET /api/data-collection/history` - 获取采集历史
- `DELETE /api/data-collection/history/:id` - 删除历史记录
- `POST /api/data-collection/retry/:id` - 重试采集

### 请求示例

**开始采集:**
```javascript
POST /api/data-collection/start
{
  "platforms": ["weibo", "zhihu"],
  "keywords": "人工智能",
  "count": 50,
  "dateRange": ["2024-01-01", "2024-01-31"]
}
```

**响应:**
```javascript
{
  "success": true,
  "data": {
    "taskId": "task_123",
    "status": "running"
  }
}
```

## 测试

运行测试:
```bash
npm run test -- DataCollection
```

测试文件位置:
- `frontend/tests/unit/DataCollection.integration.spec.js`
- `frontend/tests/unit/useDataCollection.spec.js`
- `frontend/tests/unit/CollectionForm.spec.js`

## 性能优化

- 采集历史列表使用虚拟滚动（超过100条记录时）
- 进度更新使用节流（每500ms更新一次）
- 使用WebSocket实时推送采集进度

## 错误处理

常见错误及处理:

1. **平台连接失败**
   - 检查平台配置是否正确
   - 检查网络连接
   - 查看平台API状态

2. **采集超时**
   - 减少采集数量
   - 检查关键词是否过于宽泛
   - 分批次采集

3. **API限流**
   - 等待一段时间后重试
   - 调整采集频率
   - 使用多个API密钥轮换

## 相关文档

- [组件文档](../../../docs/frontend/components-documentation.md)
- [爬虫配置指南](../../../docs/guides/crawler-configuration.md)
- [Vue 3最佳实践](../../../docs/frontend/vue3-best-practices.md)
