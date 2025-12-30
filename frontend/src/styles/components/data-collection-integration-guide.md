# Data Collection Module - Design System Integration Guide
# 数据采集模块 - 设计系统集成指南

## Overview

本指南说明如何在数据采集模块中使用新创建的设计令牌和统一页面头部样式。

## Files Created

### 1. Design Tokens (设计令牌)
**文件**: `frontend/src/styles/tokens/data-collection-tokens.css`

包含数据采集模块专用的设计令牌:
- 间距系统 (12-16px范围)
- 圆角系统 (12-16px范围)
- 阴影系统 (微妙到增强)
- 颜色系统 (浅色和深色主题)
- 字体系统
- 过渡动画系统
- 组件特定令牌

### 2. Unified Page Header Styles (统一页面头部样式)
**文件**: `frontend/src/styles/components/data-collection-page-header.css`

包含统一的页面头部样式:
- Gradient背景
- 图标和标题布局
- 统计卡片紧凑型设计
- 深色主题支持
- 响应式设计
- 可访问性增强

## Integration Steps

### Step 1: Import Design Tokens

在主样式文件中导入设计令牌:

```css
/* frontend/src/styles/index.css */
@import './tokens/data-collection-tokens.css';
```

或在组件中直接导入:

```vue
<style scoped>
@import '@/styles/tokens/data-collection-tokens.css';
</style>
```

### Step 2: Import Page Header Styles

在需要使用统一页面头部的组件中导入:

```css
/* frontend/src/styles/index.css */
@import './components/data-collection-page-header.css';
```

或在特定页面中导入:

```vue
<style scoped>
@import '@/styles/components/data-collection-page-header.css';
</style>
```

### Step 3: Use Design Tokens in Components

#### Example 1: Using Spacing Tokens

```css
.my-component {
  padding: var(--dc-content-padding);
  gap: var(--dc-card-gap);
  margin-bottom: var(--dc-section-gap);
}
```

#### Example 2: Using Border Radius Tokens

```css
.my-card {
  border-radius: var(--dc-card-radius);
}

.my-button {
  border-radius: var(--dc-button-radius);
}
```

#### Example 3: Using Shadow Tokens

```css
.my-card {
  box-shadow: var(--dc-card-shadow);
  transition: var(--dc-transition-shadow);
}

.my-card:hover {
  box-shadow: var(--dc-card-shadow-hover);
}
```

#### Example 4: Using Color Tokens

```css
.my-component {
  background-color: var(--dc-bg-primary);
  color: var(--dc-text-primary);
  border-color: var(--dc-border-primary);
}

/* 深色主题会自动应用 */
```

#### Example 5: Using Transition Tokens

```css
.my-element {
  transition: var(--dc-transition-all);
}

/* 或使用特定过渡 */
.my-button {
  transition: var(--dc-transition-bg), var(--dc-transition-shadow);
}
```

### Step 4: Use Unified Page Header

#### HTML Structure

```html
<div class="dc-page-header">
  <!-- 背景装饰层 (可选) -->
  <div class="dc-header-background">
    <div class="dc-header-gradient"></div>
    <div class="dc-header-pattern"></div>
  </div>
  
  <!-- 内容层 -->
  <div class="dc-header-content">
    <!-- 文字区域 -->
    <div class="dc-header-text">
      <h1 class="dc-header-title">
        <i class="dc-title-icon">📊</i>
        数据采集
      </h1>
      <p class="dc-header-subtitle">从多个平台采集热门内容</p>
    </div>
    
    <!-- 统计卡片区域 -->
    <div class="dc-header-stats">
      <div class="dc-stat-card">
        <div class="dc-stat-icon success">
          <i class="el-icon-check"></i>
        </div>
        <div class="dc-stat-content">
          <div class="dc-stat-value">128</div>
          <div class="dc-stat-label">已采集</div>
        </div>
      </div>
      
      <div class="dc-stat-card">
        <div class="dc-stat-icon primary">
          <i class="el-icon-loading"></i>
        </div>
        <div class="dc-stat-content">
          <div class="dc-stat-value">5</div>
          <div class="dc-stat-label">进行中</div>
        </div>
      </div>
    </div>
  </div>
</div>
```

