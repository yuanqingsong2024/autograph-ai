# 拖拽排序功能安装指南

## 概述

本指南将帮助您在项目中安装和配置拖拽排序功能。

## 前置要求

- Node.js 16+
- npm 或 yarn
- Vue 3项目

## 安装步骤

### 1. 安装依赖

在前端项目目录下运行:

```bash
cd frontend
npm install sortablejs
```

或使用yarn:

```bash
cd frontend
yarn add sortablejs
```

### 2. 验证安装

检查 `package.json` 文件,确认已添加:

```json
{
  "dependencies": {
    "sortablejs": "^1.15.0"
  }
}
```

### 3. 文件结构

确认以下文件已创建:

```
frontend/
├── src/
│   ├── composables/
│   │   └── useDragSort.js          # 拖拽排序composable
│   ├── components/
│   │   └── DragSort/
│   │       └── DragSortList.vue    # 拖拽排序组件
│   └── api/
│       └── index.js                # API接口(已更新)

backend/
└── routers/
    └── sort_order.py               # 排序路由
```

### 4. 后端配置

确认 `backend/main.py` 已注册排序路由:

```python
from routers import sort_order
app.include_router(sort_order.router, tags=["排序管理"])
```

### 5. 测试安装

创建测试页面验证功能:

```vue
<template>
  <div class="test-page">
    <h2>拖拽排序测试</h2>
    <DragSortList
      :items="testItems"
      @sort="handleSort"
    >
      <template #default="{ item }">
        <div>{{ item.title }}</div>
      </template>
    </DragSortList>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import DragSortList from '@/components/DragSort/DragSortList.vue'

const testItems = ref([
  { id: 1, title: '测试项目1' },
  { id: 2, title: '测试项目2' },
  { id: 3, title: '测试项目3' }
])

function handleSort(data) {
  console.log('排序变化:', data)
  testItems.value = data.items
}
</script>
```

## 常见问题

### Q1: 安装sortablejs失败

**A**: 尝试以下解决方案:
1. 清除npm缓存: `npm cache clean --force`
2. 删除node_modules: `rm -rf node_modules`
3. 重新安装: `npm install`

### Q2: 拖拽不生效

**A**: 检查以下几点:
1. 确认sortablejs已正确安装
2. 检查拖拽手柄选择器是否正确
3. 确认disabled属性未设置为true
4. 检查浏览器控制台是否有错误

### Q3: 排序保存失败

**A**: 检查:
1. 后端API是否正常运行
2. 网络请求是否成功
3. 数据格式是否正确
4. 权限是否足够

### Q4: 移动端拖拽不流畅

**A**: 优化建议:
1. 减少动画时长
2. 使用CSS Transform
3. 避免复杂的DOM操作
4. 使用防抖处理保存

## 性能优化

### 1. 懒加载

使用动态导入减少初始加载:

```javascript
// useDragSort.js 中已实现
const Sortable = (await import('sortablejs')).default
```

### 2. 防抖保存

避免频繁API调用:

```javascript
import { debounce } from 'lodash-es'

const debouncedSave = debounce(async (items) => {
  await api.sort.updateOrder('module', items)
}, 500)

function handleSort(data) {
  items.value = data.items
  debouncedSave(data.items)
}
```

### 3. 虚拟滚动

处理大量数据时使用虚拟滚动:

```vue
<template>
  <el-virtual-scroll
    :items="items"
    :item-size="60"
  >
    <template #default="{ item }">
      <DragSortList :items="[item]" />
    </template>
  </el-virtual-scroll>
</template>
```

## 升级指南

### 从无拖拽到有拖拽

1. 安装依赖
2. 导入组件
3. 替换列表渲染
4. 添加排序处理

### 示例迁移

**之前:**
```vue
<el-table :data="items">
  <el-table-column prop="title" label="标题" />
</el-table>
```

**之后:**
```vue
<DragSortList :items="items" @sort="handleSort">
  <template #default="{ item }">
    <div>{{ item.title }}</div>
  </template>
</DragSortList>
```

## 卸载

如果需要移除拖拽排序功能:

```bash
# 卸载依赖
npm uninstall sortablejs

# 删除文件
rm frontend/src/composables/useDragSort.js
rm -rf frontend/src/components/DragSort
rm backend/routers/sort_order.py

# 从main.py中移除路由注册
# 从api/index.js中移除sort接口
```

## 技术支持

如遇到问题:
1. 查看[完整文档](./task-3.2.5-drag-sort-implementation.md)
2. 查看[使用示例](./task-3.2.5-drag-sort-completion.md)
3. 提交Issue到GitHub
4. 联系技术支持团队

---

**最后更新**: 2025-11-05  
**文档版本**: 1.0.0
