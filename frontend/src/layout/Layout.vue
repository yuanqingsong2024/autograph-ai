<template>
  <div class="app-layout" :class="{ mobile: appStore.isMobile }">
    <!-- 侧边栏 -->
    <div
      class="sidebar-container"
      :class="{
        'hide-sidebar': !appStore.sidebar.opened,
        'without-animation': appStore.sidebar.withoutAnimation,
      }"
    >
      <Sidebar />
    </div>

    <!-- 主内容区域 -->
    <div
      class="main-container"
      :class="{ 'sidebar-collapsed': !appStore.sidebar.opened && !appStore.isMobile }"
    >
      <!-- 顶部导航 -->
      <div class="navbar-container">
        <!-- 导航栏拖拽覆盖层 -->
        <div class="navbar-drag-overlay"></div>
        <Navbar />
      </div>

      <!-- 内容区域 -->
      <div class="app-main">
        <router-view v-slot="{ Component, route }">
          <transition name="fade-transform" mode="out-in">
            <keep-alive :include="cachedViews">
              <component :is="Component" :key="route.path" />
            </keep-alive>
          </transition>
        </router-view>
      </div>
    </div>

    <!-- 移动端遮罩 -->
    <div
      v-if="appStore.isMobile && appStore.sidebar.opened"
      class="drawer-bg"
      @click="appStore.closeSidebar(false)"
    />

    <!-- 全局加载 -->
    <div v-if="appStore.globalLoading" class="global-loading" role="status" aria-live="polite">
      <div class="global-loading-spinner" aria-hidden="true"></div>
      <span class="global-loading-text">加载中...</span>
    </div>

    <!-- Agent 智能助手 -->
    <AgentLauncher />
    <AgentPanel />
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import { useAppStore } from "@/stores/app";
import { useUserStore } from "@/stores/user";
import { useAgentStore } from "@/stores/agent";
import Sidebar from "./components/Sidebar.vue";
import Navbar from "./components/Navbar.vue";
import AgentLauncher from "@/components/Agent/AgentLauncher.vue";
import AgentPanel from "@/components/Agent/AgentPanel.vue";

const appStore = useAppStore();
const userStore = useUserStore();
const agentStore = useAgentStore();
const router = useRouter();

// 缓存的视图组件
const cachedViews = computed(() => {
  // 这里可以根据需要配置需要缓存的页面
  return ["Dashboard", "DataCollection", "AiGeneration", "SeoOptimize", "SeoKeywords", "SeoAnalyze"];
});

// 处理窗口大小变化
const handleResize = () => {
  const rect = document.body.getBoundingClientRect();
  const width = rect.width;

  if (width < 768) {
    appStore.toggleDevice("mobile");
    appStore.closeSidebar(true);
  } else if (width < 1024) {
    appStore.toggleDevice("tablet");
  } else {
    appStore.toggleDevice("desktop");
  }
};

// 检查用户状态
const checkUserStatus = async () => {
  if (userStore.isLoggedIn) {
    await userStore.checkUserStatus();
  }
};

// 更新 Agent 路由上下文
function updateAgentRouteContext() {
  const route = router.currentRoute.value;
  const path = route.path;
  const name = String(route.name || '');
  const meta = route.meta;

  // 根据路由确定模块
  let module = 'other';
  if (path.startsWith('/dashboard') || path === '/') {
    module = 'dashboard';
  } else if (path.includes('/creation') || path.includes('/workspace')) {
    module = 'creation';
  } else if (path.includes('/seo')) {
    module = 'seo';
  } else if (path.includes('/geo')) {
    module = 'geo';
  } else if (path.includes('/settings')) {
    module = 'settings';
  }

  agentStore.updateRouteContext({
    path,
    name,
    title: meta.title ? String(meta.title) : undefined,
    module,
  });
}

