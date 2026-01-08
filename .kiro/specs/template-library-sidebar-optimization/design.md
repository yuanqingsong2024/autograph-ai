# Design Document: 模板库弹窗与侧边栏优化

## Overview

本设计文档描述了内容模板库弹窗优化和 AI 生成页面侧边栏内容丰富的技术实现方案。主要目标是：

1. 优化模板库弹窗的视觉效果和交互体验
2. 为 AI 生成页面添加完善的侧边栏功能（帮助文档、快速模板）
3. 实现模板组件的复用，保持创作中心和 AI 生成页面的一致性
4. 提供系统预设模板，提升新用户体验

## Architecture

### 组件架构

```
┌─────────────────────────────────────────────────────────────┐
│                    AI Generation Page                        │
├─────────────────────────────────┬───────────────────────────┤
│                                 │                           │
│     Main Content Area           │    Sidebar                │
│     ┌─────────────────────┐     │    ┌─────────────────┐   │
│     │ GenerationForm      │     │    │ QuickTemplates  │   │
│     └─────────────────────┘     │    ├─────────────────┤   │
│     ┌─────────────────────┐     │    │ HelpDocPanel    │   │
│     │ GenerationResult    │     │    ├─────────────────┤   │
│     └─────────────────────┘     │    │ HistoryPanel    │   │
│                                 │    └─────────────────┘   │
└─────────────────────────────────┴───────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│              Template Library Dialog (Shared)                │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────────────────────────────┐ │
│  │ FilterPanel  │  │ TemplateGrid                         │ │
│  │ - Search     │  │ ┌────────┐ ┌────────┐ ┌────────┐    │ │
│  │ - Category   │  │ │Template│ │Template│ │Template│    │ │
│  │ - Tags       │  │ │ Card   │ │ Card   │ │ Card   │    │ │
│  └──────────────┘  │ └────────┘ └────────┘ └────────┘    │ │
│                    └──────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### 数据流

```mermaid
graph TD
    A[用户操作] --> B{操作类型}
    B -->|打开模板库| C[加载模板列表]
    B -->|应用模板| D[填充表单数据]
    B -->|查看帮助| E[展开帮助面板]
    
    C --> F[系统模板 + 用户模板]
    F --> G[渲染模板网格]
    
    D --> H[更新表单状态]
    H --> I[记录使用历史]
    I --> J[更新快速模板面板]
    
    E --> K[显示帮助内容]
    K --> L[保存展开偏好]
```

## Components and Interfaces

### 1. TemplateLibraryEnhanced 组件

增强版模板库组件，支持多种显示模式。

```typescript
interface TemplateLibraryProps {
  // 显示模式：dialog(弹窗) | sidebar(侧边栏) | embedded(内嵌)
  mode: 'dialog' | 'sidebar' | 'embedded'
  // 是否显示系统模板
  showSystemTemplates: boolean
  // 选中的分类
  selectedCategory?: string
  // 最大显示数量（侧边栏模式）
  maxItems?: number
}

interface TemplateLibraryEmits {
  // 应用模板
  (e: 'apply', template: Template, variables: Record<string, string>): void
  // 关闭弹窗
  (e: 'close'): void
}
```

### 2. QuickTemplatePanel 组件

侧边栏快速模板面板。

```typescript
interface QuickTemplatePanelProps {
  // 最近使用的模板
  recentTemplates: Template[]
  // 推荐模板
  recommendedTemplates: Template[]
  // 是否折叠
  collapsed: boolean
}

interface QuickTemplatePanelEmits {
  // 应用模板
  (e: 'apply', template: Template): void
  // 打开完整模板库
  (e: 'open-library'): void
  // 切换折叠状态
  (e: 'toggle-collapse'): void
}
```

### 3. HelpDocPanel 组件

帮助文档面板。

```typescript
interface HelpDocPanelProps {
  // 是否展开
  expanded: boolean
  // 当前高亮的步骤
  highlightStep?: number
}

