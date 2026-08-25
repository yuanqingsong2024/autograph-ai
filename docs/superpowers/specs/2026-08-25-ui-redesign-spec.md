# Autograph.ai 整体 UI 重构方案

**版本**: v1.0
**日期**: 2026-08-25
**状态**: 待开发

---

## 一、设计愿景与原则

### 1.1 设计愿景

打造一个 **专业、高效、一致** 的内容管理与发布平台，让用户在复杂的工作流中保持清晰的思路和流畅的体验。

### 1.2 设计原则

| 原则 | 说明 | 实践 |
|------|------|------|
| **清晰优先** | 信息层次分明，重点突出 | 使用 PageHeader 展示核心信息，卡片分组相关内容 |
| **一致性** | 全局统一的视觉语言和交互模式 | 设计 Token 统一管控，所有组件遵循同一规范 |
| **高效性** | 减少操作步骤，快速完成任务 | 一键导入、智能推荐、快捷键支持 |
| **可扩展** | 模块化设计，便于功能迭代 | 组件独立、配置驱动、主题切换 |
| **无障碍** | 支持键盘操作、屏幕阅读器 | ARIA 标签、焦点管理、高对比度支持 |

### 1.3 目标用户

- **内容运营人员**: 需要快速生成和发布内容
- **SEO 专员**: 需要分析优化网站内容
- **营销团队**: 需要多平台管理和数据分析
- **技术团队**: 需要系统配置和集成

---

## 二、设计系统

### 2.1 设计 Token

设计 Token 是整个设计系统的基础，通过 CSS 变量实现统一管控。

#### 2.1.1 颜色系统

```css
:root {
  /* ==================== 主色系 ==================== */
  /* 主色 - 紫蓝色调，代表智慧和创造力 */
  --color-primary-50: #f5f3ff;
  --color-primary-100: #ede9fe;
  --color-primary-200: #ddd6fe;
  --color-primary-300: #c4b5fd;
  --color-primary-400: #a78bfa;
  --color-primary-500: #8b5cf6;  /* 主色 */
  --color-primary-600: #7c3aed;
  --color-primary-700: #6d28d9;
  --color-primary-800: #5b21b6;
  --color-primary-900: #4c1d95;

  /* ==================== 功能色系 ==================== */
  /* 成功 - 绿色调 */
  --color-success-50: #f0fdf4;
  --color-success-500: #22c55e;
  --color-success-600: #16a34a;
  --color-success-700: #15803d;

  /* 警告 - 橙色调 */
  --color-warning-50: #fffbeb;
  --color-warning-500: #f59e0b;
  --color-warning-600: #d97706;
  --color-warning-700: #b45309;

  /* 错误 - 红色调 */
  --color-danger-50: #fef2f2;
  --color-danger-500: #ef4444;
  --color-danger-600: #dc2626;
  --color-danger-700: #b91c1c;

  /* 信息 - 蓝色调 */
  --color-info-50: #eff6ff;
  --color-info-500: #3b82f6;
  --color-info-600: #2563eb;
  --color-info-700: #1d4ed8;

  /* ==================== 中性色系 ==================== */
  /* 灰色调，用于文本、边框、背景 */
  --color-gray-50: #f9fafb;
  --color-gray-100: #f3f4f6;
  --color-gray-200: #e5e7eb;
  --color-gray-300: #d1d5db;
  --color-gray-400: #9ca3af;
  --color-gray-500: #6b7280;
  --color-gray-600: #4b5563;
  --color-gray-700: #374151;
  --color-gray-800: #1f2937;
  --color-gray-900: #111827;

  /* ==================== 语义色 ==================== */
  /* 浅色主题 */
  --color-text-primary: var(--color-gray-900);
  --color-text-secondary: var(--color-gray-600);
  --color-text-tertiary: var(--color-gray-400);
  --color-text-disabled: var(--color-gray-300);

  --color-bg-primary: #ffffff;
  --color-bg-secondary: var(--color-gray-50);
  --color-bg-tertiary: var(--color-gray-100);

  --color-border-primary: var(--color-gray-200);
  --color-border-secondary: var(--color-gray-100);
  --color-border-hover: var(--color-gray-300);

  /* ==================== 渐变色 ==================== */
  --gradient-primary: linear-gradient(135deg, var(--color-primary-500) 0%, var(--color-primary-700) 100%);
  --gradient-success: linear-gradient(135deg, var(--color-success-500) 0%, var(--color-success-700) 100%);
  --gradient-warning: linear-gradient(135deg, var(--color-warning-500) 0%, var(--color-warning-700) 100%);
  --gradient-danger: linear-gradient(135deg, var(--color-danger-500) 0%, var(--color-danger-700) 100%);

  --gradient-bg-light: linear-gradient(135deg, #faf9f7 0%, #f5f3f0 100%);
  --gradient-bg-dark: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
}
```

