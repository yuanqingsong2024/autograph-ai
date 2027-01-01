<template>
  <div class="settings page-background">
    <!-- Standard shell track (1180). Nested settings-container padding neutralized by page-container.css -->
    <div class="page-track">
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
            <!-- P2: 移动端抽屉菜单 -->
            <el-drawer
              v-model="menuDrawerVisible"
              direction="ltr"
              size="280px"
              :show-close="true"
              title="配置菜单"
              class="menu-drawer"
            >
              <div class="drawer-menu-content">
                <el-menu
                  v-model:default-active="activeMenu"
                  class="settings-menu"
                  @select="handleDrawerMenuSelect"
                >
                  <!-- 开始使用 -->
                  <div class="menu-group-label">开始使用</div>
                  <el-menu-item index="ai" class="menu-item-enhanced">
                    <el-icon><Cpu /></el-icon>
                    <span>模型供应商</span>
                  </el-menu-item>
                  <el-menu-item index="brand" class="menu-item-enhanced">
                    <el-icon><Shop /></el-icon>
                    <span>品牌配置</span>
                  </el-menu-item>
                  <el-menu-item index="platforms" class="menu-item-enhanced">
                    <el-icon><Connection /></el-icon>
                    <span>平台配置</span>
                  </el-menu-item>

                  <!-- 数据与连接 -->
                  <div class="menu-group-label">数据与连接</div>
                  <el-menu-item
                    index="data-collection-api"
                    class="menu-item-enhanced"
                  >
                    <el-icon><Key /></el-icon>
                    <span>数据采集API</span>
                  </el-menu-item>
                  <el-menu-item index="gsc" class="menu-item-enhanced">
                    <el-icon><Monitor /></el-icon>
                    <span>GSC 集成</span>
                  </el-menu-item>

                  <!-- 系统 -->
                  <div class="menu-group-label">系统</div>
                  <el-menu-item index="storage" class="menu-item-enhanced">
                    <el-icon><Folder /></el-icon>
                    <span>存储管理</span>
                  </el-menu-item>
                  <el-menu-item index="system" class="menu-item-enhanced">
                    <el-icon><InfoFilled /></el-icon>
                    <span>系统信息</span>
                  </el-menu-item>

                  <!-- 管理员 -->
                  <div v-if="userStore.isAdmin" class="menu-group-label">
                    管理员
                  </div>
                  <el-menu-item
                    v-if="userStore.isAdmin"
                    index="seo-quota"
                    class="menu-item-enhanced"
                  >
                    <el-icon><Lock /></el-icon>
                    <span>SEO 套餐管理</span>
                  </el-menu-item>
                </el-menu>
              </div>
            </el-drawer>

            <!-- P2: 移动端菜单切换按钮 -->
            <div v-if="isMobile" class="mobile-menu-toggle">
              <el-button @click="menuDrawerVisible = true">
                <el-icon><Menu /></el-icon>
                配置菜单
              </el-button>
            </div>

            <!-- 桌面端左侧菜单（>=768px） -->
            <el-col
              :span="6"
              class="desktop-menu-col"
              :class="{ 'is-mobile-hidden': isMobile }"
            >
              <el-card class="menu-card modern-card" shadow="hover">
                <template #header>
                  <div class="menu-header">
                    <el-icon class="menu-icon"><Menu /></el-icon>
                    <span class="menu-title">配置菜单</span>
                  </div>
                </template>

                <el-menu
                  v-model:default-active="activeMenu"
                  class="settings-menu"
                  @select="handleMenuSelect"
                >
                  <!-- P1: 开始使用 -->
                  <div class="menu-group-label">开始使用</div>
                  <el-menu-item index="ai" class="menu-item-enhanced">
                    <div class="menu-item-content">
                      <div class="menu-item-icon-wrapper">
                        <div class="menu-item-icon ai-icon">
                          <el-icon><Cpu /></el-icon>
                        </div>
                        <div
                          v-if="overviewData.ai_models.enabled > 0"
                          class="menu-badge-corner"
                        >
                          {{ overviewData.ai_models.enabled }}
                        </div>
                      </div>
                      <div class="menu-item-text">
                        <span class="menu-item-title">模型供应商</span>
                      </div>
                    </div>
                  </el-menu-item>

                  <el-menu-item index="brand" class="menu-item-enhanced">
                    <div class="menu-item-content">
                      <div class="menu-item-icon-wrapper">
                        <div class="menu-item-icon brand-icon">
                          <el-icon><Shop /></el-icon>
                        </div>
                      </div>
                      <div class="menu-item-text">
                        <span class="menu-item-title">品牌配置</span>
                      </div>
                    </div>
                  </el-menu-item>

                  <el-menu-item index="platforms" class="menu-item-enhanced">
                    <div class="menu-item-content">
                      <div class="menu-item-icon-wrapper">
                        <div class="menu-item-icon platform-icon">
                          <el-icon><Connection /></el-icon>
                        </div>
                        <div
                          v-if="overviewData.platforms.enabled > 0"
                          class="menu-badge-corner"
                        >
                          {{ overviewData.platforms.enabled }}
                        </div>
                      </div>
                      <div class="menu-item-text">
                        <span class="menu-item-title">平台配置</span>
                      </div>
                    </div>
                  </el-menu-item>

                  <!-- P1: 数据与连接 -->
                  <div class="menu-group-label">数据与连接</div>
                  <el-menu-item
                    index="data-collection-api"
                    class="menu-item-enhanced"
                  >
                    <div class="menu-item-content">
                      <div class="menu-item-icon-wrapper">
                        <div class="menu-item-icon data-collection-icon">
                          <el-icon><Key /></el-icon>
                        </div>
                      </div>
                      <div class="menu-item-text">
                        <span class="menu-item-title">数据采集API</span>
                      </div>
                    </div>
                  </el-menu-item>

                  <el-menu-item index="gsc" class="menu-item-enhanced">
                    <div class="menu-item-content">
                      <div class="menu-item-icon-wrapper">
                        <div class="menu-item-icon gsc-icon">
                          <el-icon><Monitor /></el-icon>
                        </div>
                      </div>
                      <div class="menu-item-text">
                        <span class="menu-item-title">GSC 集成</span>
                      </div>
                    </div>
                  </el-menu-item>

                  <!-- P1: 系统 -->
                  <div class="menu-group-label">系统</div>
                  <el-menu-item index="storage" class="menu-item-enhanced">
                    <div class="menu-item-content">
                      <div class="menu-item-icon-wrapper">
                        <div class="menu-item-icon storage-icon">
                          <el-icon><Folder /></el-icon>
                        </div>
                      </div>
                      <div class="menu-item-text">
                        <span class="menu-item-title">存储管理</span>
                      </div>
                    </div>
                  </el-menu-item>

                  <el-menu-item index="system" class="menu-item-enhanced">
                    <div class="menu-item-content">
                      <div class="menu-item-icon-wrapper">
                        <div class="menu-item-icon system-icon">
                          <el-icon><InfoFilled /></el-icon>
                        </div>
                      </div>
                      <div class="menu-item-text">
                        <span class="menu-item-title">系统信息</span>
                      </div>
                    </div>
                  </el-menu-item>

                  <!-- P1: 管理员 -->
                  <div v-if="userStore.isAdmin" class="menu-group-label">
                    管理员
                  </div>
                  <el-menu-item
                    v-if="userStore.isAdmin"
                    index="seo-quota"
                    class="menu-item-enhanced"
                  >
                    <div class="menu-item-content">
                      <div class="menu-item-icon-wrapper">
                        <div class="menu-item-icon admin-icon">
                          <el-icon><Lock /></el-icon>
                        </div>
                      </div>
                      <div class="menu-item-text">
                        <span class="menu-item-title">SEO 套餐管理</span>
                      </div>
                    </div>
                  </el-menu-item>
                </el-menu>
              </el-card>
            </el-col>

            <!-- 右侧内容 -->
            <el-col :span="18" :xs="24" :sm="24" :md="18" :lg="18">
              <!-- 无权限提示 -->
              <el-alert
                v-if="showNoPermission"
                title="无权限访问"
                type="warning"
                description="您没有权限访问此设置项，已为您切换到可用配置。"
                show-icon
                :closable="false"
                class="no-permission-alert"
              />

              <!-- P1: 品牌配置 -->
              <div v-show="activeMenu === 'brand'" class="brand-config-section">
                <Suspense>
                  <template #default>
                    <BrandConfig />
                  </template>
                  <template #fallback>
                    <el-skeleton :rows="8" animated />
                  </template>
                </Suspense>
              </div>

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
              <div
                v-show="activeMenu === 'system'"
                class="system-config-section"
              >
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
              <div
                v-show="activeMenu === 'storage'"
                class="storage-config-section"
              >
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
  </div>
