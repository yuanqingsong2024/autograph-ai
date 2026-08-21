# CSS 架构文档

> 本文档记录当前 CSS 文件结构和后续维护规范。
> 更新日期：2026-08-21

## 目录结构

```
src/styles/
├── index.css                    # 全局入口（唯一加载点）
├── theme-contract.css           # 语义变量契约
├── design-system/              # 设计系统
│   ├── index.css               # 入口
│   ├── colors.css              # HSL 动态主题 + 兼容别名
│   ├── typography.css
│   ├── shadows.css
│   └── glass.css
├── themes/                     # 主题定义
│   ├── index.css               # 主入口（统一导入）
│   ├── dark/
│   │   ├── index.css           # 聚合入口
│   │   ├── variables.css       # 变量 + 浅色 MessageBox
│   │   ├── element-plus.css     # Element Plus 覆盖
│   │   ├── components.css       # 通用组件
│   │   ├── pages.css           # 页面样式
│   │   └── accessibility.css    # 无障碍/动画
│   ├── dark-unified.css        # [兼容入口] → dark/index.css
│   ├── element-plus-overrides.css  # Element Plus 变量映射
│   ├── light.css
│   └── *.css                   # 其他主题文件
├── tokens/                     # 设计令牌
│   ├── index.css
│   ├── colors.css              # 硬编码色板
│   └── *.css
├── components/                 # 组件样式
├── pages/                      # 页面样式
├── layout/                     # 布局样式
├── utilities/                  # 工具类
└── *.css                       # 其他全局样式
```

## 导入层级

```
index.css
├── design-system/index.css
│   ├── tokens/colors.css
│   ├── theme-contract.css
│   ├── typography.css
│   ├── shadows.css
│   ├── glass.css
│   └── colors.css (HSL)
├── themes/element-plus-overrides.css
├── unified-large-border-radius.css
├── settings-light-theme.css
├── themes/dark-unified.css → dark/index.css
│   ├── variables.css
│   ├── element-plus.css
│   ├── components.css
│   ├── pages.css
│   └── accessibility.css
├── quick-action-fab.css
├── theme-transition.css
├── theme-layout-stability.css
└── components/*.css
    └── ...
```

## 语义变量层级

| 层级 | 变量前缀 | 说明 |
|------|----------|------|
| 原始色板 | `--color-*` | HSL 或硬编码 |
| Element Plus | `--el-*` | UI 库兼容 |
| 语义变量 | `--surface-*`, `--text-*`, `--border-*` | 业务语义 |
| 动作/状态 | `--action-*`, `--status-*` | 功能性 |
| 组件变量 | `--component-*` | 组件特有 |

## 主题状态选择器

```css
/* 主要选择器 */
html.dark

/* 兼容选择器（待收敛） */
body.dark
[data-theme="dark"]
.dark
```

## !important 使用统计

> 更新日期：2026-08-21

| 文件 | !important 数量 | 说明 |
|------|----------------|------|
| themes/dark/components.css | 1899 | 暗色组件覆盖 |
| themes/dark-unified.css | 2100 | 兼容入口 |
| pages/data-collection-dark-theme.css | 621 | 页面覆盖 |
| components/stat-card.css | 442 | 统计卡片 |
| pages/settings.css | 394 | 设置页面 |
| components/navigation.css | 290 | 导航 |
| components/collection-form-themes.css | 259 | 采集表单 |

**后续计划**：逐步用 scoped 样式替代，减少 `!important` 使用。

## 重复文件待清理

| 文件 | 状态 | 说明 |
|------|------|------|
| components/dark-theme-unified.css | 待评估 | 与 themes/dark/ 有功能重叠 |
| utilities/helpers.css | 待评估 | 与 index.css 工具类重复 |
| themes/theme-base.css | 待评估 | 未直接加载 |
| tokens/index.css | 已导入 | 通过 design-system 导入 |

**清理约束**：
1. 不在无对应组件迁移时删除覆盖
2. 视觉回归验证通过后才能删除
3. 保留回滚点

## CSS 命名规范

### 类名
- 组件类：PascalCase 或 kebab-case（`CollectionForm`, `data-collection`）
- 工具类：BEM 风格（`card-header__title--active`）
- 页面类：kebab-case（`data-collection-page`）

### 变量
- 语义变量：`--surface-*`, `--text-*`, `--border-*`
- 兼容性别名：`--theme-*`, `--page-*`
- 组件变量：`--component-property-*`

## 新增样式指南

1. **优先使用语义变量**，不新增硬编码颜色
2. **放在正确层级**：
   - 基础变量 → design-system/
   - 组件样式 → components/
   - 页面样式 → pages/
3. **避免 `!important`**，除非覆盖第三方库
4. **添加注释**，说明选择器和目的
