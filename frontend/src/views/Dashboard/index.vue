<template>
  <div class="dashboard">
    <!-- 紧凑型页面标题 -->
    <div class="page-header page-header-compact">
      <!-- 背景装饰层 -->
      <div class="header-background">
        <div class="header-gradient"></div>
        <div class="header-pattern"></div>
      </div>

      <!-- 内容层 -->
      <div class="header-content header-content-compact">
        <div class="header-text header-text-compact">
          <h1 class="header-title header-title-compact">
            <el-icon class="title-icon title-icon-compact"
              ><TrendCharts
            /></el-icon>
            仪表盘
          </h1>
          <p class="header-subtitle header-subtitle-compact">
            欢迎回来！这里是您的数据概览和系统状态 · 最后更新:
            {{ formatDate(new Date()) }}
          </p>
        </div>
        <div class="header-stats header-stats-compact">
          <div
            class="stat-card stat-card-compact"
            role="button"
            tabindex="0"
            :aria-label="loading ? '正在刷新数据' : '刷新数据'"
            @click="loadStats"
          >
            <div class="stat-icon primary">
              <el-icon><Refresh :class="{ rotating: loading }" /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ loading ? "..." : "刷新" }}</div>
              <div class="stat-label">数据</div>
            </div>
          </div>
        </div>
      </div>
    </div>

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
    <div class="cost-monitoring-section">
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
</template>

<script setup>
/**
 * Dashboard - 仪表板主容器组件
 *
 * @component
 * @example
 * <Dashboard />
 */
import { ref, defineAsyncComponent } from "vue";
import { useRouter } from "vue-router";
import { formatDate } from "@/utils";
import { useDashboardData } from "./composables/useDashboardData";
import StatsCards from "./components/StatsCards.vue";
import ChartsSection from "./components/ChartsSection.vue";
import RecentActivity from "./components/RecentActivity.vue";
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
.dashboard {
  padding: 0;
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  background: linear-gradient(135deg, #f5f7fa 0%, #e8eef5 100%);
  min-height: 100vh;
  position: relative;

  /* 添加背景装饰 */
  &::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 400px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    opacity: 0.05;
    z-index: 0;
    pointer-events: none;
  }

  .dark & {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
    color: #e2e8f0;

    &::before {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      opacity: 0.08;
    }
  }

  * {
    box-sizing: border-box;
  }

  > * {
    position: relative;
    z-index: 1;
  }
}

/* 刷新按钮旋转动画 */
.rotating {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

/* 成本监控面板 */
.cost-monitoring-section {
  padding: 0 20px;
  margin-bottom: 32px;
}

// 响应式设计
@media (max-width: 768px) {
  .cost-monitoring-section {
    padding: 0 16px;
  }
}

@media (max-width: 480px) {
  .cost-monitoring-section {
    padding: 0 12px;
  }
}
</style>
