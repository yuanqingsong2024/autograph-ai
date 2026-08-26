<template>
  <div class="empty-state" :class="[`empty-${size}`, { 'empty-center': center }]">
    <div class="empty-illustration" v-if="illustration">
      <component :is="illustration" />
    </div>
    <div v-else class="empty-icon-wrapper">
      <el-icon class="empty-icon" :size="iconSize">
        <component :is="icon || 'Box'" />
      </el-icon>
    </div>
    <h3 v-if="title" class="empty-title">{{ title }}</h3>
    <p v-if="description" class="empty-description">{{ description }}</p>
    <div v-if="$slots.default" class="empty-actions">
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Box } from '@element-plus/icons-vue'

const props = withDefaults(defineProps<{
  icon?: any
  illustration?: any
  title?: string
  description?: string
  size?: 'small' | 'default' | 'large'
  center?: boolean
}>(), {
  icon: Box,
  size: 'default',
  center: true
})

const iconSize = computed(() => {
  const sizes = { small: 32, default: 48, large: 64 }
  return sizes[props.size]
})
</script>

<style scoped lang="scss">
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px 20px;
  text-align: center;
  
  &.empty-center {
    justify-content: center;
  }
  
  &.empty-small {
    padding: 24px 16px;
    
    .empty-title {
      font-size: 14px;
    }
    
    .empty-description {
      font-size: 12px;
    }
  }
  
  &.empty-large {
    padding: 60px 40px;
    
    .empty-title {
      font-size: 18px;
    }
  }
}

.empty-illustration {
  margin-bottom: 16px;
}

.empty-icon-wrapper {
  width: 80px;
  height: 80px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-fill-color-light);
  border-radius: 50%;
  margin-bottom: 16px;
}

.empty-icon {
  color: var(--el-text-color-placeholder);
}

.empty-title {
  margin: 0 0 8px;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.empty-description {
  margin: 0 0 16px;
  font-size: 14px;
  color: var(--el-text-color-secondary);
  max-width: 300px;
}

.empty-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: center;
}
</style>