#### Vue Component Example

```vue
<template>
  <div class="dc-page-header">
    <div class="dc-header-background">
      <div class="dc-header-gradient"></div>
      <div class="dc-header-pattern"></div>
    </div>
    
    <div class="dc-header-content">
      <div class="dc-header-text">
        <h1 class="dc-header-title">
          <el-icon class="dc-title-icon">
            <Collection />
          </el-icon>
          {{ title }}
        </h1>
        <p v-if="subtitle" class="dc-header-subtitle">{{ subtitle }}</p>
      </div>
      
      <div v-if="stats.length > 0" class="dc-header-stats">
        <div 
          v-for="(stat, index) in stats" 
          :key="index"
          class="dc-stat-card"
          @click="stat.onClick"
        >
          <div :class="['dc-stat-icon', stat.type]">
            <el-icon>
              <component :is="stat.icon" />
            </el-icon>
          </div>
          <div class="dc-stat-content">
            <div class="dc-stat-value">{{ stat.value }}</div>
            <div class="dc-stat-label">{{ stat.label }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Collection } from '@element-plus/icons-vue'

defineProps({
  title: {
    type: String,
    required: true
  },
  subtitle: {
    type: String,
    default: ''
  },
  stats: {
    type: Array,
    default: () => []
  }
})
</script>

<style scoped>
@import '@/styles/tokens/data-collection-tokens.css';
@import '@/styles/components/data-collection-page-header.css';
</style>
```

## Design Token Reference

### Spacing (间距)

| Token | Value | Usage |
|-------|-------|-------|
| `--dc-spacing-xs` | 12px | 最小间距 |
| `--dc-spacing-sm` | 14px | 小间距 |
| `--dc-spacing-md` | 16px | 标准间距 |
| `--dc-spacing-lg` | 20px | 大间距 |
| `--dc-spacing-xl` | 24px | 超大间距 |
| `--dc-card-gap` | 16px | 卡片间距 |
| `--dc-section-gap` | 20px | 区块间距 |
| `--dc-form-item-gap` | 14px | 表单项间距 |

### Border Radius (圆角)

| Token | Value | Usage |
|-------|-------|-------|
| `--dc-radius-sm` | 12px | 小圆角 |
| `--dc-radius-md` | 14px | 标准圆角 |
| `--dc-radius-lg` | 16px | 大圆角 |
| `--dc-radius-xl` | 20px | 超大圆角 |
| `--dc-card-radius` | 16px | 卡片圆角 |
| `--dc-button-radius` | 12px | 按钮圆角 |
| `--dc-input-radius` | 12px | 输入框圆角 |

### Shadows (阴影)

| Token | Value | Usage |
|-------|-------|-------|
| `--dc-shadow-subtle` | 0 2px 8px rgba(0,0,0,0.06) | 微妙阴影 - 静止状态 |
| `--dc-shadow-base` | 0 2px 12px rgba(0,0,0,0.08) | 基础阴影 |
| `--dc-shadow-enhanced` | 0 4px 16px rgba(0,0,0,0.12) | 增强阴影 - 悬停状态 |
| `--dc-shadow-strong` | 0 8px 24px rgba(0,0,0,0.15) | 强阴影 - 激活状态 |
| `--dc-card-shadow` | subtle | 卡片阴影 |
| `--dc-card-shadow-hover` | enhanced | 卡片悬停阴影 |

### Colors (颜色)

#### Light Theme (浅色主题)

| Token | Value | Usage |
|-------|-------|-------|
| `--dc-bg-primary` | #ffffff | 主背景 |
| `--dc-bg-secondary` | #f9fafb | 次要背景 |
| `--dc-text-primary` | #1f2937 | 主文字 |
| `--dc-text-secondary` | #6b7280 | 次要文字 |
| `--dc-border-primary` | #e5e7eb | 主边框 |

#### Dark Theme (深色主题)

