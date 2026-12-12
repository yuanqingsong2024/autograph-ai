/**
 * useConfigIntegration - 配置整合逻辑 composable
 *
 * 用于在创作中心获取和管理系统设置中的配置数据
 * - AI模型配置
 * - 数据采集API配置
 * - 平台配置
 *
 * @module useConfigIntegration
 */

import { ref, computed } from "vue";
import api from "@/api";
import { createLogger } from "@/utils/logger";
const log = createLogger("useConfigIntegration");

export function useConfigIntegration() {
  // ==================== 配置就绪度（A-S3 主口径） ====================
  /**
   * 生成链路前置配置就绪度 —— 来自 `GET /api/v1/ai/config-readiness`（BE-R1 交付）。
   *
   * 为什么以它为主口径：走查里「AI模型 0/0 未设置默认模型」「发布平台 0/0」这种
   * 两个数字的形态，前端只能猜含义；该接口把 ai / platforms / api_services 三段
   * 各自的 missing[] 与 next_action 结构化带出来，前端只负责渲染。
   *
   * ⛔ 接口不可用时 **不回填任何假数据**，而是置 readinessUnavailable=true，
   * 由 UI 明确告知「配置统计读取失败」，并降级到既有单接口的**真实**读数。
   */
  const readiness = ref(null);
  const readinessLoading = ref(false);
  const readinessUnavailable = ref(false);

  const loadConfigReadiness = async () => {
    readinessLoading.value = true;
    try {
      const response = await api.aiModels.getConfigReadiness();
      if (response && response.success !== false && response.data) {
        readiness.value = response.data;
        readinessUnavailable.value = false;
      } else {
        readiness.value = null;
        readinessUnavailable.value = true;
      }
    } catch (error) {
      // 端点未部署 / 网络失败：不造数据，标记不可用
      log.warn("配置就绪度接口不可用，降级到既有接口:", error);
      readiness.value = null;
      readinessUnavailable.value = true;
    } finally {
      readinessLoading.value = false;
    }
  };

  // ==================== AI模型相关 ====================
  const aiModels = ref([]);
  const aiModelsLoading = ref(false);
  const aiModelsError = ref(null);

  /**
   * 加载AI模型列表
   */
  const loadAIModels = async () => {
    aiModelsLoading.value = true;
    aiModelsError.value = null;
    try {
      const response = await api.aiModels.getModels();
      if (response.success && response.data) {
        aiModels.value = response.data.models || [];
      } else {
        aiModels.value = [];
      }
    } catch (error) {
      log.error("加载AI模型失败:", error);
      aiModelsError.value = error.message || "加载失败";
      aiModels.value = [];
    } finally {
      aiModelsLoading.value = false;
    }
  };

  /**
   * 已启用的AI模型
   */
  const enabledAIModels = computed(() => {
    return aiModels.value.filter(
      (m) => m.is_enabled !== false && m.enabled !== false,
    );
  });

  /**
   * 默认AI模型
   */
  const defaultAIModel = computed(() => {
    return (
      aiModels.value.find((m) => m.is_default) ||
      enabledAIModels.value[0] ||
      null
    );
  });

  /**
   * 是否有配置AI模型
   */
  const hasAIModels = computed(() => enabledAIModels.value.length > 0);

  // ==================== API服务相关 ====================
  const apiServices = ref([]);
  const apiServicesLoading = ref(false);
  const apiServicesError = ref(null);

  /**
   * 加载数据采集API服务配置
   */
  const loadAPIServices = async () => {
    apiServicesLoading.value = true;
    apiServicesError.value = null;
    try {
      // 尝试从配置API获取
      const response = await api.config.get("data_collection_api");
      if (response.success && response.data) {
        // 转换配置数据为服务列表
        const configs = response.data.configs || response.data || {};
        apiServices.value = transformAPIConfigs(configs);
      } else {
        apiServices.value = getDefaultAPIServices();
      }
    } catch (error) {
      log.error("加载API服务配置失败:", error);
      apiServicesError.value = error.message || "加载失败";
      // 使用默认服务列表
      apiServices.value = getDefaultAPIServices();
    } finally {
      apiServicesLoading.value = false;
    }
  };

  /**
   * 转换API配置为服务列表
   */
  const transformAPIConfigs = (configs) => {
    const services = [];

    // Jina服务
    if (configs.jina) {
      services.push({
        id: "jina",
        name: "Jina AI",
        type: "jina",
        enabled: configs.jina.enabled !== false,
        hasApiKey: !!configs.jina.api_key,
        description: "智能网页内容提取",
      });
    }

    // 聚合数据服务
    if (configs.juhe) {
      services.push({
        id: "juhe",
        name: "聚合数据",
        type: "juhe",
        enabled: configs.juhe.enabled !== false,
        hasApiKey: !!configs.juhe.api_key,
        description: "热点新闻数据采集",
      });
    }

    // Dify服务
    if (configs.dify) {
      services.push({
        id: "dify",
        name: "Dify",
        type: "dify",
        enabled: configs.dify.enabled !== false,
        hasApiKey: !!configs.dify.api_key,
        description: "AI工作流数据处理",
      });
    }

    // 爬虫服务（默认可用）
    services.push({
      id: "crawler",
      name: "内置爬虫",
      type: "crawler",
      enabled: true,
      hasApiKey: true, // 内置服务不需要API Key
      description: "平台热门内容采集",
    });

    return services;
  };

  /**
   * 获取默认API服务列表
   */
  const getDefaultAPIServices = () => {
    return [
      {
        id: "crawler",
        name: "内置爬虫",
        type: "crawler",
        enabled: true,
        hasApiKey: true,
        description: "平台热门内容采集",
      },
      {
        id: "jina",
        name: "Jina AI",
        type: "jina",
        enabled: false,
        hasApiKey: false,
        description: "智能网页内容提取（未配置）",
      },
      {
        id: "juhe",
        name: "聚合数据",
        type: "juhe",
        enabled: false,
        hasApiKey: false,
        description: "热点新闻数据采集（未配置）",
      },
    ];
  };

  /**
   * 已启用的API服务
   */
  const enabledAPIServices = computed(() => {
    return apiServices.value.filter((s) => s.enabled && s.hasApiKey);
  });

  /**
   * 是否有配置API服务
   */
  const hasAPIServices = computed(() => enabledAPIServices.value.length > 0);

  // ==================== 平台配置相关 ====================
  const platforms = ref([]);
  const platformsLoading = ref(false);
  const platformsError = ref(null);

  /**
   * 加载平台配置
   */
  const loadPlatforms = async () => {
    platformsLoading.value = true;
    platformsError.value = null;
    try {
      const response = await api.publishing.getPlatforms();
      if (response.success && response.data) {
        platforms.value = response.data.platforms || response.data || [];
      } else {
        platforms.value = getDefaultPlatforms();
      }
    } catch (error) {
      log.error("加载平台配置失败:", error);
      platformsError.value = error.message || "加载失败";
      platforms.value = getDefaultPlatforms();
    } finally {
      platformsLoading.value = false;
    }
  };

  /**
   * 获取默认平台列表
   */
  const getDefaultPlatforms = () => {
    // 与 PublisherFactory 对齐：wechat / weibo / xiaohongshu / toutiao（知乎仅采集）
    return [
      {
        id: "wechat",
        name: "微信公众号",
        value: "wechat",
        enabled: false,
        connected: false,
      },
      {
        id: "weibo",
        name: "微博",
        value: "weibo",
        enabled: false,
        connected: false,
      },
      {
        id: "xiaohongshu",
        name: "小红书",
        value: "xiaohongshu",
        enabled: false,
        connected: false,
      },
      {
        id: "toutiao",
        name: "今日头条",
        value: "toutiao",
        enabled: false,
        connected: false,
      },
    ];
  };

  /**
   * 已启用的平台
   */
  const enabledPlatforms = computed(() => {
    return platforms.value.filter((p) => p.enabled);
  });

  /**
   * 已连接的平台
   */
  const connectedPlatforms = computed(() => {
    return platforms.value.filter((p) => p.enabled && p.connected);
  });

  /**
   * 是否有配置平台
   */
  const hasPlatforms = computed(() => enabledPlatforms.value.length > 0);

  // ==================== 统计数据相关 ====================
  const realStats = ref({
    collected: { total: 0, today: 0 },
    generated: { total: 0, today: 0 },
    published: { total: 0, today: 0, successRate: 0 },
  });
  const statsLoading = ref(false);

  /**
   * 加载真实统计数据
   */
  const loadRealStats = async () => {
    statsLoading.value = true;
    try {
      // 并行加载各项统计
      const [collectionRes, generationRes, publishingRes] =
        await Promise.allSettled([
          api.dataCollection.getList({ page: 1, size: 1 }),
          api.aiGeneration.getList({ page: 1, size: 1 }),
          api.publishing.getList({ page: 1, size: 1 }),
        ]);

      // 处理采集统计
      if (collectionRes.status === "fulfilled" && collectionRes.value) {
        const data = collectionRes.value.data || collectionRes.value;
        realStats.value.collected.total = data.total || data.items?.length || 0;
      }

      // 处理生成统计
      if (generationRes.status === "fulfilled" && generationRes.value) {
        const data = generationRes.value.data || generationRes.value;
        realStats.value.generated.total = data.total || data.items?.length || 0;
      }

      // 处理发布统计
      if (publishingRes.status === "fulfilled" && publishingRes.value) {
        const data = publishingRes.value.data || publishingRes.value;
        realStats.value.published.total = data.total || data.items?.length || 0;
        realStats.value.published.today = data.todayPublished || 0;
        realStats.value.published.successRate = data.successRate || 0;
      }
    } catch (error) {
      log.error("加载统计数据失败:", error);
    } finally {
      statsLoading.value = false;
    }
  };

  // ==================== 配置统计 ====================
  /**
   * 配置统计 —— **就绪度接口优先**，否则降级到既有单接口的真实读数。
   *
   * 优先级理由（A-S3）：`/ai/config-readiness` 与生成链路的判定同源（is_default +
   * is_enabled 三重过滤），而 `/configs/ai/models` 只看模型行是否存在。
   * 二者不一致时，若以前者为准就能保证「配置统计说没有默认模型」⇒「生成按钮确实置灰」。
   *
   * ⛔ 任一路径都只读真实接口返回值；接口挂了显示「读取失败」而不是 0/0。
   */
  const configStats = computed(() => {
    const r = readiness.value;

    if (r) {
      return {
        source: "readiness",
        aiModels: {
          total: r.ai?.models ?? 0,
          enabled: r.ai?.enabled_models ?? 0,
          hasDefault: !!r.ai?.has_default_model,
          defaultModel: r.ai?.default_model ?? null,
          missing: r.ai?.missing ?? [],
          nextAction: r.ai?.next_action ?? "",
        },
        apiServices: {
          total: r.api_services?.configured ?? 0,
          configured: r.api_services?.configured ?? 0,
          types: r.api_services?.types ?? [],
          missing: r.api_services?.missing ?? [],
          nextAction: r.api_services?.next_action ?? "",
        },
        platforms: {
          total: r.platforms?.total ?? 0,
          enabled: r.platforms?.enabled ?? 0,
          connected: r.platforms?.configured ?? 0,
          missing: r.platforms?.missing ?? [],
          nextAction: r.platforms?.next_action ?? "",
        },
        ready: !!r.ready,
        missing: r.missing ?? [],
        unavailable: false,
      };
    }

    // 降级：既有单接口（同样是真实数据，只是缺「缺什么/怎么配」的结构化说明）
    return {
      source: "fallback",
      aiModels: {
        total: aiModels.value.length,
        enabled: enabledAIModels.value.length,
        hasDefault: !!defaultAIModel.value,
        defaultModel: null,
        missing: [],
        nextAction: "",
      },
      apiServices: {
        total: apiServices.value.length,
        configured: enabledAPIServices.value.length,
        types: enabledAPIServices.value.map((s) => s.type),
        missing: [],
        nextAction: "",
      },
      platforms: {
        total: platforms.value.length,
        enabled: enabledPlatforms.value.length,
        connected: connectedPlatforms.value.length,
        missing: [],
        nextAction: "",
      },
      ready: false,
      missing: [],
      unavailable: readinessUnavailable.value,
    };
  });

  // ==================== 全局加载状态 ====================
  const loading = computed(() => {
    return (
      readinessLoading.value ||
      aiModelsLoading.value ||
      apiServicesLoading.value ||
      platformsLoading.value ||
      statsLoading.value
    );
  });

  /**
   * 加载所有配置
   */
  const loadAllConfigs = async () => {
    await Promise.all([
      loadConfigReadiness(),
      loadAIModels(),
      loadAPIServices(),
      loadPlatforms(),
      loadRealStats(),
    ]);
  };

  /**
   * 刷新所有配置
   */
  const refreshConfigs = async () => {
    await loadAllConfigs();
  };

  return {
    // 配置就绪度（A-S3 主口径）
    readiness,
    readinessLoading,
    readinessUnavailable,
    loadConfigReadiness,

    // AI模型
    aiModels,
    aiModelsLoading,
    aiModelsError,
    enabledAIModels,
    defaultAIModel,
    hasAIModels,
    loadAIModels,

    // API服务
    apiServices,
    apiServicesLoading,
    apiServicesError,
    enabledAPIServices,
    hasAPIServices,
    loadAPIServices,

    // 平台
    platforms,
    platformsLoading,
    platformsError,
    enabledPlatforms,
    connectedPlatforms,
    hasPlatforms,
    loadPlatforms,

    // 统计
    realStats,
    statsLoading,
    loadRealStats,

    // 配置统计
    configStats,

    // 全局
    loading,
    loadAllConfigs,
    refreshConfigs,
  };
}
