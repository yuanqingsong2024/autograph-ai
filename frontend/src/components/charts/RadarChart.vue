<template>
  <div class="radar-chart">
    <div v-if="!data || data.length === 0" class="empty">暂无数据</div>
    <div v-else class="chart-container">
      <div class="chart-title">{{ title }}</div>
      <div class="radar-items">
        <div v-for="(item, index) in data" :key="index" class="radar-item">
          <div class="radar-label">{{ item.label || item.name }}</div>
          <div class="radar-value">
            <span class="value-number">{{
              item.value || item.score || 0
            }}</span>
            <span class="value-max">/ {{ maxValue }}</span>
          </div>
          <div class="radar-bar">
            <div
              class="radar-fill"
              :style="{ width: getPercentage(item) + '%' }"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";

interface RadarChartProps {
  data?: Array<{
    label?: string;
    name?: string;
    value?: number;
    score?: number;
  }>;
  title?: string;
}

const props = withDefaults(defineProps<RadarChartProps>(), {
  data: () => [],
  title: "",
});

const maxValue = computed(() => {
  if (props.data.length === 0) return 100;
  return Math.max(...props.data.map((d) => d.value || d.score || 0), 1);
});

function getPercentage(item: { value?: number; score?: number }): number {
  const value = item.value || item.score || 0;
  return (value / maxValue.value) * 100;
}
</script>

<style scoped>
.radar-chart {
  padding: 12px;
}

.chart-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.chart-title {
  font-weight: 600;
  color: #303133;
  text-align: center;
}

.radar-items {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.radar-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.radar-label {
  font-size: 12px;
  color: #606266;
}

.radar-value {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.value-number {
  font-size: 16px;
  font-weight: 700;
  color: #6366f1;
}

.value-max {
  font-size: 12px;
  color: #909399;
}

.radar-bar {
  height: 8px;
  background: #f0f2f5;
  border-radius: 4px;
  overflow: hidden;
}

.radar-fill {
  height: 100%;
  background: linear-gradient(90deg, #6366f1, #8b5cf6);
  border-radius: 4px;
  transition: width 0.3s ease;
}

.empty {
  text-align: center;
  color: #909399;
  padding: 24px;
}
</style>
