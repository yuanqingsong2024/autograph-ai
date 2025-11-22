<template>
  <div class="ai-model-config">
    <AIModelManager />
  </div>
</template>

<script setup>
/**
 * AIModelConfig - AI模型配置组件
 *
 * @component
 * @description 管理AI模型的增删改查功能，包括模型配置、测试和默认模型设置
 *
 * @example
 * <AIModelConfig />
 */

import AIModelManager from "@/components/AIModelManager.vue";

// 该组件作为Settings页面的子组件，封装AI模型管理功能
// 所有的业务逻辑都在AIModelManager组件中实现
</script>

<style scoped>
.ai-model-config {
  width: 100%;
}
</style>
