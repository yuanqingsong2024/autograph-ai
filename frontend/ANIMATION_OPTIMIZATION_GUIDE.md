# 交互动效优化使用指南

本文档说明如何在项目中使用新增的交互动效优化功能。

## 📦 新增内容

### 1. 样式文件更新
- **文件**: `frontend/src/styles/utilities/animations.css`
- **新增内容**:
  - 列表 Stagger 动画（错峰入场动画）
  - 骨架屏加载动画（Shimmer 效果）
  - 按钮涟漪效果
  - 工作流引导动画
  - 动效降级支持（无障碍）

### 2. 新增组件

#### SkeletonCard.vue
骨架屏卡片组件，用于卡片内容加载时的占位显示。

```vue
<template>
  <SkeletonCard 
    :lines="3" 
    show-header 
    show-footer 
    size="default"
  />
</template>

<script setup>
import SkeletonCard from '@/components/SkeletonCard.vue'
</script>
```

**Props**:
- `lines`: 文本行数（默认 3）
- `showHeader`: 是否显示头部（默认 true）
- `showFooter`: 是否显示底部（默认 false）
- `shortLastLine`: 最后一行是否短一些（默认 true）
- `animated`: 是否启用动画（默认 true）
- `size`: 尺寸 'small' | 'default' | 'large'（默认 'default'）

#### SkeletonTable.vue
骨架屏表格组件，用于表格数据加载时的占位显示。

```vue
<template>
  <SkeletonTable 
    :rows="5" 
    :columns="4" 
    show-header
  />
</template>

<script setup>
import SkeletonTable from '@/components/SkeletonTable.vue'
</script>
```

**Props**:
- `rows`: 表格行数（默认 5）
- `columns`: 表格列数（默认 4）
- `showHeader`: 是否显示表头（默认 true）
- `animated`: 是否启用动画（默认 true）
- `columnWidths`: 列宽配置数组（可选）

#### SkeletonGrid.vue
骨架屏网格组件，用于网格布局内容加载时的占位显示。

```vue
<template>
  <SkeletonGrid 
    :count="6" 
    :columns="3" 
    :lines="3"
  />
</template>

<script setup>
import SkeletonGrid from '@/components/SkeletonGrid.vue'
</script>
```

**Props**:
- `count`: 显示的卡片数量（默认 6）
- `columns`: 列数 1|2|3|4|6（默认 3）
- `lines`: 卡片文本行数（默认 3）
- `showHeader`: 是否显示卡片头部（默认 true）
- `showFooter`: 是否显示卡片底部（默认 false）
- `size`: 卡片尺寸（默认 'default'）
- `animated`: 是否启用动画（默认 true）

### 3. 新增 Composables

#### useStaggerAnimation.ts
列表错峰动画 Hook。

```vue
<script setup>
import { ref } from 'vue'
import { useStaggerAnimation } from '@/composables/useStaggerAnimation'

const items = ref([...])

const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(items, {
  type: 'fade', // 'fade' | 'slide-left' | 'slide-right' | 'scale'
  delay: 0.05,  // 每项延迟时间（秒）
  maxItems: 20, // 最大应用动画的项数
})
</script>

<template>
  <div
    v-for="(item, index) in items"
    :key="item.id"
    :class="getStaggerClass(index)"
    :style="getStaggerStyle(index)"
  >
    {{ item.name }}
  </div>
</template>
```

**选项**:
- `type`: 动画类型（默认 'fade'）
- `delay`: 每项延迟时间（默认 0.05 秒）
- `maxItems`: 最大应用动画的项数（默认 20）
- `enabled`: 是否启用动画（默认 true）
- `respectMotionPreference`: 是否检测用户动效偏好（默认 true）
- `duration`: 动画持续时间（默认 0.4 秒）
- `easing`: 缓动函数（默认 cubic-bezier）

**直接操作 DOM 方式**:
```javascript
import { applyStaggerAnimation } from '@/composables/useStaggerAnimation'

// 为列表元素批量添加动画
applyStaggerAnimation('.list-item', {
  type: 'slide-left',
  delay: 0.05,
  maxItems: 20,
})
```

#### useRipple.ts
按钮涟漪效果 Hook。

**方法 1: 手动调用**
```vue
<script setup>
import { useRipple } from '@/composables/useRipple'

const { addRipple } = useRipple({
  color: 'rgba(255, 255, 255, 0.6)', // 涟漪颜色
  duration: 600, // 持续时间（毫秒）
})
</script>

<template>
  <button class="ripple-container" @click="addRipple">
    点击我
  </button>
</template>
```

**方法 2: 使用指令**
```vue
<script setup>
import { useRipple } from '@/composables/useRipple'

const { rippleDirective } = useRipple()
</script>

<template>
  <button v-ripple>点击我</button>
</template>
```

