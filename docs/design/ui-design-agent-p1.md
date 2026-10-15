# UI 设计文档 - Agent 智能助手 P1（写动作确认协议）

## 页面信息

- 页面名称：Agent 智能助手 P1 - 二次确认卡片与状态处理
- 适用范围：Agent 面板内写动作确认流程
- 设计状态：P1 交互设计稿
- 上游需求：`workspace/autograph-agent/requirement-agent-p1.md`
- 上游 UI 设计：`docs/design/ui-design-agent-smart-assistant.md`

## 1. 二次确认卡片设计

### 1.1 组件定位

二次确认卡片是**独立组件**，不能复用普通建议标签（SuggestionTag）。其视觉层级高于普通消息，聚焦用户注意力。

### 1.2 视觉规范

```
┌────────────────────────────────────────────┐
│ ⚠️ 即将执行以下操作                      │
├────────────────────────────────────────────┤
│                                            │
│ 📝 保存内容草稿                             │
│                                            │
│ 标题：AI 搜索优化技巧完整指南               │
│ 平台：微信公众号                            │
│ 类型：文章                                 │
│                                            │
│ ⚠️ 此操作将创建草稿，发布需另行确认        │
│                                            │
│ ⏱️ 确认有效期：4 分 32 秒                 │
│                                            │
│  ┌─────────────┐  ┌─────────────┐        │
│  │   取消      │  │  确认执行   │        │
│  └─────────────┘  └─────────────┘        │
└────────────────────────────────────────────┘
```

### 1.3 卡片结构

| 区域 | 内容 | 说明 |
|------|------|------|
| 头部 | 风险等级徽标 + 操作名称 | medium=蓝色，high=橙色，critical=红色 |
| 参数摘要 | 关键参数列表 | 最多 4 项，溢出折叠 |
| 风险提示 | 操作后果说明 | 非 medium 级别必须展示 |
| 倒计时 | 有效期剩余时间 | 每秒更新，过期变灰 |
| 按钮区 | 取消 + 确认执行 | critical 确认按钮有 3 秒倒计时 |

### 1.4 风险等级徽标

| 等级 | 颜色 | 图标 | 文本 |
|------|------|------|------|
| medium | `#3b82f6` 蓝色 | 📝 | 中等风险 |
| high | `#f59e0b` 橙色 | ⚠️ | 较高风险 |
| critical | `#ef4444` 红色 | 🔴 | 极高风险 |

### 1.5 按钮规范

| 按钮 | 样式 | 状态 |
|------|------|------|
| 取消 | 白色背景，灰色边框，黑色文字 | 默认/hover/disabled |
| 确认执行 | 蓝色背景（medium/high）/ 红色背景（critical） | 默认/hover/loading/倒计时 |
| 倒计时 | 按钮文字变为"确认执行（3s）"，每秒递减 | 3s→2s→1s→执行 |

### 1.6 倒计时动画

critical 级别确认按钮：
- 初始状态：`确认执行`
- 点击后进入倒计时：`确认执行（3s）`
- 每秒递减：`确认执行（2s）` → `确认执行（1s）`
- 倒计时结束：自动触发确认

---

## 2. pendingConfirmation 状态处理

### 2.1 状态定义

```typescript
interface PendingConfirmation {
  id: string                    // confirmation_id
  toolId: string               // 工具 ID
  toolName: string             // 工具名称
  description: string          // 操作描述
  params: Record<string, any>   // 参数摘要
  riskLevel: 'medium' | 'high' | 'critical'
  expiresAt: number            // 过期时间戳
  idempotencyKey: string      // 幂等键
}

type ConfirmationStatus = 'pending' | 'confirming' | 'confirmed' | 'cancelled' | 'expired' | 'failed'
```

### 2.2 状态流转

```
用户点击确认
    ↓
[pending] → [confirming] (按钮 loading)
    ↓
成功 ← POST /confirmations { action: 'confirm' }
    ↓
[confirmed] → 显示执行结果消息
    ↓
[failed] → 显示错误提示 + 重试按钮
```

### 2.3 状态恢复

**页面刷新/重新打开面板时**：

