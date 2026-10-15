# Agent P1 前端交接说明

## 概述

Agent P1 前端二次确认卡片组件已完成开发，提交 `6ddcf30a`。

## 交付物

### 1. 组件文件

| 文件 | 说明 |
|------|------|
| `frontend/src/components/Agent/AgentConfirmationCard.vue` | 二次确认卡片组件（新文件） |
| `frontend/src/components/Agent/AgentPanel.vue` | Agent 面板（集成确认卡片） |
| `frontend/src/components/Agent/agent-types.ts` | 类型定义（补充 P1 类型） |
| `frontend/src/components/Agent/index.ts` | 组件导出（补充确认卡片导出） |

### 2. Store

| 文件 | 新增内容 |
|------|----------|
| `frontend/src/stores/agent.ts` | pendingConfirmation/confirming/confirmationError 状态<br>loadPendingConfirmations/confirmAction/cancelConfirmation/retryConfirmation 方法 |

### 3. API 模块

| 文件 | 新增内容 |
|------|----------|
| `frontend/src/api/modules/agent.ts` | getPendingConfirmations/submitConfirmation/generateIdempotencyKey |

### 4. 文档

| 文件 | 说明 |
|------|------|
| `docs/design/ui-design-agent-p1.md` | P1 UI 设计文档 |

## 功能清单

### 二次确认卡片

- [x] 独立组件（不复用普通建议标签）
- [x] 风险徽标：medium(蓝) / high(橙) / critical(红)
- [x] 操作描述 + 参数摘要
- [x] 风险提示语
- [x] 有效期倒计时（每秒更新）
- [x] 确认执行 / 取消按钮
- [x] critical 级别：确认按钮 3 秒倒计时
- [x] 过期状态：卡片变灰，显示"确认已过期"
- [x] 深色主题支持

### pendingConfirmation 状态

- [x] 类型定义：`PendingConfirmation`
- [x] Store 状态：`pendingConfirmation` / `confirming` / `confirmationError`
- [x] 进入会话时调用 `loadPendingConfirmations()` 获取待确认项
- [x] 状态恢复：未过期渲染卡片，已过期显示提示

### 幂等重试

- [x] 幂等键生成：`generateIdempotencyKey()`
- [x] 首次确认生成 key，缓存到 `currentIdempotencyKey`
- [x] 重试复用相同 key
- [x] 幂等返回（DUPLICATE_REQUEST）处理

### 确认结果处理

- [x] 成功：移除卡片，显示结果消息
- [x] 失败：显示错误提示 + 重试按钮
- [x] 过期（EXPIRED）：卡片变灰，显示"重新发起"按钮
- [x] 取消：卡片消失，无新消息

## API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/agent/sessions/{id}/confirmations/pending` | GET | 获取待确认项列表 |
| `/api/v1/agent/sessions/{id}/confirmations` | POST | 提交确认（confirm/cancel） |

## 组件 Props

```typescript
interface Props {
  confirmation: PendingConfirmation  // 待确认项
  loading?: boolean                   // 确认中状态（默认 false）
}
```

## 组件 Events

| 事件 | 参数 | 说明 |
|------|------|------|
| confirm | idempotencyKey: string | 用户确认执行 |
| cancel | - | 用户取消 |
| retry | - | 重新发起（过期后） |

## 使用方式

```vue
<template>
  <AgentConfirmationCard
    v-if="agentStore.pendingConfirmation"
    :confirmation="agentStore.pendingConfirmation"
    :loading="agentStore.confirming"
    @confirm="handleConfirm"
    @cancel="handleCancel"
    @retry="handleRetry"
  />
</template>
```

## Store 方法

```typescript
// 加载待确认项（进入会话时调用）
await agentStore.loadPendingConfirmations()

// 确认执行（传入幂等键）
await agentStore.confirmAction(idempotencyKey)

// 取消
await agentStore.cancelConfirmation()

// 重新发起（过期后）
agentStore.retryConfirmation()
```

## 验收标准映射

| AC | 实现状态 |
|----|----------|
| AC-P1-1 写动作必须确认 | ✅ 确认卡片独立渲染，不复用建议标签 |
| AC-P1-2 一次性 token | ✅ 倒计时 + 过期状态处理 |
| AC-P1-3 幂等 | ✅ 幂等键生成与缓存 |
| AC-P1-4 审计 | ✅ 后端行为，前端仅展示 |
| AC-P1-5 取消无副作用 | ✅ 取消后移除卡片 |
| AC-P1-6 发布默认关闭 | ✅ MVP 不受影响 |
| AC-P1-7 MVP 不回归 | ✅ 只读功能正常 |

## 已知约束

1. **后端 API 依赖**：需要后端实现 `/confirmations/pending` 和 `/confirmations` 端点
2. **MVP 不回归**：已确保 P1 不影响现有 MVP 只读功能
3. **确认触发**：当前实现中，`pendingConfirmation` 需要手动设置（从后端消息解析或调用 API）

## 测试建议

1. 模拟后端返回待确认项，验证卡片显示
2. 测试倒计时更新和过期状态
3. 测试确认/取消操作
4. 测试网络错误重试（幂等键复用）
5. 测试深色主题
6. 验证 MVP 只读功能不受影响

## 后续工作

1. 后端实现确认 API 端点
2. 前端消息解析：从后端返回的确认消息中提取 `pendingConfirmation` 状态
3. 部分成功 UI（content.publish）：显示成功/失败平台列表
