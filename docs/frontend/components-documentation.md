# 前端组件文档

## 概述

本文档提供项目中所有重构后组件的详细说明，包括使用示例、API文档和最佳实践。

## 目录结构

```
frontend/src/
├── views/                      # 页面级组件
│   ├── Dashboard/             # 仪表板
│   ├── Settings/              # 设置页面
│   ├── DataCollection/        # 数据采集
│   ├── AIGeneration/          # AI生成
│   └── Publishing/            # 内容发布
├── components/                # 全局组件
│   ├── APIConfig/            # API配置
│   └── ...
└── composables/              # 组合式函数
    ├── useDataCollection.js
    ├── useAIGeneration.js
    └── ...
```

## 页面组件

### Dashboard (仪表板)

**位置**: `frontend/src/views/Dashboard/`

**描述**: 系统仪表板，展示统计数据、图表和最近活动。

**子组件**:
- `StatsCards.vue` - 统计卡片
- `ChartsSection.vue` - 图表区域
- `RecentActivity.vue` - 最近活动列表

**Composable**:
- `useDashboardData.js` - 仪表板数据管理

**使用示例**:

```vue
<template>
  <Dashboard />
</template>

<script setup>
import Dashboard from '@/views/Dashboard/index.vue'
</script>
```

**相关文档**: [Dashboard README](../../frontend/src/views/Dashboard/README.md)

---

### Settings (设置)

**位置**: `frontend/src/views/Settings/`

**描述**: 系统设置页面，包含AI模型配置、平台配置和系统参数配置。

**子组件**:
- `AIModelConfig.vue` - AI模型配置
- `PlatformConfig.vue` - 平台配置
- `SystemConfig.vue` - 系统配置
- `DataCollectionAPIConfig.vue` - 数据采集API配置

**Composable**:
- `useSettingsData.js` - 设置数据管理

**使用示例**:

```vue
<template>
  <Settings />
</template>

<script setup>
import Settings from '@/views/Settings/index.vue'
</script>
```

**相关文档**: [Settings README](../../frontend/src/views/Settings/README.md)

---

### DataCollection (数据采集)

**位置**: `frontend/src/views/DataCollection/`

**描述**: 数据采集页面，支持从多个平台采集内容。

**子组件**:
- `CollectionForm.vue` - 采集配置表单
- `CollectionProgress.vue` - 采集进度显示
- `CollectionHistory.vue` - 采集历史记录
- `PlatformSelector.vue` - 平台选择器

**Composable**:
- `useDataCollection.js` - 数据采集逻辑

**使用示例**:

```vue
<template>
  <DataCollection />
</template>

<script setup>
import DataCollection from '@/views/DataCollection/index.vue'
</script>
```

**相关文档**: [DataCollection README](../../frontend/src/views/DataCollection/README.md)

---

### AIGeneration (AI生成)

**位置**: `frontend/src/views/AIGeneration/`

**描述**: AI内容生成页面，支持基于采集数据生成内容。

**子组件**:
- `DataSourceSelector.vue` - 数据源选择
- `GenerationForm.vue` - 生成配置表单
- `GenerationResult.vue` - 生成结果展示
- `GenerationHistory.vue` - 生成历史记录

**Composable**:
- `useAIGeneration.js` - AI生成逻辑

**使用示例**:

```vue
<template>
  <AIGeneration />
</template>

<script setup>
import AIGeneration from '@/views/AIGeneration/index.vue'
</script>
```

**相关文档**: [AIGeneration README](../../frontend/src/views/AIGeneration/README.md)

---

### Publishing (内容发布)

**位置**: `frontend/src/views/Publishing/`

**描述**: 内容发布页面，支持发布到多个平台。

**子组件**:
- `PlatformSelector.vue` - 平台选择器
- `ContentEditor.vue` - 内容编辑器
- `PublishPreview.vue` - 发布预览
- `PublishHistory.vue` - 发布历史

**Composable**:
- `usePublishing.js` - 发布逻辑

**使用示例**:

```vue
<template>
  <Publishing />
</template>

<script setup>
import Publishing from '@/views/Publishing/index.vue'
</script>
```

**相关文档**: [Publishing README](../../frontend/src/views/Publishing/README.md)

---

## 全局组件

### APIConfig

**位置**: `frontend/src/components/APIConfig/`

**描述**: API配置组件，用于管理第三方服务配置。

**子组件**:
- `ServiceCard.vue` - 服务配置卡片
- `ConfigForm.vue` - 配置表单
- `TestPanel.vue` - API测试面板

**Props**:

```typescript
interface APIConfigProps {
  services?: Array<Service>
}

interface Service {
  id: string
  name: string
  type: 'jina' | 'juhe' | 'dify'
  config: Record<string, any>
  enabled: boolean
}
```

