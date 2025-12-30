# 主题系统和设计规范

## 概述

Autograph.ai 采用完整的设计系统，支持亮色/暗色主题切换，基于 CSS 变量实现主题定制。

## 主题架构

```
frontend/src/styles/
├── tokens/                    # 设计令牌
│   ├── colors.css            # 颜色变量
│   ├── typography.css        # 字体变量
│   └── spacing.css           # 间距变量
├── themes/                    # 主题文件
│   ├── theme-base.css        # 主题基础
│   ├── light.css             # 亮色主题
│   ├── dark.css              # 暗色主题
│   └── theme-transition.css  # 主题切换动画
├── base/                      # 基础样式
│   ├── reset.css             # 样式重置
│   ├── normalize.css         # 标准化
│   └── typography.css        # 排版
├── components/                # 组件样式
│   ├── buttons.css
│   ├── cards.css
│   ├── forms.css
│   └── ...
├── layout/                    # 布局样式
│   ├── grid.css
│   ├── container.css
│   └── responsive.css
└── pages/                     # 页面样式
    ├── dashboard.css
    ├── data-collection.css
    └── ...
```

## 设计令牌 (Design Tokens)

### 颜色系统

```css
/* frontend/src/styles/tokens/colors.css */

:root {
  /* 主色调 */
  --color-primary: #409eff;
  --color-primary-light: #66b1ff;
  --color-primary-dark: #3a8ee6;
  
  /* 功能色 */
  --color-success: #67c23a;
  --color-warning: #e6a23c;
  --color-danger: #f56c6c;
  --color-info: #909399;
  
  /* 中性色 */
  --color-text-primary: #303133;
  --color-text-regular: #606266;
  --color-text-secondary: #909399;
  --color-text-placeholder: #c0c4cc;
  
  /* 边框色 */
  --color-border-base: #dcdfe6;
  --color-border-light: #e4e7ed;
  --color-border-lighter: #ebeef5;
  
  /* 背景色 */
  --color-bg-base: #ffffff;
  --color-bg-page: #f5f7fa;
  --color-bg-overlay: rgba(0, 0, 0, 0.5);
}
```

### 间距系统

```css
/* frontend/src/styles/tokens/spacing.css */

:root {
  --spacing-xs: 4px;
  --spacing-sm: 8px;
  --spacing-md: 16px;
  --spacing-lg: 24px;
  --spacing-xl: 32px;
  --spacing-2xl: 48px;
  
  /* 组件间距 */
  --component-gap: 16px;
  --section-gap: 24px;
  --page-padding: 24px;
}
```

### 字体系统

```css
/* frontend/src/styles/tokens/typography.css */

:root {
  /* 字体族 */
  --font-family-base: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --font-family-mono: 'SF Mono', Monaco, 'Cascadia Code', monospace;
  
  /* 字号 */
  --font-size-xs: 12px;
  --font-size-sm: 13px;
  --font-size-base: 14px;
  --font-size-lg: 16px;
  --font-size-xl: 18px;
  --font-size-2xl: 20px;
  --font-size-3xl: 24px;
  
  /* 行高 */
  --line-height-tight: 1.25;
  --line-height-base: 1.5;
  --line-height-relaxed: 1.75;
  
  /* 字重 */
  --font-weight-normal: 400;
  --font-weight-medium: 500;
  --font-weight-semibold: 600;
  --font-weight-bold: 700;
}
```

## 主题切换

### 主题变量定义

```css
/* frontend/src/styles/themes/light.css */
[data-theme="light"] {
  --bg-color: #ffffff;
  --bg-color-page: #f5f7fa;
  --bg-color-overlay: rgba(255, 255, 255, 0.9);
  
  --text-color-primary: #303133;
  --text-color-regular: #606266;
  --text-color-secondary: #909399;
  
  --border-color: #dcdfe6;
  --shadow-color: rgba(0, 0, 0, 0.1);
  
  --card-bg: #ffffff;
  --card-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

/* frontend/src/styles/themes/dark.css */
[data-theme="dark"] {
  --bg-color: #1a1a2e;
  --bg-color-page: #16213e;
  --bg-color-overlay: rgba(26, 26, 46, 0.9);
  
  --text-color-primary: #e4e4e7;
  --text-color-regular: #a1a1aa;
  --text-color-secondary: #71717a;
  
  --border-color: #3f3f46;
  --shadow-color: rgba(0, 0, 0, 0.3);
  
  --card-bg: #1e1e2d;
  --card-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.3);
}
```

