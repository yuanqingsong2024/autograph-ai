<template>
  <div
    class="platform-item"
    :class="{
      active: platform.status === 'active',
      completed: platform.status === 'success',
      failed: platform.status === 'exception',
    }"
    :style="itemStyle"
  >
    <div class="platform-info">
      <div
        class="platform-icon"
        :style="{ background: platform.color }"
      >
        <span>{{ platform.icon }}</span>
      </div>
      <div class="platform-details">
        <span class="platform-name">{{ platform.label }}</span>
        <span
          class="platform-status"
          :style="{
            color: platform.status === 'active' ? platform.color : undefined,
          }"
        >
          <template v-if="platform.status === 'active'">
            <el-icon class="is-loading"><Loading /></el-icon>
            采集中 ({{ platform.collected || 0 }}/{{ Math.ceil(total / platformCount) }})
          </template>
          <template v-else-if="platform.status === 'success'">
            <el-icon><SuccessFilled /></el-icon>
            已完成 ({{ platform.collected }})
          </template>
          <template v-else-if="platform.status === 'exception'">
            <el-icon><CircleCloseFilled /></el-icon>
            失败
          </template>
          <template v-else>
            <el-icon><Clock /></el-icon>
            等待中
          </template>
        </span>
      </div>
    </div>
    <div class="platform-progress-bar" :style="progressStyle">
      <el-progress
        :percentage="platform.percentage"
        :status="progressStatus"
        :show-text="false"
        :stroke-width="8"
        :color="platform.color"
      />
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { Loading, SuccessFilled, CircleCloseFilled, Clock } from "@element-plus/icons-vue";

const props = defineProps({
  platform: { type: Object, required: true },
  total: { type: Number, default: 0 },
  platformCount: { type: Number, default: 1 },
});

const itemStyle = computed(() => {
  const p = props.platform;
  if (p.status === "active" && p.color) {
    return { borderColor: p.color };
  }
  return {};
});

const progressStyle = computed(() => {
  const p = props.platform;
  if (p.percentage === 100 && p.status === "success") {
    return { opacity: 0.6 };
  }
  return {};
});

const progressStatus = computed(() => {
  const map = { active: undefined, success: "success", exception: "exception" };
  return map[props.platform.status] || undefined;
});
</script>

<style scoped>
.platform-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border: 1px solid var(--el-border-color-light);
  border-radius: 10px;
  transition: all 0.3s ease;
  background: var(--el-bg-color);
}

.platform-item.active {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 12px rgba(64, 158, 255, 0.1);
}

.platform-item.completed {
  opacity: 0.8;
}

.platform-item.failed {
  border-color: var(--el-color-danger);
  background: var(--el-color-danger-light-9);
}

.platform-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.platform-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
  flex-shrink: 0;
}

.platform-details {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}

.platform-name {
  font-weight: 600;
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.platform-status {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.platform-progress-bar {
  transition: opacity 0.3s ease;
}
</style>