</template>

<script setup>
/**
 * Settings - 系统设置主容器组件
 */

import {
  ref,
  computed,
  onMounted,
  nextTick,
  defineAsyncComponent,
  watch,
} from "vue";
import { useRoute, useRouter } from "vue-router";
import {
  Setting,
  Check,
  Connection,
  Menu,
  Cpu,
  Shop,
  Key,
  Monitor,
  Folder,
  InfoFilled,
  Lock,
} from "@element-plus/icons-vue";
import { useSettingsData } from "./composables/useSettingsData";
import { useUserStore } from "@/stores/user";
import PageHeader from "@/components/PageHeader.vue";
import { useRipple } from "@/composables/useRipple";
import { ElMessage } from "element-plus";

// 路由
const route = useRoute();
const router = useRouter();

// Lazy load all heavy configuration components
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

const BrandConfig = defineAsyncComponent({
  loader: () => import("./components/BrandConfig.vue"),
  delay: 200,
  timeout: 10000,
});

// 使用composable管理数据
const { overviewData, loadOverviewData } = useSettingsData();
const userStore = useUserStore();

// 响应式数据
const activeMenu = ref("ai");
const apiConfigRef = ref(null);
const showNoPermission = ref(false);

// P2: 移动端状态
const isMobile = ref(false);
const menuDrawerVisible = ref(false);

