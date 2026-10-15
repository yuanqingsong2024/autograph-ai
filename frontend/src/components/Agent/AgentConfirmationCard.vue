<template>
  <div
    class="confirmation-card"
    :class="[`risk-${confirmation.riskLevel}`, { expired: isExpired }]"
    role="alert"
    aria-live="polite"
  >
    <!-- 头部 -->
    <div class="confirmation-header">
      <span class="risk-badge" :class="confirmation.riskLevel">
        <span class="risk-icon">{{ riskIcon }}</span>
        <span class="risk-text">{{ riskLabel }}</span>
      </span>
      <span class="operation-title">{{ confirmation.toolName }}</span>
    </div>

    <!-- 操作描述 -->
    <div class="operation-description">
      {{ confirmation.description }}
    </div>

    <!-- 参数摘要 -->
    <div v-if="paramEntries.length > 0" class="params-summary">
      <div v-for="(entry, idx) in paramEntries" :key="idx" class="param-item">
        <span class="param-label">{{ entry.label }}：</span>
        <span class="param-value">{{ entry.value }}</span>
      </div>
    </div>

    <!-- 风险提示 -->
    <div v-if="riskWarning" class="risk-warning">
      <el-icon><Warning /></el-icon>
      <span>{{ riskWarning }}</span>
    </div>

    <!-- 倒计时 -->
    <div class="timer-section" :class="{ urgent: remainingSeconds < 60 }">
      <el-icon><Clock /></el-icon>
      <span v-if="!isExpired">
        确认有效期：
        <strong>{{ formattedTime }}</strong>
      </span>
      <span v-else class="expired-text">确认已过期</span>
    </div>

    <!-- 按钮区域 -->
    <div v-if="!isExpired" class="confirmation-actions">
      <el-button
        size="small"
        class="cancel-btn"
        :disabled="loading"
        @click="handleCancel"
      >
        取消
      </el-button>
      <el-button
        size="small"
        class="confirm-btn"
        :class="confirmation.riskLevel"
        :loading="loading"
        :disabled="loading"
        @click="handleConfirm"
      >
        {{ confirmButtonText }}
      </el-button>
    </div>

    <!-- 过期状态 -->
    <div v-else class="expired-notice">
      <span>此确认已过期，请重新发起操作</span>
      <el-button size="small" text @click="handleRe发起">
        重新发起
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * Agent 二次确认卡片组件
 * P1 写动作确认协议
 */
import { computed, ref, onMounted, onUnmounted, watch } from 'vue'
import { Warning, Clock } from '@element-plus/icons-vue'
import type { PendingConfirmation, RiskLevel } from './agent-types'

// Props
interface Props {
  confirmation: PendingConfirmation
  loading?: boolean
}
const props = withDefaults(defineProps<Props>(), {
  loading: false,
})

// Emits
const emit = defineEmits<{
  confirm: [idempotencyKey: string]
  cancel: []
  retry: []
}>()

// 倒计时状态
const remainingSeconds = ref(0)
let timerInterval: number | null = null

// 计算剩余秒数
const updateRemaining = () => {
  const now = Date.now()
  const remaining = Math.max(0, Math.floor((props.confirmation.expiresAt - now) / 1000))
  remainingSeconds.value = remaining
}

// 是否过期
const isExpired = computed(() => remainingSeconds.value <= 0)

// 格式化时间
const formattedTime = computed(() => {
  const minutes = Math.floor(remainingSeconds.value / 60)
  const seconds = remainingSeconds.value % 60
  return `${minutes} 分 ${seconds.toString().padStart(2, '0')} 秒`
})

// 风险图标
const riskIcon = computed(() => {
  switch (props.confirmation.riskLevel) {
    case 'medium':
      return '📝'
    case 'high':
      return '⚠️'
    case 'critical':
      return '🔴'
    default:
      return '📋'
  }
})

// 风险标签
const riskLabel = computed(() => {
  switch (props.confirmation.riskLevel) {
    case 'medium':
      return '中等风险'
    case 'high':
      return '较高风险'
    case 'critical':
      return '极高风险'
    default:
      return '风险'
  }
})

// 风险提示
const riskWarning = computed(() => {
  switch (props.confirmation.riskLevel) {
    case 'medium':
      return '此操作将创建草稿，发布需另行确认'
    case 'high':
      return '此操作可能产生费用或不可逆后果，请确认'
    case 'critical':
      return '此操作不可逆，发布后将立即生效，请谨慎确认'
    default:
      return ''
  }
})

// 参数摘要条目
const paramEntries = computed(() => {
  const params = props.confirmation.params
  const entries: Array<{ label: string; value: string }> = []

  // 常用参数映射
  const labelMap: Record<string, string> = {
    title: '标题',
    content_type: '内容类型',
    platform: '平台',
    platforms: '发布平台',
    target_name: '追踪目标',
    target_url: '目标 URL',
    name: '品牌名称',
    description: '描述',
    schema_type: 'Schema 类型',
    content_id: '内容 ID',
  }

  // 最多显示 4 项
  const keys = Object.keys(params).slice(0, 4)
  for (const key of keys) {
    const value = params[key]
    const label = labelMap[key] || key
    let displayValue = ''

    if (Array.isArray(value)) {
      displayValue = value.join('、')
    } else if (typeof value === 'object' && value !== null) {
      displayValue = JSON.stringify(value).slice(0, 50)
    } else {
      displayValue = String(value)
    }

    entries.push({ label, value: displayValue })
  }

  return entries
})