1. 调用 `GET /api/v1/agent/sessions/{id}/confirmations/pending`
2. 如果有待确认项：
   - 未过期 → 渲染确认卡片，倒计时从剩余时间继续
   - 已过期 → 显示"确认已过期，请重新发起"提示，移除卡片

### 2.4 超时处理

| 状态 | 处理方式 |
|------|----------|
| 倒计时 < 60s | 变红提示 |
| 倒计时 < 10s | 闪烁警告 |
| 倒计时 = 0 | 卡片变灰，显示"确认已过期"，移除按钮 |

---

## 3. 幂等重试 UX

### 3.1 网络错误重试

```
发送确认 → 网络错误
    ↓
显示"网络错误，是否重试？"
    ↓
┌─────────────┐  ┌─────────────┐
│   取消      │  │   重试      │
└─────────────┘  └─────────────┘
    ↓
重试 → 使用相同的 idempotencyKey
    ↓
后端幂等返回原结果 → 显示执行结果
```

### 3.2 幂等结果展示

用户因网络错误重试后：
- 收到幂等返回（首次结果）
- 显示结果消息，标注"（已恢复）"标签
- 不重复扣配额

### 3.3 失败重试

```
执行失败
    ↓
显示错误原因 + "是否重试？"
    ↓
┌─────────────┐  ┌─────────────┐
│   取消      │  │   重试      │
└─────────────┘  └─────────────┘
    ↓
重试 → 生成新幂等键
    ↓
重新执行
```

### 3.4 部分成功（content.publish）

```
一键发布到 3 个平台
    ↓
平台 A: 成功 ✓
平台 B: 失败 ✗
平台 C: 成功 ✓
    ↓
显示部分成功状态：
┌────────────────────────────────────────┐
│ 发布结果（部分成功）                    │
├────────────────────────────────────────┤
│ ✅ 微信公众号 - 已发布                   │
│ ❌ 知乎 - 发布失败，网络超时            │
│ ✅ 微博 - 已发布                       │
├────────────────────────────────────────┤
│        ┌────────────────────┐           │
│        │  重试失败平台     │           │
│        └────────────────────┘           │
└────────────────────────────────────────┘
```

---

## 4. 确认卡片组件规格

### 4.1 组件 API

```vue
<template>
  <AgentConfirmationCard
    :confirmation="pendingConfirmation"
    :loading="confirming"
    @confirm="handleConfirm"
    @cancel="handleCancel"
    @retry="handleRetry"
  />
</template>
```

### 4.2 Props

| 属性 | 类型 | 必填 | 说明 |
|------|------|------|------|
| confirmation | PendingConfirmation | ✅ | 待确认项 |
| loading | boolean | ❌ | 确认中状态 |

### 4.3 Events

| 事件 | 参数 | 说明 |
|------|------|------|
| confirm | idempotencyKey: string | 用户确认执行 |
| cancel | confirmationId: string | 用户取消 |
| retry | confirmationId: string | 用户重试 |

### 4.4 样式类名

| 类名 | 用途 |
|------|------|
| `.confirmation-card` | 卡片容器 |
| `.confirmation-header` | 头部区域 |
| `.risk-badge` | 风险等级徽标 |
| `.confirmation-body` | 参数区域 |
| `.confirmation-timer` | 倒计时区域 |
| `.confirmation-actions` | 按钮区域 |
| `.confirmation-expired` | 过期状态 |

---

## 5. 组件文件结构

```
frontend/src/components/Agent/
├── AgentLauncher.vue           # MVP 已完成
├── AgentPanel.vue              # MVP 已完成
├── AgentSessionDrawer.vue      # MVP 已完成
├── AgentConfirmationCard.vue    # P1 新增：二次确认卡片
├── AgentSuggestionActions.vue   # P1 增强：建议操作（含撤销按钮）
├── agent-types.ts              # MVP 已完成（补充 P1 类型）
└── index.ts
```

---

## 6. Store 扩展（P1）

### 6.1 新增状态

```typescript
// stores/agent.ts

// pendingConfirmation 状态
const pendingConfirmation = ref<PendingConfirmation | null>(null)
const confirming = ref(false)

// P1 方法
async function confirmAction() { ... }
async function cancelConfirmation() { ... }
async function loadPendingConfirmations() { ... }
```

