# Design Document: AI Model Dialog Redesign

## Overview

本设计文档描述了 AI 模型管理器弹窗的重新设计方案。目标是将当前需要滚动的长表单弹窗优化为紧凑的桌面友好布局，同时修复浅色主题下的颜色不一致问题。

### 设计目标

1. **紧凑布局**: 使用三列布局减少垂直高度，确保弹窗在 1080p 屏幕上无需滚动
2. **主题一致性**: 所有颜色使用 CSS 变量，确保浅色/暗色主题正确切换
3. **渐进式披露**: 必填字段优先显示，高级选项折叠隐藏
4. **视觉清晰**: 清晰的分组和视觉层次

## Architecture

### 组件结构

```
AIModelManager.vue
├── 模型列表 (el-table)
└── 模型弹窗 (el-dialog)
    ├── DialogHeader (标题)
    ├── DialogBody
    │   ├── BasicInfoSection (基本信息 - 2列)
    │   │   ├── Provider Select
    │   │   ├── Model Name Input
    │   │   └── Display Name Input
    │   ├── ApiConfigSection (API配置 - 2列)
    │   │   ├── API Key Input
    │   │   ├── Secret Key Input (条件显示)
    │   │   └── Base URL Input
    │   ├── ModelParamsSection (模型参数 - 3列)
    │   │   ├── Model Type Input
    │   │   ├── Max Tokens Input
    │   │   └── Temperature Input
    │   ├── AdvancedSection (高级选项 - 可折叠)
    │   │   ├── Cost per 1K Tokens
    │   │   └── Platform Info Panel (紧凑版)
    │   └── OptionsSection (选项 - 2列)
    │       ├── Enable Checkbox
    │       └── Default Checkbox
    └── DialogFooter (操作按钮)
```

### 布局策略

```
┌─────────────────────────────────────────────────────────────┐
│  添加/编辑 AI 模型                                    [X]   │
├─────────────────────────────────────────────────────────────┤
│  基本信息                                                    │
│  ┌─────────────────────┐  ┌─────────────────────┐          │
│  │ 提供商              │  │ 模型名称            │          │
│  │ [通义千问 ▼]        │  │ [qwen-turbo      ]  │          │
│  └─────────────────────┘  └─────────────────────┘          │
│  ┌───────────────────────────────────────────────┐          │
│  │ 显示名称                                       │          │
│  │ [通义千问 Turbo                          🪄]  │          │
│  └───────────────────────────────────────────────┘          │
├─────────────────────────────────────────────────────────────┤
│  API 配置                                                    │
│  ┌───────────────────────────────────────────────┐          │
│  │ API 密钥                                       │          │
│  │ [••••••••••••••••••••••••••••••••••••••  👁]  │          │
│  └───────────────────────────────────────────────┘          │
│  ┌───────────────────────────────────────────────┐          │
│  │ API 端点 (可选)                                │          │
│  │ [留空使用默认端点                            ] │          │
│  └───────────────────────────────────────────────┘          │
├─────────────────────────────────────────────────────────────┤
│  模型参数                                                    │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐   │
│  │ 模型类型      │  │ 最大令牌数    │  │ 温度          │   │
│  │ [qwen-turbo]  │  │ [2000    ]    │  │ [0.7     ]    │   │
│  └───────────────┘  └───────────────┘  └───────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  ▶ 高级选项                                                  │
├─────────────────────────────────────────────────────────────┤
│  选项                                                        │
│  ☑ 启用此模型                    ☐ 设为默认模型              │
├─────────────────────────────────────────────────────────────┤
│                              [取消]  [测试连接]  [确认]      │
└─────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### 1. 弹窗配置

```javascript
// 弹窗属性
const dialogConfig = {
  width: '680px',        // 固定宽度
  top: '8vh',            // 距顶部距离
  maxHeight: '84vh',     // 最大高度
  closeOnClickModal: false,
  closeOnPressEscape: true
}
```

### 2. 表单分组

```javascript
// 表单字段分组
const formSections = {
  basic: ['provider', 'model_name', 'display_name'],
  api: ['api_key', 'secret_key', 'base_url'],
  params: ['model_type', 'max_tokens', 'temperature'],
  advanced: ['cost_per_1k_tokens', 'platform_info'],
  options: ['is_enabled', 'is_default']
}
```

### 3. 高级选项折叠组件

```vue
<el-collapse v-model="advancedExpanded">
  <el-collapse-item name="advanced" title="高级选项">
    <!-- 成本配置 -->
    <!-- 平台信息面板 (紧凑版) -->
  </el-collapse-item>
