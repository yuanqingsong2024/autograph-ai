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

      <!-- 最近活动和系统状态。
           :loading 绑 !loaded（而非裸 loading）：loaded 只在某次快照成功返回后才为 true，
           ⇒ 首帧/加载中/探针失败三种情况都先落骨架屏，成功后落真实读数。
           ⚠️ 探针「失败」也走骨架而非「未知」故障态是**接受的取舍**：
           单例加载失败即停（不自动重试），下次进入或点「刷新」重拉；若要区分失败态，
           需给 useDashboardData 增设独立的 healthFailed 状态位（本次不动判定口径）。 -->
      <RecentActivity
        :activities="recentActivities"
        :system-health="systemHealth"
        :loading="!loaded"
        :refreshing="activitiesRefreshing"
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
  // loaded：某次快照成功返回后才为 true。模板用它驱动底部加载态（:loading="!loaded"）：
  // 首帧/加载中/探针失败 都先落骨架屏，成功后才落真实读数。
  loaded,
  // 周期也要解出：模板 :trend-period="trendPeriod" 绑定的是它，
  // 漏解会让 prop 恒为 undefined → ChartsSection 落默认 "7d"，周期标签与数据窗口脱钩
  trendPeriod,
  setPeriod,
  refreshActivities,
  activitiesRefreshing,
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

/* 交错入场动画
   A-G1：原 0.6s + 0.1s×index 延迟会让整页文字在 ~1s 内"发白淡入"。
   现在入场动画只在**首次加载**时播（Layout 入场结束后在 <html> 打
   `page-intro-played`）；非首次加载时元素直接是完全可见的静态态。
   ⛔ 关键：无入场时的 `opacity` 必须是 1，否则动画被关掉后卡片会永久透明。 */
.stagger-enter {
  opacity: 1;
}

html:not(.page-intro-played) .stagger-enter {
  opacity: 0;
  transform: translateY(12px);
  animation: slideInFade 0.25s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  /* 根据索引计算延迟 */
  animation-delay: calc(var(--stagger-index) * 0.04s);
}

@keyframes slideInFade {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
