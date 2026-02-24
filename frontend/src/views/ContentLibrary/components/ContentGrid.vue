<template>
  <div class="content-grid">
    <el-skeleton v-if="loading" :rows="3" animated />

    <div v-else-if="items.length === 0" class="empty-state">
      <el-empty description="暂无内容" />
    </div>

    <div v-else class="grid-container">
      <ContentCard
        v-for="item in items"
        :key="item.id"
        :item="item"
        :selected="selectedIds.includes(item.id)"
        @select="handleSelect"
        @click="handleItemClick"
        @action="handleItemAction"
        @contextmenu="handleContextMenu"
      />
    </div>
  </div>
</template>

<script setup>
/**
 * ContentGrid - 内容网格视图组件
 * 以卡片网格形式展示内容列表
 *
 * @component
 */
import ContentCard from "./ContentCard.vue";

defineProps({
  items: {
    type: Array,
    default: () => [],
  },
  selectedIds: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits([
  "select",
  "item-click",
  "item-action",
  "contextmenu",
]);

/**
 * 处理选择
 */
const handleSelect = (id, selected) => {
  emit("select", { id, selected });
};

/**
 * 处理内容项点击
 */
const handleItemClick = (item) => {
  emit("item-click", item);
};

/**
 * 处理内容项操作
 */
const handleItemAction = (action, item) => {
  emit("item-action", action, item);
};

/**
 * 处理右键菜单 (需求 4.3)
 */
const handleContextMenu = (event, item) => {
  emit("contextmenu", event, item);
};
</script>

<style lang="scss" scoped>
.content-grid {
  min-height: 200px;
}

.grid-container {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 16px;
}

.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 300px;
}

/* 响应式 */
@media (max-width: 768px) {
  .grid-container {
    grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
    gap: 12px;
  }
}
</style>
