<template>
  <HotTopicsPanel
    @topic-click="handleTopicClick"
    @close-panel="handleClosePanel"
  />
</template>

<script setup>
/**
 * HotTopicsContent - 热门话题面板内容组件（创作中心）
 *
 * 使用共享的 HotTopicsPanel 组件
 *
 * @component
 */

import { HotTopicsPanel } from "@/components/HotTopics";

const emit = defineEmits(["topic-click", "close-panel"]);

/**
 * 处理话题点击
 * @param {Object} topic - 话题对象
 */
const handleTopicClick = (topic) => {
  emit("topic-click", topic);
};

/**
 * 处理关闭面板
 */
const handleClosePanel = () => {
  emit("close-panel");
};
</script>
