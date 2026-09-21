<template>
  <div class="quick-stats" :class="[`stats-${layout}`, { 'stats-bordered': bordered }]">
    <div
      v-for="(stat, index) in stats"
      :key="index"
      class="stat-item"
      :class="{ 'stat-clickable': stat.clickable }"
      @click="handleClick(stat)"
    >
      <div class="stat-icon" v-if="stat.icon">
        <el-icon :style="{ color: stat.color || 'var(--el-color-primary)' }">
          <component :is="stat.icon" />
        </el-icon>
      </div>
      <div class="stat-content">
        <div class="stat-value">
          <span class="stat-number">{{ formatValue(stat.value) }}</span>
          <span v-if="stat.unit" class="stat-unit">{{ stat.unit }}</span>
        </div>
        <div class="stat-label">{{ stat.label }}</div>
      </div>
      <div v-if="stat.trend" class="stat-trend" :class="getTrendClass(stat.trend)">
        <el-icon>
          <component :is="stat.trend >= 0 ? 'ArrowUp' : 'ArrowDown'" />
        </el-icon>
        <span>{{ Math.abs(stat.trend) }}%</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ArrowUp, ArrowDown } from '@element-plus/icons-vue'

export interface StatItem {
  value: string | number
  label: string
  icon?: any
  unit?: string
  color?: string
  trend?: number
  clickable?: boolean
  data?: any
}

const props = withDefaults(defineProps<{
  stats: StatItem[]
  layout?: 'horizontal' | 'vertical' | 'grid'
  bordered?: boolean
}>(), {
  layout: 'horizontal',
  bordered: false
})

const emit = defineEmits<{
  click: [stat: StatItem]
}>()

function formatValue(value: string | number): string {
  if (typeof value === 'number') {
    if (value >= 1000000) {
      return (value / 1000000).toFixed(1) + 'M'
    }
    if (value >= 1000) {
      return (value / 1000).toFixed(1) + 'K'
    }
    return value.toString()
  }
  return value
}

function getTrendClass(trend: number): string {
  if (trend > 0) return 'trend-up'
  if (trend < 0) return 'trend-down'
  return 'trend-neutral'
}

function handleClick(stat: StatItem) {
  if (stat.clickable) {
    emit('click', stat)
  }
}
</script>

<style scoped lang="scss">
.quick-stats {
  display: flex;
  gap: 16px;
  
  &.stats-horizontal {
    flex-direction: row;
    
    .stat-item {
      flex: 1;
    }
  }
  
  &.stats-vertical {
    flex-direction: column;
    
    .stat-item {
      flex-direction: row;
      justify-content: space-between;
    }
  }
  
  &.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
  }
  
  &.stats-bordered {
    padding: 16px;
    background: var(--el-fill-color-light);
    border-radius: 12px;
  }
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: var(--el-bg-color);
  border-radius: 10px;
  transition: all 0.25s var(--easing-standard, ease);
  
  &.stat-clickable {
    cursor: pointer;
    
    &:hover {
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    }
  }
}

.stat-icon {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-fill-color-light);
  border-radius: 10px;
  flex-shrink: 0;
  
  .el-icon {
    font-size: 22px;
  }
}

.stat-content {
  flex: 1;
  min-width: 0;
}

.stat-value {
  display: flex;
  align-items: baseline;
  gap: 2px;
}

.stat-number {
  font-size: 24px;
  font-weight: 700;
  color: var(--el-text-color-primary);
  line-height: 1.2;
}

.stat-unit {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.stat-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  margin-top: 2px;
}

.stat-trend {
  display: flex;
  align-items: center;
  gap: 2px;
  font-size: 12px;
  font-weight: 500;
  padding: 2px 6px;
  border-radius: 4px;
  
  &.trend-up {
    color: #10b981;
    background: rgba(103, 194, 58, 0.1);
  }
  
  &.trend-down {
    color: #ef4444;
    background: rgba(245, 108, 108, 0.1);
  }
  
  &.trend-neutral {
    color: #909399;
    background: var(--el-fill-color);
  }
}

/* 响应式 */
@media (max-width: 768px) {
  .quick-stats {
    flex-direction: column;
    
    &.stats-horizontal {
      .stat-item {
        flex-direction: row;
      }
    }
  }
}
</style>
