# 任务 3.2.6 - 实现右键菜单

## 任务概述

**任务ID**: 3.2.6  
**任务名称**: 实现右键菜单  
**开始日期**: 2025-11-05  
**状态**: 🔄 进行中

## 任务目标

实现右键上下文菜单功能,为用户提供快速访问常用操作的便捷方式,提升操作效率和用户体验。

## 功能需求

### 1. 基础右键菜单
- 右键触发菜单显示
- 菜单项可配置
- 支持图标和快捷键显示
- 点击空白处关闭菜单

### 2. 高级功能
- 支持子菜单
- 支持菜单项禁用
- 支持分隔线
- 支持自定义样式

### 3. 交互体验
- 平滑的显示/隐藏动画
- 智能定位(避免超出屏幕)
- 键盘导航支持
- 响应式设计

## 技术方案

### 方案选择

使用Vue 3 Composition API + Teleport实现自定义右键菜单:

**优点**:
1. 完全可控,高度定制
2. 轻量级,无额外依赖
3. 与项目完美集成
4. 性能优秀

**缺点**:
1. 需要自己实现所有功能
2. 需要处理边界情况

### 技术栈

- **Vue 3**: Composition API
- **Teleport**: 菜单挂载到body
- **CSS**: 动画和样式
- **TypeScript**: 类型定义(可选)

## 实现计划

### 第一步: 创建右键菜单Composable

创建 `frontend/src/composables/useContextMenu.js`:

```javascript
import { ref, onMounted, onUnmounted } from 'vue'

export function useContextMenu() {
  const visible = ref(false)
  const position = ref({ x: 0, y: 0 })
  const targetElement = ref(null)
  
  const show = (event, target = null) => {
    event.preventDefault()
    
    targetElement.value = target
    
    // 计算菜单位置
    const { clientX, clientY } = event
    const menuWidth = 200
    const menuHeight = 300
    
    let x = clientX
    let y = clientY
    
    // 防止菜单超出屏幕右侧
    if (x + menuWidth > window.innerWidth) {
      x = window.innerWidth - menuWidth - 10
    }
    
    // 防止菜单超出屏幕底部
    if (y + menuHeight > window.innerHeight) {
      y = window.innerHeight - menuHeight - 10
    }
    
    position.value = { x, y }
    visible.value = true
  }
  
  const hide = () => {
    visible.value = false
    targetElement.value = null
  }
  
  // 点击其他地方关闭菜单
  const handleClickOutside = (event) => {
    if (visible.value) {
      hide()
    }
  }
  
  // ESC键关闭菜单
  const handleEscape = (event) => {
    if (event.key === 'Escape' && visible.value) {
      hide()
    }
  }
  
  onMounted(() => {
    document.addEventListener('click', handleClickOutside)
    document.addEventListener('keydown', handleEscape)
  })
  
  onUnmounted(() => {
    document.removeEventListener('click', handleClickOutside)
    document.removeEventListener('keydown', handleEscape)
  })
  
  return {
    visible,
    position,
    targetElement,
    show,
    hide
  }
}
```

### 第二步: 创建右键菜单组件

创建 `frontend/src/components/ContextMenu/ContextMenu.vue`:

```vue
<template>
  <Teleport to="body">
    <Transition name="context-menu">
      <div
        v-if="visible"
        class="context-menu"
        :style="menuStyle"
        @click.stop
        @contextmenu.prevent
      >
        <div class="context-menu-content">
          <template v-for="(item, index) in items" :key="index">
            <!-- 分隔线 -->
            <div v-if="item.divider" class="context-menu-divider"></div>
            
            <!-- 菜单项 -->
            <div
              v-else
              class="context-menu-item"
              :class="{
                'is-disabled': item.disabled,
                'has-submenu': item.children
              }"
              @click="handleItemClick(item)"
            >
              <el-icon v-if="item.icon" class="item-icon">
                <component :is="item.icon" />
              </el-icon>
              <span class="item-label">{{ item.label }}</span>
              <span v-if="item.shortcut" class="item-shortcut">
                {{ item.shortcut }}
              </span>
              <el-icon v-if="item.children" class="item-arrow">
                <ArrowRight />
              </el-icon>
            </div>
          </template>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed } from 'vue'
import { ArrowRight } from '@element-plus/icons-vue'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  position: {
    type: Object,
    default: () => ({ x: 0, y: 0 })
  },
  items: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['select', 'close'])

const menuStyle = computed(() => ({
  left: `${props.position.x}px`,
  top: `${props.position.y}px`
}))

function handleItemClick(item) {
  if (item.disabled) return
  
  if (item.handler) {
    item.handler()
  }
  
  emit('select', item)
  emit('close')
}
</script>

<style scoped>
.context-menu {
  position: fixed;
  z-index: 9999;
  min-width: 180px;
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  padding: 4px 0;
}

.context-menu-content {
  display: flex;
  flex-direction: column;
}

.context-menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  user-select: none;
}

.context-menu-item:hover:not(.is-disabled) {
  background: #f3f4f6;
}

.context-menu-item.is-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.item-icon {
  font-size: 16px;
  color: #6b7280;
}

.item-label {
  flex: 1;
  font-size: 14px;
  color: #374151;
}

.item-shortcut {
  font-size: 12px;
  color: #9ca3af;
}

.item-arrow {
  font-size: 14px;
  color: #9ca3af;
}

.context-menu-divider {
  height: 1px;
  background: #e5e7eb;
  margin: 4px 0;
}

/* 动画 */
.context-menu-enter-active,
.context-menu-leave-active {
  transition: all 0.2s ease;
}

.context-menu-enter-from {
  opacity: 0;
  transform: scale(0.95) translateY(-10px);
}

.context-menu-leave-to {
  opacity: 0;
  transform: scale(0.95);
}

/* 暗色主题 */
.dark .context-menu {
  background: #1e293b;
  border-color: #334155;
}

.dark .context-menu-item:hover:not(.is-disabled) {
  background: #334155;
}

.dark .item-label {
  color: #e2e8f0;
}

.dark .context-menu-divider {
  background: #334155;
}
</style>
```

