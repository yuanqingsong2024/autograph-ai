<template>
  <span class="glossary-term" @mouseenter="showTip" @mouseleave="hideTip">
    <slot />
    
    <el-popover
      :visible="visible"
      placement="top"
      :width="260"
      trigger="manual"
    >
      <div class="tip-content">
        <div class="tip-title">{{ title }}</div>
        <div class="tip-desc">{{ description }}</div>
        <div v-if="link" class="tip-link">
          <a :href="link" target="_blank">了解更多 ›</a>
        </div>
      </div>
    </el-popover>
  </span>
</template>

<script setup lang="ts">
import { ref } from 'vue'

defineProps<{
  title: string
  description: string
  link?: string
}>()

const visible = ref(false)
let timer: number | null = null

function showTip() {
  timer = window.setTimeout(() => {
    visible.value = true
  }, 300)
}

function hideTip() {
  if (timer) clearTimeout(timer)
  visible.value = false
}
</script>

<style scoped lang="scss">
.glossary-term {
  position: relative;
  cursor: help;
  border-bottom: 1px dashed #4a90d9;
  color: #4a90d9;
}

.tip-content {
  .tip-title {
    font-weight: 600;
    color: #2d3748;
    margin-bottom: 8px;
  }
  
  .tip-desc {
    font-size: 13px;
    color: #5a6778;
    line-height: 1.6;
  }
  
  .tip-link {
    margin-top: 8px;
    font-size: 12px;
    
    a {
      color: #4a90d9;
      text-decoration: none;
      
      &:hover {
        text-decoration: underline;
      }
    }
  }
}
</style>