// P2: 响应式检测
function checkMobile() {
  isMobile.value = window.innerWidth < 768;
  if (isMobile.value && !menuDrawerVisible.value) {
    // 移动端默认关闭抽屉
  }
}

// P2: 抽屉菜单选择
const handleDrawerMenuSelect = async (key) => {
  // P1: 权限检查
  if (!hasPermission(key)) {
    showNoPermission.value = true;
    activeMenu.value = getFirstAccessibleMenu();
    ElMessage.warning("您没有权限访问该设置项");
    menuDrawerVisible.value = false;
    return;
  }
  showNoPermission.value = false;
  activeMenu.value = key;
  menuDrawerVisible.value = false;
  if (key === "data-collection-api") {
    await nextTick();
    if (apiConfigRef.value && apiConfigRef.value.loadConfigs) {
      apiConfigRef.value.loadConfigs();
    }
  }
};

// P1: 权限检查（管理员菜单不能通过URL直接访问）
function hasPermission(menuKey) {
  if (menuKey === "seo-quota" && !userStore.isAdmin) {
    return false;
  }
  return true;
}

// P1: 获取第一个有权限的菜单
function getFirstAccessibleMenu() {
  const menus = [
    "ai",
    "brand",
    "platforms",
    "data-collection-api",
    "gsc",
    "storage",
    "system",
  ];
  for (const m of menus) {
    if (hasPermission(m)) return m;
  }
  return "ai";
}

// PageHeader 统计数据 - Requirements 3.3
// D-G10：此前第三张卡「平台配置 0」与平台配置页「8 总平台、0 已配置」措辞歧义
// （0 究竟是"总平台为 0"还是"已配置为 0"）。统一为「已配置平台」并用
// 「已配置/总数」分数式展示分母，与平台配置页摘要（总平台/已配置/已启用）同一口径。
const headerStats = computed(() => [
  {
    value: `${overviewData.ai_models.enabled}/${overviewData.ai_models.total}`,
    label: "已启用模型",
    icon: Setting,
    type: "primary",
  },
  {
    value: `${overviewData.platforms.enabled}/${overviewData.platforms.total}`,
    label: "已启用平台",
    icon: Check,
    type: "success",
  },
  {
    value: `${overviewData.platforms.configured}/${overviewData.platforms.total}`,
    label: "已配置平台",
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

// 处理路由查询参数（带 P1 权限检查）
const handleRouteQuery = async () => {
  const { tab, section } = route.query;

  // P1: 权限检查 - 普通用户不能通过 URL 访问管理员菜单
  const adminMenus = ["seo-quota"];
  if (tab && adminMenus.includes(tab) && !userStore.isAdmin) {
    showNoPermission.value = true;
    activeMenu.value = getFirstAccessibleMenu();
    router.replace({ query: { tab: getFirstAccessibleMenu() } });
    ElMessage.warning("您没有权限访问该设置项");
    return;
  }

  showNoPermission.value = false;

  // 处理 tab 参数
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
      brand: "brand",
    };
    const menuKey = tabMenuMap[tab] || tab;
    if (
      [
        "ai",
        "brand",
        "platforms",
        "data-collection-api",
        "system",
        "seo-quota",
        "storage",
        "gsc",
      ].includes(menuKey)
    ) {
      activeMenu.value = menuKey;
    }
  }

  // 处理 section 参数
  if (section && activeMenu.value === "data-collection-api") {
    await nextTick();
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
  checkMobile();
  window.addEventListener("resize", checkMobile);

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll(".settings .el-button");
    buttons.forEach((button) => {
      if (!button.classList.contains("ripple-container")) {
        button.classList.add("ripple-container");
        button.addEventListener("click", addRipple);
      }
    });
  });
});
</script>