#### 2.1.2 字体系统

```css
:root {
  /* ==================== 字体族 ==================== */
  --font-family-sans: 'Inter', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  --font-family-mono: 'JetBrains Mono', 'Fira Code', monospace;

  /* ==================== 字号 ==================== */
  /* 基于 4px 网格系统 */
  --font-size-xs: 0.75rem;    /* 12px */
  --font-size-sm: 0.875rem;   /* 14px */
  --font-size-base: 1rem;     /* 16px */
  --font-size-lg: 1.125rem;   /* 18px */
  --font-size-xl: 1.25rem;    /* 20px */
  --font-size-2xl: 1.5rem;    /* 24px */
  --font-size-3xl: 1.875rem;  /* 30px */
  --font-size-4xl: 2.25rem;   /* 36px */

  /* ==================== 字重 ==================== */
  --font-weight-normal: 400;
  --font-weight-medium: 500;
  --font-weight-semibold: 600;
  --font-weight-bold: 700;

  /* ==================== 行高 ==================== */
  --line-height-none: 1;
  --line-height-tight: 1.25;
  --line-height-snug: 1.375;
  --line-height-normal: 1.5;
  --line-height-relaxed: 1.625;
  --line-height-loose: 2;

  /* ==================== 字间距 ==================== */
  --letter-spacing-tight: -0.025em;
  --letter-spacing-normal: 0;
  --letter-spacing-wide: 0.025em;
  --letter-spacing-wider: 0.05em;
}
```

#### 2.1.3 间距系统

```css
:root {
  /* ==================== 间距刻度 ==================== */
  /* 基于 4px 网格 */
  --space-0: 0;
  --space-1: 0.25rem;   /* 4px */
  --space-2: 0.5rem;    /* 8px */
  --space-3: 0.75rem;   /* 12px */
  --space-4: 1rem;      /* 16px */
  --space-5: 1.25rem;   /* 20px */
  --space-6: 1.5rem;    /* 24px */
  --space-8: 2rem;      /* 32px */
  --space-10: 2.5rem;   /* 40px */
  --space-12: 3rem;     /* 48px */
  --space-16: 4rem;      /* 64px */
  --space-20: 5rem;     /* 80px */
  --space-24: 6rem;     /* 96px */

  /* ==================== 语义间距 ==================== */
  /* 页面级别 */
  --page-padding-x: var(--space-3);      /* 页面左右间距 */
  --page-padding-y: var(--space-3);      /* 页面上下场 */
  --page-gap: var(--space-3);            /* 页面元素间距 */
  --page-max-width: 1440px;              /* 页面最大宽度 */

  /* 卡片级别 */
  --card-padding: var(--space-4);         /* 卡片内边距 */
  --card-gap: var(--space-3);             /* 卡片间距 */
  --card-radius: var(--radius-lg);        /* 卡片圆角 */

  /* 组件级别 */
  --component-gap: var(--space-3);        /* 组件间距 */
  --input-height: var(--space-10);        /* 输入框高度 */
}
```

#### 2.1.4 圆角系统

```css
:root {
  /* ==================== 圆角刻度 ==================== */
  --radius-none: 0;
  --radius-sm: 0.25rem;    /* 4px - 小圆角 */
  --radius-md: 0.5rem;     /* 8px - 中圆角 */
  --radius-lg: 0.75rem;    /* 12px - 大圆角 */
  --radius-xl: 1rem;       /* 16px - 超大圆角 */
  --radius-2xl: 1.5rem;    /* 24px */
  --radius-full: 9999px;    /* 全圆角 - 胶囊按钮 */

  /* ==================== 语义圆角 ==================== */
  --radius-button: var(--radius-md);      /* 按钮 */
  --radius-input: var(--radius-md);       /* 输入框 */
  --radius-card: var(--radius-lg);        /* 卡片 */
  --radius-modal: var(--radius-xl);       /* 弹窗 */
  --radius-avatar: var(--radius-full);    /* 头像 */
  --radius-badge: var(--radius-sm);       /* 徽章 */
}
```

