<template>
  <div class="dashboard page-background">
    <!-- 统一容器包装 - Requirements 6.1, 3.3 -->
    <div class="dashboard-container">
      <div class="main-content-area">
        <!-- 使用 PageHeader 组件 - Requirements 3.3 -->
        <PageHeader
          title="仪表盘"
          :subtitle="`欢迎回来！这里是您的数据概览和系统状态 · 最后更新: ${formatDate(new Date())}`"
          :icon="TrendCharts"
          :stats="headerStats"
          :compact="true"
        />

        <!-- 美化的统计卡片 -->
        <StatsCards :stats="stats" :loading="loading" @navigate="handleNavigate" />

        <!-- 数据图表区域 -->
        <ChartsSection
          :stats="stats"
          :trend-period="trendPeriod"
          @update:trend-period="trendPeriod = $event"
        />

        <!-- 最近活动和系统状态 -->
        <RecentActivity
          :activities="recentActivities"
          :system-status="systemStatus"
          @refresh="refreshActivities"
        />

        <!-- 成本监控面板 - 使用Suspense包裹异步组件 -->
        <Suspense>
          <template #default>
            <CostMonitor :auto-refresh="true" :refresh-interval="60000" />
          </template>
          <template #fallback>
            <el-skeleton :rows="5" animated />
          </template>
        </Suspense>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * Dashboard - 仪表板主容器组件
 *
 * @component
 * @example
 * <Dashboard />
 */
import { ref, computed, defineAsyncComponent } from "vue";
import { useRouter } from "vue-router";
import { formatDate } from "@/utils";
import { useDashboardData } from "./composables/useDashboardData";
import StatsCards from "./components/StatsCards.vue";
import ChartsSection from "./components/ChartsSection.vue";
import RecentActivity from "./components/RecentActivity.vue";
import PageHeader from "@/components/PageHeader.vue";
// Lazy load heavy components
const CostMonitor = defineAsyncComponent(
  () => import("@/components/CostMonitor.vue"),
);
import { TrendCharts, Refresh } from "@element-plus/icons-vue";

const router = useRouter();

// 使用Dashboard数据composable
const {
  stats,
  systemStatus,
  recentActivities,
  loading,
  loadStats,
  refreshActivities,
} = useDashboardData();

// 趋势周期
const trendPeriod = ref("7d");

// PageHeader 统计数据 - Requirements 3.3
const headerStats = computed(() => [
  {
    value: '刷新',
    label: '更新数据',
    icon: Refresh,
    type: 'primary',
    clickable: true,
    loading: loading.value,
    onClick: loadStats
  }
]);



/**
 * 处理导航
 * @param {string} route - 路由路径
 */
const handleNavigate = (route) => {
  console.log(`导航到: ${route}`);
  try {
    router.push(`/${route}`);
    console.log(`导航到${route}页面成功`);
  } catch (error) {
    console.error("导航失败:", error);
  }
};
</script>

<style lang="scss" scoped>
/**
 * Dashboard Page Styles
 * 使用统一页面布局系统 - Requirements 1.3, 6.1
 * 
 * 布局结构:
 * .dashboard.page-background
 * └── .dashboard-container (统一容器)
 *     └── .main-content-area (flex + gap 布局)
 *         ├── PageHeader
 *         ├── StatsCards
 *         ├── ChartsSection
 *         ├── RecentActivity
 *         └── CostMonitor
 */

.dashboard {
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

/* 主内容区域 - 使用统一间距 */
.main-content-area {
  display: flex;
  flex-direction: column;
  gap: var(--section-gap, 8px); /* 统一使用 section-gap 变量，减少间距 */
  width: 100%;
}

/* 统一容器样式 - Requirements 1.1, 1.2, 6.1 */
/* 容器样式由 unified-page-layout.css 提供 */
/* .dashboard-container 和 .main-content-area 使用统一的 CSS 变量 */

/* 深色主题文字颜色 */
.dark .dashboard {
  color: #e2e8f0;
}
</style>
