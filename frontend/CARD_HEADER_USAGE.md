# 统一紧凑卡片头部使用指南

## 概述

所有页面的卡片头部现在使用统一的紧凑设计样式，确保一致的用户体验。

## 使用方法

### 1. 基本结构

```vue
<el-card class="modern-card-compact" shadow="hover">
  <template #header>
    <div class="card-header-compact">
      <div class="header-left">
        <div class="header-icon">
          <el-icon><YourIcon /></el-icon>
        </div>
        <div>
          <div class="header-title">卡片标题</div>
          <div class="header-subtitle">卡片描述（可选）</div>
        </div>
      </div>
      <div class="header-actions">
        <el-button>操作按钮</el-button>
      </div>
    </div>
  </template>
  
  <!-- 卡片内容 -->
  <div>卡片内容区域</div>
</el-card>
```

### 2. 颜色主题

根据卡片用途选择合适的颜色主题：

```vue
<!-- 蓝色主题 - 数据源/采集 -->
<el-card class="modern-card-compact theme-blue">

<!-- 紫色主题 - 配置/设置 -->
<el-card class="modern-card-compact theme-purple">

<!-- 橙色主题 - 历史/记录 -->
<el-card class="modern-card-compact theme-orange">

<!-- 绿色主题 - 成功/完成 -->
<el-card class="modern-card-compact theme-green">

<!-- 粉色主题 - 进度/处理中 -->
<el-card class="modern-card-compact theme-pink">
```

### 3. 完整示例

#### 数据源选择卡片
```vue
<el-card class="modern-card-compact theme-blue" shadow="hover">
  <template #header>
    <div class="card-header-compact">
      <div class="header-left">
        <div class="header-icon">
          <el-icon><Folder /></el-icon>
        </div>
        <div>
          <div class="header-title">数据源选择</div>
        </div>
        <el-tag v-if="selectedCount > 0" type="success" size="small">
          已选择 {{ selectedCount }} 个
        </el-tag>
      </div>
      <div class="header-actions">
        <el-button @click="refresh" type="primary" plain>
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>
  </template>
  
  <div>
    <!-- 内容区域 -->
  </div>
</el-card>
```

#### 配置卡片
```vue
<el-card class="modern-card-compact theme-purple" shadow="hover">
  <template #header>
    <div class="card-header-compact">
      <div class="header-left">
        <div class="header-icon">
          <el-icon><Setting /></el-icon>
        </div>
        <div>
          <div class="header-title">生成配置</div>
        </div>
      </div>
      <div class="header-actions">
        <el-button type="primary" size="large">
          <el-icon><MagicStick /></el-icon>
          开始生成
        </el-button>
      </div>
    </div>
  </template>
  
  <el-form>
    <!-- 表单内容 -->
  </el-form>
</el-card>
```

#### 历史记录卡片
```vue
<el-card class="modern-card-compact theme-orange" shadow="hover">
  <template #header>
    <div class="card-header-compact">
      <div class="header-left">
        <div class="header-icon">
          <el-icon><Clock /></el-icon>
        </div>
        <div>
          <div class="header-title">生成历史</div>
        </div>
        <el-tag v-if="total > 0" type="info" size="small">
          共 {{ total }} 条记录
        </el-tag>
      </div>
      <div class="header-actions">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索"
          class="search-input"
          clearable
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-button @click="refresh" type="primary" plain>
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>
  </template>
  
  <el-table :data="tableData">
    <!-- 表格内容 -->
  </el-table>
</el-card>
```

## 样式规范

### 尺寸规范
- 卡片头部高度：约 52px（padding: 10px 16px）
- 图标尺寸：32x32px
- 标题字体：15px，加粗
- 副标题字体：12px
- 按钮高度：32px（普通）/ 36px（large）

### 间距规范
- 卡片间距：14px
- 图标与标题间距：10px
- 按钮间距：8px
- 头部与内容间距：0（无缝连接）

### 颜色规范
- 蓝色：#3b82f6 → #2563eb
- 紫色：#a855f7 → #9333ea
- 橙色：#f97316 → #ea580c
- 绿色：#22c55e → #16a34a
- 粉色：#ec4899 → #db2777

## 注意事项

1. **必须使用 `modern-card-compact` 类**
2. **头部内容必须使用 `card-header-compact` 类**
3. **选择合适的颜色主题**
4. **保持结构一致性**
5. **响应式自动适配**

## 迁移指南

### 从旧版卡片迁移

```vue
<!-- 旧版 -->
<el-card class="modern-card">
  <template #header>
    <div class="card-header">
      ...
    </div>
  </template>
</el-card>

<!-- 新版 -->
<el-card class="modern-card-compact theme-blue">
  <template #header>
    <div class="card-header-compact">
      ...
    </div>
  </template>
</el-card>
```

## 效果对比

| 项目 | 旧版 | 新版 | 改进 |
|------|------|------|------|
| 头部高度 | ~72px | ~52px | -28% |
| 图标尺寸 | 48px | 32px | -33% |
| 卡片间距 | 20px | 14px | -30% |
| 整体紧凑度 | 标准 | 紧凑 | +40% |

## 支持的页面

- ✅ AI生成页面
- ✅ 内容发布页面
- ✅ 数据采集页面
- ✅ 仪表盘页面
- ✅ 设置页面

所有页面现在使用统一的紧凑卡片头部设计！