#### 2.1.5 阴影系统

```css
:root {
  /* ==================== 阴影层级 ==================== */
  --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
  --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
  --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);
  --shadow-xl: 0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1);
  --shadow-2xl: 0 25px 50px -12px rgb(0 0 0 / 0.25);

  /* ==================== 语义阴影 ==================== */
  --shadow-card: var(--shadow-md);        /* 卡片 */
  --shadow-card-hover: var(--shadow-lg); /* 卡片悬浮 */
  --shadow-dropdown: var(--shadow-lg);   /* 下拉菜单 */
  --shadow-modal: var(--shadow-2xl);      /* 弹窗 */
  --shadow-button: var(--shadow-sm);      /* 按钮 */
  --shadow-float: 0 8px 30px rgb(0 0 0 / 0.12); /* 浮动元素 */
}
```

---

## 三、导航重构

### 3.1 当前导航问题

| 问题 | 说明 |
|------|------|
| 菜单项过多 | 15+ 个菜单项，层次不清 |
| 功能分散 | SEO/GEO/发布分散在不同位置 |
| 缺少核心入口 | 内容工作台入口不突出 |

### 3.2 新导航结构

```
┌─────────────────────────────────────────────────────────────────┐
│  LOGO    仪表盘  │ 内容工作台  │ SEO  │ GEO  │ 内容库  │  ⚙️  👤 │
└─────────────────────────────────────────────────────────────────┘
```

#### 3.2.1 一级导航项

| 菜单项 | 图标 | 路径 | 说明 |
|--------|------|------|------|
| 仪表盘 | 📊 TrendCharts | /dashboard | 数据概览 |
| 内容工作台 | 🎯 Target | /workspace | **新核心入口** |
| SEO | 📈 ChartLine | /seo/* | SEO 分析优化 |
| GEO | 🤖 Robot | /geo/* | GEO 分析优化 |
| 内容库 | 📦 FolderOpened | /content-library | 内容管理 |
| 设置 | ⚙️ Setting | /settings/* | 系统配置 |
| 用户 | 👤 User | /profile | 个人中心 |

#### 3.2.2 二级导航 (SEO)

```
SEO
├── SEO 分析      /seo/analyze
├── SEO 优化      /seo/optimize
├── 关键词研究    /seo/keywords
└── 竞争对手     /seo/competitor
```

#### 3.2.3 二级导航 (GEO)

```
GEO
├── GEO 分析      /geo/analyze
├── GEO 优化      /geo/optimize
├── 品牌监控      /geo/monitor
└── 引用追踪      /geo/citations
```

#### 3.2.4 二级导航 (设置)

```
设置
├── AI 供应商     /settings/providers
├── 平台配置      /settings/platforms
├── 品牌管理      /settings/brands
├── API 密钥      /settings/api-keys
└── 系统配置      /settings/system
```

### 3.3 侧边栏设计

```
┌────────────────────────────────────────────────┐
│  🤖 Autograph                                │
├────────────────────────────────────────────────┤
│                                                │
│  📊 仪表盘                                    │
│                                                │
│  🎯 内容工作台 ← 新增，置顶                    │
│                                                │
│  📈 SEO                                       │
│     ├─ SEO 分析                               │
│     ├─ SEO 优化                               │
│     ├─ 关键词研究                              │
│     └─ 竞争对手                               │
│                                                │
│  🤖 GEO                                       │
│     ├─ GEO 分析                               │
│     ├─ GEO 优化                               │
│     ├─ 品牌监控                               │
│     └─ 引用追踪                               │
│                                                │
│  📦 内容库                                    │
│                                                │
│  ⚙️ 设置                                      │
│     ├─ AI 供应商                              │
│     ├─ 平台配置                               │
│     ├─ 品牌管理 ← 新增                         │
│     └─ 系统配置                               │
│                                                │
│  ──────────────────────────                    │
│                                                │
│  👤 个人资料                                  │
│                                                │
└────────────────────────────────────────────────┘
```

---

## 四、组件规范

### 4.1 按钮

#### 4.1.1 类型

| 类型 | 样式 | 使用场景 |
|------|------|----------|
| Primary | 紫色填充，主色渐变 | 主要操作，如「发布」「保存」 |
| Secondary | 白色填充，紫色边框 | 次要操作，如「取消」「返回」 |
| Ghost | 透明背景，紫色文字 | 辅助操作，如「编辑」「查看」 |
| Danger | 红色填充 | 危险操作，如「删除」 |
| Icon | 圆形，仅图标 | 工具栏、快捷操作 |

#### 4.1.2 尺寸

| 尺寸 | 高度 | 内边距 | 字号 | 使用场景 |
|------|------|--------|------|----------|
| Large | 44px | 20px 24px | 16px | 主要 CTA |
| Medium | 36px | 12px 16px | 14px | 默认 |
| Small | 28px | 8px 12px | 12px | 紧凑场景 |

#### 4.1.3 状态

| 状态 | 样式 |
|------|------|
| Default | 正常显示 |
| Hover | 亮度 +10%，轻微上移 1px |
| Active | 亮度 -5%，阴影消失 |
| Disabled | 透明度 50%，禁止光标 |
| Loading | 显示 spinner，禁用点击 |

#### 4.1.4 代码示例

```vue
<template>
  <!-- 主要按钮 -->
  <el-button type="primary" size="large">
    发布内容
  </el-button>

  <!-- 次要按钮 -->
  <el-button type="default">
    取消
  </el-button>

  <!-- 幽灵按钮 -->
  <el-button type="text">
    编辑
  </el-button>

  <!-- 危险按钮 -->
  <el-button type="danger" size="small">
    删除
  </el-button>

  <!-- 图标按钮 -->
  <el-button circle>
    <el-icon><Plus /></el-icon>
  </el-button>

  <!-- 加载状态 -->
  <el-button type="primary" :loading="submitting">
    保存中...
  </el-button>
</template>

<style scoped>
/* 按钮涟漪效果 */
.el-button {
  position: relative;
  overflow: hidden;
  transition: all 0.2s ease;
}

