# Design Document: Creation Center AI Generation Optimization

## Overview

本设计文档描述创作中心 AI 生成功能、侧边栏和弹窗样式的优化方案。优化目标是提升 PC 桌面应用的用户体验，统一视觉风格，精简冗余功能，并完善组件文档。

### 设计原则

1. **一致性**: 所有组件使用统一的设计令牌和样式规范
2. **简洁性**: 移除重复功能，精简用户界面
3. **可维护性**: 完善组件文档，提高代码可读性
4. **响应性**: 优化 PC 桌面端体验，同时保持移动端兼容

## Architecture

### 组件层次结构

```
CreationCenter/
├── index.vue                    # 主容器
├── components/
│   ├── TabNavigation.vue        # 标签页导航
│   ├── DataCollectionTab.vue    # 数据采集标签页
│   ├── AIGenerationTab.vue      # AI生成标签页（紧凑版）
│   ├── PublishingTab.vue        # 发布标签页
│   └── FloatingToolbar/         # 浮动工具栏
│       ├── index.vue            # 工具栏主组件
│       ├── ToolbarButton.vue    # 工具栏按钮
│       ├── PopupPanel.vue       # 弹出面板
│       └── *Content.vue         # 面板内容组件
└── composables/
    ├── useCreationCenter.js     # 创作中心状态管理
    ├── useFloatingToolbar.js    # 浮动工具栏逻辑
    └── useConfigIntegration.js  # 配置整合

AIGeneration/
├── index.vue                    # 独立页面主容器
├── components/
│   ├── DataSourceSelector.vue   # 数据源选择器（含刷新功能）
│   ├── GenerationForm.vue       # 生成配置表单
│   ├── GenerationResult.vue     # 生成结果展示
│   └── GenerationHistory.vue    # 历史记录（含查看全部功能）
└── composables/
    └── useAIGeneration.js       # AI生成逻辑
```

### 状态管理

使用 Pinia store (`workflow.js`) 管理跨组件状态：

- `currentTab`: 当前激活的标签页
- `generationState`: AI生成状态（表单数据、生成结果、进度）
- `navigationContext`: 页面间导航上下文

## Components and Interfaces

### 1. AIGenerationTab 组件优化

```typescript
interface AIGenerationTabProps {
  // 无需外部 props，从 store 获取状态
}

interface AIGenerationTabEmits {
  'generation-complete': (result: GenerationResult) => void
  'send-to-publishing': (contentId: number) => void
}

interface GenerationResult {
  id: number
  title: string
  content: string
  type: 'article' | 'video' | 'social' | 'marketing'
  wordCount: number
  qualityScore?: number
}
```

### 2. AI生成页浮动工具栏（精简版）

```typescript
interface FloatingToolbarButton {
  icon: Component
  label: string
  action: () => void
}

// 精简后的按钮列表（从5个减少到3个）
const toolbarButtons: FloatingToolbarButton[] = [
  { icon: Collection, label: '模板库', action: openTemplateLibrary },
  { icon: MagicStick, label: '快速生成', action: generateContent },
  { icon: QuestionFilled, label: '帮助文档', action: showHelp }
]
```

### 3. 弹窗样式接口

```css
/* 统一弹窗设计令牌 */
:root {
  --modal-border-radius: 16px;
  --modal-header-padding: 24px 24px 16px;
  --modal-body-padding: 24px;
  --modal-footer-padding: 16px 24px 24px;
  --modal-footer-gap: 12px;
  --modal-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
  
  /* 深色主题 */
  --modal-dark-bg: #1f2937;
  --modal-dark-border: #374151;
  --modal-dark-header-bg: #111827;
}
```

## Data Models

### 导航上下文模型

```typescript
interface NavigationContext {
  source: 'creation-center' | 'ai-generation' | 'data-collection'
  context: {
    form?: GenerationFormData
    currentResult?: GenerationResult
    selectedIds?: number[]
  }
  timestamp: number
}

interface GenerationFormData {
  dataSource: number[]
  contentType: string
  aiModel?: string
  keywords?: string
  requirements?: string
}
```

### 工具栏状态模型