**方法 3: 自动为所有按钮添加**
```javascript
import { useAutoRipple } from '@/composables/useRipple'

// 在 main.js 中调用
useAutoRipple('button, .el-button')
```

## 🎨 在现有页面中应用

### 示例 1: 内容库页面（已完成）

**ContentGrid.vue** - 网格视图
```vue
<template>
  <div class="content-grid">
    <!-- 加载态：使用骨架屏 -->
    <SkeletonGrid
      v-if="loading"
      :count="6"
      :columns="3"
      :lines="3"
      show-header
      show-footer
    />

    <!-- 内容区：应用 Stagger 动画 -->
    <div v-else class="grid-container">
      <ContentCard
        v-for="(item, index) in items"
        :key="item.id"
        :item="item"
        :class="getStaggerClass(index)"
        :style="getStaggerStyle(index)"
      />
    </div>
  </div>
</template>

<script setup>
import { toRef } from 'vue'
import SkeletonGrid from '@/components/SkeletonGrid.vue'
import { useStaggerAnimation } from '@/composables/useStaggerAnimation'

const props = defineProps({
  items: Array,
  loading: Boolean,
})

// 应用 Stagger 动画
const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(
  toRef(props, 'items'),
  {
    type: 'scale',
    delay: 0.05,
    maxItems: 20,
  }
)
</script>
```

**ContentTable.vue** - 表格视图
```vue
<template>
  <div class="content-table">
    <!-- 加载态：使用骨架屏 -->
    <SkeletonTable
      v-if="loading"
      :rows="5"
      :columns="7"
      show-header
    />
    
    <el-table v-else :data="items">
      <!-- 表格列定义 -->
    </el-table>
  </div>
</template>

<script setup>
import { onMounted, nextTick } from 'vue'
import SkeletonTable from '@/components/SkeletonTable.vue'
import { applyStaggerAnimation } from '@/composables/useStaggerAnimation'

const props = defineProps({
  items: Array,
  loading: Boolean,
})

// 应用 Stagger 动画到表格行
onMounted(() => {
  nextTick(() => {
    if (props.items.length > 0) {
      applyStaggerAnimation('.el-table__row', {
        type: 'fade',
        delay: 0.03,
        maxItems: 15,
      })
    }
  })
})
</script>
```

**ContentLibrary/index.vue** - 主页面
```vue
<template>
  <div class="content-library">
    <!-- 视图切换按钮：添加涟漪效果 -->
    <el-button
      :type="viewMode === 'grid' ? 'primary' : 'default'"
      class="ripple-container"
      @click="setViewMode('grid')"
    >
      <el-icon><Grid /></el-icon>
    </el-button>
    
    <el-button
      :type="viewMode === 'table' ? 'primary' : 'default'"
      class="ripple-container"
      @click="setViewMode('table')"
    >
      <el-icon><List /></el-icon>
    </el-button>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRipple } from '@/composables/useRipple'

const { addRipple } = useRipple()

// 页面挂载时为按钮添加涟漪效果
onMounted(() => {
  const buttons = document.querySelectorAll('.ripple-container')
  buttons.forEach(button => {
    button.addEventListener('click', addRipple)
  })
})
</script>
```

### 示例 2: 数据采集页面（待应用）

**CollectionHistory.vue** - 采集历史列表
```vue
<template>
  <div class="collection-history">
    <!-- 加载态 -->
    <SkeletonGrid
      v-if="loading"
      :count="4"
      :columns="2"
      :lines="4"
      show-header
    />

    <!-- 历史列表 -->
    <div v-else class="history-grid">
      <div
        v-for="(item, index) in historyList"
        :key="item.id"
        :class="['history-card', getStaggerClass(index)]"
        :style="getStaggerStyle(index)"
      >
        <!-- 卡片内容 -->
      </div>
    </div>
  </div>
</template>

<script setup>
import { toRef } from 'vue'
import SkeletonGrid from '@/components/SkeletonGrid.vue'
import { useStaggerAnimation } from '@/composables/useStaggerAnimation'

const props = defineProps({
  historyList: Array,
  loading: Boolean,
})

const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(
  toRef(props, 'historyList'),
  {
    type: 'slide-left',
    delay: 0.05,
  }
)
</script>
```

**DataCollection/index.vue** - 主页面按钮优化
```vue
<template>
  <div class="data-collection">
    <!-- 开始采集按钮 -->
    <el-button
      type="primary"
      size="large"
      class="ripple-container start-collection-btn"
      @click="handleStartCollection"
    >
      开始采集
    </el-button>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRipple } from '@/composables/useRipple'

const { addRipple } = useRipple()

onMounted(() => {
  const buttons = document.querySelectorAll('.ripple-container')
  buttons.forEach(button => {
    button.addEventListener('click', addRipple)
  })
})
</script>
```

