<template>
  <div class="skeleton-container">
    <div
      v-for="i in props.rows"
      :key="i"
      class="skeleton-row"
      :style="{ width: widths[i - 1] || '100%' }"
    >
      <div v-if="props.showAvatar && i === 1" class="skeleton-avatar"></div>
      <div class="skeleton-content">
        <div
          class="skeleton-line"
          :style="{ width: i % 2 === 0 ? '60%' : '100%' }"
        ></div>
        <div class="skeleton-line short"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    rows?: number;
    showAvatar?: boolean;
  }>(),
  {
    rows: 5,
    showAvatar: false,
  },
);

const widths = ["100%", "80%", "90%", "70%", "85%"];
</script>

<style scoped lang="scss">
.skeleton-container {
  padding: 16px;
}

.skeleton-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.skeleton-avatar {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  background: #e8ecf0;
  animation: pulse 1.5s ease-in-out infinite;
}

.skeleton-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.skeleton-line {
  height: 14px;
  background: #e8ecf0;
  border-radius: 4px;
  animation: pulse 1.5s ease-in-out infinite;

  &.short {
    height: 10px;
    width: 60% !important;
  }
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
</style>
