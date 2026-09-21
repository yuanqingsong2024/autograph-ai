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

// 将偏好解析为实际模式：system 跟随操作系统。
function resolveMode(t: Theme): 'light' | 'dark' {
  if (t === 'system') {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  }
  return t
}

// 唯一规范的浅/深状态源是 html[data-theme]；同时保留 html.dark 类，
// 以兼容仍依赖 .dark 选择器的既有主题层，保证两套选择器写法一致生效。
function applyTheme(t: Theme) {
  const html = document.documentElement
  const mode = resolveMode(t)
  html.dataset.theme = mode
  html.classList.toggle('dark', mode === 'dark')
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