.el-button:not(:disabled):hover {
  transform: translateY(-1px);
}

.el-button:not(:disabled):active {
  transform: translateY(0);
}
</style>
```

### 4.2 卡片

#### 4.2.1 类型

| 类型 | 样式 | 使用场景 |
|------|------|----------|
| Default | 白底，浅灰边框 | 普通内容卡片 |
| Elevated | 白底，阴影 | 突出内容卡片 |
| Gradient | 渐变背景 | 统计卡片、状态卡片 |
| Borderless | 无边框 | 表格内嵌卡片 |

#### 4.2.2 结构

```
┌─────────────────────────────────────────────────────┐
│  卡片标题                              [操作按钮]  │  ← Header (可选)
├─────────────────────────────────────────────────────┤
│                                                     │
│                    内容区域                         │
│                                                     │
├─────────────────────────────────────────────────────┤
│                    Footer (可选)                    │
└─────────────────────────────────────────────────────┘
```

#### 4.2.3 代码示例

```vue
<template>
  <!-- 普通卡片 -->
  <div class="card">
    <div class="card-header">
      <h3 class="card-title">卡片标题</h3>
      <el-button type="text">操作</el-button>
    </div>
    <div class="card-body">
      卡片内容
    </div>
  </div>

  <!-- 统计卡片 -->
  <div class="stat-card gradient-primary">
    <div class="stat-icon">
      <el-icon><TrendCharts /></el-icon>
    </div>
    <div class="stat-content">
      <div class="stat-value">1,234</div>
      <div class="stat-label">总发布量</div>
    </div>
  </div>
</template>

<style scoped>
.card {
  background: var(--color-bg-primary);
  border-radius: var(--radius-card);
  border: 1px solid var(--color-border-primary);
  transition: all 0.2s ease;
}

.card:hover {
  box-shadow: var(--shadow-card-hover);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-4);
  border-bottom: 1px solid var(--color-border-secondary);
}

.card-title {
  font-size: var(--font-size-lg);
  font-weight: var(--font-weight-semibold);
  color: var(--color-text-primary);
  margin: 0;
}

.card-body {
  padding: var(--space-4);
}

/* 统计卡片 */
.stat-card {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-4);
  border-radius: var(--radius-lg);
  color: white;
}

.stat-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.2);
  border-radius: var(--radius-md);
  font-size: 24px;
}

