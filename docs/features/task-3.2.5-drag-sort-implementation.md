# 任务 3.2.5 - 实现拖拽排序

## 任务概述

**任务ID**: 3.2.5  
**任务名称**: 实现拖拽排序  
**开始日期**: 2025-11-05  
**状态**: 🔄 进行中

## 任务目标

实现拖拽排序功能,允许用户通过拖拽来重新排列列表项的顺序,提升用户体验和操作效率。

## 功能需求

### 1. 基础拖拽功能
- 支持鼠标拖拽排序
- 拖拽时显示视觉反馈
- 拖拽过程中显示占位符
- 拖拽完成后保存新顺序

### 2. 交互体验
- 平滑的拖拽动画
- 清晰的拖拽手柄
- 拖拽时的阴影效果
- 拖拽区域高亮

### 3. 数据持久化
- 拖拽完成后自动保存
- 支持撤销操作
- 支持批量拖拽
- 跨页面拖拽

## 技术方案

### 方案选择

我们将使用 **Sortable.js** 库来实现拖拽排序功能,原因如下:

1. **成熟稳定**: 广泛使用,经过充分测试
2. **功能丰富**: 支持多种拖拽场景
3. **性能优秀**: 优化的拖拽算法
4. **易于集成**: 与Vue 3完美兼容
5. **体积小巧**: 压缩后仅约30KB

### 技术栈

- **前端库**: Sortable.js
- **Vue集成**: @vueuse/integrations
- **动画**: CSS Transitions
- **状态管理**: Pinia
- **API**: RESTful API

## 实现计划

### 第一步: 安装依赖

```bash
npm install sortablejs
npm install @vueuse/integrations
```

### 第二步: 创建拖拽排序Composable

创建 `frontend/src/composables/useDragSort.js`:

```javascript
import { ref, onMounted, onUnmounted } from 'vue'
import Sortable from 'sortablejs'

export function useDragSort(options = {}) {
  const sortableInstance = ref(null)
  const isDragging = ref(false)
  
  const initSortable = (el, items, onSort) => {
    if (!el) return
    
    sortableInstance.value = new Sortable(el, {
      animation: 150,
      handle: options.handle || '.drag-handle',
      ghostClass: 'sortable-ghost',
      chosenClass: 'sortable-chosen',
      dragClass: 'sortable-drag',
      onStart: () => {
        isDragging.value = true
      },
      onEnd: (evt) => {
        isDragging.value = false
        if (evt.oldIndex !== evt.newIndex) {
          onSort(evt.oldIndex, evt.newIndex)
        }
      },
      ...options
    })
  }
  
  const destroy = () => {
    if (sortableInstance.value) {
      sortableInstance.value.destroy()
      sortableInstance.value = null
    }
  }
  
  onUnmounted(() => {
    destroy()
  })
  
  return {
    initSortable,
    destroy,
    isDragging,
    sortableInstance
  }
}
```

### 第三步: 创建拖拽排序组件

创建 `frontend/src/components/DragSort/DragSortList.vue`:

```vue
<template>
  <div class="drag-sort-list">
    <div ref="listRef" class="sortable-list">
      <div
        v-for="(item, index) in items"
        :key="item.id"
        class="sortable-item"
        :class="{ 'is-dragging': isDragging }"
      >
        <div class="drag-handle">
          <el-icon><Rank /></el-icon>
        </div>
        <div class="item-content">
          <slot :item="item" :index="index"></slot>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { Rank } from '@element-plus/icons-vue'
import { useDragSort } from '@/composables/useDragSort'

const props = defineProps({
  items: {
    type: Array,
    required: true
  },
  handle: {
    type: String,
    default: '.drag-handle'
  }
})

const emit = defineEmits(['sort'])

const listRef = ref()
const { initSortable, isDragging } = useDragSort({
  handle: props.handle
})

watch(() => props.items, () => {
  if (listRef.value) {
    initSortable(listRef.value, props.items, handleSort)
  }
}, { immediate: true })

function handleSort(oldIndex, newIndex) {
  const newItems = [...props.items]
  const [movedItem] = newItems.splice(oldIndex, 1)
  newItems.splice(newIndex, 0, movedItem)
  emit('sort', newItems, oldIndex, newIndex)
}
</script>

<style scoped>
.drag-sort-list {
  width: 100%;
}

.sortable-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.sortable-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  transition: all 0.3s ease;
  cursor: move;
}

.sortable-item:hover {
  border-color: #667eea;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.1);
}

.sortable-item.is-dragging {
  opacity: 0.5;
}

.drag-handle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  color: #9ca3af;
  cursor: grab;
  transition: color 0.3s ease;
}

.drag-handle:hover {
  color: #667eea;
}

.drag-handle:active {
  cursor: grabbing;
}

.item-content {
  flex: 1;
}

/* Sortable.js 样式 */
:global(.sortable-ghost) {
  opacity: 0.4;
  background: #f3f4f6;
}

:global(.sortable-chosen) {
  background: #f9fafb;
  border-color: #667eea;
}

:global(.sortable-drag) {
  opacity: 1;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

/* 暗色主题 */
.dark .sortable-item {
  background: #1e293b;
  border-color: #334155;
}

.dark .sortable-item:hover {
  border-color: #667eea;
}

.dark :global(.sortable-ghost) {
  background: #0f172a;
}

.dark :global(.sortable-chosen) {
  background: #1e293b;
}
</style>
```

