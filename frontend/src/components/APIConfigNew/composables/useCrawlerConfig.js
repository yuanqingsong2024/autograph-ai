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
      // 后端 services/collector_manager.py 已注册 weibo 适配器
      integrated: true,
      enabled: true,
      stats: null,
    },
    {
      id: "zhihu",
      name: "知乎热榜",
      description: "知乎热门问题和话题",
      icon: "💡",
      color: "#0084FF",
      integrated: true,
      enabled: true,
      stats: null,
    },
    {
      id: "douyin",
      name: "抖音热点",
      description: "抖音热门话题和视频",
      icon: "🎵",
      color: "#000000",
      // 后端 collector_manager 已移除 douyin 适配器（视频平台，非文章内容）
      // ⇒ 未接入，不得显示为「已启用」，也不参与启用数统计
      integrated: false,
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

  /** 已接入（后端存在适配器）的平台数 —— 用作启用统计的分母 */
  const integratedCrawlersCount = computed(
    () => crawlerPlatforms.value.filter((c) => c.integrated !== false).length,
  );

  /** 已启用且已接入的平台数 —— 未接入的平台永不计入 */
  const enabledCrawlersCount = computed(
    () =>
      crawlerPlatforms.value.filter((c) => c.integrated !== false && c.enabled)
        .length,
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
    // 后端采集源被拦截时会静默走降级策略（metadata.is_fallback=true），
    // 这类「成功」不是真实连通结果，必须在弹窗里说清楚。
    isFallback: false,
    // 降级原因（后端透出的 fallback_reason），用于弹窗显著说明
    fallbackReason: "",
    // 本次整体数据来源标识（顶层 data_source，如 weibo/hot_band）
    dataSource: "",
    // 本次真实抓取时刻（顶层 fetched_at；缓存命中时为缓存写入时刻=真实抓取时刻）
    fetchedAt: "",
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
            platform.enabled =
              platform.integrated !== false && stats.enabled !== false;
          }
        }
        return;
      }
    }

    try {
      const fetchStats = () =>
        service.get("/data-collection/crawler/statistics");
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
              // R2：降级（占位）次数单列，用于在 UI 上区分「成功/降级/失败」。
              // 降级不计入成功率分子/分母，只额外标注。
              fallback_count: stats.fallback_count || 0,
            };
            platform.enabled =
              platform.integrated !== false && stats.enabled !== false;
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

  /**
   * D-G1：平台代码 → 中文显示名（与 crawlerPlatforms 的 name 同源）
   * 提示文案里一旦出现这些代码，就替换成显示名。
   */
  const PLATFORM_CODE_LABELS = {
    weibo: "微博热搜",
    zhihu: "知乎热榜",
    douyin: "抖音热点",
  };

  /**
   * D-G1：把提示文案里的平台代码替换成中文平台名。
   *
   * 后端 `/crawler/enable|disable/{id}` 返回的 message 形如「平台 weibo 爬虫已禁用」，
   * 直接把 message 弹给用户 = 界面上出现未翻译代码（走查 D-G1 的原始现象）。
   * 这里只做「代码 → 显示名」的替换，不改变后端的其它语义。
   */
  function localizePlatformCode(message, platformId, platformName) {
    if (!message || typeof message !== "string") return "";
    const name = platformName || "";
    const id = platformId || "";
    let text = message;
    if (id && name) {
      // 只在「独立出现」时替换，避免误伤 weibo_hot 之类的复合词
      text = text.replace(new RegExp(`\\b${id}\\b`, "gi"), name);
    }
    // 兜底：文案里若仍残留任何已知平台代码，统一映射
    for (const [code, cn] of Object.entries(PLATFORM_CODE_LABELS)) {
      if (code === id && name) continue;
      text = text.replace(new RegExp(`\\b${code}\\b`, "gi"), cn);
    }
    return text;
  }

  /**
   * D-G1：提示里**不得出现平台代码**。后端返回的是
   * 「平台 weibo 爬虫已禁用/已启用」，`weibo` 是未翻译的 platformId，
   * 走查里用户看到的就是这串。这里把 message 里的 platformId 统一
   * 映射成平台显示名（保留后端语义，不丢信息），映射不到再用前端文案。
   */
  async function toggleCrawler(platformId, enabled) {
    const target = crawlerPlatforms.value.find((p) => p.id === platformId);
    // 未接入的平台不允许被启用，避免页面上出现虚假的「已启用」
    if (enabled && target && target.integrated === false) {
      target.enabled = false;
      ElMessage.warning(`${target.name} 尚未接入，无法启用`);
      return;
    }
    try {
      const endpoint = enabled
        ? `/data-collection/crawler/enable/${platformId}`
        : `/data-collection/crawler/disable/${platformId}`;
      const response = await service.post(endpoint);
      if (response?.status === "success") {
        // D-G1：提示里**不得出现平台代码**。后端返回的是
        // 「平台 weibo 爬虫已禁用/已启用」，`weibo` 是未翻译的 platformId，
        // 走查里用户看到的就是这串。这里把 message 里的 platformId 统一
        // 映射成平台显示名（保留后端语义，不丢信息），映射不到再用前端文案。
        const fallback = `${target?.name || "该平台"} 爬虫已${enabled ? "启用" : "禁用"}`;
        ElMessage.success(
          localizePlatformCode(response.message, platformId, target?.name) || fallback,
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
    testResultDialog.isFallback = false;
    testResultDialog.fallbackReason = "";
    testResultDialog.dataSource = "";
    testResultDialog.fetchedAt = "";
    testResultDialog.error = "";
    testResultDialog.visible = true;
    testingCrawlers[platformId] = true;

    // 未接入后端的平台：不发请求、直接给出具体原因，避免落到 404「Not Found」
    if (platform.integrated === false) {
      testResultDialog.loading = false;
      testResultDialog.success = false;
      testResultDialog.error = `「${platform.name}」尚未接入后端爬虫适配器，暂无法测试连通性`;
      testingCrawlers[platformId] = false;
      return;
    }

    try {
      // 注意：service 的 baseURL 已是 /api/v1，路径不得再带 /api 前缀
      const response = await service.post(
        `/data-collection/crawler/test/${platformId}`,
        null,
        { params: { count: 5 } },
      );
      if (response?.status === "success" && response.data) {
        const previewItems = response.data.items_preview || [];
        // R1+R2：优先消费后端提到顶层的 is_fallback 标记（run_test 归类产物）；
        // 该字段为显式 boolean 时以它为准，否则再用 items_preview 逐条推断，兼容旧后端。
        const fallbackOnly =
          typeof response.data.is_fallback === "boolean"
            ? response.data.is_fallback
            : previewItems.length > 0 &&
              previewItems.every(
                (it) => it?.metadata?.is_fallback === true,
              );

        testResultDialog.success = true;
        testResultDialog.responseTime = response.data.response_time;
        testResultDialog.itemsCount = response.data.items_count;
        testResultDialog.items = previewItems;
        testResultDialog.isFallback = fallbackOnly;
        testResultDialog.fallbackReason = response.data.fallback_reason || "";
        // R1-1b：透传本次整体数据来源与真实抓取时刻，供弹窗顶部/汇总区展示
        testResultDialog.dataSource = response.data.data_source || "";
        testResultDialog.fetchedAt = response.data.fetched_at || "";

        await loadCrawlerStats(true);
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
      const response = await service.post("/data-collection/crawler/test-all");
      if (response?.status === "success" && response.data) {
        ElMessage.success({
          message: `测试完成：${response.data.success_count}/${response.data.total_count} 个平台连接正常`,
          duration: 3000,
        });
        await loadCrawlerStats(true);
      } else if (response?.status === "warning") {
        ElMessage.warning({
          message: `测试完成：${response.data.success_count}/${response.data.total_count} 个平台连接正常`,
          duration: 3000,
        });
        await loadCrawlerStats(true);
      } else {
        ElMessage.error(response.message || "测试失败");
      }
    } catch (error) {
      ElMessage.error("测试失败: " + (error.message || "未知错误"));
    } finally {
      testingAllCrawlers.value = false;
    }
  }

  async function showCrawlerConfig(platformId) {
    const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
    if (!platform) return;
    crawlerConfigDialog.platformId = platformId;
    crawlerConfigDialog.platformName = platform.name;
    // D-S2①（合并裁决）：打开弹窗时先读后端持久化值，不再硬编码 {10,300}。
    // 旧实现每次都用固定默认值，即使上次保存过也会显示 10/300 ⇒「保存了却没变」的假象。
    // 读取顺序：后端 GET 端点（权威落库值）→ 前端 platform 对象（列表接口携带的快照）→ 默认值。
    const stats = platform.stats || {};
    let initial = {
      rate_limit: stats.rate_limit ?? platform.config?.rate_limit ?? 10,
      cache_ttl: stats.cache_ttl ?? platform.config?.cache_ttl ?? 300,
    };
    try {
      const resp = await service.get(
        `/data-collection/crawler/config/${platformId}`,
      );
      if (resp?.status === "success" && resp.data) {
        initial = {
          rate_limit: resp.data.rate_limit ?? initial.rate_limit,
          cache_ttl: resp.data.cache_ttl ?? initial.cache_ttl,
        };
      }
    } catch (e) {
      log.warn(`读取平台 ${platformId} 配置失败，使用默认值:`, e);
    }
    crawlerConfigDialog.config = { ...initial };
    crawlerConfigDialog.visible = true;
  }

  async function saveCrawlerConfig({ platformId, config }) {
    try {
      const response = await service.put(
        `/data-collection/crawler/config/${platformId}`,
        null,
        {
          params: {
            rate_limit: config.rate_limit,
            cache_ttl: config.cache_ttl,
          },
        },
      );
      if (response?.status === "success") {
        // D-S2①（合并裁决）：保存后读回后端持久化值做「重读校验」，
        // 并同步 dialog.config 与 platform.config —— 保证下次打开弹窗显示的是
        // 真实落库值而非默认值（这是走查里「保存提示成功、重开仍为 10」的触发面）。
        // 成功提示使用重读到的真实值，让用户当场看到落库结果。
        let persisted = { ...config };
        try {
          const reread = await service.get(
            `/data-collection/crawler/config/${platformId}`,
          );
          if (reread?.status === "success" && reread.data) {
            persisted = {
              rate_limit: reread.data.rate_limit ?? config.rate_limit,
              cache_ttl: reread.data.cache_ttl ?? config.cache_ttl,
            };
          }
        } catch (e) {
          log.warn("保存后重读配置失败（不影响已保存）:", e);
        }
        crawlerConfigDialog.config = { ...persisted };
        const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
        if (platform) {
          platform.config = { ...persisted };
        }
        ElMessage.success(
          response.message ||
            `配置已保存（频率 ${persisted.rate_limit}/分钟，缓存 ${persisted.cache_ttl} 秒）`,
        );
        await loadCrawlerStats(true);
      } else {
        ElMessage.error(response.message || "配置保存失败");
      }
    } catch (error) {
      const detail =
        error?.response?.data?.detail || error?.message || "未知错误";
      ElMessage.error("保存配置失败: " + detail);
    }
  }

  // 批量操作
  async function handleBatchEnable(platformIds) {
    // 未接入的平台不可能被启用，先剔除，避免出现「启用成功」的假象
    const enableableIds = platformIds.filter((id) => {
      const platform = crawlerPlatforms.value.find((p) => p.id === id);
      return platform && platform.integrated !== false;
    });
    if (enableableIds.length === 0) {
      // 全是未接入平台：提示并回滚其开关状态，避免页面上残留「已启用」
      for (const id of platformIds) {
        const platform = crawlerPlatforms.value.find((p) => p.id === id);
        if (platform && platform.integrated === false) platform.enabled = false;
      }
      ElMessage.warning("选中的平台尚未接入，无法启用");
      return;
    }
    platformIds = enableableIds;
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
            `/data-collection/crawler/enable/${platformId}`,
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
      await loadCrawlerStats(true);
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
            `/data-collection/crawler/disable/${platformId}`,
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
      await loadCrawlerStats(true);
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
            `/data-collection/crawler/test/${platformId}`,
            null,
            { params: { count: 5 } },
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
      await loadCrawlerStats(true);
    } catch {
      /* 用户取消 */
    }
  }

  return {
    crawlerPlatforms,
    testingCrawlers,
    testingAllCrawlers,
    enabledCrawlersCount,
    integratedCrawlersCount,
    crawlerConfigDialog,
    testResultDialog,
    loadCrawlerStats,
    toggleCrawler,
    localizePlatformCode,
    testCrawler,
    testAllCrawlers,
    showCrawlerConfig,
    saveCrawlerConfig,
    handleBatchEnable,
    handleBatchDisable,
    handleBatchTest,
  };
}