.stat-value {
  font-size: var(--font-size-2xl);
  font-weight: var(--font-weight-bold);
}

.stat-label {
  font-size: var(--font-size-sm);
  opacity: 0.9;
}
</style>
```

### 4.3 表单

#### 4.3.1 输入框

| 类型 | 样式 | 使用场景 |
|------|------|----------|
| Default | 灰边框，透明背景 | 普通输入 |
| Filled | 灰色背景 | 强调输入 |
| Outlined | 粗边框，无背景 | 高对比度 |

#### 4.3.2 标签位置

| 位置 | 样式 | 使用场景 |
|------|------|----------|
| Top | 标签在上方 | 默认，标准表单 |
| Left | 标签在左侧 | 行内表单，空间有限 |
| Floating | 浮动标签 | 极简风格 |

#### 4.3.3 代码示例

```vue
<template>
  <el-form label-position="top" :model="form">
    <el-form-item label="内容标题">
      <el-input
        v-model="form.title"
        placeholder="请输入标题"
        clearable
      />
    </el-form-item>

    <el-form-item label="内容正文">
      <el-input
        v-model="form.content"
        type="textarea"
        :rows="6"
        placeholder="请输入内容"
        show-word-limit
        maxlength="5000"
      />
    </el-form-item>

    <el-form-item label="选择平台">
      <el-select v-model="form.platform" placeholder="请选择">
        <el-option label="微博" value="weibo" />
        <el-option label="知乎" value="zhihu" />
        <el-option label="小红书" value="xiaohongshu" />
      </el-select>
    </el-form-item>
  </el-form>
</template>

<style scoped>
:deep(.el-input__wrapper) {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-input);
  box-shadow: none;
  border: 1px solid var(--color-border-primary);
  transition: all 0.2s ease;
}

:deep(.el-input__wrapper:hover) {
  border-color: var(--color-primary-400);
}

:deep(.el-input__wrapper.is-focus) {
  border-color: var(--color-primary-500);
  box-shadow: 0 0 0 3px var(--color-primary-100);
}

:deep(.el-form-item__label) {
  font-weight: var(--font-weight-medium);
  color: var(--color-text-primary);
  margin-bottom: var(--space-2);
}
</style>
```

### 4.4 表格

#### 4.4.1 类型

| 类型 | 样式 | 使用场景 |
|------|------|----------|
| Default | 白底，斑马纹 | 普通列表 |
| Bordered | 带边框 | 紧凑展示 |
| Striped | 斑马纹 | 长列表阅读 |
| Hover | 行悬浮高亮 | 可交互列表 |

#### 4.4.2 功能

| 功能 | 说明 |
|------|------|
| 多选 | Checkbox 列，支持全选 |
| 排序 | 点击列头排序 |
| 筛选 | 列筛选器 |
| 分页 | 底部分页器 |
| 空状态 | 无数据占位 |

#### 4.4.3 代码示例

```vue
<template>
  <el-table
    :data="tableData"
    stripe
    @selection-change="handleSelection"
    @sort-change="handleSort"
  >
    <el-table-column type="selection" width="55" />
    <el-table-column prop="title" label="标题" min-width="200" sortable />
    <el-table-column prop="platform" label="平台" width="120">
      <template #default="{ row }">
        <el-tag>{{ row.platform }}</el-tag>
      </template>
    </el-table-column>
    <el-table-column prop="status" label="状态" width="100">
      <template #default="{ row }">
        <el-tag :type="getStatusType(row.status)">
          {{ row.status }}
        </el-tag>
      </template>
    </el-table-column>
    <el-table-column prop="createdAt" label="创建时间" width="180" sortable />
    <el-table-column label="操作" width="150" fixed="right">
      <template #default="{ row }">
        <el-button type="text" @click="handleEdit(row)">编辑</el-button>
        <el-button type="text" @click="handleDelete(row)">删除</el-button>
      </template>
    </el-table-column>
  </el-table>