### 第三步: 创建右键菜单指令

创建 `frontend/src/directives/contextmenu.js`:

```javascript
/**
 * 右键菜单指令
 * v-contextmenu="{ items, handler }"
 */

export const contextmenu = {
  mounted(el, binding) {
    const { items, handler } = binding.value || {}
    
    el._contextmenuHandler = (event) => {
      event.preventDefault()
      
      if (handler) {
        handler(event, items)
      }
    }
    
    el.addEventListener('contextmenu', el._contextmenuHandler)
  },
  
  unmounted(el) {
    if (el._contextmenuHandler) {
      el.removeEventListener('contextmenu', el._contextmenuHandler)
      delete el._contextmenuHandler
    }
  }
}
```

### 第四步: 集成到页面

在 `DataCollection.vue` 中使用:

```vue
<template>
  <div class="data-collection-page">
    <!-- 表格行右键菜单 -->
    <el-table :data="items">
      <el-table-column prop="title" label="标题">
        <template #default="{ row }">
          <div
            v-contextmenu="{
              items: getContextMenuItems(row),
              handler: showContextMenu
            }"
          >
            {{ row.title }}
          </div>
        </template>
      </el-table-column>
    </el-table>
    
    <!-- 右键菜单组件 -->
    <ContextMenu
      :visible="contextMenuVisible"
      :position="contextMenuPosition"
      :items="contextMenuItems"
      @select="handleMenuSelect"
      @close="contextMenuVisible = false"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Edit, Delete, Share, Download } from '@element-plus/icons-vue'
import ContextMenu from '@/components/ContextMenu/ContextMenu.vue'
import { useContextMenu } from '@/composables/useContextMenu'

const items = ref([...])

const {
  visible: contextMenuVisible,
  position: contextMenuPosition,
  show: showContextMenu,
  hide: hideContextMenu
} = useContextMenu()

const contextMenuItems = ref([])
const currentRow = ref(null)

function getContextMenuItems(row) {
  return [
    {
      label: '编辑',
      icon: Edit,
      shortcut: 'Ctrl+E',
      handler: () => handleEdit(row)
    },
    {
      label: '删除',
      icon: Delete,
      shortcut: 'Delete',
      handler: () => handleDelete(row)
    },
    { divider: true },
    {
      label: '发布',
      icon: Share,
      handler: () => handlePublish(row)
    },
    {
      label: '导出',
      icon: Download,
      handler: () => handleExport(row)
    }
  ]
}

function handleMenuSelect(item) {
  console.log('选中菜单项:', item)
}

function handleEdit(row) {
  ElMessage.info(`编辑: ${row.title}`)
}

function handleDelete(row) {
  ElMessage.warning(`删除: ${row.title}`)
}

function handlePublish(row) {
  ElMessage.success(`发布: ${row.title}`)
}

function handleExport(row) {
  ElMessage.info(`导出: ${row.title}`)
}
</script>
```

## 功能特性

### 1. 智能定位
- 自动检测屏幕边界
- 防止菜单超出可视区域
- 支持多显示器

### 2. 丰富的菜单项
- 图标显示
- 快捷键提示
- 子菜单支持
- 分隔线

### 3. 键盘支持
- ESC关闭菜单
- 方向键导航(可扩展)
- Enter选择(可扩展)

### 4. 响应式设计
- 移动端适配
- 触摸事件支持
- 暗色主题

## 使用场景

### 1. 列表项操作
- 编辑/删除/复制
- 移动/排序
- 属性查看

### 2. 文件管理
- 重命名
- 移动到文件夹
- 下载/分享

### 3. 内容编辑
- 复制/粘贴
- 格式化
- 插入元素

## 性能优化

### 1. 事件委托
使用事件委托减少事件监听器数量

### 2. 懒加载
菜单内容按需加载

### 3. 虚拟滚动
长菜单使用虚拟滚动

## 浏览器兼容性

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## 后续优化

### 短期
- 添加子菜单支持
- 键盘导航完善
- 触摸长按支持

### 中期
- 菜单主题定制
- 动画效果增强
- 国际化支持

### 长期
- 智能菜单推荐
- 使用频率统计
- 个性化菜单

---

**创建日期**: 2025-11-05  
**最后更新**: 2025-11-05  
**文档版本**: 1.0.0
