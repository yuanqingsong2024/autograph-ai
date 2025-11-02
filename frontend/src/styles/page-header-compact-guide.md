# 紧凑型页面头部使用指南

## 概述

紧凑型页面头部样式系统旨在优化所有页面的头部区域，减少不必要的空白，提升空间利用率和视觉美感。

## 快速开始

### 1. 引入样式文件

确保在 `main.js` 中引入了紧凑型头部样式：

```javascript
import './styles/page-header-compact.css'
import './styles/page-header-responsive.css'
```

### 2. 应用样式类

在页面组件中使用紧凑型头部样式：

```vue
<template>
  <div class="your-page">
    <!-- 紧凑型页面头部 -->
    <div class="page-header page-header-compact">
      <!-- 背景装饰层 -->
      <div class="header-background">
        <div class="header-gradient"></div>
        <div class="header-pattern"></div>
      </div>
      
      <!-- 内容层 -->
      <div class="header-content header-content-compact">
        <!-- 标题区域 -->
        <div class="header-text header-text-compact">
          <h1 class="header-title header-title-compact">
            <el-icon class="title-icon title-icon-compact"><YourIcon /></el-icon>
            页面标题
          </h1>
          <p class="header-subtitle header-subtitle-compact">
            页面描述文字
          </p>
        </div>
        
        <!-- 统计卡片区域 -->
        <div class="header-stats header-stats-compact">
          <div class="stat-card stat-card-compact">
            <div class="stat-icon success">
              <el-icon><Check /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">123</div>
              <div class="stat-label">标签</div>
            </div>
          </div>
          <!-- 更多统计卡片... -->
        </div>
      </div>
    </div>
  </div>
</template>
```

## 样式类说明

### 核心样式类

| 样式类 | 说明 | 应用元素 |
|--------|------|----------|
| `page-header-compact` | 紧凑型页面头部容器 | 头部最外层div |
| `header-content-compact` | 头部内容区域 | 内容容器div |
| `header-text-compact` | 标题文本区域 | 标题容器div |
| `header-title-compact` | 页面标题 | h1标签 |
| `title-icon-compact` | 标题图标 | el-icon |
| `header-subtitle-compact` | 页面副标题/描述 | p标签 |
| `header-stats-compact` | 统计卡片容器 | 统计区域div |
| `stat-card-compact` | 统计卡片 | 单个卡片div |

### 统计图标类型

统计卡片的图标支持以下类型：

- `success` - 成功/绿色主题
- `warning` - 警告/橙色主题
- `primary` - 主要/蓝色主题
- `info` - 信息/青色主题

## 迁移指南

### 从旧版头部迁移

如果你的页面使用了旧版头部样式，按以下步骤迁移：

#### 步骤1：添加紧凑样式类

```html
<!-- 旧版 -->
<div class="page-header">
  <div class="header-content">
    <h1 class="page-title">标题</h1>
  </div>
</div>

<!-- 新版 -->
<div class="page-header page-header-compact">
  <div class="header-content header-content-compact">
    <div class="header-text header-text-compact">
      <h1 class="header-title header-title-compact">标题</h1>
    </div>
  </div>
</div>
```

#### 步骤2：添加背景装饰层

```html
<div class="page-header page-header-compact">
  <!-- 添加背景装饰层 -->
  <div class="header-background">
    <div class="header-gradient"></div>
    <div class="header-pattern"></div>
  </div>
  
  <div class="header-content header-content-compact">
    <!-- 内容... -->
  </div>
</div>
```

#### 步骤3：更新统计卡片

```html
<!-- 旧版 -->
<div class="stat-card">
  <div class="stat-number">123</div>
  <div class="stat-label">标签</div>
</div>

<!-- 新版 -->
<div class="stat-card stat-card-compact">
  <div class="stat-icon success">
    <el-icon><Check /></el-icon>
  </div>
  <div class="stat-content">
    <div class="stat-value">123</div>
    <div class="stat-label">标签</div>
  </div>
</div>
```

## 响应式设计

紧凑型头部样式系统内置了完整的响应式支持：

### 断点说明

- **桌面端** (> 1024px): 完整布局，水平排列
- **平板端** (768px - 1023px): 适度压缩，统计卡片可换行
- **移动端** (< 768px): 垂直堆叠，统计卡片全宽显示
- **小屏手机** (< 480px): 进一步压缩，统计卡片两列布局

### 横屏模式

在移动设备横屏模式下，头部会自动切换为更紧凑的水平布局。

