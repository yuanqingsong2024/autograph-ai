# 发布页面设计系统 - Publishing Page Design System

## 概述

这是为 Autograph.ai 发布页面UI美化专门构建的设计系统，提供了统一的设计令牌、组件样式、响应式布局和动画效果。

## 文件结构

```
frontend/src/
├── design-system/
│   ├── index.js                    # 设计系统入口文件
│   └── README.md                   # 使用文档
├── config/
│   ├── design-tokens.js            # 设计令牌配置
│   ├── theme.js                    # 主题系统配置
│   ├── animation.js                # 动画系统配置
│   └── grid-system.js              # 网格系统配置
├── utils/
│   └── responsive.js               # 响应式工具
└── styles/
    ├── design-system.css           # 基础设计系统样式
    └── publishing-design-system.css # 发布页面专用样式
```

## 核心功能

### 1. 设计令牌 (Design Tokens)

统一管理颜色、间距、字体、阴影等设计元素：

```javascript
import { DesignTokens, getPlatformColor } from '@/design-system'

// 使用颜色令牌
const primaryColor = DesignTokens.colors.primary[500] // #667eea
const wechatColor = getPlatformColor('wechat') // #07C160

// 使用间距令牌
const spacing = DesignTokens.spacing[4] // 16px

// 使用字体令牌
const fontSize = DesignTokens.typography.fontSize.lg // 18px
```

### 2. 主题系统 (Theme System)

支持浅色/深色主题切换：

```javascript
import { designSystem } from '@/design-system'

// 切换主题
designSystem.toggleTheme()

// 获取当前主题
const currentTheme = designSystem.getCurrentTheme() // 'light' | 'dark'

// 监听主题变化
const unsubscribe = designSystem.onThemeChange((event) => {
  console.log('主题已切换到:', event.detail.theme)
})
```

### 3. 响应式系统 (Responsive System)

提供断点管理和响应式工具：

```javascript
import { designSystem } from '@/design-system'

// 检查设备类型
const isMobile = designSystem.isMobile()
const isTablet = designSystem.isTablet()
const isDesktop = designSystem.isDesktop()

// 获取当前断点
const breakpoint = designSystem.getCurrentBreakpoint() // 'xs' | 'sm' | 'md' | 'lg' | 'xl' | '2xl'

// 监听断点变化
const unsubscribe = designSystem.onBreakpointChange((newBreakpoint, oldBreakpoint) => {
  console.log(`断点从 ${oldBreakpoint} 变更为 ${newBreakpoint}`)
})
```

### 4. 网格系统 (Grid System)

提供灵活的网格布局：

```javascript
import { designSystem } from '@/design-system'

// 创建自定义网格
const gridStyles = designSystem.createGrid(4, '16px')

// 在模板中使用预定义网格类
<div class="platform-grid">
  <!-- 平台卡片会自动响应式布局 -->
</div>

<div class="stats-grid">
  <!-- 统计卡片会自动响应式布局 -->
</div>
```

### 5. 动画系统 (Animation System)

提供统一的动画配置：

```javascript
import { designSystem, ANIMATION_PRESETS } from '@/design-system'

// 创建动画
const transition = designSystem.createAnimation('all', 'normal', 'smooth')

// 使用预设动画类
<div class="ds-animate-fade-in">淡入动画</div>
<div class="ds-animate-slide-in-up">上滑动画</div>
<div class="ds-hover-lift">悬停提升效果</div>
```

## CSS 类使用指南

### 1. 布局类

```html
<!-- 容器 -->
<div class="grid-container">
  <!-- 网格 -->
  <div class="grid grid-cols-4 gap-md">
    <div>网格项 1</div>
    <div>网格项 2</div>
    <div>网格项 3</div>
    <div>网格项 4</div>
  </div>
</div>

<!-- 平台卡片网格 -->
<div class="platform-grid">
  <div class="publishing-platform-card">平台卡片</div>
</div>

<!-- 统计卡片网格 -->
<div class="stats-grid">
  <div class="publishing-stat-card">统计卡片</div>
</div>
```

### 2. 样式类

```html
<!-- 卡片样式 -->
<div class="publishing-card">
  <div class="publishing-card-header">
    <h3 class="publishing-card-title">卡片标题</h3>
  </div>
  <div class="publishing-card-body">
    卡片内容
  </div>
</div>

<!-- 平台卡片 -->
<div class="publishing-platform-card selected">
  <div class="publishing-platform-header">
    <div class="publishing-platform-icon-wrapper">
      <i class="publishing-platform-icon">📱</i>
    </div>
  </div>
  <h4 class="publishing-platform-name">微信公众号</h4>
  <p class="publishing-platform-description">发布到微信公众号</p>
</div>
```

### 3. 工具类

```html
<!-- 阴影 -->
<div class="ds-shadow-card">卡片阴影</div>
<div class="ds-shadow-card-hover">悬停阴影</div>

<!-- 圆角 -->
<div class="ds-rounded-xl">大圆角</div>
<div class="ds-rounded-3xl">超大圆角</div>

<!-- 背景 -->
<div class="ds-bg-gradient-primary">主色渐变背景</div>
<div class="ds-bg-gradient-card">卡片渐变背景</div>

<!-- 文本 -->
<p class="ds-text-primary">主要文本</p>
<p class="ds-text-secondary">次要文本</p>

<!-- 动画 -->
<div class="ds-transition-all">过渡动画</div>
<div class="ds-hover-lift">悬停提升</div>
```

