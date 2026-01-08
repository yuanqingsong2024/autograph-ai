# AI Model Manager Optimization - Design Document

## Overview

本设计文档描述了 AI 模型管理器的优化方案，主要解决数据获取显示问题、模型提供商定位调整和浅色主题样式问题。

## Architecture

### 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (Vue 3)                          │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              AIModelManager.vue                      │    │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │    │
│  │  │ Model List  │  │ Add Dialog  │  │ Edit Dialog │  │    │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  │    │
│  └─────────────────────────────────────────────────────┘    │
│                           │                                  │
│                           ▼                                  │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                   API Layer                          │    │
│  │              api.aiModels.getModels()               │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend (FastAPI)                         │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              /api/configs/ai/models                  │    │
│  │  GET  - 获取模型列表                                 │    │
│  │  POST - 创建模型                                     │    │
│  │  PUT  - 更新模型                                     │    │
│  │  DELETE - 删除模型                                   │    │
│  └─────────────────────────────────────────────────────┘    │
│                           │                                  │
│                           ▼                                  │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              ai_model_configs 表                     │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### 1. 前端组件 (AIModelManager.vue)

#### 提供商配置
```javascript
// 国内主流提供商（优先显示）
const domesticProviders = [
  { label: '通义千问 (Qwen)', value: 'qwen' },
  { label: '文心一言 (ERNIE)', value: 'wenxin' },
  { label: '智谱AI (GLM)', value: 'zhipu' },
  { label: 'DeepSeek', value: 'deepseek' },
  { label: '月之暗面 (Kimi)', value: 'moonshot' },
  { label: '百川智能 (Baichuan)', value: 'baichuan' },
  { label: 'MiniMax', value: 'minimax' }
]

// 国际提供商
const internationalProviders = [
  { label: 'OpenAI (GPT)', value: 'openai' },
  { label: 'Anthropic (Claude)', value: 'anthropic' },
  { label: 'Google (Gemini)', value: 'google' },
  { label: 'Meta (Llama)', value: 'meta' },
  { label: 'Mistral AI', value: 'mistral' },
  { label: 'Cohere', value: 'cohere' }
]
```

#### 默认模型类型映射
```javascript
const defaultModels = {
  qwen: 'qwen-turbo',
  wenxin: 'ernie-bot-turbo',
  zhipu: 'glm-4',
  deepseek: 'deepseek-chat',
  moonshot: 'moonshot-v1-8k',
  baichuan: 'baichuan2-turbo',
  minimax: 'abab5.5-chat',
  openai: 'gpt-3.5-turbo',
  anthropic: 'claude-3-sonnet-20240229',
  google: 'gemini-pro',
  meta: 'llama-2-70b-chat',
  mistral: 'mistral-medium',
  cohere: 'command'
}
```

### 2. 后端 API (config.py)

#### GET /api/configs/ai/models
- 从 `ai_model_configs` 表获取所有模型配置
- 按 `is_default DESC, created_at ASC` 排序
- 返回格式：`{ success: true, data: { models: [], total: number, default_model: string } }`

#### POST /api/configs/ai/models
- 创建新模型配置
- 加密 API 密钥存储
- 如果设置为默认，清除其他模型的默认状态

#### PUT /api/configs/ai/models/{model_name}
- 更新模型配置
- 支持部分更新
- 密钥为空时保持原值

#### DELETE /api/configs/ai/models/{model_name}
- 删除模型配置
- 禁止删除默认模型

## Data Models

### ai_model_configs 表结构

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| model_name | VARCHAR(100) | 模型名称（唯一） |
| display_name | VARCHAR(200) | 显示名称 |
| provider | VARCHAR(50) | 提供商 |
| api_key | TEXT | 加密的 API 密钥 |
| secret_key | TEXT | 加密的 Secret 密钥（可选） |
| base_url | VARCHAR(500) | API 端点（可选） |
| model_type | VARCHAR(50) | 模型类型 |
| max_tokens | INTEGER | 最大令牌数 |
| temperature | FLOAT | 温度参数 |
| cost_per_1k_tokens | FLOAT | 每 1K 令牌成本 |
| is_default | BOOLEAN | 是否默认 |
| is_enabled | BOOLEAN | 是否启用 |
| is_available | BOOLEAN | 是否可用 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: 数据获取完整性
*For any* 数据库中的模型配置集合，调用 GET /api/configs/ai/models 返回的模型列表长度应该等于数据库中的记录数，且每条记录的内容应该与数据库一致。
**Validates: Requirements 1.1, 1.2**

### Property 2: 添加后列表更新
*For any* 有效的模型配置，添加模型后，列表长度应该增加 1，且新模型应该在列表中。
**Validates: Requirements 1.3**

### Property 3: 删除后列表更新
*For any* 非默认模型，删除模型后，列表长度应该减少 1，且被删除的模型不应该在列表中。
**Validates: Requirements 1.4**

### Property 4: 提供商默认模型映射
*For any* 提供商，选择后应该自动填充对应的默认模型类型，且映射关系应该是确定的。
**Validates: Requirements 2.2**

### Property 5: 默认模型唯一性
*For any* 模型列表，设置某模型为默认后，有且仅有一个模型的 is_default 为 true。
**Validates: Requirements 5.1**

### Property 6: 默认模型删除保护
*For any* 默认模型，删除操作应该被阻止并返回错误。
**Validates: Requirements 5.3**

## Error Handling

### 前端错误处理
1. API 调用失败时显示友好的错误消息
2. 表单验证失败时高亮错误字段
3. 网络超时时提示用户重试

### 后端错误处理
1. 模型名称重复时返回 409 Conflict
2. 模型不存在时返回 404 Not Found
3. 删除默认模型时返回 400 Bad Request
4. 数据库错误时返回 500 Internal Server Error

## Testing Strategy

### 单元测试
- 使用 Vitest 测试前端组件逻辑
- 使用 pytest 测试后端 API 逻辑

### 属性测试
- 使用 fast-check 测试前端属性
- 使用 hypothesis 测试后端属性
- 每个属性测试运行至少 100 次迭代

### 测试标注格式
每个属性测试必须使用以下格式标注：
```
**Feature: ai-model-manager-optimization, Property {number}: {property_text}**
```

### 浅色主题样式修复

需要修复的 CSS 样式问题：

1. **弹窗背景** - 确保 `.model-dialog` 在浅色主题下使用 `var(--el-bg-color)` 而非硬编码颜色
2. **表单区域** - 确保 `.model-form` 背景色跟随主题变化
3. **分组标题** - 确保 `.section-title` 文字颜色使用 CSS 变量
4. **输入框** - 确保 Element Plus 输入框组件正确继承主题样式

```css
/* 浅色主题修复 */
.model-dialog :deep(.el-dialog) {
  background-color: var(--el-bg-color);
}

.model-dialog :deep(.el-dialog__body) {
  background-color: var(--el-bg-color);
}

.model-form {
  background-color: var(--el-bg-color);
}

.form-section {
  background-color: var(--el-bg-color);
}

.section-title {
  color: var(--el-text-color-primary);
}
```
