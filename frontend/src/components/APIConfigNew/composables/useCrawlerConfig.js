import { ref, reactive, computed } from "vue";
import { service } from "@/api";
import { ElMessage, ElMessageBox } from "element-plus";
import { createLogger } from "@/utils/logger";
const log = createLogger("useCrawlerConfig");

/**
 * Crawler Configuration Composable
 *
 * Manages the state and operations for crawler platforms (Weibo, Zhihu, etc.).
 * Handles enabling/disabling, testing, and configuring crawler parameters.
 *
 * @param {Object} requestQueue - Queue manager for API requests
 * @param {Object} dataCacheManager - Cache manager for crawler stats
 * @returns {Object} Crawler config state and methods
 */
export function useCrawlerConfig(requestQueue, dataCacheManager) {
  /**
   * List of supported crawler platforms with their state and stats
   * @type {import('vue').Ref<Array>}
   */
  const crawlerPlatforms = ref([
    {
      id: "weibo",
      name: "微博热搜",
      description: "新浪微博实时热搜榜单",
      icon: "🔥",
      color: "#E6162D",
      enabled: true,
      stats: null,
    },
    {
      id: "zhihu",
      name: "知乎热榜",
      description: "知乎热门问题和话题",
      icon: "💡",
      color: "#0084FF",
      enabled: true,
      stats: null,
    },
    {
      id: "douyin",
      name: "抖音热点",
      description: "抖音热门话题和视频",
      icon: "🎵",
      color: "#000000",
      enabled: false,
      stats: null,
    },
  ]);

  const testingCrawlers = reactive({
    weibo: false,
    zhihu: false,
    douyin: false,
  });
  const testingAllCrawlers = ref(false);

  const enabledCrawlersCount = computed(
    () => crawlerPlatforms.value.filter((c) => c.enabled).length,
  );

  // 对话框状态
  const crawlerConfigDialog = reactive({
    visible: false,
    platformId: "",
    platformName: "",
    config: { rate_limit: 10, cache_ttl: 300 },
  });

  const testResultDialog = reactive({
    visible: false,
    platformName: "",
    loading: false,
    success: false,
    responseTime: 0,
    itemsCount: 0,
    items: [],
    error: "",
  });

  async function loadCrawlerStats(force = false) {
    if (!force && dataCacheManager) {
      const cached = dataCacheManager.get("crawler-stats");
      if (cached) {
        for (const platform of crawlerPlatforms.value) {
          const stats = cached[platform.id];
          if (stats) {
            platform.stats = stats.stats;
            platform.enabled = stats.enabled;
          }
        }
        return;
      }
    }

    try {
      const fetchStats = () =>
        service.get("/api/data-collection/crawler/statistics");
      const response = requestQueue
        ? await requestQueue.add(fetchStats)
        : await fetchStats();

      if (response?.status === "success" && response.data) {
        const cacheData = {};
        for (const platform of crawlerPlatforms.value) {
          const stats = response.data[platform.id];
          if (stats) {
            platform.stats = {
              today_count: stats.total_requests || 0,
              success_rate: stats.success_rate || 0,
              avg_response_time: stats.average_response_time || 0,
            };
            platform.enabled = stats.enabled !== false;
            cacheData[platform.id] = {
              stats: platform.stats,
              enabled: platform.enabled,
            };
          }
        }
        if (dataCacheManager) {
          dataCacheManager.set("crawler-stats", cacheData);
        }
      }
    } catch (error) {
      log.error("加载爬虫统计失败:", error);
    }
  }

  async function toggleCrawler(platformId, enabled) {
    try {
      const endpoint = enabled
        ? `/api/data-collection/crawler/enable/${platformId}`
        : `/api/data-collection/crawler/disable/${platformId}`;
      const response = await service.post(endpoint);
      if (response?.status === "success") {
        ElMessage.success(
          response.message ||
            `${platformId} 爬虫已${enabled ? "启用" : "禁用"}`,
        );
      } else {
        const platform = crawlerPlatforms.value.find(
          (p) => p.id === platformId,
        );
        if (platform) platform.enabled = !enabled;
        ElMessage.error(response.message || "操作失败");
      }
    } catch (error) {
      const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
      if (platform) platform.enabled = !enabled;
      ElMessage.error("操作失败: " + (error.message || "未知错误"));
    }
  }

  async function testCrawler(platformId) {
    const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
    if (!platform) return;

    testResultDialog.platformName = platform.name;
    testResultDialog.loading = true;
    testResultDialog.success = false;
    testResultDialog.items = [];
    testResultDialog.error = "";
    testResultDialog.visible = true;
    testingCrawlers[platformId] = true;

    try {
      const response = await service.post(
        `/api/data-collection/crawler/test/${platformId}?count=5`,
      );
      if (response?.status === "success" && response.data) {
        testResultDialog.success = true;
        testResultDialog.responseTime = response.data.response_time;
        testResultDialog.itemsCount = response.data.items_count;
        testResultDialog.items = response.data.items_preview || [];
        await loadCrawlerStats();
      } else {
        testResultDialog.success = false;
        testResultDialog.error = response.message || "测试失败";
      }
    } catch (error) {
      testResultDialog.success = false;
      testResultDialog.error =
        error.response?.data?.detail || error.message || "未知错误";
    } finally {
      testResultDialog.loading = false;
      testingCrawlers[platformId] = false;
    }
  }

  async function testAllCrawlers() {
    testingAllCrawlers.value = true;
    try {
      const response = await service.post(
        "/api/data-collection/crawler/test-all",
      );
      if (response?.status === "success" && response.data) {
        ElMessage.success({
          message: `测试完成：${response.data.success_count}/${response.data.total_count} 个平台连接正常`,
          duration: 3000,
        });
        await loadCrawlerStats();
      } else if (response?.status === "warning") {
        ElMessage.warning({
          message: `测试完成：${response.data.success_count}/${response.data.total_count} 个平台连接正常`,
          duration: 3000,
        });
        await loadCrawlerStats();
      } else {
        ElMessage.error(response.message || "测试失败");
      }
    } catch (error) {
      ElMessage.error("测试失败: " + (error.message || "未知错误"));
    } finally {
      testingAllCrawlers.value = false;
    }
  }

  function showCrawlerConfig(platformId) {
    const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
    if (!platform) return;
    crawlerConfigDialog.platformId = platformId;
    crawlerConfigDialog.platformName = platform.name;
    crawlerConfigDialog.config = { rate_limit: 10, cache_ttl: 300 };
    crawlerConfigDialog.visible = true;
  }

  async function saveCrawlerConfig({ platformId, config }) {
    try {
      const response = await service.put(
        `/api/data-collection/crawler/config/${platformId}`,
        null,
        {
          params: {
            rate_limit: config.rate_limit,
            cache_ttl: config.cache_ttl,
          },
        },
      );
      if (response?.status === "success") {
        ElMessage.success(response.message || "配置保存成功");
        await loadCrawlerStats();
      } else {
        ElMessage.error(response.message || "配置保存失败");
      }
    } catch (error) {
      ElMessage.error("保存配置失败: " + (error.message || "未知错误"));
    }
  }

  // 批量操作
  async function handleBatchEnable(platformIds) {
    try {
      await ElMessageBox.confirm(
        `确定要启用选中的 ${platformIds.length} 个爬虫吗？`,
        "批量启用确认",
        {
          confirmButtonText: "确定启用",
          cancelButtonText: "取消",
          type: "info",
        },
      );
      let successCount = 0;
      for (const platformId of platformIds) {
        try {
          const response = await service.post(
            `/api/data-collection/crawler/enable/${platformId}`,
          );
          if (response?.status === "success") {
            successCount++;
            const platform = crawlerPlatforms.value.find(
              (p) => p.id === platformId,
            );
            if (platform) platform.enabled = true;
          }
        } catch (e) {
          log.error(`启用${platformId}失败:`, e);
        }
      }
      ElMessage.success(`成功启用 ${successCount} 个爬虫`);
      await loadCrawlerStats();
    } catch {
      /* 用户取消 */
    }
  }

  async function handleBatchDisable(platformIds) {
    try {
      await ElMessageBox.confirm(
        `确定要禁用选中的 ${platformIds.length} 个爬虫吗？`,
        "批量禁用确认",
        {
          confirmButtonText: "确定禁用",
          cancelButtonText: "取消",
          type: "warning",
        },
      );
      let successCount = 0;
      for (const platformId of platformIds) {
        try {
          const response = await service.post(
            `/api/data-collection/crawler/disable/${platformId}`,
          );
          if (response?.status === "success") {
            successCount++;
            const platform = crawlerPlatforms.value.find(
              (p) => p.id === platformId,
            );
            if (platform) platform.enabled = false;
          }
        } catch (e) {
          log.error(`禁用${platformId}失败:`, e);
        }
      }
      ElMessage.success(`成功禁用 ${successCount} 个爬虫`);
      await loadCrawlerStats();
    } catch {
      /* 用户取消 */
    }
  }

  async function handleBatchTest(platformIds) {
    try {
      await ElMessageBox.confirm(
        `确定要测试选中的 ${platformIds.length} 个爬虫吗？`,
        "批量测试确认",
        {
          confirmButtonText: "开始测试",
          cancelButtonText: "取消",
          type: "info",
        },
      );
      const loadingMessage = ElMessage({
        message: `正在测试 ${platformIds.length} 个爬虫，请稍候...`,
        type: "info",
        duration: 0,
      });
      let successCount = 0;
      for (const platformId of platformIds) {
        try {
          const response = await service.post(
            `/api/data-collection/crawler/test/${platformId}?count=5`,
          );
          if (response?.status === "success") successCount++;
        } catch (e) {
          log.error(`测试${platformId}失败:`, e);
        }
      }
      loadingMessage.close();
      ElMessage.success({
        message: `批量测试完成：${successCount}/${platformIds.length} 个爬虫连接正常`,
        duration: 3000,
      });
      await loadCrawlerStats();
    } catch {
      /* 用户取消 */
    }
  }

  return {
    crawlerPlatforms,
    testingCrawlers,
    testingAllCrawlers,
    enabledCrawlersCount,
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
  };
}
