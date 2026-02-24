<template>
  <APIConfigNew ref="apiConfigNewRef" />
</template>

<script setup>
/**
 * APIConfig - API配置组件入口
 *
 * 此组件作为包装器，导出重构后的 APIConfigNew 组件
 * 保持向后兼容性，同时使用新的组件架构
 */
import { ref } from "vue";
import APIConfigNew from "./APIConfigNew/index.vue";

const apiConfigNewRef = ref(null);

/**
 * 加载配置
 * 代理到子组件的 loadConfigs 方法
 */
const loadConfigs = () => {
  if (apiConfigNewRef.value && apiConfigNewRef.value.loadConfigs) {
    apiConfigNewRef.value.loadConfigs();
  }
};

/**
 * 加载爬虫统计
 * 代理到子组件的 loadCrawlerStats 方法
 */
const loadCrawlerStats = () => {
  if (apiConfigNewRef.value && apiConfigNewRef.value.loadCrawlerStats) {
    apiConfigNewRef.value.loadCrawlerStats();
  }
};

/**
 * 滚动到指定配置区域
 * @param {string} section - 区域标识 (juhe, jina, crawler)
 */
const scrollToSection = (section) => {
  if (apiConfigNewRef.value && apiConfigNewRef.value.scrollToSection) {
    apiConfigNewRef.value.scrollToSection(section);
  }
};

// 暴露方法给父组件
defineExpose({
  loadConfigs,
  loadCrawlerStats,
  scrollToSection,
});
</script>