### 主题切换实现

```javascript
// frontend/src/utils/theme-system.js

class ThemeSystem {
  constructor() {
    this.currentTheme = this.loadTheme()
    this.init()
  }
  
  init() {
    this.applyTheme(this.currentTheme)
    this.watchSystemTheme()
  }
  
  loadTheme() {
    // 优先级：localStorage > 系统偏好 > 默认
    const saved = localStorage.getItem('theme')
    if (saved) return saved
    
    if (window.matchMedia('(prefers-color-scheme: dark)').matches) {
      return 'dark'
    }
    return 'light'
  }
  
  applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme)
    this.currentTheme = theme
    localStorage.setItem('theme', theme)
    
    // 更新 Element Plus 主题
    this.updateElementPlusTheme(theme)
  }
  
  toggleTheme() {
    const newTheme = this.currentTheme === 'light' ? 'dark' : 'light'
    this.applyTheme(newTheme)
    return newTheme
  }
  
  watchSystemTheme() {
    window.matchMedia('(prefers-color-scheme: dark)')
      .addEventListener('change', (e) => {
        if (!localStorage.getItem('theme')) {
          this.applyTheme(e.matches ? 'dark' : 'light')
        }
      })
  }
  
  updateElementPlusTheme(theme) {
    // 动态更新 Element Plus CSS 变量
    const root = document.documentElement
    if (theme === 'dark') {
      root.style.setProperty('--el-bg-color', '#1a1a2e')
      root.style.setProperty('--el-text-color-primary', '#e4e4e7')
      // ...
    } else {
      root.style.removeProperty('--el-bg-color')
      root.style.removeProperty('--el-text-color-primary')
    }
  }
}

export const themeSystem = new ThemeSystem()
```

### 主题切换组件

```vue
<!-- frontend/src/components/ThemeSwitch.vue -->
<template>
  <el-switch
    v-model="isDark"
    :active-icon="Moon"
    :inactive-icon="Sunny"
    @change="handleThemeChange"
  />
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Moon, Sunny } from '@element-plus/icons-vue'
import { themeSystem } from '@/utils/theme-system'

const isDark = ref(false)

onMounted(() => {
  isDark.value = themeSystem.currentTheme === 'dark'
})

const handleThemeChange = (value) => {
  themeSystem.applyTheme(value ? 'dark' : 'light')
}
</script>
```

## 组件样式规范

### 卡片组件

```css
/* frontend/src/styles/components/cards.css */

.card {
  background: var(--card-bg);
  border-radius: var(--border-radius-lg, 12px);
  box-shadow: var(--card-shadow);
  padding: var(--spacing-lg);
  transition: all 0.3s ease;
}

.card:hover {
  transform: translateY(-2px);
  box-shadow: var(--card-shadow-hover, 0 4px 16px rgba(0, 0, 0, 0.15));
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--spacing-md);
  padding-bottom: var(--spacing-md);
  border-bottom: 1px solid var(--border-color);
}

.card-title {
  font-size: var(--font-size-lg);
  font-weight: var(--font-weight-semibold);
  color: var(--text-color-primary);
}
```

### 按钮样式

```css
/* frontend/src/styles/components/buttons.css */

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--spacing-xs);
  padding: var(--spacing-sm) var(--spacing-md);
  border-radius: var(--border-radius-md, 8px);
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-medium);
  transition: all 0.2s ease;
  cursor: pointer;
}

.btn-primary {
  background: var(--color-primary);
  color: #ffffff;
  border: none;
}

.btn-primary:hover {
  background: var(--color-primary-dark);
}

/* 暗色主题适配 */
[data-theme="dark"] .btn-primary {
  background: var(--color-primary-light);
}
```

