<template>
  <div class="line-chart">
    <div v-if="!data || data.length === 0" class="empty">
      暂无数据
    </div>
    <div v-else class="chart-container">
      <div class="chart-info">
        <span class="chart-title">{{ title }}</span>
        <span class="chart-total">{{ total }}</span>
      </div>
      <div class="chart-content">
        <div
          v-for="(point, index) in data"
          :key="index"
          class="data-point"
        >
          <div class="point-marker" />
          <div class="point-info">
            <span class="point-label">{{ point.label || point.name }}</span>
            <span class="point-value">{{ point.value || point.score }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

interface LineChartProps {
  data?: Array<{ label?: string; name?: string; value?: number; score?: number }>
  title?: string
}

const props = withDefaults(defineProps<LineChartProps>(), {
  data: () => [],
  title: ''
})

const total = computed(() => {
  return props.data.reduce((sum, item) => sum + (item.value || item.score || 0), 0)
})
</script>

<style scoped>
.line-chart {
  padding: 12px;
}

.chart-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.chart-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chart-title {
  font-weight: 600;
  color: #303133;
}

.chart-total {
  font-size: 18px;
  font-weight: 700;
  color: #6366f1;
}

.chart-content {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.data-point {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 8px;
}

.point-marker {
  width: 8px;
  height: 8px;
  background: #6366f1;
  border-radius: 50%;
}

.point-info {
  flex: 1;
  display: flex;
  justify-content: space-between;
}

.point-label {
  color: #606266;
  font-size: 13px;
}

.point-value {
  color: #303133;
  font-weight: 600;
}

.empty {
  text-align: center;
  color: #909399;
  padding: 24px;
}
</style>