onMounted(() => {
  // 初始化应用
  appStore.initApp();

  // 检查用户状态
  checkUserStatus();

  // 监听窗口大小变化
  window.addEventListener("resize", handleResize);

  // 定期检查用户状态（每5分钟）
  const statusCheckInterval = setInterval(checkUserStatus, 5 * 60 * 1000);

  // 路由变化时更新 Agent 上下文
  router.afterEach(() => {
    updateAgentRouteContext();
  });

  // 初始更新路由上下文
  updateAgentRouteContext();

  // 清理定时器
  onUnmounted(() => {
    clearInterval(statusCheckInterval);
  });
});

onUnmounted(() => {
  window.removeEventListener("resize", handleResize);
});
</script>

<style lang="scss" scoped>
.app-layout {
  --app-navbar-height: 60px;
  position: relative;
  height: 100vh;
  width: 100%;
  display: flex;

  &.mobile {
    .sidebar-container {
      position: fixed;
      top: 0;
      left: 0;
      z-index: 1001;
      height: 100vh;
      transition: transform 0.28s;

      &.hide-sidebar {
        transform: translate3d(-240px, 0, 0);
      }
    }

    .main-container {
      margin-left: 0;
      width: 100%;
    }
  }
}

.sidebar-container {
  width: var(--sidebar-width, 240px);
  height: 100vh;
  position: fixed;
  top: 0;
  left: 0;
  z-index: 1001;
  overflow: hidden;
  transition: width 0.28s, transform 0.28s;

  &.hide-sidebar {
    width: 64px;

    .logo-text,
    .nav-text,
    .nav-section-title {
      opacity: 0;
      width: 0;
      overflow: hidden;
    }
  }

  &.without-animation {
    transition: none;
  }

  // 平板：折叠为 64px 图标模式
  @media (max-width: 1024px) {
    width: 64px;

    .logo-text,
    .nav-text,
    .nav-section-title {
      opacity: 0;
      width: 0;
      overflow: hidden;
    }
  }

  // 移动：抽屉模式
  @media (max-width: 768px) {
    width: 240px;
    transform: translate3d(-240px, 0, 0);

    .logo-text,
    .nav-text,
    .nav-section-title {
      opacity: 1;
      width: auto;
      overflow: visible;
    }

    &.open {
      transform: translate3d(0, 0, 0);
    }
  }
}

.main-container {
  min-height: 100vh;
  margin-left: var(--sidebar-width, 240px);
  position: relative;
  flex: 1;
  display: flex;
  flex-direction: column;
  transition: margin-left 0.28s;
  width: calc(100% - var(--sidebar-width, 240px));
  max-width: 100%;
  overflow: hidden;

  // 侧栏收缩时调整
  &.sidebar-collapsed {
    margin-left: 64px;
    width: calc(100% - 64px);
  }

  @media (max-width: 1024px) {
    margin-left: 64px;
    width: calc(100% - 64px);
  }

  @media (max-width: 768px) {
    margin-left: 0;
    width: 100%;
  }
}

/* A-G4 / B-G6 / A-M3：顶栏高度必须单一来源。
   历史缺陷：.navbar-container 写死 50px，而 Navbar.vue 内 .navbar 写死 60px，
   两者相差 10px ⇒ 顶栏标题行盒被父容器裁掉一半，且 .app-main 的
   min-height 基准（100vh - 50px）与实际顶栏高度不符，滚动时内容与顶栏错位叠印。
   改为共享变量 --app-navbar-height，Navbar 自身用 height:100% 填满容器。 */
.navbar-container {
  height: var(--app-navbar-height, 60px);
  flex: 0 0 auto;
  position: relative;
  background: var(--theme-bg-secondary);
  box-shadow: 0 1px 2px rgba(0, 21, 41, 0.04);
  border-bottom: 1px solid var(--theme-border-primary);
  z-index: 998; /* 降低z-index，避免遮挡页面内容 */
  transition: all 0.3s ease;
}

