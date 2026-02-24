<template>
  <div class="skeleton-loader" :class="[type, { animated }]">
    <!-- 图片骨架屏 -->
    <div v-if="type === 'image'" class="skeleton-image" :style="imageStyle">
      <div class="skeleton-shimmer"></div>
    </div>

    <!-- 文本骨架屏 -->
    <div v-else-if="type === 'text'" class="skeleton-text">
      <div
        v-for="i in rows"
        :key="i"
        class="skeleton-text-line"
        :style="getTextLineStyle(i)"
      ></div>
    </div>

    <!-- 卡片骨架屏 -->
    <div v-else-if="type === 'card'" class="skeleton-card">
      <div class="skeleton-card-image"></div>
      <div class="skeleton-card-content">
        <div class="skeleton-card-title"></div>
        <div class="skeleton-card-text"></div>
        <div class="skeleton-card-text short"></div>
      </div>
    </div>

    <!-- 列表项骨架屏 -->
    <div v-else-if="type === 'list-item'" class="skeleton-list-item">
      <div class="skeleton-avatar"></div>
      <div class="skeleton-list-content">
        <div class="skeleton-list-title"></div>
        <div class="skeleton-list-subtitle"></div>
      </div>
    </div>

    <!-- 自定义骨架屏 -->
    <slot v-else></slot>
  </div>
</template>

<script setup>
/**
 * SkeletonLoader - 骨架屏加载组件
 *
 * 用于图片和内容加载时的占位显示
 * 提供多种预设样式和自定义选项
 */

import { computed } from "vue";

const props = defineProps({
  // 骨架屏类型
  type: {
    type: String,
    default: "image",
    validator: (value) =>
      ["image", "text", "card", "list-item", "custom"].includes(value),
  },

  // 是否显示动画
  animated: {
    type: Boolean,
    default: true,
  },

  // 图片宽度
  width: {
    type: [String, Number],
    default: "100%",
  },

  // 图片高度
  height: {
    type: [String, Number],
    default: "200px",
  },

  // 文本行数
  rows: {
    type: Number,
    default: 3,
  },

  // 圆角
  borderRadius: {
    type: String,
    default: "8px",
  },
});

// 图片样式
const imageStyle = computed(() => ({
  width: typeof props.width === "number" ? `${props.width}px` : props.width,
  height: typeof props.height === "number" ? `${props.height}px` : props.height,
  borderRadius: props.borderRadius,
}));

// 文本行样式
const getTextLineStyle = (index) => {
  // 最后一行宽度随机
  if (index === props.rows) {
    return { width: `${60 + Math.random() * 30}%` };
  }
  return {};
};
</script>

<style scoped>
.skeleton-loader {
  position: relative;
  overflow: hidden;
}

/* 图片骨架屏 */
.skeleton-image {
  position: relative;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
}

.skeleton-image.animated {
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

.skeleton-shimmer {
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(
    90deg,
    transparent,
    rgba(255, 255, 255, 0.4),
    transparent
  );
  animation: shimmer 2s infinite;
}

/* 文本骨架屏 */
.skeleton-text {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.skeleton-text-line {
  height: 16px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  border-radius: 4px;
}

.skeleton-text-line.animated {
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

/* 卡片骨架屏 */
.skeleton-card {
  border-radius: 12px;
  overflow: hidden;
  background: white;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.skeleton-card-image {
  width: 100%;
  height: 200px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
}

.skeleton-card-image.animated {
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

.skeleton-card-content {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.skeleton-card-title {
  height: 20px;
  width: 70%;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  border-radius: 4px;
}

.skeleton-card-text {
  height: 16px;
  width: 100%;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  border-radius: 4px;
}

.skeleton-card-text.short {
  width: 60%;
}

.animated .skeleton-card-title,
.animated .skeleton-card-text {
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

/* 列表项骨架屏 */
.skeleton-list-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px;
}

.skeleton-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  flex-shrink: 0;
}

.skeleton-avatar.animated {
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

.skeleton-list-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.skeleton-list-title {
  height: 18px;
  width: 60%;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  border-radius: 4px;
}

.skeleton-list-subtitle {
  height: 14px;
  width: 40%;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  border-radius: 4px;
}

.animated .skeleton-list-title,
.animated .skeleton-list-subtitle {
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

/* 动画 */
@keyframes skeleton-loading {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

@keyframes shimmer {
  0% {
    left: -100%;
  }
  100% {
    left: 100%;
  }
}

/* 深色主题 */
.dark .skeleton-image,
.dark .skeleton-text-line,
.dark .skeleton-card-image,
.dark .skeleton-card-title,
.dark .skeleton-card-text,
.dark .skeleton-avatar,
.dark .skeleton-list-title,
.dark .skeleton-list-subtitle {
  background: linear-gradient(90deg, #2a2a2a 25%, #1f1f1f 50%, #2a2a2a 75%);
  background-size: 200% 100%;
}

.dark .skeleton-card {
  background: #1f2937;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}
</style>
