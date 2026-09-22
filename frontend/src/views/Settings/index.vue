<template>
  <div class="settings page-background">
    <!-- 统一容器包装 - Requirements 6.3, 3.3 -->
    <div class="settings-container">
      <div class="main-content-area">
        <!-- 使用 PageHeader 组件 - Requirements 3.3 -->
        <PageHeader
          title="系统设置"
          subtitle="配置大模型供应商、平台连接和系统参数"
          :icon="Setting"
          :stats="headerStats"
          :compact="true"
        />

        <!-- 需求 8.3: 响应式布局 -->
        <el-row :gutter="20" class="settings-layout-row">
          <!-- 左侧菜单 -->
          <el-col :span="6" :xs="24" :sm="24" :md="6" :lg="6">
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
                      <span class="menu-item-title">模型供应商</span>
                      <span class="menu-item-desc">配置AI大模型及API Key</span>
                    </div>
                  </div>
                </el-menu-item>

                <el-menu-item index="platforms" class="menu-item-enhanced">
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
                      <span class="menu-item-title">平台配置</span>
                      <span class="menu-item-desc">管理发布平台连接</span>
                    </div>
                  </div>
                </el-menu-item>

                <el-menu-item
                  index="data-collection-api"
                  class="menu-item-enhanced"
                >
                  <div class="menu-item-content">
                    <div class="menu-item-icon-wrapper">
                      <div class="menu-item-icon data-collection-icon">🔌</div>
                    </div>
                    <div class="menu-item-text">
                      <span class="menu-item-title">数据采集API</span>
                      <span class="menu-item-desc">配置采集服务密钥</span>
                    </div>
                  </div>
                </el-menu-item>

                <el-menu-item
                  v-if="userStore.isAdmin"
                  index="seo-quota"
                  class="menu-item-enhanced"
                >
                  <div class="menu-item-content">
                    <div class="menu-item-icon-wrapper">
                      <div class="menu-item-icon system-icon">🛡️</div>
                    </div>
                    <div class="menu-item-text">
                      <span class="menu-item-title">SEO 套餐管理</span>
                      <span class="menu-item-desc">管理用户 SEO 配额</span>
                    </div>
                  </div>
                </el-menu-item>

                <el-menu-item index="system" class="menu-item-enhanced">
                  <div class="menu-item-content">
                    <div class="menu-item-icon-wrapper">
                      <div class="menu-item-icon system-icon">ℹ️</div>
                    </div>
                    <div class="menu-item-text">
                      <span class="menu-item-title">系统信息</span>
                      <span class="menu-item-desc">查看系统运行信息</span>
                    </div>
                  </div>
                </el-menu-item>

                <el-menu-item index="storage" class="menu-item-enhanced">
                  <div class="menu-item-content">
                    <div class="menu-item-icon-wrapper">
                      <div class="menu-item-icon storage-icon">💾</div>
                    </div>
                    <div class="menu-item-text">
                      <span class="menu-item-title">存储管理</span>
                      <span class="menu-item-desc">查看存储状态与统计</span>
                    </div>
                  </div>
                </el-menu-item>

                <el-menu-item index="gsc" class="menu-item-enhanced">
                  <div class="menu-item-content">
                    <div class="menu-item-icon-wrapper">
                      <div class="menu-item-icon gsc-icon">🔎</div>
                    </div>
                    <div class="menu-item-text">
                      <span class="menu-item-title">GSC 集成</span>
                      <span class="menu-item-desc">连接 Google Search Console</span>
                    </div>
                  </div>
                </el-menu-item>
              </el-menu>
            </el-card>
          </el-col>

          <!-- 右侧内容 -->
          <el-col :span="18" :xs="24" :sm="24" :md="18" :lg="18">
            <!-- 模型供应商配置 -->
            <div v-show="activeMenu === 'ai'" class="ai-config-section">
              <Suspense>
                <template #default>
                  <AIProviderConfig />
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
              <DataCollectionAPIConfig ref="apiConfigRef" />
            </div>

            <!-- SEO 套餐管理（管理员） -->
            <div
              v-if="userStore.isAdmin && activeMenu === 'seo-quota'"
              class="seo-quota-config-section"
            >
              <Suspense>
                <template #default>
                  <SEOQuotaAdmin />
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

            <!-- 存储管理 -->
            <div v-show="activeMenu === 'storage'" class="storage-config-section">
              <Suspense>
                <template #default>
                  <StorageConfig />
                </template>
                <template #fallback>
                  <el-skeleton :rows="8" animated />
                </template>
              </Suspense>
            </div>

            <!-- GSC 集成 -->
            <div v-show="activeMenu === 'gsc'" class="gsc-config-section">
              <Suspense>
                <template #default>
                  <GSCConfig />
                </template>
                <template #fallback>
                  <el-skeleton :rows="8" animated />
                </template>
              </Suspense>
            </div>
          </el-col>
        </el-row>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * Settings - 系统设置主容器组件
 * 
 * 优化内容：
 * - 为所有按钮添加涟漪点击效果
 * - 为菜单项添加悬停动画
 *
 * @component
 * @description 系统设置页面的主容器，协调各个配置子组件
 * 使用<script setup>语法以获得更好的性能
 *
 * @example
 * <Settings />
 */