// 确认按钮文字（critical 有倒计时）
const confirmButtonText = computed(() => {
  if (props.confirmation.riskLevel === 'critical' && !props.loading) {
    const seconds = Math.min(3, remainingSeconds.value)
    if (seconds > 0 && seconds <= 3) {
      return `确认执行（${seconds}s）`
    }
  }
  return '确认执行'
})

// 生命周期
onMounted(() => {
  updateRemaining()
  timerInterval = window.setInterval(updateRemaining, 1000)
})

onUnmounted(() => {
  if (timerInterval) {
    clearInterval(timerInterval)
  }
})

// 监听过期时间变化
watch(
  () => props.confirmation.expiresAt,
  () => {
    updateRemaining()
  }
)

// 确认处理
function handleConfirm() {
  // 生成幂等键
  const idempotencyKey = `${Date.now()}-${Math.random().toString(36).substring(2, 15)}`
  emit('confirm', idempotencyKey)
}

// 取消处理
function handleCancel() {
  emit('cancel')
}

// 重新发起
function handleRe发起() {
  emit('retry')
}
</script>

<style scoped>
.confirmation-card {
  background: #ffffff;
  border: 1px solid #dbe2ec;
  border-radius: 12px;
  padding: 16px;
  margin: 8px 0;
}

.confirmation-card.expired {
  opacity: 0.6;
  background: #f9fafb;
}

/* 风险等级边框 */
.confirmation-card.risk-medium {
  border-left: 4px solid #3b82f6;
}

.confirmation-card.risk-high {
  border-left: 4px solid #f59e0b;
}

.confirmation-card.risk-critical {
  border-left: 4px solid #ef4444;
}

/* 深色主题 */
:deep(.dark) .confirmation-card {
  background: #1a2233;
  border-color: #2b3648;
}

:deep(.dark) .confirmation-card.expired {
  background: #0d1117;
}

/* 头部 */
.confirmation-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.risk-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.risk-badge.medium {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
}

.risk-badge.high {
  background: rgba(245, 158, 11, 0.1);
  color: #f59e0b;
}

.risk-badge.critical {
  background: rgba(239, 68, 68, 0.1);
  color: #ef4444;
}

.risk-icon {
  font-size: 14px;
}

.operation-title {
  font-size: 15px;
  font-weight: 600;
  color: #1f2937;
}

:deep(.dark) .operation-title {
  color: #e6edf3;
}

/* 操作描述 */
.operation-description {
  font-size: 14px;
  color: #4b5563;
  margin-bottom: 12px;
  line-height: 1.5;
}

:deep(.dark) .operation-description {
  color: #b1bac4;
}

/* 参数摘要 */
.params-summary {
  background: #f9fafb;
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 12px;
}

:deep(.dark) .params-summary {
  background: #0d1117;
}

.param-item {
  display: flex;
  font-size: 13px;
  margin-bottom: 4px;
}

.param-item:last-child {
  margin-bottom: 0;
}

.param-label {
  color: #6b7280;
  min-width: 80px;
}

.param-value {
  color: #374151;
  word-break: break-all;
}

:deep(.dark) .param-label {
  color: #8b949e;
}

:deep(.dark) .param-value {
  color: #b1bac4;
}

/* 风险提示 */
.risk-warning {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #92400e;
  background: #fef3c7;
  padding: 8px 10px;
  border-radius: 6px;
  margin-bottom: 12px;
}

:deep(.dark) .risk-warning {
  background: #422006;
  color: #fcd34d;
}

.risk-warning .el-icon {
  color: #f59e0b;
}

/* 倒计时 */
.timer-section {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #6b7280;
  margin-bottom: 12px;
}

.timer-section.urgent {
  color: #ef4444;
  animation: pulse-warning 1s ease-in-out infinite;
}

@keyframes pulse-warning {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.6;
  }
}

.timer-section strong {
  color: #374151;
  font-weight: 600;
}

:deep(.dark) .timer-section {
  color: #8b949e;
}

:deep(.dark) .timer-section strong {
  color: #e6edf3;
}

.expired-text {
  color: #ef4444;
}

/* 按钮区域 */
.confirmation-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
}

.cancel-btn {
  min-width: 80px;
}

.confirm-btn {
  min-width: 100px;
}

.confirm-btn.medium {
  background: #3b82f6;
  border-color: #3b82f6;
  color: #fff;
}

.confirm-btn.medium:hover:not(:disabled) {
  background: #2563eb;
  border-color: #2563eb;
}

.confirm-btn.high {
  background: #f59e0b;
  border-color: #f59e0b;
  color: #fff;
}

.confirm-btn.high:hover:not(:disabled) {
  background: #d97706;
  border-color: #d97706;
}

.confirm-btn.critical {
  background: #ef4444;
  border-color: #ef4444;
  color: #fff;
}

.confirm-btn.critical:hover:not(:disabled) {
  background: #dc2626;
  border-color: #dc2626;
}

/* 过期提示 */
.expired-notice {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  color: #6b7280;
}

.expired-notice .el-button {
  font-size: 13px;
}

/* 响应式 */
@media (max-width: 380px) {
  .confirmation-actions {
    flex-direction: column-reverse;
  }

  .cancel-btn,
  .confirm-btn {
    width: 100%;
  }
}
</style>