</template>
```

### 4.5 弹窗

#### 4.5.1 类型

| 类型 | 尺寸 | 使用场景 |
|------|------|----------|
| Dialog | 480px / 640px / 800px | 表单、确认 |
| Drawer | 400px / 600px / 800px | 详情、编辑 |
| Popconfirm | 自动 | 操作确认 |
| Message | 自动 | 通知提示 |

#### 4.5.2 代码示例

```vue
<template>
  <!-- 弹窗 -->
  <el-dialog
    v-model="dialogVisible"
    title="编辑内容"
    width="640px"
    :close-on-click-modal="false"
  >
    <el-form :model="form">
      <!-- 表单内容 -->
    </el-form>
    <template #footer>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button type="primary" @click="handleSave">保存</el-button>
    </template>
  </el-dialog>

  <!-- 抽屉 -->
  <el-drawer
    v-model="drawerVisible"
    title="内容详情"
    size="600px"
    direction="rtl"
  >
    <!-- 详情内容 -->
  </el-drawer>
</template>
```

---

## 五、页面模板

### 5.1 标准页面结构

```
┌─────────────────────────────────────────────────────────────────┐
│                         侧边栏 (固定)                            │
├─────────────────────────────────────────────────────────────────┤
│  PageHeader                                                    │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  标题                           [统计1] [统计2] [统计3] │   │
│  │  副标题                                                  │   │
│  └─────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  主内容区                                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                                                         │   │
│  │                    页面内容                              │   │
│  │                                                         │   │
│  │                                                         │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  [浮动操作按钮]                                                 │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 5.2 PageHeader 组件

```vue
<template>
  <div class="page-header" :class="{ 'page-header--compact': compact }">
    <div class="page-header__main">
      <div class="page-header__icon" v-if="icon">
        <el-icon><component :is="icon" /></el-icon>
      </div>
      <div class="page-header__content">
        <h1 class="page-header__title">{{ title }}</h1>
        <p class="page-header__subtitle" v-if="subtitle">{{ subtitle }}</p>
      </div>
    </div>
    <div class="page-header__stats" v-if="stats?.length">
      <div
        v-for="(stat, index) in stats"
        :key="index"
        class="page-header__stat"
      >
        <span class="stat-value">{{ stat.value }}</span>
        <span class="stat-label">{{ stat.label }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: var(--space-4) var(--space-6);
  background: var(--color-bg-primary);
  border-radius: var(--radius-lg);
  margin-bottom: var(--page-gap);
}

.page-header--compact {
  padding: var(--space-3) var(--space-4);
}

.page-header__main {
  display: flex;
  align-items: center;
  gap: var(--space-4);
}

.page-header__icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--gradient-primary);
  color: white;
  border-radius: var(--radius-md);
  font-size: 24px;
}

.page-header__title {
  font-size: var(--font-size-2xl);
  font-weight: var(--font-weight-bold);
  color: var(--color-text-primary);
  margin: 0;
}

.page-header__subtitle {
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
  margin: var(--space-1) 0 0;
}

.page-header__stats {
  display: flex;
  gap: var(--space-6);
}

.page-header__stat {
  text-align: center;
}

.stat-value {
  display: block;
  font-size: var(--font-size-xl);
  font-weight: var(--font-weight-bold);
  color: var(--color-text-primary);
}

.stat-label {
  display: block;
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
  margin-top: var(--space-1);
}
</style>
```

### 5.3 页面布局示例

```vue
<template>
  <div class="page page-background">
    <div class="page-container">
      <div class="page-main">
        <!-- 页面头部 -->
        <PageHeader
          title="内容工作台"
          subtitle="一站式内容生成与发布"
          :icon="Target"
          :stats="headerStats"
          :compact="true"
        />

        <!-- 标签页导航 -->
        <el-tabs v-model="activeTab">
          <el-tab-pane label="数据采集" name="collection" />
          <el-tab-pane label="AI生成" name="generation" />
          <el-tab-pane label="内容发布" name="publishing" />
        </el-tabs>

        <!-- 主内容卡片 -->
        <div class="card">
          页面内容
        </div>

        <!-- 统计网格 -->
        <div class="stats-grid">
          <div class="stat-card">...</div>
          <div class="stat-card">...</div>
          <div class="stat-card">...</div>
          <div class="stat-card">...</div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page {
  min-height: 100vh;
  background: var(--gradient-bg-light);
  padding: var(--space-3);
}

.page-container {
  max-width: var(--page-max-width);
  margin: 0 auto;
}

.page-main {
  display: flex;
  flex-direction: column;
  gap: var(--page-gap);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--card-gap);
}

@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
```

---

## 六、响应式策略

### 6.1 断点定义

