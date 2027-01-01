<template>
  <div class="stat-card" :class="{ clickable: clickable }" @click="handleClick">
    <div class="stat-icon" :class="iconClass">
      <span v-if="typeof icon === 'string'" class="ti" :class="icon"></span>
      <el-icon v-else-if="icon"><component :is="icon" /></el-icon>
      <el-icon v-else-if="iconComponent"
        ><component :is="iconComponent"
      /></el-icon>
    </div>
    <div class="stat-info">
      <div class="stat-value">{{ value }}</div>
      <div class="stat-label">{{ label }}</div>
      <div v-if="subText" class="stat-sub-text">{{ subText }}</div>
      <div v-if="trend" class="stat-trend" :class="trendClass">
        {{ trend }}
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, type Component } from "vue";

const props = defineProps<{
  value: string | number;
  label: string;
  icon?: string | Component;
  iconComponent?: Component;
  type?: "blue" | "green" | "orange" | "red" | "purple" | "teal";
  trend?: string;
  trendType?: "up" | "down";
  clickable?: boolean;
  subText?: string;
}>();

const emit = defineEmits<{
  click: [];
}>();

const iconClass = computed(() => props.type || "blue");

const trendClass = computed(() => {
  if (!props.trendType) return "";
  return props.trendType === "up" ? "trend-up" : "trend-down";
});

function handleClick() {
  if (props.clickable) {
    emit("click");
  }
}
</script>

<style scoped lang="scss">
.stat-card {
  background: var(--surface-card);
  border-radius: var(--radius-md);
  padding: 14px 16px;
  border: 1px solid var(--border-subtle);
  box-shadow: 0 1px 4px var(--color-shadow-light);
  display: flex;
  align-items: center;
  gap: 14px;
  transition: all 0.2s ease;

  &.clickable {
    cursor: pointer;

    &:hover {
      box-shadow: 0 2px 8px var(--color-shadow-base);
      transform: translateY(-2px);
    }
  }
}

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;

  &.blue {
    background: var(--color-primary-100, #e8f4fd);
    color: var(--color-primary-500, #4a90d9);
  }
  &.green {
    background: var(--color-success-100, #e8f7ed);
    color: var(--color-success, #3dbd6e);
  }
  &.orange {
    background: var(--color-warning-100, #fef5e8);
    color: var(--color-warning, #d4880c);
  }
  &.red {
    background: var(--color-danger-100, #fdeaea);
    color: var(--color-danger, #d45c5c);
  }
  &.purple {
    background: var(--color-primary-100, #f3f0ff);
    color: var(--color-secondary-500, #7c5cff);
  }
  &.teal {
    background: var(--color-success-100, #e8faf6);
    color: var(--color-success, #20b2aa);
  }
}

.stat-info {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-ink);
  line-height: 1.2;
}

.stat-label {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
}

.stat-sub-text {
  font-size: 10px;
  color: var(--text-muted);
  margin-top: 2px;
  font-style: italic;
}

.stat-trend {
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 10px;
  margin-top: 4px;
  display: inline-block;

  &.trend-up {
    background: var(--color-success-100, #e8f7ed);
    color: var(--color-success, #3dbd6e);
  }
  &.trend-down {
    background: var(--color-danger-100, #fdeaea);
    color: var(--color-danger, #d45c5c);
  }
}
</style>