## 响应式设计

### 断点定义

```css
/* frontend/src/styles/layout/responsive.css */

:root {
  --breakpoint-sm: 640px;
  --breakpoint-md: 768px;
  --breakpoint-lg: 1024px;
  --breakpoint-xl: 1280px;
  --breakpoint-2xl: 1536px;
}

/* 移动端优先 */
.container {
  width: 100%;
  padding: var(--spacing-md);
}

@media (min-width: 768px) {
  .container {
    padding: var(--spacing-lg);
  }
}

@media (min-width: 1024px) {
  .container {
    max-width: 1200px;
    margin: 0 auto;
    padding: var(--spacing-xl);
  }
}
```

### 响应式工具类

```css
/* 隐藏/显示 */
.hidden-sm { display: none; }
@media (min-width: 640px) { .hidden-sm { display: block; } }

.visible-sm { display: block; }
@media (min-width: 640px) { .visible-sm { display: none; } }

/* 栅格系统 */
.grid {
  display: grid;
  gap: var(--spacing-md);
}

.grid-cols-1 { grid-template-columns: repeat(1, 1fr); }
.grid-cols-2 { grid-template-columns: repeat(2, 1fr); }
.grid-cols-3 { grid-template-columns: repeat(3, 1fr); }
.grid-cols-4 { grid-template-columns: repeat(4, 1fr); }

@media (max-width: 768px) {
  .md\:grid-cols-1 { grid-template-columns: repeat(1, 1fr); }
  .md\:grid-cols-2 { grid-template-columns: repeat(2, 1fr); }
}
```

## 动画效果

### 过渡动画

```css
/* frontend/src/styles/themes/theme-transition.css */

/* 主题切换过渡 */
* {
  transition: 
    background-color 0.3s ease,
    border-color 0.3s ease,
    color 0.2s ease;
}

/* 禁用过渡（用于初始加载） */
.no-transition * {
  transition: none !important;
}
```

### 微交互动画

```css
/* frontend/src/styles/utilities/animations.css */

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes slideUp {
  from { 
    opacity: 0;
    transform: translateY(20px);
  }
  to { 
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.animate-fade-in { animation: fadeIn 0.3s ease; }
.animate-slide-up { animation: slideUp 0.4s ease; }
.animate-pulse { animation: pulse 2s infinite; }
```

## Element Plus 主题定制

```javascript
// frontend/src/config/theme.js

export const elementPlusTheme = {
  // 覆盖 Element Plus 变量
  'color-primary': '#409eff',
  'color-success': '#67c23a',
  'color-warning': '#e6a23c',
  'color-danger': '#f56c6c',
  
  // 圆角
  'border-radius-base': '8px',
  'border-radius-small': '4px',
  'border-radius-round': '20px',
  
  // 字体
  'font-size-base': '14px',
  'font-size-small': '13px',
  'font-size-extra-small': '12px',
}
```

## 开发规范

### 新组件样式规范

1. **使用 CSS 变量** - 颜色、间距等使用设计令牌
2. **支持主题切换** - 使用 `[data-theme="dark"]` 选择器
3. **响应式设计** - 移动端优先，使用断点媒体查询
4. **BEM 命名** - 使用 Block__Element--Modifier 命名

```css
/* 示例：新组件样式 */
.stats-card {
  background: var(--card-bg);
  border-radius: var(--border-radius-lg);
  padding: var(--spacing-lg);
}

.stats-card__title {
  color: var(--text-color-primary);
  font-size: var(--font-size-lg);
}

.stats-card__value {
  color: var(--color-primary);
  font-size: var(--font-size-3xl);
}

.stats-card--highlight {
  border: 2px solid var(--color-primary);
}

/* 暗色主题 */
[data-theme="dark"] .stats-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
}
```

## 相关文件

- `frontend/src/styles/` - 样式目录
- `frontend/src/utils/theme-system.js` - 主题系统
- `frontend/src/config/theme.js` - 主题配置
- `frontend/src/config/design-tokens.js` - 设计令牌
- `frontend/src/design-system/` - 设计系统文档
