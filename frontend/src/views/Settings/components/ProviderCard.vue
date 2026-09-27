<template>
  <div 
    class="provider-card-new"
    :class="{ 'is-disabled': !provider.enabled, 'is-default': provider.is_default }"
    @click="$emit('click', provider)"
  >
    <!-- 卡片头部 -->
    <div class="card-header">
      <div class="provider-avatar" :class="`avatar-${provider.provider_key}`">
        {{ provider.display_name?.charAt(0) || '?' }}
      </div>
      <div class="provider-status">
        <span v-if="provider.is_default" class="default-badge">默认</span>
        <span class="status-dot" :class="provider.enabled ? 'active' : 'inactive'"></span>
      </div>
    </div>

    <!-- 卡片信息 -->
    <div class="card-body">
      <h3 class="provider-name">{{ provider.display_name }}</h3>
      <p class="provider-type">{{ getProviderTypeLabel(provider.provider_key) }}</p>
      
      <div class="provider-stats">
        <div class="stat-item">
          <span class="stat-value">{{ provider.enabled_model_count || 0 }}</span>
          <span class="stat-label">模型</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ formatCost(provider.monthly_cost) }}</span>
          <span class="stat-label">本月</span>
        </div>
      </div>
    </div>

    <!-- 卡片底部 -->
    <div class="card-footer">
      <div class="api-key-status">
        <el-icon v-if="provider.has_api_key" class="status-icon success"><CircleCheckFilled /></el-icon>
        <el-icon v-else class="status-icon warning"><WarningFilled /></el-icon>
        <span>{{ provider.has_api_key ? '已配置' : '未配置' }}</span>
      </div>
      <el-switch
        :model-value="provider.enabled"
        size="small"
        @change="$emit('toggle', provider.id, $event as boolean)"
        @click.stop
      />
    </div>

    <!-- 操作按钮 -->
    <div class="card-actions">
      <el-button size="small" text @click.stop="$emit('edit', provider)">
        <el-icon><Edit /></el-icon>
        编辑
      </el-button>
      <el-button
        size="small"
        text
        :disabled="!provider.has_api_key"
        @click.stop="$emit('test', provider.id)"
      >
        <el-icon><Connection /></el-icon>
        测试
      </el-button>
      <el-button
        size="small"
        text
        type="danger"
        :disabled="provider.is_default || provider.is_builtin || !provider.can_delete"
        :title="provider.is_default ? '默认供应商不可删除' : provider.is_builtin ? '内置供应商不可删除' : !provider.can_delete ? '不可删除' : '删除供应商'"
        @click.stop="$emit('delete', provider)"
      >
        <el-icon><Delete /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Edit, Connection, CircleCheckFilled, WarningFilled, Delete } from '@element-plus/icons-vue'

interface Provider {
  id: number
  display_name: string
  provider_key: string
  enabled: boolean
  is_default: boolean
  has_api_key: boolean
  enabled_model_count: number
  monthly_cost?: number
  website?: string
}

const props = defineProps<{
  provider: Provider
}>()

defineEmits<{
  click: [provider: Provider]
  edit: [provider: Provider]
  test: [id: number]
  toggle: [id: number, enabled: boolean]
  delete: [provider: Provider]
}>()

function getProviderTypeLabel(key: string): string {
  const labels: Record<string, string> = {
    'openai': 'OpenAI',
    'anthropic': 'Anthropic',
    'claude': 'Claude',
    'qwen': '通义千问',
    'wenxin': '文心一言',
    'moonshot': '月之暗面',
    'zhipu': '智谱AI',
    'google': 'Google',
    'azure': 'Azure',
    'ollama': 'Ollama',
    'custom': '自定义'
  }
  return labels[key] || key
}

function formatCost(cost?: number): string {
  if (!cost || cost === 0) return '¥0'
  if (cost < 1) return `¥${cost.toFixed(2)}`
  return `¥${cost.toFixed(2)}`
}
</script>

<style scoped>
.provider-card-new {
  position: relative;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-md, 12px);
  padding: 16px;
  cursor: pointer;
  transition: all 0.25s var(--easing-standard, ease);
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.provider-card-new:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.15);
  border-color: var(--el-color-primary-light-7, #a5b8fc);
}

.provider-card-new.is-disabled {
  opacity: 0.6;
}

.provider-card-new.is-default {
  border-color: var(--el-color-primary);
}

/* 卡片头部 */
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.provider-avatar {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-md, 12px);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: 700;
  color: #fff;
  background: var(--el-color-primary);
}

.avatar-openai { background: linear-gradient(135deg, #10a37f 0%, #059669 100%); }
.avatar-anthropic { background: linear-gradient(135deg, #d97706 0%, #b45309 100%); }
.avatar-deepseek { background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); }
.avatar-qwen { background: linear-gradient(135deg, #7c3aed 0%, #6d28d9 100%); }
.avatar-wenxin { background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%); }
.avatar-moonshot { background: linear-gradient(135deg, #0891b2 0%, #0e7490 100%); }
.avatar-zhipu { background: linear-gradient(135deg, #059669 0%, #047857 100%); }
.avatar-google { background: linear-gradient(135deg, #ea4335 0%, #c5221f 100%); }
.avatar-azure { background: linear-gradient(135deg, #0078d4 0%, #005a9e 100%); }
.avatar-ollama { background: linear-gradient(135deg, #6b7280 0%, #4b5563 100%); }
.avatar-custom { background: linear-gradient(135deg, #6b7280 0%, #4b5563 100%); }

.provider-status {
  display: flex;
  align-items: center;
  gap: 6px;
}

.default-badge {
  font-size: 11px;
  padding: 2px 6px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  border-radius: var(--radius-xs, 4px);
  font-weight: 500;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.status-dot.active {
  background: var(--el-color-success);
  box-shadow: 0 0 6px var(--el-color-success);
}

.status-dot.inactive {
  background: var(--el-color-warning);
}

/* 卡片内容 */
.card-body {
  flex: 1;
}

.provider-name {
  margin: 0 0 4px;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.provider-type {
  margin: 0 0 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.provider-stats {
  display: flex;
  gap: 16px;
}

.stat-item {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 18px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.stat-label {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

/* 卡片底部 */
.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.api-key-status {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary, #909399);
}

.status-icon {
  font-size: 14px;
}

.status-icon.success {
  color: var(--el-color-success);
}

.status-icon.warning {
  color: var(--el-color-warning);
}

/* 操作按钮 */
.card-actions {
  display: flex;
  gap: 8px;
  opacity: 0;
  transition: opacity 0.2s ease;
}

.provider-card-new:hover .card-actions {
  opacity: 1;
}

.card-actions .el-button {
  flex: 1;
}

/* 响应式 */
@media (max-width: 768px) {
  .provider-card-new {
    padding: 12px;
  }

  .card-actions {
    opacity: 1;
  }
}
</style>