```typescript
interface FloatingToolbarState {
  activePanel: 'config' | 'actions' | 'topics' | null
  isMobile: boolean
  mobileSheetOpen: boolean
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Navigation Context Round-Trip Preservation

*For any* form state in the AI Generation Tab, navigating to the full AI Generation Page and back SHALL preserve the original form state exactly.

**Validates: Requirements 1.2, 2.1, 2.5**

### Property 2: History Display Count Constraint

*For any* history list with N items, the displayed count SHALL be exactly min(N, 5), and a "查看全部" link SHALL be visible if and only if N > 5.

**Validates: Requirements 1.4**

### Property 3: Click-Outside Panel Closure

*For any* open popup panel, clicking outside the panel area SHALL close the panel within 300ms.

**Validates: Requirements 3.3**

### Property 4: Design Token Consistency

*For any* modal dialog, card, or button component, the border-radius, shadow, and color values SHALL match the design token specifications (16px for modals, 12px for cards, 8px for buttons).

**Validates: Requirements 5.1, 5.4, 6.2, 6.3, 9.4**

### Property 5: Keyboard Shortcut Response

*For any* keyboard shortcut (Ctrl+1/2/3 for tabs, Escape for closing), the corresponding action SHALL execute immediately without delay.

**Validates: Requirements 7.4, 7.5**

### Property 6: Tag Type Consistency

*For any* status tag displayed in the application, the tag type SHALL be one of the allowed Element Plus types: 'success', 'info', 'warning', 'danger'.

**Validates: Requirements 6.4**

### Property 7: Documentation Completeness

*For any* Vue component file, the file SHALL contain JSDoc comments with @component annotation, and all props SHALL have type and description documentation.

**Validates: Requirements 10.1, 10.2, 10.3**

### Property 8: Single Generate Button Per View

*For any* view (Tab or Page), there SHALL be exactly one primary "生成" action button visible at any time.

**Validates: Requirements 11.2**

### Property 9: Status Synchronization

*For any* generation status change, all components displaying the status SHALL reflect the same value within 100ms.

**Validates: Requirements 11.5**

### Property 10: Hover State Presence

*For any* interactive element (button, link, menu item), there SHALL be a defined hover state with visual feedback.

**Validates: Requirements 8.4**

## Error Handling

### 生成失败处理

```typescript
try {
  const result = await generateContent(formData)
  showSuccess('内容生成成功')
} catch (error) {
  if (error.code === 'API_KEY_INVALID') {
    showError('API密钥无效，请检查配置')
    router.push('/settings?section=ai-models')
  } else if (error.code === 'RATE_LIMIT') {
    showWarning('请求过于频繁，请稍后重试')
  } else {
    showError(`生成失败: ${error.message}`)
  }
}
```

### 导航上下文丢失处理

```typescript
if (!workflowStore.hasNavigationContext()) {
  // 上下文丢失时使用默认值
  console.warn('Navigation context lost, using defaults')
  initializeWithDefaults()
}
```

## Testing Strategy

### 单元测试

使用 Vitest 进行单元测试：

- 测试组件渲染和 props 传递
- 测试 composable 函数的返回值
- 测试 store actions 和 mutations

### 属性测试

使用 fast-check 进行属性测试：

- 测试导航上下文的往返保持
- 测试历史记录显示数量约束
- 测试设计令牌一致性
- 测试键盘快捷键响应

**属性测试配置**:
- 每个属性测试运行至少 100 次迭代
- 使用 `@fast-check/vitest` 集成
- 测试文件命名: `*.properties.test.js`

### 测试文件结构

```
frontend/src/
├── views/
│   ├── CreationCenter/
│   │   └── __tests__/
│   │       ├── AIGenerationTab.test.js
│   │       └── AIGenerationTab.properties.test.js
│   └── AIGeneration/
│       └── __tests__/
│           ├── index.test.js
│           └── FloatingToolbar.properties.test.js
└── components/
    └── __tests__/
        └── Modal.properties.test.js
```

## Implementation Notes

### AI生成页浮动工具栏精简

移除的功能及其新位置：

| 原工具栏按钮 | 新位置 | 原因 |
|-------------|--------|------|
| 刷新数据源 | DataSourceSelector 组件内的刷新按钮 | 功能与数据源选择器强相关 |
| 历史记录 | GenerationHistory 组件标题栏 | 历史记录组件已有展开/折叠功能 |

保留的按钮：

| 按钮 | 功能 | 保留原因 |
|------|------|----------|
| 模板库 | 打开模板选择对话框 | 核心功能，需要快速访问 |
| 快速生成 | 触发内容生成 | 主要操作，需要快速访问 |
| 帮助文档 | 显示帮助信息 | 用户支持功能 |

### 弹窗样式统一

所有弹窗组件应用以下样式规范：

```scss
// 浅色主题
.el-dialog {
  border-radius: var(--modal-border-radius);
  box-shadow: var(--modal-shadow);
}

.el-dialog__header {
  background: linear-gradient(135deg, var(--color-bg-light) 0%, var(--color-bg-lighter) 100%);
  padding: var(--modal-header-padding);
}

.el-dialog__footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--modal-footer-gap);
  padding: var(--modal-footer-padding);
}

// 深色主题
.dark .el-dialog {
  background: var(--modal-dark-bg);
  border: 1px solid var(--modal-dark-border);
}

.dark .el-dialog__header {
  background: var(--modal-dark-header-bg);
}
```

### 组件文档规范

每个 Vue 组件应包含以下文档：

```vue
<script setup>
/**
 * ComponentName - 组件简短描述
 * 
 * 详细描述组件的功能和用途
 * 
 * @component
 * @example
 * <ComponentName
 *   :prop1="value1"
 *   @event1="handler"
 * />
 */

/**
 * Props定义
 */
const props = defineProps({
  /**
   * 属性描述
   * @type {string}
   * @default 'default'
   */
  propName: {
    type: String,
    default: 'default',
    validator: (value) => ['option1', 'option2'].includes(value)
  }
})

/**
 * Emits定义
 */
const emit = defineEmits({
  /**
   * 事件描述
   * @param {Object} payload - 事件载荷
   */
  'event-name': (payload) => true
})
</script>

<style scoped>
/**
 * 样式说明
 * 
 * 实现需求: X.X
 * 设计令牌: --token-name
 */
</style>
```