| Token | Value | Usage |
|-------|-------|-------|
| `--dc-bg-primary` | #1f2937 | 主背景 |
| `--dc-bg-secondary` | #111827 | 次要背景 |
| `--dc-text-primary` | #f3f4f6 | 主文字 |
| `--dc-text-secondary` | #e5e7eb | 次要文字 |
| `--dc-border-primary` | #374151 | 主边框 |
| `--dc-icon-primary` | #a5b4fc | 主图标 |

### Transitions (过渡)

| Token | Value | Usage |
|-------|-------|-------|
| `--dc-transition-fast` | 150ms ease | 快速过渡 |
| `--dc-transition-base` | 300ms ease | 标准过渡 (0.3s) |
| `--dc-transition-slow` | 500ms ease | 慢速过渡 |
| `--dc-transition-all` | all 300ms ease | 全部属性过渡 |

## Best Practices

### 1. Always Use Design Tokens

❌ **Bad:**
```css
.my-component {
  padding: 16px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
```

✅ **Good:**
```css
.my-component {
  padding: var(--dc-content-padding);
  border-radius: var(--dc-card-radius);
  box-shadow: var(--dc-card-shadow);
}
```

### 2. Use Semantic Tokens

❌ **Bad:**
```css
.my-card {
  gap: var(--dc-spacing-md);
}
```

✅ **Good:**
```css
.my-card {
  gap: var(--dc-card-gap);
}
```

### 3. Maintain Consistency

- 使用统一的间距系统 (12-16px范围)
- 使用统一的圆角系统 (12-16px范围)
- 使用统一的阴影系统 (微妙到增强)
- 使用统一的过渡时间 (0.3s ease)

### 4. Dark Theme Support

设计令牌已经包含深色主题支持,无需额外代码:

```css
.my-component {
  background-color: var(--dc-bg-primary);
  color: var(--dc-text-primary);
}

/* 深色主题会自动应用正确的颜色 */
```

### 5. Responsive Design

使用设计令牌的响应式值:

```css
/* 令牌会自动在不同屏幕尺寸下调整 */
.my-component {
  padding: var(--dc-content-padding);
  font-size: var(--dc-font-size-base);
}
```

## Migration Guide

### Migrating Existing Components

1. **识别硬编码值**
   - 查找所有硬编码的间距、圆角、阴影值
   - 查找所有硬编码的颜色值

2. **替换为设计令牌**
   ```css
   /* Before */
   padding: 16px;
   border-radius: 12px;
   box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
   
   /* After */
   padding: var(--dc-content-padding);
   border-radius: var(--dc-card-radius);
   box-shadow: var(--dc-card-shadow);
   ```

3. **测试深色主题**
   - 确保组件在深色主题下正常显示
   - 检查颜色对比度

4. **测试响应式**
   - 在不同屏幕尺寸下测试
   - 确保布局正常

## Troubleshooting

### Issue: Design tokens not working

**Solution:** 确保已导入设计令牌文件:
```css
@import '@/styles/tokens/data-collection-tokens.css';
```

### Issue: Dark theme colors not applying

**Solution:** 确保HTML元素有正确的class:
```html
<html class="dark">
```

或使用data属性:
```html
<html data-theme="dark">
```

### Issue: Styles not applying in scoped components

**Solution:** 使用`:deep()`选择器或在全局样式中导入:
```vue
<style scoped>
:deep(.dc-page-header) {
  /* styles */
}
</style>
```

## Next Steps

1. 在数据采集主页面应用统一页面头部
2. 在API配置页面应用统一页面头部
3. 在所有数据采集相关组件中使用设计令牌
4. 测试深色主题和响应式布局
5. 进行可访问性测试

## Resources

- [Design Tokens Specification](./data-collection-tokens.css)
- [Page Header Styles](./data-collection-page-header.css)
- [Requirements Document](../../../.kiro/specs/data-collection-comprehensive-optimization/requirements.md)
- [Design Document](../../../.kiro/specs/data-collection-comprehensive-optimization/design.md)