interface HelpDocPanelEmits {
  // 切换展开状态
  (e: 'toggle'): void
  // 点击步骤
  (e: 'step-click', stepIndex: number): void
}

interface HelpSection {
  id: string
  title: string
  icon: string
  content: string | HelpStep[]
}

interface HelpStep {
  step: number
  title: string
  description: string
  targetSelector?: string
}
```

### 4. AIGenerationSidebar 组件

AI 生成页面侧边栏容器。

```typescript
interface AIGenerationSidebarProps {
  // 是否显示
  visible: boolean
  // 面板展开状态
  panelStates: {
    templates: boolean
    help: boolean
    history: boolean
  }
}

interface AIGenerationSidebarEmits {
  // 应用模板
  (e: 'apply-template', template: Template): void
  // 打开模板库
  (e: 'open-library'): void
  // 面板状态变化
  (e: 'panel-change', panel: string, expanded: boolean): void
}
```

## Data Models

### Template 模型

```typescript
interface Template {
  id: string
  name: string
  description: string
  // 模板类型：system(系统) | user(用户)
  type: 'system' | 'user'
  // 内容类型
  contentType: string
  // 写作风格
  style: string
  // 目标平台
  platform: string
  // 模板内容
  templateContent: string
  // 变量定义
  variables: TemplateVariable[]
  // 标签
  tags: string[]
  // 分类
  category: string
  // 使用次数
  usageCount: number
  // 评分
  rating: number
  // 缩略图
  thumbnail?: string
  // 示例内容
  exampleContent?: string
  // 适用场景
  scenarios?: string[]
  // 创建时间
  createdAt: string
  // 更新时间
  updatedAt: string
}

interface TemplateVariable {
  name: string
  label: string
  type: 'text' | 'select' | 'number'
  required: boolean
  defaultValue?: string
  options?: string[]
}
```

### 用户偏好模型

```typescript
interface UserTemplatePreferences {
  // 最近使用的模板 ID 列表
  recentTemplateIds: string[]
  // 收藏的模板 ID 列表
  favoriteTemplateIds: string[]
  // 面板展开状态
  panelStates: {
    templates: boolean
    help: boolean
    history: boolean
  }
  // 帮助文档是否已读
  helpDocRead: boolean
  // 上次使用的分类
  lastCategory?: string
}
```

### 系统预设模板数据

```typescript
const SYSTEM_TEMPLATES: Template[] = [
  {
    id: 'sys-article-professional',
    name: '专业文章模板',
    description: '适用于行业分析、深度报道等专业内容',
    type: 'system',
    contentType: 'article',
    style: 'professional',
    platform: 'wechat',
    category: '文章',
    tags: ['专业', '深度', '分析'],
    scenarios: ['行业报告', '市场分析', '技术解读'],
    // ...
  },
  {
    id: 'sys-social-casual',
    name: '社交媒体轻松文案',
    description: '适用于微博、小红书等社交平台的轻松内容',
    type: 'system',
    contentType: 'social',
    style: 'casual',
    platform: 'weibo',
    category: '社交媒体',
    tags: ['轻松', '互动', '日常'],
    // ...
  },
  {
    id: 'sys-marketing-creative',
    name: '创意营销文案',
    description: '适用于产品推广、活动宣传等营销场景',
    type: 'system',
    contentType: 'marketing',
    style: 'creative',
    platform: 'xiaohongshu',
    category: '营销',
    tags: ['创意', '营销', '推广'],
    // ...
  },
  {
    id: 'sys-video-script',
    name: '短视频脚本模板',
    description: '适用于抖音、快手等短视频平台的脚本创作',
    type: 'system',
    contentType: 'video',
    style: 'creative',
    platform: 'douyin',
    category: '视频',
    tags: ['短视频', '脚本', '创意'],
    // ...
  },
  {
    id: 'sys-news-formal',
    name: '新闻稿模板',
    description: '适用于企业新闻、产品发布等正式场合',
    type: 'system',
    contentType: 'news',
    style: 'formal',
    platform: 'toutiao',
    category: '新闻',
    tags: ['新闻', '正式', '发布'],
    // ...
  },
  {
    id: 'sys-blog-humorous',
    name: '幽默博客模板',
    description: '适用于个人博客、生活分享等轻松内容',
    type: 'system',
    contentType: 'blog',
    style: 'humorous',
    platform: 'zhihu',
    category: '博客',
    tags: ['幽默', '生活', '分享'],
    // ...
  }
]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: 系统模板数量保证