## 响应式断点

| 断点 | 最小宽度 | 设备类型 |
|------|----------|----------|
| xs   | 0px      | 超小屏幕 |
| sm   | 640px    | 小屏幕   |
| md   | 768px    | 中等屏幕 |
| lg   | 1024px   | 大屏幕   |
| xl   | 1280px   | 超大屏幕 |
| 2xl  | 1536px   | 超宽屏幕 |

## 平台品牌色彩

| 平台     | 颜色代码 | 变量名 |
|----------|----------|--------|
| 微信     | #07C160  | --platform-wechat |
| 微博     | #E6162D  | --platform-weibo |
| 知乎     | #0084FF  | --platform-zhihu |
| 头条     | #FF6B35  | --platform-toutiao |
| 小红书   | #FF2442  | --platform-xiaohongshu |
| 抖音     | #000000  | --platform-douyin |
| B站      | #00A1D6  | --platform-bilibili |
| 快手     | #FF6600  | --platform-kuaishou |

## 使用示例

### 在 Vue 组件中使用

```vue
<template>
  <div class="publishing-container">
    <!-- 页面头部 -->
    <header class="publishing-header">
      <div class="publishing-header-content">
        <div class="publishing-header-left">
          <h1>
            <i class="publishing-header-icon">📤</i>
            内容发布
          </h1>
          <p>将生成的内容发布到各大平台</p>
        </div>
        <div class="publishing-header-stats">
          <div class="publishing-stat-item">
            <span class="publishing-stat-number">{{ enabledPlatforms }}</span>
            <span class="publishing-stat-label">已启用平台</span>
          </div>
        </div>
      </div>
    </header>

    <!-- 平台选择 -->
    <div class="publishing-card">
      <div class="publishing-card-header">
        <h3 class="publishing-card-title">选择发布平台</h3>
      </div>
      <div class="publishing-card-body">
        <div class="platform-grid">
          <div 
            v-for="platform in platforms" 
            :key="platform.id"
            class="publishing-platform-card"
            :class="{ selected: platform.selected }"
            @click="togglePlatform(platform)"
          >
            <div class="publishing-platform-header">
              <div class="publishing-platform-icon-wrapper">
                <i class="publishing-platform-icon" :style="{ color: platform.color }">
                  {{ platform.icon }}
                </i>
              </div>
            </div>
            <h4 class="publishing-platform-name">{{ platform.name }}</h4>
            <p class="publishing-platform-description">{{ platform.description }}</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { designSystem } from '@/design-system'

const platforms = ref([])
const enabledPlatforms = ref(0)

onMounted(() => {
  // 监听断点变化
  designSystem.onBreakpointChange((newBreakpoint) => {
    console.log('当前断点:', newBreakpoint)
  })
  
  // 监听主题变化
  designSystem.onThemeChange((event) => {
    console.log('主题变化:', event.detail.theme)
  })
})

const togglePlatform = (platform) => {
  platform.selected = !platform.selected
}
</script>
```

## 自定义和扩展

### 1. 添加新的设计令牌

```javascript
// 在 design-tokens.js 中添加新的令牌
export const CustomTokens = {
  colors: {
    brand: '#your-brand-color'
  },
  spacing: {
    custom: '48px'
  }
}
```

### 2. 创建自定义组件样式

```css
/* 在 publishing-design-system.css 中添加 */
.custom-component {
  background: var(--gradient-primary);
  border-radius: var(--radius-3xl);
  padding: var(--space-6);
  box-shadow: var(--shadow-card);
  transition: var(--transition-all);
}

.custom-component:hover {
  box-shadow: var(--shadow-card-hover);
  transform: translateY(-4px);
}
```

### 3. 扩展响应式配置

```javascript
// 在组件中使用自定义响应式配置
import { GridUtils } from '@/design-system'

const customGrid = GridUtils.createResponsiveGrid({
  xs: { columns: 1, gap: '12px' },
  md: { columns: 2, gap: '16px' },
  lg: { columns: 3, gap: '20px' }
})
```

## 最佳实践

1. **使用设计令牌**：始终使用预定义的设计令牌，避免硬编码数值
2. **响应式优先**：优先考虑移动端体验，然后向上扩展
3. **语义化类名**：使用有意义的类名，便于维护
4. **性能优化**：合理使用动画，避免过度动画影响性能
5. **可访问性**：确保颜色对比度符合标准，支持键盘导航
6. **一致性**：保持整个应用的视觉和交互一致性

## 浏览器支持

- Chrome 88+
- Firefox 85+
- Safari 14+
- Edge 88+

## 更新日志

### v1.0.0 (2024-01-XX)
- 初始版本发布
- 完整的设计令牌系统
- 响应式网格布局
- 主题切换支持
- 动画系统集成
- 发布页面专用样式