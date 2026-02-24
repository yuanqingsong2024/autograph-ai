<template>
  <SharedHotTopicsPanel
    @topic-click="handleTopicClick"
    @close-panel="handleClosePanel"
  />
</template>

<script setup>
/**
 * HotTopicsPanel - 热门话题面板组件（数据采集页面）
 *
 * 使用共享的 HotTopicsPanel 组件
 *
 * @component
 */

import { HotTopicsPanel as SharedHotTopicsPanel } from "@/components/HotTopics";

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
