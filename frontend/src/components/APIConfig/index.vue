<template>
  <div class="api-config-container">
    <!-- 页面头部 -->
    <div class="enhanced-header">
      <div class="header-left">
        <div class="ai-header-icon">🔌</div>
        <div class="header-info">
          <h3 class="header-title">数据采集API配置</h3>
          <p class="header-subtitle">
            配置聚合数据、Jina Reader和Dify智能体的API密钥
          </p>
        </div>
      </div>
    </div>

    <!-- 服务列表 -->
    <div class="api-services-grid">
      <ServiceCard
        v-for="service in services"
        :key="service.id"
        :service="service"
        :config="configs[service.id]"
        :testing="testing[service.id]"
        :expanded="expandedServices[service.id]"
        :saving="saving"
        @toggle-expand="toggleServiceExpand"
        @save="saveConfig"
        @test="testConnection"
      />
    </div>

    <!-- 批量操作 -->
    <div class="batch-actions">
      <el-button
        type="primary"
        :loading="saving"
        :disabled="configuredServicesCount === 0"
        @click="saveAllConfigs"
      >
        保存所有配置
      </el-button>
      <el-button
        type="default"
        @click="loadConfigs"
      >
        刷新配置
      </el-button>
    </div>
  </div>
</template>

<script setup>
/**
 * APIConfig - API配置主容器组件
 * 
 * @component
 * 负责协调ServiceCard、ConfigForm和TestPanel子组件
 * 使用useAPIConfig composable管理状态和逻辑
 */
import { useAPIConfig } from '@/composables/useAPIConfig'
import ServiceCard from './components/ServiceCard.vue'

// 使用composable获取所有状态和方法
const {
  services,
  configs,
  testing,
  expandedServices,
  saving,
  configuredServicesCount,
  loadConfigs,
  saveConfig,
  saveAllConfigs,
  testConnection,
  toggleServiceExpand
} = useAPIConfig()
</script>

<style scoped>
.api-config-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.enhanced-header {
  margin-bottom: 24px;
  padding: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: white;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.ai-header-icon {
  font-size: 48px;
  line-height: 1;
}

.header-info {
  flex: 1;
}

.header-title {
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
}

.header-subtitle {
  margin: 0;
  font-size: 14px;
  opacity: 0.9;
}

.api-services-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  gap: 20px;
  margin-bottom: 24px;
}

.batch-actions {
  display: flex;
  justify-content: center;
  gap: 12px;
  padding: 20px;
  background: var(--el-bg-color-page);
  border-radius: 8px;
}

@media (max-width: 768px) {
  .api-services-grid {
    grid-template-columns: 1fr;
  }
}
</style>