*For any* 模板库初始化状态，系统预设模板的数量应该至少为 6 个。

**Validates: Requirements 1.1, 5.1**

### Property 2: 分类筛选正确性

*For any* 模板列表和分类筛选条件，筛选后的结果列表中的每个模板都应该属于所选分类。

**Validates: Requirements 1.4**

### Property 3: 模板应用数据一致性

*For any* 模板应用操作，应用后的表单数据应该包含模板定义的内容类型、写作风格和目标平台。

**Validates: Requirements 1.5, 3.2**

### Property 4: 最近使用模板数量限制

*For any* 模板使用历史，快速模板面板显示的最近使用模板数量应该不超过 3 个。

**Validates: Requirements 3.1**

### Property 5: 使用历史更新正确性

*For any* 模板应用操作，应用后的最近使用列表应该包含该模板，且该模板应该在列表的第一位。

**Validates: Requirements 3.4**

### Property 6: 显示模式配置正确性

*For any* 模板库组件的显示模式配置（dialog/sidebar/embedded），组件应该渲染对应模式的布局结构。

**Validates: Requirements 4.2**

### Property 7: 系统模板标识正确性

*For any* 系统模板，模板卡片应该显示"系统"标签，且 type 属性应该为 'system'。

**Validates: Requirements 5.2**

### Property 8: 模板卡片内容完整性

*For any* 模板，渲染后的模板卡片应该包含模板名称、描述、分类和标签信息。

**Validates: Requirements 5.3**

### Property 9: 使用次数统计正确性

*For any* 模板使用操作，使用后该模板的 usageCount 应该比使用前增加 1。

**Validates: Requirements 5.4**

### Property 10: 搜索结果包含性

*For any* 搜索关键词，搜索结果应该同时包含匹配的系统模板和用户模板（如果存在匹配项）。

**Validates: Requirements 5.5**

### Property 11: 用户偏好持久化

*For any* 面板展开/折叠操作，下次加载时面板状态应该与上次保存的状态一致。

**Validates: Requirements 2.5, 6.3**

### Property 12: 主题适配正确性

*For any* 主题切换操作，侧边栏组件应该使用对应主题的 CSS 变量值。

**Validates: Requirements 7.5**

## Error Handling

### 模板加载失败

- 显示友好的错误提示
- 提供重试按钮
- 降级显示本地缓存的模板（如果有）

### 模板应用失败

- 显示错误原因
- 保持当前表单状态不变
- 提供手动填写的引导

### 偏好保存失败

- 静默失败，不影响用户操作
- 下次尝试重新保存
- 使用默认偏好值

## Testing Strategy

### 单元测试

使用 Vitest 进行单元测试：

1. 测试模板筛选逻辑
2. 测试模板应用逻辑
3. 测试使用历史更新逻辑
4. 测试偏好持久化逻辑

### 属性测试

使用 fast-check 进行属性测试：

1. 系统模板数量保证
2. 分类筛选正确性
3. 模板应用数据一致性
4. 最近使用模板数量限制
5. 使用历史更新正确性
6. 显示模式配置正确性
7. 系统模板标识正确性
8. 模板卡片内容完整性
9. 使用次数统计正确性
10. 搜索结果包含性
11. 用户偏好持久化
12. 主题适配正确性

### 测试框架配置

```javascript
// vitest.config.js
export default {
  test: {
    // 属性测试最小运行 100 次
    testTimeout: 30000,
  }
}
```