<style scoped lang="scss">
/* 统一容器样式 */
.settings {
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

.settings .main-content-area {
  gap: 16px;
}

.menu-card {
  border-radius: var(--radius-md);
  border: 1px solid var(--el-border-color);
}

.menu-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.menu-icon {
  font-size: 18px;
  color: var(--action-primary);
}

.settings-menu {
  border: none;
}

/* P1: 菜单分组标签 */
.menu-group-label {
  padding: 12px 12px 4px;
  font-size: 11px;
  font-weight: 700;
  color: var(--el-text-color-placeholder);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

/* P2: 移动端抽屉 */
.menu-drawer {
  :deep(.el-drawer__header) {
    margin-bottom: 0;
    padding: 16px;
    border-bottom: 1px solid var(--el-border-color);
  }
}

.drawer-menu-content {
  padding: 8px 0;
}

.mobile-menu-toggle {
  margin-bottom: 8px;
}

.is-mobile-hidden {
  display: none !important;
}

.menu-item-enhanced {
  margin-bottom: 4px;
  border-radius: var(--radius-sm);
  transition: all 0.2s ease;
}

.menu-item-enhanced:hover {
  background: var(--el-fill-color-light);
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
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  color: var(--el-color-white);
  transition: all 0.2s ease;

  .el-icon {
    font-size: 16px;
  }
}

.menu-item-icon.ai-icon {
  background: var(--action-primary);
}

.menu-item-icon.brand-icon {
  background: var(--el-color-success);
}

.menu-item-icon.platform-icon {
  background: var(--el-color-success);
}

.menu-item-icon.data-collection-icon {
  background: var(--el-color-primary);
}

.menu-item-icon.system-icon {
  background: var(--el-color-warning);
}

.menu-item-icon.storage-icon {
  background: var(--el-color-info);
}

.menu-item-icon.gsc-icon {
  background: var(--el-color-primary);
}

.menu-item-icon.admin-icon {
  background: var(--el-color-danger);
}

.menu-badge-corner {
  position: absolute;
  top: -6px;
  right: -6px;
  background: var(--el-color-danger);
  color: white;
  font-size: 11px;
  font-weight: 700;
  padding: 0;
  width: 18px;
  height: 18px;
  line-height: 18px;
  border-radius: 50%;
  text-align: center;
  box-shadow: 0 2px 8px rgba(239, 68, 68, 0.4);
  border: 2px solid var(--el-bg-color);
  animation: badge-pulse 2s ease-in-out infinite;
  z-index: 10;
}

@keyframes badge-pulse {
  0%,
  100% {
    transform: scale(1);
    box-shadow: 0 2px 8px rgba(239, 68, 68, 0.4);
  }
  50% {
    transform: scale(1.05);
    box-shadow: 0 3px 12px rgba(239, 68, 68, 0.6);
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
  color: var(--el-text-color-primary);
  margin-bottom: 2px;
  line-height: 1.4;
}

.menu-item-text .menu-item-desc {
  display: none; /* P2: 说明移到 tooltip */
}

/* P1: 无权限提示 */
.no-permission-alert {
  margin-bottom: 16px;
}

/* 内容区域样式 */
.ai-config-section,
.platform-config-section,
.data-collection-api-section,
.system-config-section,
.brand-config-section {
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

/* 响应式布局 */
.settings-layout-row,
.settings-layout-row .el-col {
  transition: all 0.3s ease;
}

@media (max-width: 767px) {
  .settings-layout-row {
    flex-direction: column !important;
  }

  .settings-layout-row > .el-col {
    flex: 0 0 100% !important;
    max-width: 100% !important;
    width: 100% !important;
  }

  .menu-card {
    margin-bottom: 16px;
  }

  .menu-header {
    font-size: 14px;
  }

  .menu-item-content {
    gap: 10px;
  }

  .menu-item-icon {
    width: 28px;
    height: 28px;
  }

  .menu-item-text .menu-item-title {
    font-size: 13px;
  }
}

@media (min-width: 768px) and (max-width: 1023px) {
  .menu-item-icon {
    width: 30px;
    height: 30px;
  }

  .menu-item-text .menu-item-title {
    font-size: 13px;
  }
}

@media (min-width: 1200px) {
  .menu-item-icon {
    width: 36px;
    height: 36px;
    font-size: 18px;

    .el-icon {
      font-size: 18px;
    }
  }

  .menu-item-text .menu-item-title {
    font-size: 15px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .settings-layout-row,
  .settings-layout-row * {
    transition: none !important;
    animation: none !important;
  }
}

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
