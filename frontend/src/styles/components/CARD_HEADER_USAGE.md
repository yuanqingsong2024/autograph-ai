# 统一卡片头部样式使用指南

## 概述

`card-header-unified.css` 提供了一套统一的卡片头部样式,用于在整个应用中保持一致的视觉风格。该样式已经应用于成本监控组件,并可以轻松应用到其他页面。

## 基础使用

### 1. HTML 结构

```html
<div class="unified-card-header">
  <h3 class="header-title">
    <el-icon><Money /></el-icon>
    标题文字
  </h3>
  <div class="header-actions">
    <el-select v-model="value" size="small">
      <el-option label="选项1" value="1" />
    </el-select>
    <el-button size="small">
      <el-icon><Refresh /></el-icon>
      刷新
    </el-button>
  </div>
</div>
```

### 2. Vue 组件中使用

```vue
<template>
  <el-card class="my-card">
    <template #header>
      <div class="unified-card-header gradient-primary">
        <h3 class="header-title">
          <el-icon><DataAnalysis /></el-icon>
          数据分析
        </h3>
        <div class="header-actions">
          <el-select v-model="timeRange" size="small">
            <el-option label="今日" value="today" />
            <el-option label="本周" value="week" />
          </el-select>
          <el-button size="small" @click="refresh">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </div>
    </template>
    
    <!-- 卡片内容 -->
    <div class="card-content">
      <!-- 你的内容 -->
    </div>
  </el-card>
</template>

<script setup>
import { ref } from 'vue'
import { DataAnalysis, Refresh } from '@element-plus/icons-vue'

const timeRange = ref('today')

const refresh = () => {
  // 刷新逻辑
}
</script>
```

## 渐变色变体

### 可用的渐变色类

- `.gradient-primary` - 主色调渐变 (紫色,默认)
- `.gradient-success` - 成功色渐变 (绿色)
- `.gradient-info` - 信息色渐变 (蓝色)
- `.gradient-warning` - 警告色渐变 (橙色)
- `.gradient-danger` - 危险色渐变 (红色)
- `.gradient-dark` - 深色渐变 (灰黑色)
- `.gradient-cyan` - 青色渐变
- `.gradient-purple` - 紫色渐变

### 使用示例

```html
<!-- 成功色渐变 -->
<div class="unified-card-header gradient-success">
  <h3 class="header-title">
    <el-icon><SuccessFilled /></el-icon>
    操作成功
  </h3>
</div>

<!-- 警告色渐变 -->
<div class="unified-card-header gradient-warning">
  <h3 class="header-title">
    <el-icon><Warning /></el-icon>
    注意事项
  </h3>
</div>
```

## 辅助类

### 紧凑模式

适用于需要更小高度的场景:

```html
<div class="unified-card-header compact gradient-primary">
  <h3 class="header-title">
    <el-icon><Setting /></el-icon>
    设置
  </h3>
</div>
```

### 无装饰模式

移除背景装饰图案:

```html
<div class="unified-card-header no-decoration gradient-info">
  <h3 class="header-title">简洁标题</h3>
</div>
```

### 居中对齐

标题居中显示:

```html
<div class="unified-card-header center gradient-primary">
  <h3 class="header-title">
    <el-icon><Star /></el-icon>
    居中标题
  </h3>
</div>
```

### 无阴影

移除文字阴影效果:

```html
<div class="unified-card-header no-shadow gradient-primary">
  <h3 class="header-title">无阴影标题</h3>
</div>
```

## 完整示例

### 数据统计卡片

```vue
<template>
  <el-card class="stats-card">
    <template #header>
      <div class="unified-card-header gradient-info">
        <h3 class="header-title">
          <el-icon><TrendCharts /></el-icon>
          数据统计
        </h3>
        <div class="header-actions">
          <el-select v-model="period" size="small" style="width: 120px">
            <el-option label="今日" value="today" />
            <el-option label="本周" value="week" />
            <el-option label="本月" value="month" />
          </el-select>
          <el-button size="small" :loading="loading" @click="loadData">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </div>
    </template>
    
    <div class="stats-content">
      <!-- 统计内容 -->
    </div>
  </el-card>
</template>
```

### 设置面板

```vue
<template>
  <el-card class="settings-card">
    <template #header>
      <div class="unified-card-header gradient-dark compact">
        <h3 class="header-title">
          <el-icon><Setting /></el-icon>
          系统设置
        </h3>
        <div class="header-actions">
          <el-button size="small" type="primary" @click="save">
            <el-icon><Check /></el-icon>
            保存
          </el-button>
          <el-button size="small" @click="reset">
            <el-icon><RefreshLeft /></el-icon>
            重置
          </el-button>
        </div>
      </div>
    </template>
    
    <div class="settings-content">
      <!-- 设置表单 -->
    </div>
  </el-card>
</template>
```

### 警告提示卡片

```vue
<template>
  <el-card class="warning-card">
    <template #header>
      <div class="unified-card-header gradient-warning no-decoration">
        <h3 class="header-title">
          <el-icon><Warning /></el-icon>
          重要提示
        </h3>
        <div class="header-actions">
          <el-button size="small" text @click="dismiss">
            <el-icon><Close /></el-icon>
            关闭
          </el-button>
        </div>
      </div>
    </template>
    
    <div class="warning-content">
      <!-- 警告内容 -->
    </div>
  </el-card>
</template>
```

## 响应式行为

该样式已经内置了响应式支持:

- **桌面端 (> 1024px)**: 标题和操作按钮横向排列
- **平板端 (768px - 1023px)**: 保持横向布局,但间距调整
- **移动端 (< 768px)**: 标题和操作按钮纵向排列
- **小屏移动端 (< 480px)**: 进一步优化间距和字体大小

无需额外配置,样式会自动适配不同屏幕尺寸。

## 深色主题支持

样式已经内置了深色主题支持,当应用切换到深色主题时,卡片头部会自动调整:

- 渐变色会变得更深
- 文字阴影会增强
- 按钮和选择器的背景会调整

无需额外配置,只需确保你的应用正确设置了 `.dark` 或 `html.dark` 类。

## 自定义样式

如果需要自定义样式,可以在组件的 scoped 样式中覆盖:

```vue
<style scoped>
/* 自定义标题字体大小 */
.unified-card-header .header-title {
  font-size: 22px;
}

/* 自定义按钮样式 */
.unified-card-header .header-actions .el-button {
  background: rgba(255, 255, 255, 0.3);
}

/* 自定义渐变色 */
.unified-card-header.custom-gradient {
  background: linear-gradient(135deg, #ff6b6b 0%, #feca57 100%);
}
</style>
```

## 注意事项

1. **图标大小**: 建议使用 Element Plus 的图标组件,大小会自动适配
2. **按钮数量**: 操作区域建议不超过 3 个按钮,以保持视觉平衡
3. **标题长度**: 标题文字建议不超过 20 个字符,避免换行
4. **移动端**: 在移动端,操作按钮会自动换行,请确保按钮文字简洁
5. **深色主题**: 如果使用自定义渐变色,请同时定义深色主题下的样式

## 浏览器兼容性

- Chrome/Edge: 完全支持
- Firefox: 完全支持
- Safari: 完全支持
- IE11: 不支持 (应用已不再支持 IE11)

## 可访问性

该样式已经考虑了可访问性:

- 支持键盘导航
- 支持高对比度模式
- 支持减少动画偏好设置
- 按钮有适当的焦点样式

## 更新日志

### v1.0.0 (2024-12-03)
- 初始版本
- 支持 8 种渐变色变体
- 内置响应式支持
- 深色主题适配
- 可访问性增强
