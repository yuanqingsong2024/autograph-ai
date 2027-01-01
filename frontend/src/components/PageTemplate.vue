<template>
  <div class="page-shell page-background" :class="rootClass">
    <div class="page-track" :class="{ 'page-track--wide': wide }">
      <!-- Optional built-in header; prefer #header slot for PageHeader -->
      <div v-if="showBuiltInHeader" class="page-header">
        <div class="page-header-left">
          <div class="page-title">
            <span v-if="icon" class="page-icon ti" :class="icon"></span>
            <span v-else-if="iconComponent" class="page-icon">
              <component :is="iconComponent" />
            </span>
            {{ title }}
          </div>
          <div v-if="subtitle" class="page-subtitle">{{ subtitle }}</div>
        </div>
        <div v-if="$slots.actions" class="page-actions">
          <slot name="actions" />
        </div>
      </div>

      <div v-if="$slots.header" class="page-header-slot">
        <slot name="header" />
      </div>

      <div class="page-content">
        <slot />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, useSlots } from "vue";

const props = withDefaults(
  defineProps<{
    title?: string;
    subtitle?: string;
    icon?: string; // Tabler icon class, e.g., 'ti-dashboard'
    iconComponent?: any; // Element Plus icon component
    /** Use .page-track--wide (1440) for data-dense pages */
    wide?: boolean;
    /** Extra class on the outer page-background shell */
    rootClass?: string | string[] | Record<string, boolean>;
  }>(),
  {
    wide: false,
  },
);

const slots = useSlots();

const showBuiltInHeader = computed(() => Boolean(props.title) && !slots.header);
</script>

<style scoped lang="scss">
.page-shell {
  width: 100%;
  min-height: 100%;
  box-sizing: border-box;
}

/* Header chrome only — width/padding owned by .page-track */
.page-header {
  width: 100%;
  max-width: none;
  box-sizing: border-box;
  background: var(--surface-card);
  border-radius: 10px;
  padding: 14px 18px;
  margin: 0 0 12px 0;
  box-shadow: 0 1px 4px var(--color-shadow-light, rgba(0, 0, 0, 0.06));
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-header-slot {
  width: 100%;
  max-width: none;
  margin: 0 0 12px 0;
  box-sizing: border-box;
}

.page-header-left {
  flex: 1;
  min-width: 0;
}

.page-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-ink, var(--text-strong));
  display: flex;
  align-items: center;
  gap: 8px;
}

.page-icon {
  font-size: 18px;
  color: var(--action-accent, var(--action-primary));
}

.page-subtitle {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
}

.page-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.page-content {
  width: 100%;
}

@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .page-actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style>
