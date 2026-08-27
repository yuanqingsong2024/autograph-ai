<template>
  <div class="theme-switcher">
    <el-dropdown trigger="click" @command="handleCommand">
      <div class="theme-trigger">
        <span class="ti" :class="currentIcon"></span>
        <span class="theme-label">{{ currentLabel }}</span>
        <span class="ti ti-chevron-down"></span>
      </div>
      <template #dropdown>
        <el-dropdown-menu>
          <el-dropdown-item command="light">
            <span class="ti ti-sun"></span>
            亮色主题
          </el-dropdown-item>
          <el-dropdown-item command="dark">
            <span class="ti ti-moon"></span>
            暗色主题
          </el-dropdown-item>
          <el-dropdown-item command="system">
            <span class="ti ti-device-desktop"></span>
            跟随系统
          </el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'

type Theme = 'light' | 'dark' | 'system'

const theme = ref<Theme>((localStorage.getItem('theme') as Theme) || 'light')

const currentIcon = computed(() => {
  switch (theme.value) {
    case 'dark': return 'ti-moon'
    case 'system': return 'ti-device-desktop'
    default: return 'ti-sun'
  }
})

const currentLabel = computed(() => {
  switch (theme.value) {
    case 'dark': return '暗色'
    case 'system': return '跟随系统'
    default: return '亮色'
  }
})

function handleCommand(cmd: Theme) {
  theme.value = cmd
  localStorage.setItem('theme', cmd)
  applyTheme(cmd)
}

function applyTheme(t: Theme) {
  const html = document.documentElement
  
  if (t === 'system') {
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
    html.classList.toggle('dark', prefersDark)
  } else {
    html.classList.toggle('dark', t === 'dark')
  }
}

// 初始化
applyTheme(theme.value)

// 监听系统主题变化
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
  if (theme.value === 'system') {
    applyTheme('system')
  }
})
</script>

<style scoped lang="scss">
.theme-switcher {
  display: inline-block;
}

.theme-trigger {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #f5f6f8;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    background: #e8ecf0;
  }
  
  .ti {
    font-size: 16px;
    color: #5a6778;
  }
  
  .theme-label {
    font-size: 13px;
    color: #2d3748;
  }
}

:deep(.el-dropdown-menu__item) {
  display: flex;
  align-items: center;
  gap: 8px;
  
  .ti {
    font-size: 16px;
    color: #5a6778;
  }
}
</style>
