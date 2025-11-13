<template>
  <div class="drag-sort-list" :class="{ 'is-disabled': disabled }">
    <div ref="listRef" class="sortable-list">
      <div
        v-for="(item, index) in items"
        :key="item.id || index"
        class="sortable-item"
        :class="{ 'is-dragging': isDragging }"
      >
        <div v-if="showHandle" class="drag-handle">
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
import { ref, watch, onMounted } from "vue";
import { Rank } from "@element-plus/icons-vue";
import { useDragSort } from "@/composables/useDragSort";

const props = defineProps({
  items: {
    type: Array,
    required: true,
  },
  handle: {
    type: String,
    default: ".drag-handle",
  },
  showHandle: {
    type: Boolean,
    default: true,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  animation: {
    type: Number,
    default: 150,
  },
});

const emit = defineEmits(["sort", "start", "end"]);

const listRef = ref();
const { initSortable, isDragging, setEnabled } = useDragSort({
  handle: props.handle,
  animation: props.animation,
  onStart: (evt) => {
    emit("start", evt);
  },
  onEnd: (evt) => {
    emit("end", evt);
  },
});

// 初始化拖拽排序
onMounted(() => {
  if (listRef.value && props.items.length > 0) {
    initSortable(listRef.value, props.items, handleSort);
  }
});

// 监听items变化,重新初始化
watch(
  () => props.items,
  (newItems) => {
    if (listRef.value && newItems.length > 0) {
      initSortable(listRef.value, newItems, handleSort);
    }
  },
  { deep: true },
);

// 监听disabled状态
watch(
  () => props.disabled,
  (disabled) => {
    setEnabled(!disabled);
  },
);

function handleSort(oldIndex, newIndex, evt) {
  const newItems = [...props.items];
  const [movedItem] = newItems.splice(oldIndex, 1);
  newItems.splice(newIndex, 0, movedItem);

  emit("sort", {
    items: newItems,
    oldIndex,
    newIndex,
    movedItem,
    event: evt,
  });
}
</script>

<style scoped>
.drag-sort-list {
  width: 100%;
}

.drag-sort-list.is-disabled {
  opacity: 0.6;
  pointer-events: none;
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
  flex-shrink: 0;
}

.drag-handle:hover {
  color: #667eea;
}

.drag-handle:active {
  cursor: grabbing;
}

.item-content {
  flex: 1;
  min-width: 0;
}

/* Sortable.js 全局样式 */
:global(.sortable-ghost) {
  opacity: 0.4;
  background: #f3f4f6 !important;
  border-color: #d1d5db !important;
}

:global(.sortable-chosen) {
  background: #f9fafb !important;
  border-color: #667eea !important;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2) !important;
}

:global(.sortable-drag) {
  opacity: 1 !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15) !important;
  transform: rotate(2deg);
}

/* 暗色主题 */
.dark .sortable-item {
  background: #1e293b;
  border-color: #334155;
}

.dark .sortable-item:hover {
  border-color: #667eea;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
}

.dark :global(.sortable-ghost) {
  background: #0f172a !important;
  border-color: #1e293b !important;
}

.dark :global(.sortable-chosen) {
  background: #1e293b !important;
  border-color: #667eea !important;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .sortable-item {
    padding: 10px;
    gap: 10px;
  }

  .drag-handle {
    width: 20px;
    height: 20px;
  }
}
</style>
