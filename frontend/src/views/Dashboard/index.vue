<template>
  <div class="dashboard page-background">
    <div class="dashboard-container">
      <div class="main-content-area">
        <PageHeader
          title="仪表盘"
          :subtitle="`欢迎回来！深入分析系统运行状态和数据流 · ${formatDate(currentTime)}`"
          :icon="TrendCharts"
          :stats="headerStats"
          :compact="true"
        />

        <el-tabs v-model="activeTab" class="dashboard-tabs">
          <el-tab-pane label="概览" name="overview">
            <transition name="fade-slide" mode="out-in">
              <OverviewTab v-if="activeTab === 'overview'" />
            </transition>
          </el-tab-pane>
          <el-tab-pane label="深入分析" name="analytics">
            <transition name="fade-slide" mode="out-in">
              <AnalyticsTab
                v-if="activeTab === 'analytics'"
                :active="activeTab === 'analytics'"
              />
            </transition>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from "vue";
import OverviewTab from "./components/OverviewTab.vue";
import AnalyticsTab from "./components/AnalyticsTab.vue";
import PageHeader from "@/components/PageHeader.vue";
import { TrendCharts, Sunny, Connection, Timer } from "@element-plus/icons-vue";
import { formatDate } from "@/utils";
import { useRipple } from "@/composables/useRipple";

const activeTab = ref("overview");
const currentTime = ref(new Date());

let timer = null;
onMounted(() => {
  timer = setInterval(() => {
    currentTime.value = new Date();
  }, 60000); // 每分钟更新一次

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll('.dashboard .el-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
});
onUnmounted(() => {
  if (timer) clearInterval(timer);
});

// 仪表盘全局头部统计
const headerStats = computed(() => [
  {
    value: "运行中",
    label: "系统状态",
    icon: Sunny,
    type: "success",
  },
  {
    value: "100%",
    label: "服务连通性",
    icon: Connection,
    type: "primary",
  },
  {
    value: "实时",
    label: "数据更新",
    icon: Timer,
    type: "info",
  },
]);
</script>

<style lang="scss" scoped>
.dashboard {
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  min-height: 100vh;
  position: relative;
}

.dashboard-container {
  width: 100%;
  max-width: var(--page-container-max-width, none);
  padding: var(--page-top-spacing, 12px) var(--page-side-spacing, 12px);
  box-sizing: border-box;
}

.main-content-area {
  display: flex;
  flex-direction: column;
  gap: var(--section-gap, 16px);
  width: 100%;
}

/* 调整 Tabs 样式以匹配整体风格 */
.dashboard-tabs {
  width: 100%;
}

:deep(.el-tabs__nav-wrap::after) {
  height: 1px;
  background-color: var(--el-border-color-light);
}

:deep(.el-tabs__item) {
  font-size: 16px;
  height: 50px;
  line-height: 50px;
  color: var(--el-text-color-regular);
  transition: all 0.3s ease;

  &.is-active {
    color: var(--el-color-primary);
    font-weight: 600;
  }

  &:hover {
    color: var(--el-color-primary);
  }
}

:deep(.el-tabs__content) {
  padding-top: 0px;
  overflow: visible; /* 允许子元素溢出（如下拉菜单） */
}

/* Tab切换动画 */
.fade-slide-enter-active,
.fade-slide-leave-active {
  transition:
    opacity 0.3s ease,
    transform 0.3s ease;
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateX(10px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateX(-10px);
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