import {
  ref,
  computed,
  onMounted,
  nextTick,
  defineAsyncComponent,
  watch,
} from "vue";
import { useRoute } from "vue-router";
import { Setting, Check, Connection, Menu } from "@element-plus/icons-vue";
import { useSettingsData } from "./composables/useSettingsData";
import { useUserStore } from "@/stores/user";
import PageHeader from "@/components/PageHeader.vue";
import { useRipple } from "@/composables/useRipple";

// 路由
const route = useRoute();

// Lazy load all heavy configuration components with prefetch hints
const DataCollectionAPIConfig = defineAsyncComponent({
  loader: () => import("./components/DataCollectionAPIConfig.vue"),
  delay: 200,
  timeout: 10000,
});

const AIProviderConfig = defineAsyncComponent({
  loader: () => import("./components/AIProviderConfig.vue"),
  delay: 200,
  timeout: 10000,
});

const PlatformConfig = defineAsyncComponent({
  loader: () => import("./components/PlatformConfig.vue"),
  delay: 200,
  timeout: 10000,
});

const SystemConfig = defineAsyncComponent({
  loader: () => import("./components/SystemConfig.vue"),
  delay: 200,
  timeout: 10000,
});

const SEOQuotaAdmin = defineAsyncComponent({
  loader: () => import("./components/SEOQuotaAdmin.vue"),
  delay: 200,
  timeout: 10000,
});

const StorageConfig = defineAsyncComponent({
  loader: () => import("./components/StorageConfig.vue"),
  delay: 200,
  timeout: 10000,
});

const GSCConfig = defineAsyncComponent({
  loader: () => import("./components/GSCConfig.vue"),
  delay: 200,
  timeout: 10000,
});

// 使用composable管理数据
const { overviewData, loadOverviewData } = useSettingsData();
const userStore = useUserStore();

// 响应式数据
const activeMenu = ref("ai");
const apiConfigRef = ref(null);

// PageHeader 统计数据 - Requirements 3.3
const headerStats = computed(() => [
  {
    value: overviewData.ai_models.enabled,
    label: "模型供应商",
    icon: Setting,
    type: "primary",
  },
  {
    value: overviewData.platforms.enabled,
    label: "已启用",
    icon: Check,
    type: "success",
  },
  {
    value: overviewData.platforms.configured,
    label: "平台配置",
    icon: Connection,
    type: "info",
  },
]);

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

// 处理路由查询参数
const handleRouteQuery = async () => {
  const { tab, section } = route.query;

  // 处理 tab 参数 - 映射到菜单项
  if (tab) {
    const tabMenuMap = {
      ai: "ai",
      "ai-config": "ai",
      platforms: "platforms",
      "platform-config": "platforms",
      "api-config": "data-collection-api",
      "data-collection-api": "data-collection-api",
      system: "system",
      "seo-quota": "seo-quota",
      storage: "storage",
      gsc: "gsc",
    };
    const menuKey = tabMenuMap[tab] || tab;
    if (
      ["ai", "platforms", "data-collection-api", "system", "seo-quota", "storage", "gsc"].includes(menuKey)
    ) {
      activeMenu.value = menuKey;
    }
  }

  // 处理 section 参数 - 滚动到特定配置区域
  if (section && activeMenu.value === "data-collection-api") {
    await nextTick();
    // 等待组件加载完成
    setTimeout(() => {
      if (apiConfigRef.value && apiConfigRef.value.scrollToSection) {
        apiConfigRef.value.scrollToSection(section);
      }
    }, 300);
  }
};

// 监听路由变化
watch(
  () => route.query,
  () => {
    handleRouteQuery();
  },
  { immediate: false },
);

