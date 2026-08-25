<template>
  <div class="cost-monitor">
    <!-- 头部统计 -->
    <div class="cost-header">
      <div class="cost-title">
        <el-icon class="title-icon"><Coin /></el-icon>
        <span>本月消耗</span>
      </div>
      <el-button text size="small" @click="refresh">
        <el-icon><Refresh /></el-icon>
      </el-button>
    </div>

    <!-- 消耗进度 -->
    <div class="cost-progress">
      <div class="cost-amount">
        <span class="amount-current">¥{{ currentCost.toFixed(2) }}</span>
        <span class="amount-separator">/</span>
        <span class="amount-limit">¥{{ budgetLimit.toFixed(2) }}</span>
      </div>
      <el-progress
        :percentage="usagePercent"
        :color="progressColor"
        :stroke-width="8"
        :show-text="false"
      />
      <div class="cost-percent">{{ usagePercent.toFixed(1) }}%</div>
    </div>

    <!-- 警告提示 -->
    <el-alert
      v-if="usagePercent > 80"
      :title="warningMessage"
      :type="usagePercent > 95 ? 'error' : 'warning'"
      :closable="false"
      show-icon
      class="cost-warning"
    />

    <!-- 供应商分布 -->
    <div class="provider-breakdown">
      <h4 class="breakdown-title">按供应商分布</h4>
      <div class="breakdown-list">
        <div 
          v-for="item in providerCosts" 
          :key="item.provider_id"
          class="breakdown-item"
        >
          <div class="breakdown-label">
            <span class="provider-name">{{ item.provider_name }}</span>
            <span class="provider-percent">{{ ((item.cost / currentCost) * 100).toFixed(0) }}%</span>
          </div>
          <el-progress
            :percentage="(item.cost / currentCost) * 100"
            :color="getProviderColor(item.provider_key)"
            :stroke-width="4"
            :show-text="false"
          />
          <div class="breakdown-value">¥{{ item.cost.toFixed(2) }}</div>
        </div>
      </div>
    </div>

    <!-- 快捷操作 -->
    <div class="cost-actions">
      <el-button size="small" @click="showDetailedReport">
        <el-icon><DataAnalysis /></el-icon>
        详细报表
      </el-button>
      <el-button size="small" @click="showBudgetSettings">
        <el-icon><Setting /></el-icon>
        设置预算
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Coin, Refresh, DataAnalysis, Setting } from '@element-plus/icons-vue'

interface ProviderCost {
  provider_id: number
  provider_name: string
  provider_key: string
  cost: number
  input_tokens: number
  output_tokens: number
}

const props = defineProps<{
  currentCost?: number
  budgetLimit?: number
  providerCosts?: ProviderCost[]
}>()

const emit = defineEmits<{
  refresh: []
  showReport: []
  showBudget: []
}>()

const loading = ref(false)

// 默认值
const currentCost = computed(() => props.currentCost || 0)
const budgetLimit = computed(() => props.budgetLimit || 100)
const providerCosts = computed(() => props.providerCosts || [])

// 使用百分比
const usagePercent = computed(() => {
  if (budgetLimit.value === 0) return 0
  return Math.min((currentCost.value / budgetLimit.value) * 100, 100)
})

// 进度条颜色
const progressColor = computed(() => {
  const percent = usagePercent.value
  if (percent >= 95) return '#f56c6c'
  if (percent >= 80) return '#e6a23c'
  return '#67c23a'
})

// 警告消息
const warningMessage = computed(() => {
  if (usagePercent.value >= 95) {
    return `预算即将耗尽！剩余 ¥${(budgetLimit.value - currentCost.value).toFixed(2)}`
  }
  return `本月已使用 ${usagePercent.value.toFixed(1)}%，建议关注消耗情况`
})

// 供应商颜色映射
const providerColors: Record<string, string> = {
  'openai': '#10a37f',
  'anthropic': '#d97706',
  'claude': '#2563eb',
  'claude': '#7c3aed',
  'google': '#ea4335',
  'azure': '#0078d4',
  'ollama': '#6b7280',
  'custom': '#6b7280'
}

function getProviderColor(key: string): string {
  return providerColors[key] || '#667eea'
}

function refresh() {
  emit('refresh')
}

function showDetailedReport() {
  emit('showReport')
}

function showBudgetSettings() {
  emit('showBudget')
}
</script>

<style scoped>
.cost-monitor {
  background: var(--el-bg-color, #fff);
  border: 1px solid var(--el-border-color-lighter, #e4e7ed);
  border-radius: 12px;
  padding: 16px;
}

/* 头部 */
.cost-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.cost-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary, #303133);
}

.title-icon {
  font-size: 18px;
  color: var(--el-color-primary, #409eff);
}

/* 消耗进度 */
.cost-progress {
  margin-bottom: 16px;
}

.cost-amount {
  display: flex;
  align-items: baseline;
  gap: 4px;
  margin-bottom: 8px;
}

.amount-current {
  font-size: 28px;
  font-weight: 700;
  color: var(--el-text-color-primary, #303133);
}

.amount-separator {
  font-size: 16px;
  color: var(--el-text-color-secondary, #909399);
}

.amount-limit {
  font-size: 16px;
  color: var(--el-text-color-secondary, #909399);
}

.cost-percent {
  text-align: right;
  font-size: 12px;
  color: var(--el-text-color-secondary, #909399);
  margin-top: 4px;
}

/* 警告 */
.cost-warning {
  margin-bottom: 16px;
}

/* 供应商分布 */
.provider-breakdown {
  margin-bottom: 16px;
}

.breakdown-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-secondary, #909399);
  margin: 0 0 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.breakdown-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.breakdown-item {
  display: grid;
  grid-template-columns: 1fr auto;
  grid-template-rows: auto auto;
  gap: 4px 12px;
}

.breakdown-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.provider-name {
  font-size: 13px;
  color: var(--el-text-color-primary, #303133);
}

.provider-percent {
  font-size: 11px;
  color: var(--el-text-color-secondary, #909399);
}

.breakdown-value {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary, #303133);
  text-align: right;
}

/* 操作按钮 */
.cost-actions {
  display: flex;
  gap: 8px;
}

.cost-actions .el-button {
  flex: 1;
}

/* 响应式 */
@media (max-width: 768px) {
  .cost-monitor {
    padding: 12px;
  }

  .amount-current {
    font-size: 24px;
  }
}
</style>
