<template>
  <div class="density-selector">
    <el-radio-group v-model="density" size="small" @change="handleChange">
      <el-radio-button value="compact">
        <span class="ti ti-minus"></span>
      </el-radio-button>
      <el-radio-button value="default">
        <span class="ti ti-layout-sidebar"></span>
      </el-radio-button>
      <el-radio-button value="comfortable">
        <span class="ti ti-layout-grid"></span>
      </el-radio-button>
    </el-radio-group>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

type Density = 'compact' | 'default' | 'comfortable'

const density = ref<Density>(
  (localStorage.getItem('ui_density') as Density) || 'default'
)

function handleChange(val: Density) {
  localStorage.setItem('ui_density', val)
  document.documentElement.setAttribute('data-density', val)
}

// 初始化
onMounted(() => {
  document.documentElement.setAttribute('data-density', density.value)
})
</script>

<style scoped lang="scss">
.density-selector {
  display: inline-flex;
}

:deep(.el-radio-button__inner) {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 6px 12px;
  
  .ti {
    font-size: 14px;
  }
}
</style>