```css
/* ==================== 断点定义 ==================== */
/* 移动端优先 */

@media (min-width: 640px)  { /* sm - 平板竖屏 */ }
@media (min-width: 768px)  { /* md - 平板横屏 */ }
@media (min-width: 1024px) { /* lg - 小桌面 */ }
@media (min-width: 1280px) { /* xl - 标准桌面 */ }
@media (min-width: 1536px) { /* 2xl - 大桌面 */ }
```

### 6.2 栅格系统

| 断点 | 列数 | 间距 | 最大宽度 |
|------|------|------|----------|
| Mobile (<640px) | 4 | 16px | 100% |
| Tablet (640-1023px) | 8 | 24px | 100% |
| Desktop (≥1024px) | 12 | 24px | 1440px |

### 6.3 响应式行为

| 组件 | <640px | 640-1023px | ≥1024px |
|------|--------|-------------|----------|
| 侧边栏 | 隐藏，可展开 | 收起，仅图标 | 完整显示 |
| 表格 | 卡片化 | 横向滚动 | 完整显示 |
| 表单 | 单列 | 单列/双列 | 可双列 |
| 栅格 | 1列 | 2列 | 4列 |
| 卡片 | 堆叠 | 堆叠/并排 | 并排 |

### 6.4 侧边栏响应式

```css
/* 桌面端：完整侧边栏 */
.sidebar {
  width: 210px;
}

/* 平板端：收起侧边栏 */
@media (max-width: 1023px) {
  .sidebar {
    width: 54px;
  }
  .sidebar__label {
    display: none;
  }
}

/* 移动端：隐藏侧边栏 */
@media (max-width: 767px) {
  .sidebar {
    position: fixed;
    transform: translateX(-100%);
  }
  .sidebar.is-open {
    transform: translateX(0);
  }
}
```

---

## 七、动效规范

### 7.1 动效原则

| 原则 | 说明 |
|------|------|
| **快速响应** | 交互反馈 < 100ms |
| **自然流畅** | 使用缓动函数，避免线性动画 |
| **有目的性** | 动效传达信息，而非装饰 |
| **可关闭** | 尊重用户减少动效偏好 |

### 7.2 缓动函数

```css
:root {
  /* ==================== 缓动函数 ==================== */
  --ease-in: cubic-bezier(0.4, 0, 1, 1);        /* 加速 */
  --ease-out: cubic-bezier(0, 0, 0.2, 1);       /* 减速 */
  --ease-in-out: cubic-bezier(0.4, 0, 0.2, 1); /* 先加后减 */
  --ease-bounce: cubic-bezier(0.68, -0.55, 0.265, 1.55); /* 弹跳 */

  /* ==================== 时长 ==================== */
  --duration-instant: 50ms;   /* 极快 - 颜色变化 */
  --duration-fast: 150ms;     /* 快 - 按钮反馈 */
  --duration-normal: 250ms;   /* 正常 - 展开/收起 */
  --duration-slow: 400ms;     /* 慢 - 页面切换 */
  --duration-slower: 600ms;   /* 更慢 - 大型动画 */
}
```

### 7.3 常用动效

#### 7.3.1 页面切换

```css
.page-enter-active,
.page-leave-active {
  transition: opacity var(--duration-normal) var(--ease-out),
              transform var(--duration-normal) var(--ease-out);
}

.page-enter-from {
  opacity: 0;
  transform: translateX(20px);
}

.page-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}
```

#### 7.3.2 卡片悬浮

```css
.card {
  transition: transform var(--duration-fast) var(--ease-out),
              box-shadow var(--duration-fast) var(--ease-out);
}

.card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
}
```

#### 7.3.3 按钮涟漪

```css
.el-button {
  position: relative;
  overflow: hidden;
}

.ripple {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.3);
  transform: scale(0);
  animation: ripple-effect var(--duration-normal) var(--ease-out);
}

@keyframes ripple-effect {
  to {
    transform: scale(4);
    opacity: 0;
  }
}
```

#### 7.3.4 骨架屏

```css
.skeleton {
  background: linear-gradient(
    90deg,
    var(--color-gray-100) 25%,
    var(--color-gray-200) 50%,
    var(--color-gray-100) 75%
  );
  background-size: 200% 100%;
  animation: skeleton-loading var(--duration-slow) ease-in-out infinite;
}

@keyframes skeleton-loading {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
```

### 7.4 减少动效

