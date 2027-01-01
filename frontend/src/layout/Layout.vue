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
      :class="{
        'sidebar-collapsed': !appStore.sidebar.opened && !appStore.isMobile,
      }"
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
          <!--
            A-G1：整页淡入只在「首次加载」播一次。之后 pageTransitionName 置空，
            路由切换不再有任何整页 opacity 过渡（原来每次切页都 0.3s 淡入 + out-in
            叠加，加上页眉/卡片入场动画接近 1 秒，首帧整页发白）。

            N5：路由切换后不得残留上一页内容。
            两个根因都在这里：
            1) keep-alive 的 include 原来是**硬编码名字数组**（Dashboard / DataCollection / …），
               而仓库里的视图全是 index.vue、没有任何 SFC 声明 name ⇒ 名单与实际组件名对不上，
               缓存边界退化成未定义行为，同一路由序列下时好时坏（「偶发」「第二下恢复」）。
               现改为只认路由 meta.keepAlive 显式声明（见 utils/view-cache.ts），
               未声明的页面一律不进缓存，每次进入都是新实例。
            2) mode="out-in" 没有时长上限：出栈动画一旦丢 transitionend，
               新页面会被一直挡在门外（URL 已变、屏幕仍是上一页）。
               现给 transition 一个显式 :duration 上限。
          -->
          <transition
            :name="pageTransitionName"
            mode="out-in"
            :duration="VIEW_TRANSITION_MAX_MS"
          >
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
    <div
      v-if="appStore.globalLoading"
      class="global-loading"
      role="status"
      aria-live="polite"
    >
      <div class="global-loading-spinner" aria-hidden="true"></div>
      <span class="global-loading-text">加载中...</span>
    </div>

    <!-- Agent 智能助手 -->
    <AgentLauncher />
    <AgentPanel />
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from "vue";
import { useExperience } from "@/composables/useExperience";
import { useRouter } from "vue-router";
import { useAppStore } from "@/stores/app";
import { useUserStore } from "@/stores/user";
import { useAgentStore } from "@/stores/agent";
// A-G1：一次性「首次加载」开关（见 utils/page-intro.ts 的取舍说明）
import { isFirstPageLoad, markPageIntroPlayed } from "@/utils/page-intro";
import { resolveCachedViews, VIEW_TRANSITION_MAX_MS } from "@/utils/view-cache";
import Sidebar from "./components/Sidebar.vue";
import Navbar from "./components/Navbar.vue";
import AgentLauncher from "@/components/Agent/AgentLauncher.vue";
import AgentPanel from "@/components/Agent/AgentPanel.vue";

const appStore = useAppStore();
const userStore = useUserStore();
const agentStore = useAgentStore();
const router = useRouter();
useExperience();

/**
 * N5：缓存名单**只**由路由表显式声明派生（meta.keepAlive）。
 *
 * 不再维护一份与真实组件名对不上的硬编码名单：仓库里的视图都是 index.vue、
 * 没有 SFC name，硬编码名单永远命中不了，缓存边界因此变成「有时缓存有时不缓存」，
 * 表现为侧栏切换时偶发残留上一页内容。派生名单为空 ⇒ 一个页面都不缓存 ⇒ 不可能残留。
 */
const cachedViews = computed(() => resolveCachedViews(router.options.routes));

/* ============================================================================
   A-G1：整页淡入只在「首次加载」播一次
   ----------------------------------------------------------------------------
   走查复验：每次进入/切换页面，整页文字都淡入发白约 1 秒。
   实现：首次加载仍用 `fade-transform`（保留品牌入场感），入场动画播完
   （0.3s 过渡 + 页眉/卡片动画最长 0.65s）后在 <html> 打 `page-intro-played`，
   CSS 以 `html:not(.page-intro-played)` 为前缀承载所有整页入场动画
   ⇒ 之后所有路由切换不再有任何整页淡入，且刷新页面会重新算「首次加载」。
   ⛔ 不是全局关动画：动画样式仍在，只是不再对「非首次加载」生效。
   ============================================================================ */
const INTRO_TOTAL_MS = 650;
const pageTransitionName = ref(isFirstPageLoad() ? "fade-transform" : "");
let introTimer;

