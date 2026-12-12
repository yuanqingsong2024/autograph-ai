<template>
  <div id="app">
    <!--
      C-M3：首屏骨架。
      Layout 与页面都是异步 chunk，导航确认前 #app 里是空的（纯空白）。
      在「导航待定 && 尚未渲染过真实页面」时先渲染骨架，让首屏是「骨架 → 内容」。
      一旦真实页面渲染过（firstRouteRendered=true），后续切页不再出骨架，
      避免每次切页都闪一下——那时页面内的局部加载态已经足够。
    -->
    <AppBootSkeleton v-if="showBootSkeleton" />
    <router-view v-show="!showBootSkeleton" />
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("App");
import { computed, onMounted } from "vue";
import { useAppStore } from "@/stores/app";
import { useUserStore } from "@/stores/user";
import AppBootSkeleton from "@/components/AppBootSkeleton.vue";
import { routePending, routeFirstRendered, shouldShowBootSkeleton } from "@/utils/route-pending";

const showBootSkeleton = computed(() =>
  shouldShowBootSkeleton(routePending.value, routeFirstRendered.value),
);

const appStore = useAppStore();
const userStore = useUserStore();

onMounted(() => {
  // 初始化应用
  appStore.initApp();

  // 检查用户状态
  userStore.checkUserStatus();
});

log.debug("App.vue loaded - store initialized");
</script>

<style>
#app {
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background-color: var(--theme-bg-primary);
  color: var(--theme-text-primary);
  transition:
    background-color 0.3s ease,
    color 0.3s ease;
}

/* 全局滚动条样式 - 主题适配 */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: var(--theme-bg-secondary);
  border-radius: 4px;
}

::-webkit-scrollbar-thumb {
  background: var(--theme-border-primary);
  border-radius: 4px;
  transition: background 0.3s;
}

::-webkit-scrollbar-thumb:hover {
  background: var(--theme-text-tertiary);
}

/* 全局动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.slide-fade-enter-active {
  transition: all 0.3s ease-out;
}

.slide-fade-leave-active {
  transition: all 0.3s cubic-bezier(1, 0.5, 0.8, 1);
}

.slide-fade-enter-from,
.slide-fade-leave-to {
  transform: translateX(20px);
  opacity: 0;
}

/* 响应式断点 */
@media (max-width: 768px) {
  #app {
    font-size: 14px;
  }
}

@media (max-width: 480px) {
  #app {
    font-size: 12px;
  }
}
</style>
