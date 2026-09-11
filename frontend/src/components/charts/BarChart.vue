<template>
  <div class="bar-chart">
    <div v-if="!data || data.length === 0" class="empty">
      暂无数据
    </div>
    <div v-else class="chart-container">
      <div
        v-for="(item, index) in data"
        :key="index"
        class="bar-item"
      >
        <div class="bar-label">{{ item.label || item.name }}</div>
        <div class="bar-wrapper">
          <div
            class="bar-fill"
            :style="{ width: getPercentage(item) + '%' }"
          />
          <div class="bar-value">{{ item.value || item.score }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
interface BarChartProps {
  data?: Array<{ label?: string; name?: string; value?: number; score?: number }>
  maxValue?: number
  title?: string
}

const props = withDefaults(defineProps<BarChartProps>(), {
  data: () => [],
  maxValue: undefined,
  title: ''
})

function getPercentage(item: { value?: number; score?: number }): number {
  const value = item.value || item.score || 0
  if (props.maxValue) {
    return Math.min((value / props.maxValue) * 100, 100)
  }
  const max = Math.max(...(props.data.map(d => d.value || d.score || 0)))
  return max > 0 ? (value / max) * 100 : 0
}
</script>

<style scoped>
.bar-chart {
  padding: 12px;
}

.chart-container {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.bar-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.bar-label {
  font-size: 12px;
  color: #606266;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.bar-wrapper {
  position: relative;
  height: 20px;
  background: #f0f2f5;
  border-radius: 4px;
  overflow: hidden;
}

.bar-fill {
  position: absolute;
  left: 0;
  top: 0;
  height: 100%;
  background: linear-gradient(90deg, #6366f1, #8b5cf6);
  border-radius: 4px;
  transition: width 0.3s ease;
}

.bar-value {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 11px;
  color: #303133;
  font-weight: 500;
}

.empty {
  text-align: center;
  color: #909399;
  padding: 24px;
}
</style>
