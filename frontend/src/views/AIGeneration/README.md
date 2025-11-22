# AIGeneration 组件

## 概述

AIGeneration是AI内容生成页面，支持基于采集的数据使用AI模型生成高质量内容。

## 组件结构

```
AIGeneration/
├── index.vue                      # 主容器组件
├── components/
│   ├── DataSourceSelector.vue    # 数据源选择
│   ├── GenerationForm.vue        # 生成配置表单
│   ├── GenerationResult.vue      # 生成结果展示
│   └── GenerationHistory.vue     # 生成历史记录
└── composables/
    └── useAIGeneration.js        # 生成逻辑（已移至全局）
```

## 使用示例

```vue
<template>
  <AIGeneration />
</template>

<script setup>
import AIGeneration from '@/views/AIGeneration/index.vue'
</script>
```

## 子组件

### DataSourceSelector

数据源选择组件。

**Props:**
```typescript
interface DataSourceSelectorProps {
  modelValue: Array<number>
  sources: Array<{
    id: number
    title: string
    platform: string
    content: string
    createdAt: string
  }>
}
```

**Events:**
- `update:modelValue` - 更新选中的数据源

**使用示例:**
```vue
<DataSourceSelector 
  v-model="selectedSources"
  :sources="availableSources"
/>
```

### GenerationForm

生成配置表单组件。

**Props:**
```typescript
interface GenerationFormProps {
  modelValue: {
    model: string
    prompt: string
    temperature: number
    maxTokens: number
    style?: string
  }
  models: Array<{
    id: string
    name: string
    enabled: boolean
  }>
}
```

**Events:**
- `update:modelValue` - 更新表单数据
- `submit` - 提交生成请求

**使用示例:**
```vue
<GenerationForm 
  v-model="generateForm"
  :models="aiModels"
  @submit="handleGenerate"
/>
```

### GenerationResult

生成结果展示组件。

**Props:**
```typescript
interface GenerationResultProps {
  result: {
    content: string
    model: string
    tokens: number
    cost: number
    createdAt: string
  } | null
  generating: boolean
}
```

**Events:**
- `save` - 保存结果
- `regenerate` - 重新生成
- `copy` - 复制内容
- `edit` - 编辑内容

**使用示例:**
```vue
<GenerationResult 
  :result="generationResult"
  :generating="generating"
  @save="handleSave"
  @regenerate="handleRegenerate"
  @copy="handleCopy"
/>
```

### GenerationHistory

生成历史记录组件。

**Props:**
```typescript
interface GenerationHistoryProps {
  items: Array<{
    id: number
    content: string
    model: string
    prompt: string
    tokens: number
    cost: number
    createdAt: string
  }>
  loading?: boolean
}
```

**Events:**
- `view` - 查看详情
- `delete` - 删除记录
- `reuse` - 复用配置

**使用示例:**
```vue
<GenerationHistory 
  :items="history"
  :loading="loading"
  @view="handleView"
  @delete="handleDelete"
  @reuse="handleReuse"
/>
```

## Composable

### useAIGeneration

管理AI生成的状态和逻辑。

**位置:** `frontend/src/composables/useAIGeneration.js`

**返回值:**
```typescript
{
  generateForm: Ref<GenerateForm>
  generating: Ref<boolean>
  result: Ref<GenerationResult | null>
  history: Ref<Array<GenerationRecord>>
  error: Ref<Error | null>
  
  generate: () => Promise<void>
  regenerate: () => Promise<void>
  saveResult: () => Promise<void>
  loadHistory: () => Promise<void>
  deleteRecord: (id: number) => Promise<void>
}
```

**使用示例:**
```javascript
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
```

## API

### 数据接口

- `POST /api/ai-generation/generate` - 生成内容
- `GET /api/ai-generation/history` - 获取生成历史
- `POST /api/ai-generation/save` - 保存生成结果
- `DELETE /api/ai-generation/history/:id` - 删除历史记录
- `GET /api/data-collection/sources` - 获取可用数据源

### 请求示例

**生成内容:**
```javascript
POST /api/ai-generation/generate
{
  "model": "gpt-4",
  "sources": [1, 2, 3],
  "prompt": "基于以下内容生成一篇文章",
  "temperature": 0.7,
  "maxTokens": 2000,
  "style": "professional"
}
```

**响应:**
```javascript
{
  "success": true,
  "data": {
    "content": "生成的内容...",
    "model": "gpt-4",
    "tokens": 1500,
    "cost": 0.03,
    "createdAt": "2024-01-15T10:30:00Z"
  }
}
```

## 测试

运行测试:
```bash
npm run test -- AIGeneration
```

测试文件位置:
- `frontend/tests/unit/AIGeneration.integration.spec.js`
- `frontend/tests/unit/useAIGeneration.spec.js`

## 性能优化

- 生成历史使用虚拟滚动
- 结果内容使用`shallowRef`避免深层响应式
- 使用防抖处理表单输入
- 流式输出支持（逐字显示生成内容）

## 成本控制

1. **Token估算**
   - 在生成前估算token消耗
   - 显示预估成本
   - 设置token上限

2. **模型选择**
   - 根据任务复杂度选择合适的模型
   - 简单任务使用较小的模型
   - 复杂任务使用更强大的模型

3. **缓存机制**
   - 相似请求使用缓存结果
   - 减少重复生成

## 错误处理

常见错误及处理:

1. **API密钥无效**
   - 检查AI模型配置
   - 更新API密钥
   - 联系管理员

2. **Token超限**
   - 减少输入内容
   - 降低maxTokens设置
   - 分批次生成

3. **内容过滤**
   - 检查输入内容是否违规
   - 调整prompt
   - 使用其他模型

4. **生成超时**
   - 检查网络连接
   - 减少生成长度
   - 重试请求

## 提示词优化建议

1. **明确目标**
   ```
   ❌ "写一篇文章"
   ✅ "基于以下微博内容，写一篇800字的科技评论文章，风格专业，面向技术从业者"
   ```

2. **提供上下文**
   ```
   ✅ "你是一位资深科技记者，擅长分析行业趋势。请基于以下内容..."
   ```

3. **指定格式**
   ```
   ✅ "请按以下格式输出：
   1. 标题（不超过20字）
   2. 摘要（100字）
   3. 正文（800字）
   4. 结论（100字）"
   ```

4. **设置约束**
   ```
   ✅ "要求：
   - 使用简体中文
   - 避免使用专业术语
   - 保持客观中立
   - 不要包含个人观点"
   ```

## 相关文档

- [组件文档](../../../docs/frontend/components-documentation.md)
- [AI模型使用指南](../../../docs/guides/ai-model-usage.md)
- [Vue 3最佳实践](../../../docs/frontend/vue3-best-practices.md)
