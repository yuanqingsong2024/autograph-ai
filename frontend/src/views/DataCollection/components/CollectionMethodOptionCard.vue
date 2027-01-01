<template>
  <div
    class="method-card"
    :class="{
      'is-selected': selected,
      'is-disabled': !available,
    }"
    @click="$emit('select', method.type)"
    @mouseenter="$emit('hover', method.type)"
    @mouseleave="$emit('hover', null)"
  >
    <div class="method-header">
      <div
        class="method-icon"
        :style="{
          backgroundColor: `${method.color}20`,
          color: method.color,
        }"
      >
        <el-icon :size="20"><component :is="method.icon" /></el-icon>
      </div>
      <div class="method-info">
        <h4 class="method-title">{{ method.title }}</h4>
        <span class="method-subtitle">{{ method.subtitle }}</span>
      </div>
      <div class="method-status">
        <el-tag v-if="!available" type="info" size="small">未配置</el-tag>
        <el-tag v-else-if="method.isFree" type="success" size="small"
          >免费</el-tag
        >
        <el-tag v-else-if="method.isRecommended" type="primary" size="small"
          >推荐</el-tag
        >
      </div>
    </div>

    <p class="method-description">{{ method.description }}</p>

    <div v-if="serviceStats" class="service-stats">
      <div class="stats-row">
        <span class="stats-label">调用次数</span>
        <span class="stats-value">{{
          formatNumber(serviceStats.totalCalls)
        }}</span>
      </div>
      <div v-if="!method.isFree" class="stats-row">
        <span class="stats-label">累计成本</span>
        <span class="stats-value">{{
          formatCost(serviceStats.totalCost)
        }}</span>
      </div>
      <div v-if="serviceStats.hasQuota" class="stats-row quota-row">
        <span class="stats-label">配额使用</span>
        <div class="quota-info">
          <el-progress
            :percentage="quotaPercentage"
            :stroke-width="6"
            :color="quotaColor"
            :show-text="false"
            class="quota-progress"
          />
          <span class="quota-text">
            {{ formatNumber(serviceStats.quotaUsed) }} /
            {{ formatNumber(serviceStats.quotaLimit) }}
          </span>
        </div>
      </div>
    </div>

    <div v-if="quotaLow" class="quota-warning">
      <el-icon><WarningFilled /></el-icon>
      <span>配额即将用尽，剩余 {{ serviceStats?.quotaRemaining }} 次</span>
    </div>

    <div v-if="quotaExhausted" class="quota-exhausted">
      <el-icon><CircleCloseFilled /></el-icon>
      <span>配额已用尽，请充值或等待配额重置</span>
    </div>

    <div v-if="selected" class="selected-indicator">
      <el-icon><Check /></el-icon>
    </div>

    <div v-if="!available" class="disabled-overlay">
      <el-button
        v-if="quotaExhausted"
        type="warning"
        size="small"
        @click.stop="$emit('quota-exhausted', method.type)"
      >
        <el-icon><WarningFilled /></el-icon>
        充值配额
      </el-button>
      <el-button
        v-else
        type="primary"
        size="small"
        @click.stop="$emit('configure', method.type)"
      >
        <el-icon><Setting /></el-icon>
        前往配置
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import {
  WarningFilled,
  CircleCloseFilled,
  Check,
  Setting,
} from "@element-plus/icons-vue";

const props = defineProps({
  method: { type: Object, required: true },
  selected: { type: Boolean, default: false },
  available: { type: Boolean, default: false },
  serviceStats: { type: Object, default: null },
  quotaPercentage: { type: Number, default: 0 },
  quotaLow: { type: Boolean, default: false },
  quotaExhausted: { type: Boolean, default: false },
  formatNumber: { type: Function, required: true },
  formatCost: { type: Function, required: true },
});

defineEmits(["select", "hover", "quota-exhausted", "configure"]);

const quotaColor = computed(() => {
  if (props.quotaPercentage >= 80) return "var(--el-color-danger)";
  if (props.quotaPercentage >= 60) return "var(--el-color-warning)";
  return "var(--el-color-success)";
});
</script>

<style scoped>
.method-card {
  position: relative;
  padding: 10px;
  border: 2px solid var(--el-border-color);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  background: var(--el-bg-color);
  display: flex;
  flex-direction: column;
  min-height: auto;
}

.method-card:hover:not(.is-disabled) {
  border-color: var(--el-color-primary-light-3);
  box-shadow: 0 8px 24px var(--el-box-shadow-light);
  transform: translateY(-4px);
}

.method-card.is-selected {
  border-color: var(--el-color-primary);
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-bg-color) 100%
  );
  box-shadow: 0 4px 16px
    color-mix(in srgb, var(--el-color-primary) 15%, transparent);
}

.method-card.is-disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.method-header {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-bottom: 6px;
}

.method-icon {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 6px var(--el-box-shadow-lighter);
}

.method-icon .el-icon {
  font-size: 16px !important;
}

.method-info {
  flex: 1;
  min-width: 0;
}

.method-title {
  margin: 0 0 1px;
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.method-subtitle,
.method-description {
  color: var(--el-text-color-secondary);
}

.method-subtitle {
  font-size: 10px;
}

.method-status {
  flex-shrink: 0;
}

.method-status :deep(.el-tag) {
  border-radius: 4px;
  padding: 0 6px;
  height: 18px;
  line-height: 16px;
  font-size: 10px;
}

.method-description {
  margin: 0;
  font-size: 10px;
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.service-stats {
  margin-top: 8px;
}

.stats-row,
.quota-info {
  display: flex;
  align-items: center;
}

.stats-row {
  justify-content: space-between;
  gap: 8px;
  font-size: 11px;
  margin-top: 4px;
}

.stats-label {
  color: var(--el-text-color-secondary);
}

.stats-value,
.quota-text {
  color: var(--el-text-color-primary);
  font-weight: 500;
}

.quota-info {
  flex: 1;
  gap: 6px;
}

.quota-progress {
  flex: 1;
}

.quota-text {
  white-space: nowrap;
}

.quota-warning,
.quota-exhausted {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 8px;
  font-size: 11px;
}

.quota-warning {
  color: var(--el-color-warning);
}

.quota-exhausted {
  color: var(--el-color-danger);
}

.selected-indicator {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--el-color-primary);
  color: var(--el-color-white);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 6px
    color-mix(in srgb, var(--el-color-primary) 40%, transparent);
  animation: scaleIn 0.2s ease-out;
}

.disabled-overlay {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--el-border-color-lighter);
  display: flex;
  justify-content: center;
}

.disabled-overlay .el-button {
  font-weight: 500;
  font-size: 11px;
  padding: 4px 12px;
  height: 24px;
  border-radius: 4px;
}

@keyframes scaleIn {
  from {
    transform: scale(0);
    opacity: 0;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}
</style>