### 第四步: 创建API接口

在 `frontend/src/api/index.js` 中添加排序API:

```javascript
// 保存排序
async saveOrder(module, items) {
  return request({
    url: `/api/${module}/order`,
    method: 'PUT',
    data: {
      items: items.map((item, index) => ({
        id: item.id,
        order: index
      }))
    }
  })
}
```

### 第五步: 后端API实现

创建 `backend/routers/sort_order.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["sort"])

class OrderItem(BaseModel):
    id: int
    order: int

class UpdateOrderRequest(BaseModel):
    items: List[OrderItem]

@router.put("/{module}/order")
async def update_order(
    module: str,
    request: UpdateOrderRequest,
    db: Session = Depends(get_db)
):
    """更新项目排序"""
    try:
        # 根据模块类型选择对应的表
        model_map = {
            'data_collection': DataCollection,
            'ai_generation': AIGeneration,
            'publishing': PublishingRecord
        }
        
        if module not in model_map:
            raise HTTPException(status_code=400, detail="Invalid module")
        
        model = model_map[module]
        
        # 批量更新排序
        for item in request.items:
            db.query(model).filter(model.id == item.id).update({
                'sort_order': item.order
            })
        
        db.commit()
        
        return {
            "success": True,
            "message": "排序更新成功"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
```

### 第六步: 集成到页面

在 `DataCollection.vue` 中集成拖拽排序:

```vue
<template>
  <div class="data-collection-page">
    <!-- 启用拖拽排序 -->
    <el-switch
      v-model="sortEnabled"
      active-text="拖拽排序"
      inactive-text="正常模式"
    />
    
    <!-- 使用拖拽排序列表 -->
    <DragSortList
      v-if="sortEnabled"
      :items="collectedData"
      @sort="handleSort"
    >
      <template #default="{ item }">
        <div class="item-info">
          <h4>{{ item.title }}</h4>
          <p>{{ item.description }}</p>
        </div>
      </template>
    </DragSortList>
    
    <!-- 普通表格 -->
    <el-table
      v-else
      :data="collectedData"
    >
      <!-- 表格列 -->
    </el-table>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import DragSortList from '@/components/DragSort/DragSortList.vue'
import api from '@/api'

const sortEnabled = ref(false)
const collectedData = ref([])

async function handleSort(newItems, oldIndex, newIndex) {
  try {
    // 更新本地数据
    collectedData.value = newItems
    
    // 保存到服务器
    await api.saveOrder('data_collection', newItems)
    
    ElMessage.success('排序已保存')
  } catch (error) {
    console.error('保存排序失败:', error)
    ElMessage.error('保存排序失败')
  }
}
</script>
```

## 功能特性

### 1. 拖拽手柄
- 专用的拖拽图标
- 鼠标悬停时高亮
- 拖拽时改变光标样式

### 2. 视觉反馈
- 拖拽时半透明效果
- 占位符显示目标位置
- 拖拽项阴影效果
- 平滑的动画过渡

### 3. 性能优化
- 虚拟滚动支持
- 防抖保存
- 批量更新
- 本地缓存

### 4. 用户体验
- 支持键盘操作
- 支持触摸设备
- 支持撤销/重做
- 自动保存

## 使用场景

### 1. 内容列表排序
- 调整文章显示顺序
- 调整模板优先级
- 调整推荐内容顺序

### 2. 工作流排序
- 调整任务执行顺序
- 调整步骤顺序
- 调整优先级

### 3. 导航菜单排序
- 调整菜单项顺序
- 调整侧边栏顺序
- 调整快捷操作顺序

## 测试计划

### 单元测试
- [ ] useDragSort composable测试
- [ ] DragSortList组件测试
- [ ] API接口测试

### 集成测试
- [ ] 拖拽排序流程测试
- [ ] 数据持久化测试
- [ ] 错误处理测试

### E2E测试
- [ ] 完整拖拽流程测试
- [ ] 跨浏览器兼容性测试
- [ ] 触摸设备测试

## 性能指标

- 拖拽响应时间: < 16ms (60fps)
- 排序保存时间: < 500ms
- 内存占用: < 2MB
- 支持列表项数: 1000+

## 浏览器兼容性

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+
- 移动端浏览器

## 后续优化

### 短期
- 添加拖拽预览
- 支持多选拖拽
- 添加拖拽音效

### 中期
- 支持跨列表拖拽
- 添加拖拽历史
- 实现智能排序建议

### 长期
- AI辅助排序
- 拖拽数据分析
- 个性化排序推荐

## 参考资料

- [Sortable.js 官方文档](https://github.com/SortableJS/Sortable)
- [Vue 3 拖拽最佳实践](https://vuejs.org/guide/extras/drag-and-drop.html)
- [HTML5 拖放 API](https://developer.mozilla.org/zh-CN/docs/Web/API/HTML_Drag_and_Drop_API)

---

**创建日期**: 2025-11-05  
**最后更新**: 2025-11-05  
**文档版本**: 1.0.0
