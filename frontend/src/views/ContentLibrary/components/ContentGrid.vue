<template>
  <div class="content-grid">
    <!-- 骨架屏加载态 -->
    <SkeletonGrid
      v-if="loading"
      :count="6"
      :columns="3"
      :lines="3"
      show-header
      show-footer
    />

    <!-- 空状态：由父级 index.vue 统一渲染，网格内不再重复一份，避免「暂无内容」插画出现两次 -->
    <div v-else-if="items.length > 0" class="grid-container">
      <ContentCard
        v-for="(item, index) in items"
        :key="item.selectionKey"
        :item="item"
        :selected="selectedIds.includes(item.selectionKey)"
        :class="getStaggerClass(index)"
        :style="getStaggerStyle(index)"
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
 * 优化内容：
 * - 使用骨架屏替代简单的 skeleton
 * - 添加列表 Stagger 动画
 *
 * @component
 */
import { toRef } from "vue";
import ContentCard from "./ContentCard.vue";
import SkeletonGrid from "@/components/SkeletonGrid.vue";
import { useStaggerAnimation } from "@/composables/useStaggerAnimation";

const props = defineProps({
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

// 使用 Stagger 动画
const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(
  toRef(props, "items"),
  {
    type: "scale", // 使用缩放动画，适合卡片
    delay: 0.05,
    maxItems: 20,
  },
);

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