**Events**:
- `update:service` - 更新服务配置
- `test:service` - 测试服务连接

**使用示例**:

```vue
<template>
  <APIConfig 
    :services="services"
    @update:service="handleUpdate"
    @test:service="handleTest"
  />
</template>

<script setup>
import APIConfig from '@/components/APIConfig/index.vue'
import { ref } from 'vue'

const services = ref([
  {
    id: '1',
    name: 'Jina API',
    type: 'jina',
    config: { apiKey: '' },
    enabled: true
  }
])

const handleUpdate = (service) => {
  console.log('Update service:', service)
}

const handleTest = (serviceId) => {
  console.log('Test service:', serviceId)
}
</script>
```

---

## Composables

### useDataCollection

**位置**: `frontend/src/composables/useDataCollection.js`

**描述**: 数据采集逻辑的组合式函数。

**返回值**:

```typescript
interface UseDataCollectionReturn {
  // 状态
  collectionForm: Ref<CollectionForm>
  collecting: Ref<boolean>
  progress: Ref<number>
  history: Ref<Array<CollectionRecord>>
  error: Ref<Error | null>
  
  // 方法
  startCollection: () => Promise<void>
  stopCollection: () => void
  loadHistory: () => Promise<void>
  deleteRecord: (id: number) => Promise<void>
}
```

**使用示例**:

```vue
<script setup>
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
</script>
```

---

### useAIGeneration

**位置**: `frontend/src/composables/useAIGeneration.js`

**描述**: AI内容生成逻辑的组合式函数。

**返回值**:

```typescript
interface UseAIGenerationReturn {
  // 状态
  generateForm: Ref<GenerateForm>
  generating: Ref<boolean>
  result: Ref<GenerationResult | null>
  history: Ref<Array<GenerationRecord>>
  error: Ref<Error | null>
  
  // 方法
  generate: () => Promise<void>
  regenerate: () => Promise<void>
  saveResult: () => Promise<void>
  loadHistory: () => Promise<void>
}
```

**使用示例**:

```vue
<script setup>
import { useAIGeneration } from '@/composables/useAIGeneration'

const {
  generateForm,
  generating,
  result,
  generate,
  saveResult
} = useAIGeneration()

// 生成内容
const handleGenerate = async () => {
  try {
    await generate()
  } catch (error) {
    console.error('Generation failed:', error)
  }
}

// 保存结果
const handleSave = async () => {
  try {
    await saveResult()
  } catch (error) {
    console.error('Save failed:', error)
  }
}
</script>
```

---

### usePublishing

**位置**: `frontend/src/composables/usePublishing.js`

**描述**: 内容发布逻辑的组合式函数。

**返回值**:

```typescript
interface UsePublishingReturn {
  // 状态
  publishForm: Ref<PublishForm>
  publishing: Ref<boolean>
  history: Ref<Array<PublishRecord>>
  error: Ref<Error | null>
  
  // 方法
  publish: () => Promise<void>
  saveDraft: () => Promise<void>
  loadHistory: () => Promise<void>
  deleteRecord: (id: number) => Promise<void>
}
```

**使用示例**:

```vue
<script setup>
import { usePublishing } from '@/composables/usePublishing'

const {
  publishForm,
  publishing,
  publish,
  saveDraft
} = usePublishing()

// 发布内容
const handlePublish = async () => {
  try {
    await publish()
  } catch (error) {
    console.error('Publish failed:', error)
  }
}

// 保存草稿
const handleSaveDraft = async () => {
  try {
    await saveDraft()
  } catch (error) {
    console.error('Save draft failed:', error)
  }
}
</script>
```

---

### useSettingsData

**位置**: `frontend/src/views/Settings/composables/useSettingsData.js`

**描述**: 设置数据管理的组合式函数。

**返回值**:

```typescript
interface UseSettingsDataReturn {
  // 状态
  loading: Ref<boolean>
  aiModels: Ref<Array<AIModel>>
  platforms: Ref<Array<Platform>>
  systemConfig: Ref<SystemConfig>
  
  // 方法
  loadAIModels: () => Promise<void>
  updateAIModel: (model: AIModel) => Promise<void>
  deleteAIModel: (id: number) => Promise<void>
  loadPlatforms: () => Promise<void>
  updatePlatform: (platform: Platform) => Promise<void>
}
```

**使用示例**:

```vue
<script setup>
import { useSettingsData } from '@/views/Settings/composables/useSettingsData'

const {
  loading,
  aiModels,
  loadAIModels,
  updateAIModel
} = useSettingsData()

// 加载AI模型
onMounted(async () => {
  await loadAIModels()
})

// 更新模型
const handleUpdate = async (model) => {
  try {
    await updateAIModel(model)
  } catch (error) {
    console.error('Update failed:', error)
  }
}
</script>
```