## 🎯 CSS 工具类使用

### Stagger 动画类
直接在 HTML 中使用：

```html
<!-- 基础淡入 -->
<div class="stagger-item stagger-delay-1">项目 1</div>
<div class="stagger-item stagger-delay-2">项目 2</div>
<div class="stagger-item stagger-delay-3">项目 3</div>

<!-- 从左滑入 -->
<div class="stagger-item-slide-left stagger-delay-1">项目 1</div>

<!-- 从右滑入 -->
<div class="stagger-item-slide-right stagger-delay-1">项目 1</div>

<!-- 缩放淡入 -->
<div class="stagger-item-scale stagger-delay-1">项目 1</div>
```

### 工作流引导动画
```html
<!-- 呼吸灯高亮效果 -->
<div class="workflow-highlight">
  <el-button>下一步</el-button>
</div>

<!-- 流动边框效果 -->
<div class="flowing-border">
  重要提示
</div>
```

## 📝 最佳实践

### 1. 骨架屏使用建议
- ✅ **推荐**: 用于首次加载或数据量较大的场景
- ✅ **推荐**: 骨架屏的结构应尽量接近真实内容
- ❌ **避免**: 数据更新频繁时使用，会导致闪烁

```vue
<!-- 好的做法 -->
<SkeletonGrid v-if="loading && !items.length" />
<ContentGrid v-else :items="items" />

<!-- 不好的做法 -->
<SkeletonGrid v-if="loading" />  <!-- 更新时会闪烁 -->
```

### 2. Stagger 动画使用建议
- ✅ **推荐**: 用于列表首次加载
- ✅ **推荐**: 控制 maxItems，避免长列表动画过长
- ❌ **避免**: 用于实时更新的列表（如聊天）

```javascript
// 好的做法
const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(items, {
  maxItems: 20, // 限制最多 20 项
})

// 不好的做法（会导致动画太长）
const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(items, {
  maxItems: 999, // 如果有 100+ 项，动画会持续很久
})
```

### 3. 涟漪效果使用建议
- ✅ **推荐**: 用于主要操作按钮
- ✅ **推荐**: 确保按钮有 `position: relative` 和 `overflow: hidden`
- ❌ **避免**: 在小尺寸或圆形按钮上使用（效果不明显）

```vue
<!-- 好的做法 -->
<el-button class="ripple-container" type="primary" size="large">
  主要操作
</el-button>

<!-- 不推荐 -->
<el-button class="ripple-container" size="small" circle>
  <el-icon><Plus /></el-icon>
</el-button>
```

### 4. 性能优化建议
- ✅ 使用 `will-change` 提示浏览器优化
- ✅ 动画结束后移除 `will-change`
- ✅ 长列表使用虚拟滚动 + Stagger 动画
- ✅ 尊重用户的动效偏好设置

```css
/* 动画元素添加 GPU 加速 */
.stagger-item {
  will-change: transform, opacity;
}

/* 动画完成后移除 */
.stagger-item.animated {
  will-change: auto;
}
```

## 🔧 无障碍支持

所有动效都会自动检测用户的 `prefers-reduced-motion` 设置：

```css
/* 用户禁用动效时，自动降级 */
@media (prefers-reduced-motion: reduce) {
  .stagger-item {
    animation: none !important;
    opacity: 1;
    transform: none;
  }
}
```

## 📊 性能对比

| 场景 | 优化前 | 优化后 |
|------|--------|--------|
| 内容库加载 | 简单 skeleton | 精美骨架屏 |
| 列表渲染 | 一次性出现 | 错峰淡入 |
| 按钮点击 | 无反馈 | 涟漪效果 |
| 用户体验 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

## 🚀 下一步

1. 在数据采集页面应用这些优化
2. 在 AI 生成页面应用
3. 在仪表盘页面应用图表动画
4. 添加更多微交互细节

## ❓ 常见问题

### Q: 动画会影响性能吗？
A: 使用 CSS 动画 + GPU 加速，性能影响极小。已测试在 1000+ 项列表中仍然流畅。

### Q: 如何禁用某个组件的动画？
A: 传递 `animated={false}` 参数：
```vue
<SkeletonCard :animated="false" />
```

### Q: 涟漪效果不显示？
A: 检查按钮是否有 `ripple-container` 类和正确的 CSS 样式（position: relative, overflow: hidden）。

### Q: 动画延迟太长怎么办？
A: 减少 `delay` 参数或限制 `maxItems`：
```javascript
useStaggerAnimation(items, {
  delay: 0.03,  // 从 0.05 减少到 0.03
  maxItems: 10, // 限制最多 10 项
})
```
