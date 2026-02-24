<template>
  <div class="overview-tab">
    <div class="main-content-area">
      <!-- 使用 PageHeader 组件 -->
      <PageHeader
        title="仪表盘"
        :subtitle="`欢迎回来！这里是您的数据概览和系统状态 · 最后更新: ${formatDate(new Date())}`"
        :icon="TrendCharts"
        :stats="headerStats"
        :compact="true"
        class="stagger-enter"
        style="--stagger-index: 0"
      />

      <!-- 美化的统计卡片 -->
      <StatsCards
        :stats="stats"
        :loading="loading"
        @navigate="handleNavigate"
        class="stagger-enter"
        style="--stagger-index: 1"
      />

      <!-- 数据图表区域 -->
      <ChartsSection
        :stats="stats"
        :trend-period="trendPeriod"
        @update:trend-period="trendPeriod = $event"
        class="stagger-enter"
        style="--stagger-index: 2"
      />

      <!-- 最近活动和系统状态 -->
      <RecentActivity
        :activities="recentActivities"
        :system-status="systemStatus"
        @refresh="refreshActivities"
        class="stagger-enter"
        style="--stagger-index: 3"
      />

      <!-- 成本监控面板 - 使用Suspense包裹异步组件 -->
      <Suspense>
        <template #default>
          <div class="stagger-enter" style="--stagger-index: 4">
            <CostMonitor :auto-refresh="true" :refresh-interval="60000" />
          </div>
        </template>
        <template #fallback>
          <el-skeleton :rows="5" animated />
        </template>
      </Suspense>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, defineAsyncComponent } from "vue";
import { useRouter } from "vue-router";
import { formatDate } from "@/utils";
import { useDashboardData } from "../composables/useDashboardData";
import StatsCards from "../components/StatsCards.vue";
import ChartsSection from "../components/ChartsSection.vue";
import RecentActivity from "../components/RecentActivity.vue";
import PageHeader from "@/components/PageHeader.vue";
import { TrendCharts, Refresh } from "@element-plus/icons-vue";

// Lazy load heavy components
const CostMonitor = defineAsyncComponent(
  () => import("@/components/CostMonitor.vue"),
);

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

// PageHeader 统计数据
const headerStats = computed(() => [
  {
    value: "刷新",
    label: "更新数据",
    icon: Refresh,
    type: "primary",
    clickable: true,
    loading: loading.value,
    onClick: loadStats,
  },
]);

const handleNavigate = (route) => {
  try {
    router.push(`/${route}`);
  } catch (error) {
    console.error("导航失败:", error);
  }
};
</script>

<style lang="scss" scoped>
.main-content-area {
  display: flex;
  flex-direction: column;
  gap: var(--section-gap, 8px);
  width: 100%;
}

/* 交错入场动画 */
.stagger-enter {
  opacity: 0;
  transform: translateY(20px);
  animation: slideInFade 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  /* 根据索引计算延迟 */
  animation-delay: calc(var(--stagger-index) * 0.1s);
}

@keyframes slideInFade {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