---

### useDashboardData

**位置**: `frontend/src/views/Dashboard/composables/useDashboardData.js`

**描述**: 仪表板数据管理的组合式函数。

**返回值**:

```typescript
interface UseDashboardDataReturn {
  // 状态
  loading: Ref<boolean>
  stats: Ref<DashboardStats>
  chartData: Ref<ChartData>
  recentActivity: Ref<Array<Activity>>
  
  // 方法
  loadStats: () => Promise<void>
  loadChartData: () => Promise<void>
  loadRecentActivity: () => Promise<void>
  refresh: () => Promise<void>
}
```

**使用示例**:

```vue
<script setup>
import { useDashboardData } from '@/views/Dashboard/composables/useDashboardData'

const {
  loading,
  stats,
  chartData,
  recentActivity,
  refresh
} = useDashboardData()

// 刷新数据
const handleRefresh = async () => {
  try {
    await refresh()
  } catch (error) {
    console.error('Refresh failed:', error)
  }
}
</script>
```

---

## 组件开发指南

### 创建新组件

1. **确定组件位置**
   - 页面专属组件 → `views/[PageName]/components/`
   - 全局可复用组件 → `components/`

2. **使用组件模板**
   ```bash
   # 复制模板
   cp frontend/src/templates/component.template.vue frontend/src/components/MyComponent.vue
   ```

3. **定义Props和Emits**
   ```vue
   <script setup>
   const props = defineProps({
     title: {
       type: String,
       required: true
     }
   })
   
   const emit = defineEmits(['update', 'delete'])
   </script>
   ```

4. **编写测试**
   ```bash
   # 复制测试模板
   cp frontend/src/templates/test.template.spec.js frontend/tests/unit/MyComponent.spec.js
   ```

### 创建Composable

1. **确定Composable位置**
   - 页面专属逻辑 → `views/[PageName]/composables/`
   - 全局可复用逻辑 → `composables/`

2. **使用Composable模板**
   ```bash
   # 复制模板
   cp frontend/src/templates/composable.template.js frontend/src/composables/useMyFeature.js
   ```

3. **遵循命名规范**
   - 使用`use`前缀
   - 使用驼峰命名法
   - 名称应描述功能

4. **编写测试**
   ```bash
   # 复制测试模板
   cp frontend/src/templates/composable-test.template.spec.js frontend/tests/unit/useMyFeature.spec.js
   ```

## 测试指南

### 组件测试

```javascript
import { mount } from '@vue/test-utils'
import { describe, it, expect } from 'vitest'
import MyComponent from '@/components/MyComponent.vue'

describe('MyComponent', () => {
  it('should render correctly', () => {
    const wrapper = mount(MyComponent, {
      props: { title: 'Test' }
    })
    expect(wrapper.text()).toContain('Test')
  })
  
  it('should emit event on click', async () => {
    const wrapper = mount(MyComponent)
    await wrapper.find('button').trigger('click')
    expect(wrapper.emitted('update')).toBeTruthy()
  })
})
```

### Composable测试

```javascript
import { describe, it, expect } from 'vitest'
import { useMyFeature } from '@/composables/useMyFeature'

describe('useMyFeature', () => {
  it('should initialize correctly', () => {
    const { data, loading } = useMyFeature()
    expect(data.value).toBeNull()
    expect(loading.value).toBe(false)
  })
  
  it('should load data', async () => {
    const { data, loadData } = useMyFeature()
    await loadData()
    expect(data.value).not.toBeNull()
  })
})
```

## 性能优化建议

1. **使用虚拟滚动处理大列表**
2. **使用`v-memo`优化列表渲染**
3. **使用`shallowRef`处理大型数据**
4. **使用`computed`缓存计算结果**
5. **使用组件懒加载**
6. **使用`KeepAlive`缓存组件**

详见: [Vue 3最佳实践文档](./vue3-best-practices.md)

## 相关文档

- [组件重构指南](./component-refactoring-guide.md)
- [Vue 3最佳实践](./vue3-best-practices.md)
- [Composable使用指南](./composables-guide.md)
- [测试指南](../../frontend/tests/TEST_SETUP_GUIDE.md)

## 更新日志

### 2024-01 - 组件重构完成
- 完成Dashboard、Settings、DataCollection、AIGeneration、Publishing页面重构
- 创建对应的Composable函数
- 添加单元测试和集成测试
- 更新文档

---

**最后更新**: 2024-01
**维护者**: 前端开发团队