```css
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## 八、深色模式

### 8.1 颜色变量覆盖

```css
/* ==================== 深色模式 ==================== */
:root.dark,
[data-theme="dark"] {
  /* 文本色 */
  --color-text-primary: #f9fafb;
  --color-text-secondary: #9ca3af;
  --color-text-tertiary: #6b7280;
  --color-text-disabled: #4b5563;

  /* 背景色 */
  --color-bg-primary: #1f2937;
  --color-bg-secondary: #111827;
  --color-bg-tertiary: #0f172a;

  /* 边框色 */
  --color-border-primary: #374151;
  --color-border-secondary: #1f2937;
  --color-border-hover: #4b5563;

  /* 阴影调整 */
  --shadow-card: 0 4px 6px -1px rgb(0 0 0 / 0.3);
  --shadow-modal: 0 25px 50px -12px rgb(0 0 0 / 0.5);
}
```

### 8.2 切换实现

```typescript
// 主题切换 composable
export function useTheme() {
  const theme = ref<'light' | 'dark'>('light')

  const toggleTheme = () => {
    theme.value = theme.value === 'light' ? 'dark' : 'light'
    document.documentElement.classList.toggle('dark', theme.value === 'dark')
    localStorage.setItem('theme', theme.value)
  }

  onMounted(() => {
    // 恢复保存的主题
    const saved = localStorage.getItem('theme')
    if (saved) {
      theme.value = saved as 'light' | 'dark'
      document.documentElement.classList.toggle('dark', theme.value === 'dark')
    } else if (window.matchMedia('(prefers-color-scheme: dark)').matches) {
      theme.value = 'dark'
      document.documentElement.classList.add('dark')
    }
  })

  return { theme, toggleTheme }
}
```

---

## 九、图标系统

### 9.1 图标库

| 用途 | 图标库 | 说明 |
|------|--------|------|
| UI 图标 | Element Plus Icons | 与 Element Plus 配套 |
| 功能图标 | Heroicons | 简洁、风格统一 |
| 品牌图标 | 自定义 SVG | Logo、平台标识 |

### 9.2 图标使用规范

```vue
<template>
  <!-- 使用 Element Plus 图标 -->
  <el-icon><Edit /></el-icon>

  <!-- 带文字的图标 -->
  <el-button>
    <el-icon><Plus /></el-icon>
    新增
  </el-button>

  <!-- 装饰性图标 -->
  <div class="icon-wrapper">
    <el-icon class="icon"><Setting /></el-icon>
  </div>
</template>

<style scoped>
.icon {
  font-size: 20px;
  color: var(--color-primary-500);
}
</style>
```

---

## 十、实施检查清单

### Phase 0 UI 重构任务

| 任务 | 状态 | 说明 |
|------|------|------|
| 创建 design-tokens.css | ⬜ | 颜色、字体、间距、圆角、阴影 |
| 创建 typography.css | ⬜ | 字体规范 |
| 创建 animations.css | ⬜ | 动效规范 |
| 创建 dark-theme.css | ⬜ | 深色模式 |
| 重构 PageHeader 组件 | ⬜ | 统一页面头部 |
| 重构卡片组件 | ⬜ | 统一卡片样式 |
| 重构表单样式 | ⬜ | 统一输入框、下拉框 |
| 重构表格样式 | ⬜ | 统一表格外观 |
| 重构按钮样式 | ⬜ | 涟漪效果、统一风格 |
| 重构弹窗样式 | ⬜ | 统一对话框、抽屉 |
| 重构侧边栏 | ⬜ | 响应式、菜单调整 |
| 更新 Layout 组件 | ⬜ | 统一布局 |
| 更新响应式断点 | ⬜ | 媒体查询 |
| 测试深色模式 | ⬜ | 全局测试 |
| 测试响应式 | ⬜ | 各断点测试 |

---

## 附录

### A. 浏览器支持

| 浏览器 | 版本 |
|--------|------|
| Chrome | ≥ 90 |
| Firefox | ≥ 88 |
| Safari | ≥ 14 |
| Edge | ≥ 90 |

### B. 设计工具

| 工具 | 用途 |
|------|------|
| Figma | 界面设计 |
| Notion | 设计文档 |
| VS Code | 代码实现 |

### C. 相关资源

- Element Plus 组件库: https://element-plus.org/
- Design Tokens 规范: https://designtokens.org/
- Heroicons: https://heroicons.com/
