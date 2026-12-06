<template>
  <div class="api-config-page">
    <!-- 页面头部 -->
    <PageHeader
      :configured-count="configuredCount"
      :total-count="services.length"
      :enabled-count="enabledCrawlersCount"
      :crawler-count="integratedCrawlersCount"
    />

    <!-- 标签页导航 -->
    <TabHeader
      v-model="activeTab"
      :configured-count="configuredCount"
      :total-count="services.length"
      :enabled-count="enabledCrawlersCount"
      :crawler-count="integratedCrawlersCount"
    >
      <!-- API服务内容 -->
      <template #services>
        <div class="services-grid">
          <ServiceCard
            v-for="service in services"
            :key="service.id"
            :service="service"
            :is-expanded="expandedServices[service.id]"
            :testing="testing[service.id]"
            @toggle="toggleExpand(service.id)"
            @test="testConnection(service.id)"
            @edit="expandService(service.id)"
          >
            <ConfigForm
              v-model="configs[service.id]"
              :service="service"
              :testing="testing[service.id]"
              :saving="saving"
              @test="testConnection(service.id)"
              @save="saveConfig(service.id)"
            />
          </ServiceCard>
        </div>
      </template>

      <!-- 免费爬虫内容 -->
      <template #crawlers>
        <CrawlerSection
          :testing-all="testingAllCrawlers"
          @test-all="testAllCrawlers"
        >
          <CrawlerTable
            :crawlers="crawlerPlatforms"
            :show-batch-actions="true"
            @toggle="toggleCrawler"
            @test="testCrawler"
            @config="showCrawlerConfig"
            @batch-enable="handleBatchEnable"
            @batch-disable="handleBatchDisable"
            @batch-test="handleBatchTest"
          />
        </CrawlerSection>
      </template>

      <!-- 使用说明内容 -->
      <template #guide>
        <GuidePanel />
      </template>
    </TabHeader>

    <!-- 爬虫配置对话框 -->
    <CrawlerConfigDialog
      v-model="crawlerConfigDialog.visible"
      :platform-id="crawlerConfigDialog.platformId"
      :platform-name="crawlerConfigDialog.platformName"
      :config="crawlerConfigDialog.config"
      @save="saveCrawlerConfig"
    />

    <!-- 测试结果对话框 -->
    <TestResultDialog
      v-model="testResultDialog.visible"
      :platform-name="testResultDialog.platformName"
      :loading="testResultDialog.loading"
      :success="testResultDialog.success"
      :response-time="testResultDialog.responseTime"
      :items-count="testResultDialog.itemsCount"
      :items="testResultDialog.items"
      :is-fallback="testResultDialog.isFallback"
      :fallback-reason="testResultDialog.fallbackReason"
      :data-source="testResultDialog.dataSource"
      :fetched-at="testResultDialog.fetchedAt"
      :error="testResultDialog.error"
    />
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("APIConfigNew");
import {
  ref,
  onMounted,
  onActivated,
  onBeforeUnmount,
  onDeactivated,
  watch,
} from "vue";

// 子组件
import CrawlerTable from "@/components/CrawlerTable.vue";
import PageHeader from "./components/PageHeader.vue";
import TabHeader from "./components/TabHeader.vue";
import ServiceCard from "./components/ServiceCard.vue";
import ConfigForm from "./components/ConfigForm.vue";
import CrawlerSection from "./components/CrawlerSection.vue";
import GuidePanel from "./components/GuidePanel.vue";
import CrawlerConfigDialog from "./components/CrawlerConfigDialog.vue";
import TestResultDialog from "./components/TestResultDialog.vue";

// 性能工具
import {
  SmartRefreshManager,
  DataCacheManager,
  RequestQueueManager,
  PerformanceMonitor,
} from "@/utils/api-config-performance";

// Composables
import { useServiceConfig } from "./composables/useServiceConfig";
import { useCrawlerConfig } from "./composables/useCrawlerConfig";

const activeTab = ref("services");

// 性能工具实例
const performanceMonitor = new PerformanceMonitor();
const dataCacheManager = new DataCacheManager({ ttl: 5000 });
const requestQueue = new RequestQueueManager({ maxConcurrent: 3 });
let smartRefreshManager = null;

