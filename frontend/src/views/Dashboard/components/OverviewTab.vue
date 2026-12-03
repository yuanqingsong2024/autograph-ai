<template>
  <div class="overview-tab">
    <div class="main-content-area">
      <!-- 建议下一步行动 -->
      <NextActionsPanel class="stagger-enter" style="--stagger-index: 1" />

      <!-- 美化的统计卡片（传入 systemHealth：顶部「系统状态」与底部同源判定） -->
      <StatsCards
        :stats="stats"
        :loading="loading"
        :system-health="systemHealth"
        class="stagger-enter"
        style="--stagger-index: 2"
        @navigate="handleNavigate"
      />

      <!-- 数据图表区域（趋势 / 平台分布：与概览卡片同一份快照） -->
      <ChartsSection
        :stats="stats"
        :trend="trend"
        :platform-distribution="platformDistribution"
        :trend-period="trendPeriod"
        class="stagger-enter"
        style="--stagger-index: 3"
        @update:trend-period="handlePeriodChange"
      />

      <!-- 最近活动和系统状态 -->
      <RecentActivity
        :activities="recentActivities"
        :system-health="systemHealth"
        class="stagger-enter"
        style="--stagger-index: 4"
        @refresh="refreshActivities"
      />

      <!-- 成本监控面板 - 使用Suspense包裹异步组件 -->
      <Suspense>
        <template #default>
          <div class="stagger-enter" style="--stagger-index: 5">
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
import { createLogger } from "@/utils/logger";
const log = createLogger("OverviewTab");
import { useRouter } from "vue-router";
import NextActionsPanel from "@/components/NextActionsPanel.vue";
import { defineLazyComponent } from "@/utils/lazy-view";
import { useDashboardData } from "../composables/useDashboardData";
import StatsCards from "../components/StatsCards.vue";
import ChartsSection from "../components/ChartsSection.vue";
import RecentActivity from "../components/RecentActivity.vue";
import { Refresh } from "@element-plus/icons-vue";

// 重量级组件懒加载：走统一重试封装（瞬时 chunk 失败自动重试，全失败降级为区块占位，
// 不会把整个 Dashboard 拖成空白页）
// ⚠️ 模板内联必须用 defineLazyComponent（返回真正的异步组件）；
// 若误用 defineLazyView（返回异步 loader 函数），会把 Promise 渲染成 `[object Promise]`。
const CostMonitor = defineLazyComponent(
  () => import("@/components/CostMonitor.vue"),
  {
    variant: "inline",
    failureTitle: "成本监控模块加载失败",
  },
);

const router = useRouter();

// 使用Dashboard数据composable（模块级单例：概览 / 深入分析 / 图表共用同一份快照）
const {
  stats,
  systemHealth,
  recentActivities,
  trend,
  platformDistribution,
  loading,
  // 周期也要解出：模板 :trend-period="trendPeriod" 绑定的是它，
  // 漏解会让 prop 恒为 undefined → ChartsSection 落默认 "7d"，周期标签与数据窗口脱钩
  trendPeriod,
  setPeriod,
  refreshActivities,
} = useDashboardData();

// PageHeader 统计数据已移到外部

const handleNavigate = (route) => {
  try {
    router.push(`/${route}`);
  } catch (error) {
    log.error("导航失败:", error);
  }
};

// 周期切换：走 composable 的唯一周期源，保证与「深入分析」页签一致
const handlePeriodChange = (period) => {
  setPeriod(period);
};
</script>

<style lang="scss" scoped>
.main-content-area {
  display: flex;
  flex-direction: column;
  gap: var(--section-gap, 8px);
  width: 100%;
  padding: 0;
  margin: 0;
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
