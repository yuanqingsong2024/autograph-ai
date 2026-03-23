<template>
  <div class="ai-model-config">
    <AIProviderConfig />
  </div>
</template>

<script setup lang="ts">
/**
 * AIModelConfig - AI 模型配置入口
 *
 * 已升级为供应商分层架构（参考 Cherry Studio）：
 *  - 供应商层：管理 API Key / base_url
 *  - 模型层：启用/禁用，设置默认
 */
import AIProviderConfig from "./AIProviderConfig.vue";
</script>

<style scoped>
.ai-model-config {
  width: 100%;
  height: 100%;
}
</style>