### 6.2 新增 API 调用

```typescript
// api/modules/agent.ts

export async function getPendingConfirmations(sessionId: string) { ... }
export async function submitConfirmation(sessionId: string, data: {
  confirmationId: string
  action: 'confirm' | 'cancel'
  idempotencyKey: string
}) { ... }
```

---

## 7. 交互流程

### 7.1 完整流程时序

```
用户: "保存为草稿"
    ↓
Agent: 返回确认卡片消息
    ↓
Store: pendingConfirmation = {...}
    ↓
UI: 渲染 AgentConfirmationCard
    ↓
用户: 点击"确认执行"
    ↓
UI: 按钮变为 loading，显示倒计时
    ↓
API: POST /confirmations { action: 'confirm', idempotencyKey }
    ↓
成功 → 移除确认卡，显示结果消息
失败 → 显示错误，可重试/取消
```

### 7.2 页面刷新恢复

```
页面刷新
    ↓
Store 初始化
    ↓
调用 loadPendingConfirmations()
    ↓
有待确认项？
    ↓
是 → 未过期: 渲染确认卡（倒计时继续）
      已过期: 显示提示，移除
    ↓
否 → 正常加载消息列表
```

---

## 8. 响应式与主题

### 8.1 响应式

| 断点 | 面板宽度 | 确认卡片 |
|------|----------|----------|
| 桌面 > 768px | 380px | 正常展示 |
| 平板 481-768px | min(380px, 100vw-24px) | 紧凑模式 |
| 移动 ≤ 480px | 100vw | 全宽，单列按钮 |

### 8.2 深色主题

| 元素 | 浅色 | 深色 |
|------|------|------|
| 卡片背景 | `#ffffff` | `#1a2233` |
| 边框 | `#dbe2ec` | `#2b3648` |
| 参数项 | `#4b5563` | `#b1bac4` |
| 警告文本 | `#92400e` | `#fcd34d` |

---

## 9. 可访问性

| 要求 | 实现 |
|------|------|
| 键盘导航 | Tab 聚焦按钮，Enter 触发 |
| 焦点管理 | 确认卡打开时聚焦"取消"按钮 |
| ARIA | `role="alert"`, `aria-live="polite"` |
| 屏幕阅读 | 倒计时用"剩余 X 秒"播报 |
| 高对比度 | 风险徽标有足够对比度 |

---

## 10. 验收标准映射

| P1 AC | UI 验收点 |
|--------|----------|
| AC-P1-1 写动作必须确认 | 写意图消息后跟随确认卡片，不直接执行 |
| AC-P1-2 一次性 token | 确认卡显示有效期，过期自动禁用按钮 |
| AC-P1-3 幂等 | 重试使用相同幂等键，结果不重复 |
| AC-P1-4 审计 | 后端行为，前端仅展示 |
| AC-P1-5 取消无副作用 | 取消后卡片消失，无新消息 |
| AC-P1-6 发布默认关闭 | 写工具按 flag 状态显示/隐藏 |
| AC-P1-7 MVP 不回归 | P1 不影响 MVP 只读工具展示 |

---

## 11. 与 MVP 设计的关系

### 11.1 复用部分

- 消息气泡结构（外层容器）
- 建议操作区域定位
- 面板容器（AgentPanel.vue）
- 输入区（不受影响）

### 11.2 新增/修改

| 项 | MVP | P1 |
|----|-----|-----|
| 确认卡片 | 无 | 新增独立组件 |
| pendingConfirmation 状态 | 无 | Store 扩展 |
| 撤销按钮 | 无 | SuggestionActions 增强 |
| 幂等重试 UI | 无 | 错误提示 + 重试按钮 |

---

## 12. 设计资源

- 设计文档：`docs/design/ui-design-agent-p1.md`
- 需求文档：`workspace/autograph-agent/requirement-agent-p1.md`
- MVP UI 设计：`docs/design/ui-design-agent-smart-assistant.md`
- 架构文档：`workspace/autograph-agent/architecture-agent-smart-assistant.md`
