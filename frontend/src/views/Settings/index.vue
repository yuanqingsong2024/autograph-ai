<template>
  <div class="settings">
    <!-- 页面标题 - 紧凑型设计 -->
    <div class="page-header page-header-compact">
      <!-- 背景装饰层 -->
      <div class="header-background">
        <div class="header-gradient"></div>
        <div class="header-pattern"></div>
      </div>

      <!-- 内容层 -->
      <div class="header-content header-content-compact">
        <div class="title-section header-text-compact">
          <h1 class="page-title header-title-compact">
            <el-icon class="title-icon title-icon-compact">
              <Setting />
            </el-icon>
            系统设置
          </h1>
          <p class="page-description header-subtitle-compact">
            配置AI模型、平台连接和系统参数
          </p>
        </div>
        <div class="header-stats header-stats-compact">
          <div class="stat-card stat-card-compact">
            <div class="stat-icon primary">
              <el-icon><Setting /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ overviewData.ai_models.enabled }}</div>
              <div class="stat-label">AI模型</div>
            </div>
          </div>
          <div class="stat-card stat-card-compact">
            <div class="stat-icon success">
              <el-icon><Check /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ overviewData.platforms.enabled }}</div>
              <div class="stat-label">已启用</div>
            </div>
          </div>
          <div class="stat-card stat-card-compact">
            <div class="stat-icon info">
              <el-icon><Connection /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">
                {{ overviewData.platforms.configured }}
              </div>
              <div class="stat-label">平台配置</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <el-row :gutter="20">
      <!-- 左侧菜单 -->
      <el-col :span="6">
        <el-card class="menu-card modern-card" shadow="hover">
          <template #header>
            <div class="menu-header">
              <el-icon class="menu-icon">
                <Menu />
              </el-icon>
              <span class="menu-title">配置菜单</span>
            </div>
          </template>

          <el-menu
            v-model:default-active="activeMenu"
            class="settings-menu"
            @select="handleMenuSelect"
          >
            <el-menu-item index="ai" class="menu-item-enhanced">
              <template #title>
                <div class="menu-item-content">
                  <div class="menu-item-icon-wrapper">
                    <div class="menu-item-icon ai-icon">🤖</div>
                    <div
                      v-if="overviewData.ai_models.enabled > 0"
                      class="menu-badge-corner"
                    >
                      {{ overviewData.ai_models.enabled }}
                    </div>
                  </div>
                  <div class="menu-item-text">
                    <span class="menu-title">AI模型</span>
                    <span class="menu-desc">配置AI模型和API</span>
                  </div>
                </div>
              </template>
            </el-menu-item>

            <el-menu-item index="platforms" class="menu-item-enhanced">
              <template #title>
                <div class="menu-item-content">
                  <div class="menu-item-icon-wrapper">
                    <div class="menu-item-icon platform-icon">🌐</div>
                    <div
                      v-if="overviewData.platforms.enabled > 0"
                      class="menu-badge-corner"
                    >
                      {{ overviewData.platforms.enabled }}
                    </div>
                  </div>
                  <div class="menu-item-text">
                    <span class="menu-title">平台配置</span>
                    <span class="menu-desc">管理发布平台连接</span>
                  </div>
                </div>
              </template>
            </el-menu-item>

            <el-menu-item
              index="data-collection-api"
              class="menu-item-enhanced"
            >
              <template #title>
                <div class="menu-item-content">
                  <div class="menu-item-icon-wrapper">
                    <div class="menu-item-icon data-collection-icon">🔌</div>
                  </div>
                  <div class="menu-item-text">
                    <span class="menu-title">数据采集API</span>
                    <span class="menu-desc">配置采集服务密钥</span>
                  </div>
                </div>
              </template>
            </el-menu-item>

            <el-menu-item index="system" class="menu-item-enhanced">
              <template #title>
                <div class="menu-item-content">
                  <div class="menu-item-icon-wrapper">
                    <div class="menu-item-icon system-icon">ℹ️</div>
                  </div>
                  <div class="menu-item-text">
                    <span class="menu-title">系统信息</span>
                    <span class="menu-desc">查看系统运行信息</span>
                  </div>
                </div>
              </template>
            </el-menu-item>
          </el-menu>
        </el-card>
      </el-col>

      <!-- 右侧内容 -->
      <el-col :span="18">
        <!-- AI模型配置 -->
        <div v-show="activeMenu === 'ai'" class="ai-config-section">
          <Suspense>
            <template #default>
              <AIModelManager />
            </template>
            <template #fallback>
              <el-skeleton :rows="8" animated />
            </template>
          </Suspense>
        </div>

        <!-- 平台配置 -->
        <div
          v-show="activeMenu === 'platforms'"
          class="platform-config-section"
        >
          <Suspense>
            <template #default>
              <PlatformConfig />
            </template>
            <template #fallback>
              <el-skeleton :rows="8" animated />
            </template>
          </Suspense>
        </div>

        <!-- 数据采集API配置 -->
        <div
          v-show="activeMenu === 'data-collection-api'"
          class="data-collection-api-section"
        >
          <Suspense>
            <template #default>
              <DataCollectionAPIConfig ref="apiConfigRef" />
            </template>
            <template #fallback>
              <el-skeleton :rows="8" animated />
            </template>
          </Suspense>
        </div>

        <!-- 系统信息 -->
        <div v-show="activeMenu === 'system'" class="system-config-section">
          <Suspense>
            <template #default>
              <SystemConfig />
            </template>
            <template #fallback>
              <el-skeleton :rows="8" animated />
            </template>
          </Suspense>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