.navbar-drag-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 150px; /* 留出右侧空间给窗口控制按钮，避免遮挡 */
  height: 60px;
  width: calc(100vw - 150px);
  z-index: 997; /* 降低z-index，确保低于右侧控制按钮 */
  -webkit-app-region: drag;
  background: rgba(64, 158, 255, 0); /* 开发调试时可以设为0.2查看区域 */
  transition: all 0.2s;
  pointer-events: auto; /* 必须是auto才能拖拽，但要在右侧留白 */
  cursor: move;

  &:hover {
    background: rgba(64, 158, 255, 0.05);
  }
}

.app-main {
  flex: 1;
  /* Shell only: background + scroll. Business vertical padding lives in .page-track. */
  padding: 0;
  background: var(--surface-page, var(--page-bg-light, #f7f8fa));
  background-color: var(--surface-page, var(--page-bg-light, #f7f8fa));
  overflow-y: auto;
  overflow-x: hidden;
  height: auto;
  /* A-M3 / B-G6：与顶栏高度同源，避免滚动时内容与顶栏错位叠印 */
  min-height: calc(100vh - var(--app-navbar-height, 60px));
  width: 100%;
  max-width: 100%;
  box-sizing: border-box;
  transition: background-color 0.3s ease, color 0.3s ease;

  &::-webkit-scrollbar {
    width: 6px;
    height: 6px;
  }

  &::-webkit-scrollbar-track {
    background: var(--theme-bg-secondary);
    border-radius: 3px;
  }

  &::-webkit-scrollbar-thumb {
    background: var(--theme-border-primary);
    border-radius: 3px;

    &:hover {
      background: var(--theme-text-tertiary);
    }
  }
}

.drawer-bg {
  background: #000;
  opacity: 0.3;
  width: 100%;
  top: 0;
  height: 100%;
  position: absolute;
  z-index: 999;
}

.global-loading {
  position: fixed;
  inset: 0;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background: rgba(15, 23, 42, 0.42);
  color: #fff;
  pointer-events: auto;
}

.global-loading-spinner {
  width: 42px;
  height: 42px;
  border: 4px solid rgba(255, 255, 255, 0.35);
  border-top-color: #fff;
  border-radius: 50%;
  animation: global-loading-spin 0.8s linear infinite;
}

.global-loading-text {
  font-size: 14px;
  line-height: 20px;
}

@keyframes global-loading-spin {
  to { transform: rotate(360deg); }
}

// 页面切换动画
.fade-transform-enter-active,
.fade-transform-leave-active {
  transition: all 0.3s;
}

.fade-transform-enter-from {
  opacity: 0;
  transform: translateX(30px);
}

.fade-transform-leave-to {
  opacity: 0;
  transform: translateX(-30px);
}

// 响应式设计
@media (max-width: 768px) {
  .app-main {
    padding: 0;
  }
}

@media (max-width: 480px) {
  .app-main {
    padding: 0;
  }
}

/* A-G4：响应式顶栏高度也只改这一个变量，Navbar 内部不再各自写死 */
@media (max-width: 768px) {
  .app-layout {
    --app-navbar-height: 56px;
  }
}

@media (max-width: 480px) {
  .app-layout {
    --app-navbar-height: 52px;
  }
}

// 暗色主题

.dark {
  .navbar-container {
    background: var(--theme-bg-secondary);
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2);
    border-bottom-color: var(--theme-border-primary);
  }

  .navbar-drag-overlay {
    background: color-mix(in srgb, var(--action-primary) 25%, transparent);

    &:hover {
      background: color-mix(in srgb, var(--action-primary) 45%, transparent);
      box-shadow: inset 0 0 10px color-mix(in srgb, var(--action-primary) 60%, transparent);
    }
  }

  .app-main {
    background: var(--surface-page, var(--page-bg-dark, #0f1420));
    background-color: var(--surface-page, var(--page-bg-dark, #0f1420));
    color: var(--theme-text-primary);
  }

  .drawer-bg {
    background: #000;
    opacity: 0.5;
  }
}
</style>
