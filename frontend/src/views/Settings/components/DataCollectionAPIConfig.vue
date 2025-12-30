<template>
  <div class="data-collection-api-config-component">
    <APIConfig ref="apiConfigRef" />
  </div>
</template>

<script setup>
/**
 * DataCollectionAPIConfig - 数据采集API配置组件
 *
 * @component
 * @description 配置数据采集服务的API密钥（Jina、Juhe、Dify等）
 *
 * @example
 * <DataCollectionAPIConfig />
 */

import { ref } from "vue";
import APIConfig from "@/components/APIConfig.vue";

// 组件引用
const apiConfigRef = ref(null);

/**
 * 加载配置
 * 调用子组件的加载方法
 */
const loadConfigs = () => {
  if (apiConfigRef.value && apiConfigRef.value.loadConfigs) {
    apiConfigRef.value.loadConfigs();
  }
};

/**
 * 滚动到指定配置区域
 * @param {string} section - 区域标识 (juhe, jina, crawler)
 */
const scrollToSection = (section) => {
  if (apiConfigRef.value && apiConfigRef.value.scrollToSection) {
    apiConfigRef.value.scrollToSection(section);
  }
};

// 暴露方法给父组件
defineExpose({
  loadConfigs,
  scrollToSection,
});
</script>

<style scoped>
.data-collection-api-config-component {
  width: 100%;
}
</style>