// 使用 Composables
const {
  services,
  configs,
  expandedServices,
  testing,
  saving,
  configuredCount,
  toggleExpand,
  expandService,
  loadConfigs,
  testConnection,
  saveConfig,
} = useServiceConfig();

const {
  crawlerPlatforms,
  testingCrawlers,
  testingAllCrawlers,
  enabledCrawlersCount,
  integratedCrawlersCount,
  crawlerConfigDialog,
  testResultDialog,
  loadCrawlerStats,
  toggleCrawler,
  testCrawler,
  testAllCrawlers,
  showCrawlerConfig,
  saveCrawlerConfig,
  handleBatchEnable,
  handleBatchDisable,
  handleBatchTest,
} = useCrawlerConfig(requestQueue, dataCacheManager);

// ==================== 自动刷新管理 ====================

function startStatsAutoRefresh() {
  if (smartRefreshManager) smartRefreshManager.destroy();
  smartRefreshManager = new SmartRefreshManager({
    normalInterval: 30000,
    slowInterval: 60000,
    fastInterval: 15000,
    callback: () => {
      if (activeTab.value === "crawlers") loadCrawlerStats();
    },
  });
  smartRefreshManager.start();
}

function stopStatsAutoRefresh() {
  if (smartRefreshManager) {
    smartRefreshManager.destroy();
    smartRefreshManager = null;
  }
}

// ==================== 监听和生命周期 ====================

watch(activeTab, (newTab) => {
  if (newTab === "crawlers") loadCrawlerStats(true);
});

/**
 * 滚动到指定配置区域
 * @param {string} section - 区域标识 (juhe, jina, crawler)
 */
function scrollToSection(section) {
  // 根据 section 切换到对应的 tab 并展开对应的服务卡片
  if (section === "crawler" || section === "crawlers") {
    activeTab.value = "crawlers";
  } else if (["juhe", "jina", "dify"].includes(section)) {
    activeTab.value = "services";
    // 展开对应的服务卡片
    setTimeout(() => {
      expandService(section);
      // 滚动到对应的服务卡片
      const serviceCard = document.querySelector(
        `[data-service-id="${section}"]`,
      );
      if (serviceCard) {
        serviceCard.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }, 100);
  }
}

defineExpose({
  loadConfigs,
  loadCrawlerStats,
  performanceMonitor,
  scrollToSection,
});

onMounted(async () => {
  try {
    await loadConfigs();
  } catch (e) {
    log.error("加载配置失败:", e);
  }
  try {
    await loadCrawlerStats();
  } catch (e) {
    log.error("加载爬虫统计失败:", e);
  }
  startStatsAutoRefresh();
  setInterval(() => dataCacheManager.clearExpired(), 60000);
});

onActivated(() => {
  if (activeTab.value === "services") loadConfigs();
  else if (activeTab.value === "crawlers") loadCrawlerStats(true);
  startStatsAutoRefresh();
});

onBeforeUnmount(() => {
  stopStatsAutoRefresh();
  dataCacheManager.clear();
  requestQueue.clear();
  performanceMonitor.clear();
});

onDeactivated(() => {
  stopStatsAutoRefresh();
});
</script>

<style scoped>
.api-config-page {
  padding: 0;
  max-width: 100%;
  margin: 0;
  min-height: 100%;
}

/* 服务网格布局 - 使用 CSS Grid 实现独立卡片高度 */
/* Requirements: 1.1, 1.2, 1.3, 1.4 - 每个卡片独立展开/折叠，不影响其他卡片高度 */
.services-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
  align-items: start; /* 卡片顶部对齐，高度独立 - 关键属性 */
}

/* 大屏幕（>1200px）三列布局 */
@media (min-width: 1200px) {
  .services-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

/* 中等屏幕（768px - 1200px）两列布局 */
@media (min-width: 768px) and (max-width: 1199px) {
  .services-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
  }
}

/* 小屏幕（<768px）单列布局 */
@media (max-width: 767px) {
  .services-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}

/* 布局过渡动画 - 需求 8.4 */
.api-config-page {
  transition: padding 0.3s ease;
}

/* 减少动画偏好支持 */
@media (prefers-reduced-motion: reduce) {
  .services-grid,
  .api-config-page {
    transition: none !important;
  }
}
</style>