/**
 * Settings - 系统设置主容器组件
 *
 * @component
 * @description 系统设置页面的主容器，协调各个配置子组件
 * 使用<script setup>语法以获得更好的性能
 *
 * @example
 * <Settings />
 */

import { ref, onMounted, nextTick, defineAsyncComponent } from "vue";
import { Setting, Check, Connection, Menu } from "@element-plus/icons-vue";
import { useSettingsData } from "./composables/useSettingsData";
// Lazy load heavy configuration components
const AIModelManager = defineAsyncComponent(
  () => import("@/components/AIModelManager.vue"),
);
const PlatformConfig = defineAsyncComponent(
  () => import("./components/PlatformConfig.vue"),
);
const DataCollectionAPIConfig = defineAsyncComponent(
  () => import("./components/DataCollectionAPIConfig.vue"),
);
const SystemConfig = defineAsyncComponent(
  () => import("./components/SystemConfig.vue"),
);

// 使用composable管理数据
const { overviewData, loadOverviewData } = useSettingsData();

// 响应式数据
const activeMenu = ref("ai");
const apiConfigRef = ref(null);

/**
 * 处理菜单选择
 * @param {string} key - 菜单项的key
 */
const handleMenuSelect = async (key) => {
  activeMenu.value = key;

  // 切换到数据采集API时，调用子组件的加载方法
  if (key === "data-collection-api") {
    await nextTick();
    if (apiConfigRef.value && apiConfigRef.value.loadConfigs) {
      apiConfigRef.value.loadConfigs();
    }
  }
};

// 生命周期
onMounted(() => {
  loadOverviewData();
});
</script>

<style scoped>
.settings {
  padding: 20px;
  min-height: 100vh;
}

/* 页面标题样式 */
.page-header {
  position: relative;
  overflow: hidden;
  margin-bottom: 24px;
}

.page-header-compact {
  border-radius: 16px;
}

.header-background {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 0;
}

.header-gradient {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  opacity: 0.9;
}

.header-pattern {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image:
    radial-gradient(
      circle at 20% 50%,
      rgba(255, 255, 255, 0.1) 0%,
      transparent 50%
    ),
    radial-gradient(
      circle at 80% 80%,
      rgba(255, 255, 255, 0.1) 0%,
      transparent 50%
    );
}

.header-content {
  position: relative;
  z-index: 1;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 32px;
}

.header-content-compact {
  padding: 24px 32px;
}

.title-section {
  flex: 1;
  min-width: 0;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 12px;
  color: white;
  margin: 0 0 8px 0;
  font-weight: 700;
}

.header-title-compact {
  font-size: 28px;
}

.title-icon {
  font-size: 32px;
}

.title-icon-compact {
  font-size: 28px;
}

.page-description {
  color: rgba(255, 255, 255, 0.9);
  margin: 0;
  font-size: 14px;
}

.header-subtitle-compact {
  font-size: 14px;
}

.header-stats {
  display: flex;
  gap: 16px;
  flex-shrink: 0;
}

.header-stats-compact {
  gap: 12px;
}

.stat-card {
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  padding: 16px 20px;
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 120px;
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.stat-card-compact {
  padding: 12px 16px;
  min-width: 100px;
}

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: white;
}

.stat-icon.primary {
  background: linear-gradient(135deg, #667eea, #764ba2);
}

.stat-icon.success {
  background: linear-gradient(135deg, #52c41a, #389e0d);
}

.stat-icon.info {
  background: linear-gradient(135deg, #1890ff, #096dd9);
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: white;
  line-height: 1;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.8);
  line-height: 1;
}

/* 菜单卡片样式 */
.menu-card {
  border-radius: 12px;
  border: 1px solid #e8e8e8;
}

.menu-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #2c3e50;
}

.menu-icon {
  font-size: 18px;
  color: #667eea;
}

.settings-menu {
  border: none;
}

.menu-item-enhanced {
  margin-bottom: 8px;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.menu-item-enhanced:hover {
  background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
}

.menu-item-content {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.menu-item-icon-wrapper {
  position: relative;
  flex-shrink: 0;
}

.menu-item-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  transition: all 0.3s ease;
}

.menu-item-icon.ai-icon {
  background: linear-gradient(135deg, #667eea, #764ba2);
}

.menu-item-icon.platform-icon {
  background: linear-gradient(135deg, #52c41a, #389e0d);
}

.menu-item-icon.data-collection-icon {
  background: linear-gradient(135deg, #1890ff, #096dd9);
}

.menu-item-icon.system-icon {
  background: linear-gradient(135deg, #fa8c16, #fa541c);
}

.menu-badge-corner {
  position: absolute;
  top: -4px;
  right: -4px;
  background: #ff4d4f;
  color: white;
  font-size: 10px;
  font-weight: 600;
  padding: 2px 6px;
  border-radius: 10px;
  min-width: 18px;
  text-align: center;
  box-shadow: 0 2px 4px rgba(255, 77, 79, 0.3);
}

.menu-item-text {
  flex: 1;
  min-width: 0;
}

.menu-item-text .menu-title {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 2px;
}

.menu-item-text .menu-desc {
  display: block;
  font-size: 12px;
  color: #7f8c8d;
}

/* 内容区域样式 */
.ai-config-section,
.platform-config-section,
.data-collection-api-section,
.system-config-section {
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