</el-collapse>
```

## Data Models

### 表单数据模型 (无变化)

```typescript
interface AIModelFormData {
  model_name: string;
  display_name: string;
  provider: string;
  api_key: string;
  secret_key?: string;
  base_url?: string;
  model_type: string;
  max_tokens: number;
  temperature: number;
  cost_per_1k_tokens: number;
  is_default: boolean;
  is_enabled: boolean;
}
```

### 主题 CSS 变量

```css
/* 弹窗背景 */
--dialog-bg: var(--el-bg-color);
--dialog-header-bg: var(--el-bg-color);
--dialog-footer-bg: var(--el-bg-color);

/* 分组背景 */
--section-bg: var(--el-fill-color-lighter);
--section-border: var(--el-border-color-lighter);

/* 文本颜色 */
--section-title-color: var(--el-text-color-primary);
--label-color: var(--el-text-color-regular);
--hint-color: var(--el-text-color-secondary);
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Dialog Height Constraint

*For any* form state (add or edit mode, any provider selected), the dialog height SHALL not exceed 80% of the viewport height on a 1080p screen.

**Validates: Requirements 1.2**

### Property 2: Theme Color Consistency

*For any* color value used in the dialog component, the value SHALL be defined using CSS custom properties (var()) that reference theme variables, ensuring the color adapts correctly when switching between light and dark themes.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

### Property 3: Provider Auto-Population

*For any* provider selection from the provider dropdown, the model_type field SHALL be auto-populated with the provider's default model, and the display_name field SHALL be auto-generated based on provider and model type.

**Validates: Requirements 3.3**

### Property 4: Required Field Validation

*For any* form submission attempt, if any required field (provider, model_name, display_name, api_key in add mode, model_type) is empty or invalid, the submission SHALL be prevented and an error message SHALL be displayed.

**Validates: Requirements 3.4**

### Property 5: Error Message Positioning

*For any* field with a validation error, the error message SHALL be displayed immediately below the field input element, not in a separate location.

**Validates: Requirements 4.2**

### Property 6: Platform Info Panel Height Constraint

*For any* provider with platform info, the platform info panel height SHALL not exceed 80 pixels.

**Validates: Requirements 5.2**

## Error Handling

### 表单验证错误

- 使用 Element Plus 的表单验证机制
- 错误信息显示在字段下方
- 提交时滚动到第一个错误字段

### API 错误

- 测试连接失败时显示具体错误信息
- 保存失败时保持弹窗打开，显示错误提示

### 主题切换

- 使用 CSS 变量确保主题切换时无闪烁
- 避免使用硬编码颜色值

## Testing Strategy

### 单元测试 (Vitest)

1. **表单验证测试**
   - 测试必填字段验证
   - 测试 API 密钥长度验证
   - 测试模型名称格式验证

2. **自动填充测试**
   - 测试提供商选择后的默认值填充
   - 测试显示名称自动生成

### 属性测试 (fast-check)

使用 fast-check 进行属性测试，验证以下属性：

1. **Property 2: Theme Color Consistency**
   - 生成随机的 CSS 选择器
   - 验证所有颜色属性使用 var() 函数

2. **Property 3: Provider Auto-Population**
   - 生成随机的 provider 值
   - 验证 model_type 和 display_name 被正确填充

3. **Property 4: Required Field Validation**
   - 生成随机的表单数据（包含空值）
   - 验证缺少必填字段时提交被阻止

### 视觉回归测试

1. 浅色主题截图对比
2. 暗色主题截图对比
3. 不同表单状态的截图对比

## Implementation Notes

### CSS 变量使用规范

```css
/* ✅ 正确 - 使用 CSS 变量 */
.dialog-body {
  background-color: var(--el-bg-color);
  color: var(--el-text-color-primary);
}

/* ❌ 错误 - 硬编码颜色 */
.dialog-body {
  background-color: #ffffff;
  color: #303133;
}
```

### 响应式断点

```css
/* 默认: 680px 宽度, 3列参数布局 */
@media (max-width: 768px) {
  /* 移动端: 全宽, 单列布局 */
  .model-dialog :deep(.el-dialog) {
    width: 95% !important;
  }
}
```

### 高级选项默认折叠

```javascript
const advancedExpanded = ref([]) // 默认折叠

// 编辑模式下，如果有自定义成本，展开高级选项
watch(() => formData.cost_per_1k_tokens, (val) => {
  if (val > 0 && isEdit.value) {
    advancedExpanded.value = ['advanced']
  }
})
```