function finishPageIntro() {
  document.documentElement.classList.add("page-intro-played");
  markPageIntroPlayed();
  // 首次过渡已结束，把过渡名置空 ⇒ 后续路由切换无整页淡入
  pageTransitionName.value = "";
}

onMounted(() => {
  if (pageTransitionName.value) {
    introTimer = setTimeout(finishPageIntro, INTRO_TOTAL_MS);
  } else {
    // 非首次加载（同一次页面生命周期内的第二次 Layout 挂载）：立刻标记，跳过入场
    finishPageIntro();
  }
});

onUnmounted(() => {
  if (introTimer) clearTimeout(introTimer);
});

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
  const name = String(route.name || "");
  const meta = route.meta;

  // 根据路由确定模块
  let module = "other";
  if (path.startsWith("/dashboard") || path === "/") {
    module = "dashboard";
  } else if (path.includes("/creation") || path.includes("/workspace")) {
    module = "creation";
  } else if (path.includes("/seo")) {
    module = "seo";
  } else if (path.includes("/geo")) {
    module = "geo";
  } else if (path.includes("/settings")) {
    module = "settings";
  }

  agentStore.updateRouteContext({
    path,
    name,
    title: meta.title ? String(meta.title) : undefined,
    module,
  });
}

onMounted(() => {
  // 检查用户状态
  checkUserStatus();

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
  transition:
    width 0.28s,
    transform 0.28s;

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
  /* FIX-R4：底部安全区。固定浮层（Agent 浮球，右下 56×56 + 24px 底距）不得覆盖
     页面内容，因此外壳统一在底部预留 --app-content-bottom-gutter（= 56+24+8 = 88px）：
     - 满高页面（如 /geo/chat 的 height:100% 聊天壳）⇒ 内容盒缩短，输入区自动上移出浮球带；
     - 滚动页面 ⇒ 滚到底时最后一行内容不会被浮球永久压住。
     这是「浮层 vs 内容」的通用关系，不是某个页面的特例 margin。 */
  padding: 0 0 var(--app-content-bottom-gutter, 88px);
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
  transition:
    background-color 0.3s ease,
    color 0.3s ease;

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
  to {
    transform: rotate(360deg);
  }
}

/* 页面切换动画 —— A-G1：整页淡入只在首次加载时生效。
   过渡名由 Layout 在首次入场后置空（pageTransitionName），这里再用
   `html:not(.page-intro-played)` 兜一层：即便过渡名被误设回来，
   首次加载结束后也不会再出现整页 opacity 过渡。 */
html:not(.page-intro-played) .fade-transform-enter-active,
html:not(.page-intro-played) .fade-transform-leave-active {
  transition: all 0.3s;
}

html:not(.page-intro-played) .fade-transform-enter-from {
  opacity: 0;
  transform: translateX(30px);
}

html:not(.page-intro-played) .fade-transform-leave-to {
  opacity: 0;
  transform: translateX(-30px);
}

// 响应式设计
/* FIX-R4：小屏同样必须保留底部安全区 —— 浮球在任何视口都固定在右下 56×56，
   这里若把 padding 归零，移动端会重新出现「浮球压住底部主操作」的同类缺陷。 */
@media (max-width: 768px) {
  .app-main {
    padding: 0 0 var(--app-content-bottom-gutter, 88px);
  }
}

@media (max-width: 480px) {
  .app-main {
    padding: 0 0 var(--app-content-bottom-gutter, 88px);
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
      box-shadow: inset 0 0 10px
        color-mix(in srgb, var(--action-primary) 60%, transparent);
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

<style>
html[data-density="compact"] .app-main {
  --workspace-padding: 10px;
  --row-padding: 4px;
}
html[data-density="comfortable"] .app-main {
  --workspace-padding: 26px;
  --row-padding: 16px;
}
html:is([data-density="compact"], [data-density="comfortable"])
  .app-main
  .el-card__body {
  padding: var(--workspace-padding);
}
html:is([data-density="compact"], [data-density="comfortable"])
  .app-main
  .el-table
  .el-table__cell {
  padding-block: var(--row-padding);
}
html:is([data-density="compact"], [data-density="comfortable"])
  .app-main
  .el-form-item {
  margin-bottom: var(--workspace-padding);
}
</style>
