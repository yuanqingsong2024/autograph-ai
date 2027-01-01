<template>
  <div class="page-card">
    <div v-if="title || $slots.header" class="card-header">
      <slot name="header">
        <span class="card-title">
          <span v-if="icon" class="ti" :class="icon"></span>
          {{ title }}
        </span>
      </slot>
      <div v-if="$slots.actions" class="card-actions">
        <slot name="actions" />
      </div>
    </div>
    <div class="card-body">
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  title?: string;
  icon?: string;
}>();
</script>

<style scoped lang="scss">
.page-card {
  background: var(--surface-card);
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  box-shadow: 0 1px 4px var(--color-shadow-light);
  margin-bottom: 12px;
  overflow: hidden;
  transition: box-shadow 0.2s ease;

  &:hover {
    box-shadow: 0 2px 8px var(--color-shadow-base);
  }
}

.card-header {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: var(--surface-sunken);
}

.card-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-ink);
  display: flex;
  align-items: center;
  gap: 8px;

  .ti {
    font-size: 16px;
    color: var(--action-accent);
  }
}

.card-actions {
  display: flex;
  gap: 8px;
}

.card-body {
  padding: 14px 16px;
}
</style>