## 自定义配置

### CSS变量

你可以通过覆盖CSS变量来自定义头部样式：

```css
:root {
  /* 调整垂直内边距 */
  --header-compact-padding-y: 20px;
  
  /* 调整标题字号 */
  --header-title-size: 26px;
  
  /* 调整统计卡片间距 */
  --header-stat-card-gap: 12px;
}
```

### 页面特定样式

如果需要为特定页面添加自定义样式：

```css
/* 在页面组件的 <style scoped> 中 */
.your-page .page-header-compact {
  /* 自定义样式 */
  background: linear-gradient(135deg, #your-color-1, #your-color-2);
}
```

## 浏览器兼容性

紧凑型头部样式系统支持以下浏览器：

- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+
- ✅ iOS Safari 14+
- ✅ Chrome Mobile 90+

### 降级方案

对于不支持某些CSS特性的浏览器，系统提供了优雅降级：

- **Flexbox不支持**: 自动降级为浮动布局
- **Backdrop-filter不支持**: 使用纯色背景替代
- **CSS变量不支持**: 使用固定值作为fallback

## 可访问性

紧凑型头部样式系统遵循WCAG 2.1 AA标准：

### 键盘导航

- 统计卡片支持Tab键导航
- 提供清晰的焦点指示器

### 屏幕阅读器

- 使用语义化HTML标签
- 为图标提供文本替代
- 支持ARIA标签

### 颜色对比度

- 标题文字与背景对比度 ≥ 4.5:1
- 描述文字与背景对比度 ≥ 3:1
- 统计数字与背景对比度 ≥ 4.5:1

### 减少动画

系统自动检测用户的动画偏好设置，在用户启用"减少动画"时禁用所有动画效果。

## 性能优化

### GPU加速

所有动画效果使用`transform`和`opacity`属性，充分利用GPU加速。

### 关键CSS

建议将头部样式内联到HTML中，以加快首次渲染速度。

### 懒加载

非关键装饰元素可以延迟加载，优先渲染核心内容。

## 已知问题

### IE11兼容性

IE11不支持CSS变量和backdrop-filter，会自动降级为固定值和纯色背景。

### Safari旧版本

Safari 13及以下版本的backdrop-filter效果可能不理想，建议升级到Safari 14+。

## 示例代码

### Dashboard页面示例

```vue
<div class="page-header page-header-compact">
  <div class="header-background">
    <div class="header-gradient"></div>
    <div class="header-pattern"></div>
  </div>
  <div class="header-content header-content-compact">
    <div class="header-text header-text-compact">
      <h1 class="header-title header-title-compact">
        <el-icon class="title-icon title-icon-compact"><TrendCharts /></el-icon>
        仪表盘
      </h1>
      <p class="header-subtitle header-subtitle-compact">
        欢迎回来！这里是您的数据概览和系统状态
      </p>
    </div>
    <div class="header-stats header-stats-compact">
      <div class="stat-card stat-card-compact">
        <div class="stat-icon primary">
          <el-icon><Refresh /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">刷新</div>
          <div class="stat-label">数据</div>
        </div>
      </div>
    </div>
  </div>
</div>
```

### Settings页面示例

```vue
<div class="page-header page-header-compact">
  <div class="header-background">
    <div class="header-gradient"></div>
    <div class="header-pattern"></div>
  </div>
  <div class="header-content header-content-compact">
    <div class="header-text header-text-compact">
      <h1 class="header-title header-title-compact">
        <el-icon class="title-icon title-icon-compact"><Setting /></el-icon>
        系统设置
      </h1>
      <p class="header-subtitle header-subtitle-compact">
        配置AI模型、平台连接和系统参数
      </p>
    </div>
    <div class="header-stats header-stats-compact">
      <div class="stat-card stat-card-compact">
        <div class="stat-icon primary">
          <el-icon><Setting /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">5</div>
          <div class="stat-label">AI模型</div>
        </div>
      </div>
      <div class="stat-card stat-card-compact">
        <div class="stat-icon success">
          <el-icon><Check /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">3</div>
          <div class="stat-label">已启用</div>
        </div>
      </div>
    </div>
  </div>
</div>
```

## 技术支持

如有问题或建议，请联系开发团队。

## 更新日志

### v1.0.0 (2024-11)

- ✨ 初始版本发布
- ✅ 支持所有主要页面
- ✅ 完整的响应式设计
- ✅ 浏览器兼容性支持
- ✅ 可访问性增强
- ✅ 性能优化