// 生命周期
onMounted(() => {
  loadOverviewData();
  handleRouteQuery();

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll('.settings .el-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
});
</script>

<style scoped>
/**
 * Settings Page Styles
 * 使用统一页面布局系统 - Requirements 3.1, 3.2, 6.3
 * 
 * 布局结构:
 * .settings.page-background
 * └── .settings-container (统一容器)
 *     └── .main-content-area (flex + gap 布局)
 *         ├── PageHeader
 *         └── el-row (两列布局)
 *             ├── 左侧菜单
 *             └── 右侧内容
 * 
 * 页面头部样式由 PageHeader 组件和统一 CSS 文件提供
 * 容器样式由 unified-page-layout.css 提供
 */

.settings {
  /* 页面根容器 - 背景由 page-background.css 统一管理 */
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  min-height: 100vh;
  position: relative;

  * {
    box-sizing: border-box;
  }

  > * {
    position: relative;
    z-index: 1;
  }
}

/* 统一容器样式 - Requirements 1.1, 1.2, 6.3 */
/* 容器样式由 unified-page-layout.css 提供 */
/* .settings-container 和 .main-content-area 使用统一的 CSS 变量 */

/* 内容区域间距 - 与 Dashboard 保持一致 */
.settings .main-content-area {
  gap: var(--section-gap, 8px);
}

/* PageHeader 样式由 unified-section-spacing.css 统一管理 */

/* 深色主题文字颜色 */
.dark .settings {
  color: #e2e8f0;
}

/* 菜单卡片样式 */
.menu-card {
  border-radius: var(--radius-md, 12px);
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
  border-radius: var(--radius-sm, 8px);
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
  border-radius: var(--radius-sm, 8px);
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

.menu-item-icon.storage-icon {
  background: linear-gradient(135deg, #36cfc9, #08979c);
}

.menu-item-icon.gsc-icon {
  background: linear-gradient(135deg, #69c0ff, #1677ff);
}

.menu-badge-corner {
  position: absolute;
  top: -6px;
  right: -6px;
  background: linear-gradient(135deg, #ff6b6b, #ee5a5a);
  color: white;
  font-size: 11px;
  font-weight: 700;
  padding: 0;
  width: 20px;
  height: 20px;
  line-height: 20px;
  border-radius: 50%;
  text-align: center;
  box-shadow: 0 2px 8px rgba(238, 90, 90, 0.4);
  border: 2px solid white;
  animation: badge-pulse 2s ease-in-out infinite;
  z-index: 10;
}

@keyframes badge-pulse {
  0%,
  100% {
    transform: scale(1);
    box-shadow: 0 2px 8px rgba(238, 90, 90, 0.4);
  }
  50% {
    transform: scale(1.05);
    box-shadow: 0 3px 12px rgba(238, 90, 90, 0.6);
  }
}

.menu-item-text {
  flex: 1;
  min-width: 0;
}

.menu-item-text .menu-item-title {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 2px;
  line-height: 1.4;
}

.menu-item-text .menu-item-desc {
  display: block;
  font-size: 12px;
  color: #7f8c8d;
  line-height: 1.3;
  white-space: normal;
  word-break: break-word;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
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

/* ==================== 响应式布局 - 需求 8.3, 8.4 ==================== */

/* 布局过渡动画 - 需求 8.4 */
.settings-layout-row,
.settings-layout-row .el-col {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

/* 小屏幕（<768px）单列布局 */
@media (max-width: 767px) {
  .settings-layout-row {
    flex-direction: column !important;
  }

  .settings-layout-row > .el-col {
    flex: 0 0 100% !important;
    max-width: 100% !important;
    width: 100% !important;
  }

  /* 菜单卡片响应式 */
  .menu-card {
    margin-bottom: 16px;
  }

  .menu-header {
    font-size: 14px;
  }

  .menu-icon {
    font-size: 16px;
  }

  .menu-item-content {
    gap: 10px;
  }

  .menu-item-icon {
    width: 32px;
    height: 32px;
    font-size: 16px;
  }

  .menu-item-text .menu-item-title {
    font-size: 13px;
  }

  .menu-item-text .menu-item-desc {
    font-size: 11px;
  }

  .menu-badge-corner {
    width: 18px;
    height: 18px;
    line-height: 18px;
    font-size: 10px;
    top: -4px;
    right: -4px;
  }

  /* 内容区域响应式 */
  .ai-config-section,
  .platform-config-section,
  .data-collection-api-section,
  .system-config-section {
    padding: 0;
  }
}

/* 平板屏幕（768px - 1024px）优化 */
@media (min-width: 768px) and (max-width: 1023px) {
  .menu-item-icon {
    width: 34px;
    height: 34px;
    font-size: 17px;
  }

  .menu-item-text .menu-item-title {
    font-size: 13px;
  }

  .menu-item-text .menu-item-desc {
    font-size: 11px;
  }
}

/* 大屏幕（>1200px）优化 */
@media (min-width: 1200px) {
  .menu-item-icon {
    width: 40px;
    height: 40px;
    font-size: 20px;
  }

  .menu-item-text .menu-item-title {
    font-size: 15px;
  }

  .menu-item-text .menu-item-desc {
    font-size: 13px;
  }
}

/* 减少动画偏好支持 */
@media (prefers-reduced-motion: reduce) {
  .settings-layout-row,
  .settings-layout-row * {
    transition: none !important;
    animation: none !important;
  }
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
