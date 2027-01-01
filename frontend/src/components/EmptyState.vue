<template>
  <div class="empty-state">
    <div class="empty-icon">
      <span class="ti" :class="icon || 'ti-inbox'"></span>
    </div>
    <div class="empty-title">{{ title }}</div>
    <div v-if="description" class="empty-desc">{{ description }}</div>
    <div v-if="$slots.action" class="empty-action">
      <slot name="action" />
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  icon?: string;
  title: string;
  description?: string;
}>();
</script>

<style scoped lang="scss">
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
}

.empty-icon {
  .ti {
    font-size: 48px;
    color: #d0d4da;
  }
}

.empty-title {
  font-size: 16px;
  font-weight: 600;
  color: #5a6778;
  margin-top: 16px;
}

.empty-desc {
  font-size: 13px;
  color: #8a97a8;
  margin-top: 8px;
  max-width: 300px;
}

.empty-action {
  margin-top: 20px;
}
</style>
