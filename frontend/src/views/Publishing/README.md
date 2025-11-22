# Publishing 组件

## 概述

Publishing是内容发布页面，支持将生成的内容发布到微博、知乎、抖音等多个平台。

## 组件结构

```
Publishing/
├── index.vue                    # 主容器组件
├── components/
│   ├── PlatformSelector.vue    # 平台选择器
│   ├── ContentEditor.vue       # 内容编辑器
│   ├── PublishPreview.vue      # 发布预览
│   └── PublishHistory.vue      # 发布历史
└── composables/
    └── usePublishing.js        # 发布逻辑（已移至全局）
```

## 使用示例

```vue
<template>
  <Publishing />
</template>

<script setup>
import Publishing from '@/views/Publishing/index.vue'
</script>
```

## 子组件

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
    configured: boolean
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

### ContentEditor

内容编辑器组件。

**Props:**
```typescript
interface ContentEditorProps {
  modelValue: {
    title: string
    content: string
    tags: Array<string>
    images: Array<string>
  }
  platform?: string
}
```

**Events:**
- `update:modelValue` - 更新内容
- `upload:image` - 上传图片

**使用示例:**
```vue
<ContentEditor 
  v-model="publishContent"
  :platform="currentPlatform"
  @upload:image="handleImageUpload"
/>
```

### PublishPreview

发布预览组件。

**Props:**
```typescript
interface PublishPreviewProps {
  content: {
    title: string
    content: string
    tags: Array<string>
    images: Array<string>
  }
  platform: string
}
```

**使用示例:**
```vue
<PublishPreview 
  :content="publishContent"
  :platform="selectedPlatform"
/>
```

### PublishHistory

发布历史记录组件。

**Props:**
```typescript
interface PublishHistoryProps {
  items: Array<{
    id: number
    title: string
    platforms: Array<string>
    status: 'success' | 'failed' | 'partial'
    publishedAt: string
  }>
  loading?: boolean
}
```

**Events:**
- `view` - 查看详情
- `delete` - 删除记录
- `republish` - 重新发布

**使用示例:**
```vue
<PublishHistory 
  :items="history"
  :loading="loading"
  @view="handleView"
  @delete="handleDelete"
  @republish="handleRepublish"
/>
```

## Composable

### usePublishing

管理内容发布的状态和逻辑。

**位置:** `frontend/src/composables/usePublishing.js`

**返回值:**
```typescript
{
  publishForm: Ref<PublishForm>
  publishing: Ref<boolean>
  history: Ref<Array<PublishRecord>>
  error: Ref<Error | null>
  
  publish: () => Promise<void>
  saveDraft: () => Promise<void>
  loadHistory: () => Promise<void>
  deleteRecord: (id: number) => Promise<void>
  republish: (id: number) => Promise<void>
}
```

**使用示例:**
```javascript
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
```

## API

### 数据接口

- `POST /api/publishing/publish` - 发布内容
- `POST /api/publishing/draft` - 保存草稿
- `GET /api/publishing/history` - 获取发布历史
- `DELETE /api/publishing/history/:id` - 删除历史记录
- `POST /api/publishing/republish/:id` - 重新发布
- `POST /api/publishing/upload-image` - 上传图片

### 请求示例

**发布内容:**
```javascript
POST /api/publishing/publish
{
  "platforms": ["weibo", "zhihu"],
  "title": "文章标题",
  "content": "文章内容...",
  "tags": ["科技", "AI"],
  "images": ["https://example.com/image1.jpg"],
  "publishAt": "2024-01-15T10:00:00Z" // 可选，定时发布
}
```

**响应:**
```javascript
{
  "success": true,
  "data": {
    "id": 123,
    "results": {
      "weibo": {
        "success": true,
        "postId": "weibo_123",
        "url": "https://weibo.com/..."
      },
      "zhihu": {
        "success": true,
        "postId": "zhihu_456",
        "url": "https://zhihu.com/..."
      }
    }
  }
}
```

## 测试

运行测试:
```bash
npm run test -- Publishing
```

测试文件位置:
- `frontend/tests/unit/Publishing.integration.spec.js`
- `frontend/tests/unit/usePublishing.spec.js`

## 性能优化

- 发布历史使用虚拟滚动
- 图片上传使用压缩和懒加载
- 内容编辑使用防抖
- 草稿自动保存（每30秒）

## 平台特性支持

### 微博
- 最大字数：2000字
- 图片数量：最多9张
- 支持话题标签
- 支持@用户

### 知乎
- 支持Markdown格式
- 支持代码块
- 支持数学公式
- 图片无限制

### 抖音
- 视频为主
- 标题最多55字
- 支持话题标签
- 支持@用户

## 内容审核

发布前自动检查：

1. **敏感词过滤**
   - 检测政治敏感词
   - 检测违禁词
   - 提供替换建议

2. **格式检查**
   - 检查字数限制
   - 检查图片数量
   - 检查链接有效性

3. **质量评估**
   - 标题吸引力
   - 内容可读性
   - SEO优化建议

## 错误处理

常见错误及处理:

1. **平台认证失败**
   - 检查平台配置
   - 重新授权
   - 更新访问令牌

2. **内容违规**
   - 查看违规原因
   - 修改内容
   - 申诉处理

3. **发布失败**
   - 检查网络连接
   - 检查平台状态
   - 重试发布

4. **图片上传失败**
   - 检查图片大小
   - 检查图片格式
   - 压缩后重试

## 定时发布

支持定时发布功能：

```javascript
// 设置定时发布
publishForm.value.publishAt = new Date('2024-01-15T10:00:00')

// 发布
await publish()
```

定时任务会在后端执行，前端可以查看和管理定时任务。

## 草稿管理

自动保存草稿：

```javascript
// 启用自动保存
const { enableAutoSave, disableAutoSave } = usePublishing()

// 开启自动保存（每30秒）
enableAutoSave()

// 关闭自动保存
disableAutoSave()
```

## 批量发布

支持批量发布多篇内容：

```javascript
// 批量发布
const batchPublish = async (contents) => {
  for (const content of contents) {
    await publish(content)
  }
}
```

## 相关文档

- [组件文档](../../../docs/frontend/components-documentation.md)
- [平台配置指南](../../../docs/guides/platform-configuration.md)
- [Vue 3最佳实践](../../../docs/frontend/vue3-best-practices.md)
