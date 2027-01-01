/**
 * useCollectionMethod - 采集方式管理组合式函数
 *
 * 管理采集方式选择相关的状态和方法，包括：
 * - 服务状态加载
 * - 成本预估
 * - 偏好保存/读取
 * - 连接测试
 *
 * @module composables/useCollectionMethod
 * @returns {Object} 采集方式管理相关的状态和方法
 *
 * @typedef {Object} ServiceStatus
 * @property {string} name - 服务名称
 * @property {string} displayName - 显示名称
 * @property {string} description - 服务描述
 * @property {boolean} configured - 是否已配置
 * @property {boolean} enabled - 是否启用
 * @property {string|null} lastTestTime - 最后测试时间
 * @property {boolean|null} lastTestResult - 最后测试结果
 * @property {number} totalCalls - 总调用次数
 * @property {number} totalCost - 总成本
 * @property {Array<string>} supportedPlatforms - 支持的平台列表
 * @property {string} icon - 图标
 * @property {string} color - 颜色
 *
 * @typedef {Object} CostEstimate
 * @property {number} totalCost - 总成本
 * @property {string} currency - 货币单位
 * @property {Array<CostBreakdown>} breakdown - 成本明细
 * @property {boolean} isFree - 是否免费
 * @property {string|null} warning - 警告信息
 *
 * @typedef {Object} CostBreakdown
 * @property {string} service - 服务名称
 * @property {string} display_name - 显示名称
 * @property {number} cost - 成本
 * @property {number} calls - 调用次数
 * @property {number} unit_price - 单价
 *
 * @typedef {Object} CollectionPreference
 * @property {string} defaultMethod - 默认采集方式
 * @property {boolean} rememberChoice - 是否记住选择
 * @property {number} costWarningThreshold - 成本警告阈值
 *
 * @typedef {Object} TestResult
 * @property {boolean} success - 是否成功
 * @property {string} message - 消息
 * @property {number|null} responseTime - 响应时间（毫秒）
 *
 * 需求: 7.1, 7.2, 7.3
 */

import { ref, computed } from "vue";
import { ElMessage } from "element-plus";
import api from "@/api";
import { createLogger } from "@/utils/logger";
const log = createLogger("useCollectionMethod");

// ==================== 类型定义 ====================

/** 后端统一响应结构（运行时由拦截器解包为该形状） */
interface ApiResponse<T = unknown> {
  status: string;
  data?: T;
  message?: string;
}

/** 服务状态 */
interface ServiceStatus {
  name: string;
  displayName: string;
  description: string;
  configured: boolean;
  enabled: boolean;
  lastTestTime: string | null;
  lastTestResult: boolean | null;
  totalCalls: number;
  totalCost: number;
  supportedPlatforms: string[];
  icon: string;
  color: string;
}

/** 成本预估 */
interface CostEstimate {
  totalCost: number;
  currency: string;
  breakdown: unknown[];
  isFree: boolean;
  warning: string | null;
}

/** 采集偏好 */
interface CollectionPreference {
  defaultMethod: string;
  rememberChoice: boolean;
  costWarningThreshold: number;
  savedAt?: string;
}

/** 偏好后端结构（snake_case） */
interface PreferenceBackendData {
  default_method?: string;
  defaultMethod?: string;
  remember_choice?: boolean;
  rememberChoice?: boolean;
  cost_warning_threshold?: number;
  costWarningThreshold?: number;
}

/** 测试结果 */
interface TestResult {
  success: boolean;
  message: string;
  responseTime: number | null;
}

/** 健康检查中的单个服务条目 */
interface ServiceHealth {
  name: string;
  connected: boolean;
  error?: string;
  response_time_ms: number | null;
  display_name?: string;
}

/** 成本预估参数 */
interface EstimateCostParams {
  platforms?: string[];
  count?: number;
  method?: string;
  useAIOptimization?: boolean;
}

/** 保存偏好参数 */
interface SavePreferenceParams {
  defaultMethod?: string;
  rememberChoice?: boolean;
  costWarningThreshold?: number;
}

/**
 * useCollectionMethod - 采集方式管理组合式函数
 *
 * @returns {Object} 采集方式管理相关的状态和方法
 */
export function useCollectionMethod() {
  // ==================== 状态定义 ====================

  /**
   * 服务状态列表
   * @type {Ref<Array<ServiceStatus>>}
   */
  const serviceStatus = ref<ServiceStatus[]>([]);

  /**
   * 选中的采集方式
   * @type {Ref<string>}
   */
  const selectedMethod = ref("auto");

  /**
   * 成本预估结果
   * @type {Ref<CostEstimate|null>}
   */
  const costEstimate = ref<CostEstimate | null>(null);

  /**
   * 用户偏好设置
   * @type {Ref<CollectionPreference|null>}
   */
  const preference = ref<CollectionPreference | null>(null);

  /**
   * 加载状态
   * @type {Ref<boolean>}
   */
  const loading = ref(false);

  /**
   * 服务状态加载中
   * @type {Ref<boolean>}
   */
  const loadingServiceStatus = ref(false);

  /**
   * 成本预估加载中
   * @type {Ref<boolean>}
   */
  const loadingCostEstimate = ref(false);

  /**
   * 偏好加载中
   * @type {Ref<boolean>}
   */
  const loadingPreference = ref(false);

  /**
   * 连接测试中的服务名称
   * @type {Ref<string|null>}
   */
  const testingService = ref<string | null>(null);

  /**
   * 测试结果缓存
   * @type {Ref<Object<string, TestResult>>}
   */
  const testResults = ref<Record<string, TestResult | null>>({});

  /**
   * 错误信息
   * @type {Ref<Error|null>}
   */
  const error = ref<unknown | null>(null);

  // ==================== 计算属性 ====================

  /**
   * 是否有任何服务已配置
   */
  const hasAnyServiceConfigured = computed(() => {
    return serviceStatus.value.some((service) => service.configured);
  });

  /**
   * 已配置的服务数量
   */
  const configuredServicesCount = computed(() => {
    return serviceStatus.value.filter((service) => service.configured).length;
  });

  /**
   * 获取指定类型的服务状态
   * @param {string} methodType - 采集方式类型 (api/crawler/ai)
   * @returns {ServiceStatus|undefined}
   */
  const getServiceByMethod = (
    methodType: string,
  ): ServiceStatus | undefined => {
    const methodServiceMap: Record<string, string> = {
      api: "juhe",
      crawler: "crawler",
      ai: "jina_reader",
    };
    const serviceName = methodServiceMap[methodType];
    return serviceStatus.value.find((s) => s.name === serviceName);
  };

  /**
   * 检查采集方式是否可用
   * @param {string} methodType - 采集方式类型
   * @returns {boolean}
   */
  const isMethodAvailable = (methodType: string): boolean => {
    const service = getServiceByMethod(methodType);
    return service?.configured === true;
  };

  // ==================== 服务状态加载方法 ====================

  /**
   * 加载服务状态
   * 需求: 7.1 - 实现服务状态加载方法
   *
   * @async
   * @returns {Promise<Array<ServiceStatus>>}
   * @throws {Error} 加载失败时抛出错误
   */
  const loadServiceStatus = async () => {
    loadingServiceStatus.value = true;
    error.value = null;

    // 默认服务状态（爬虫默认可用）
    const defaultServiceStatus: ServiceStatus[] = [
      {
        name: "juhe",
        displayName: "聚合数据API",
        description: "使用聚合数据API快速获取热搜数据",
        configured: false,
        enabled: false,
        lastTestTime: null,
        lastTestResult: null,
        totalCalls: 0,
        totalCost: 0,
        supportedPlatforms: ["weibo", "zhihu", "baidu"],
        icon: "Connection",
        color: "#1890ff",
      },
      {
        name: "crawler",
        displayName: "网页爬虫",
        description: "使用网页爬虫直接采集平台数据，完全免费",
        configured: true, // 爬虫默认可用
        enabled: true,
        lastTestTime: null,
        lastTestResult: null,
        totalCalls: 0,
        totalCost: 0,
        supportedPlatforms: [
          "weibo",
          "zhihu",
          "baidu",
          "36kr",
          "huxiu",
          "sspai",
          "ithome",
          "wallstreetcn",
          "cls",
        ],
        icon: "Monitor",
        color: "#fa8c16",
      },
      {
        name: "jina_reader",
        displayName: "Jina Reader",
        description: "使用AI智能提取网页内容",
        configured: false,
        enabled: false,
        lastTestTime: null,
        lastTestResult: null,
        totalCalls: 0,
        totalCost: 0,
        supportedPlatforms: ["weibo", "zhihu", "baidu"],
        icon: "MagicStick",
        color: "#52c41a",
      },
    ];

    try {
      const response =
        (await api.dataCollection.getServicesStatus()) as unknown as ApiResponse<
          ServiceStatus[]
        >;

      if (response.status === "success" && response.data) {
        serviceStatus.value = response.data;
        return response.data;
      } else {
        // API 返回失败，使用默认状态
        log.warn("获取服务状态失败，使用默认状态");
        serviceStatus.value = defaultServiceStatus;
        return defaultServiceStatus;
      }
    } catch (err) {
      log.error("加载服务状态失败:", err);
      error.value = err;
      // API 调用失败，使用默认状态（爬虫默认可用）
      serviceStatus.value = defaultServiceStatus;
      return defaultServiceStatus;
    } finally {
      loadingServiceStatus.value = false;
    }
  };

  // ==================== 成本预估方法 ====================

  /**
   * 预估采集成本
   * 需求: 7.2 - 实现成本预估方法
   *
   * @async
   * @param {Object} params - 预估参数
   * @param {Array<string>} params.platforms - 平台列表
   * @param {number} params.count - 采集数量
   * @param {string} params.method - 采集方式
   * @param {boolean} params.useAIOptimization - 是否使用AI优化
   * @returns {Promise<CostEstimate>}
   * @throws {Error} 预估失败时抛出错误
   */
  const estimateCost = async (params: EstimateCostParams) => {
    loadingCostEstimate.value = true;
    error.value = null;

    try {
      const response = (await api.dataCollection.estimateCost({
        platforms: params.platforms || [],
        count: params.count || 10,
        method: params.method || "auto",
        use_ai_optimization: params.useAIOptimization || false,
      } as unknown as Parameters<
        typeof api.dataCollection.estimateCost
      >[0])) as unknown as ApiResponse<CostEstimate>;

      if (response.status === "success" && response.data) {
        costEstimate.value = response.data;
        return response.data;
      } else {
        throw new Error(response.message || "成本预估失败");
      }
    } catch (err) {
      log.error("成本预估失败:", err);
      error.value = err;
      costEstimate.value = null;
      throw err;
    } finally {
      loadingCostEstimate.value = false;
    }
  };

  // ==================== 偏好设置方法 ====================

  /**
   * 从本地存储加载偏好设置
   * @returns {Object|null} 偏好设置对象或null
   */
  const loadLocalPreference = (): CollectionPreference | null => {
    try {
      const stored = localStorage.getItem("collection_method_preference");
      if (stored) {
        const pref = JSON.parse(stored) as Partial<CollectionPreference>;
        if (pref && pref.defaultMethod) {
          return {
            defaultMethod: pref.defaultMethod,
            rememberChoice: pref.rememberChoice !== false,
            costWarningThreshold: pref.costWarningThreshold || 10.0,
          };
        }
      }
    } catch (e) {
      log.warn("加载本地偏好失败:", e);
    }
    return null;
  };

  /**
   * 加载用户偏好设置
   * 需求: 5.3, 7.3 - 实现偏好读取方法，优先从后端加载，失败时从本地存储加载
   *
   * @async
   * @returns {Promise<CollectionPreference|null>}
   * @throws {Error} 加载失败时抛出错误
   */
  const loadPreference = async () => {
    loadingPreference.value = true;
    error.value = null;

    // 默认偏好
    const defaultPreference: CollectionPreference = {
      defaultMethod: "auto",
      rememberChoice: true,
      costWarningThreshold: 10.0,
    };

    try {
      const response =
        (await api.dataCollection.getPreferences()) as unknown as ApiResponse<PreferenceBackendData>;

      if (response.status === "success" && response.data) {
        const d = response.data;
        const pref: CollectionPreference = {
          defaultMethod: d.default_method || d.defaultMethod || "auto",
          rememberChoice:
            d.remember_choice !== false && d.rememberChoice !== false,
          costWarningThreshold:
            d.cost_warning_threshold || d.costWarningThreshold || 10.0,
        };
        preference.value = pref;

        // 需求: 5.3 - 如果有保存的默认方式且记住选择，更新选中状态
        if (pref.defaultMethod && pref.rememberChoice) {
          selectedMethod.value = pref.defaultMethod;
        }

        return pref;
      } else {
        // 尝试从本地存储加载
        const localPref = loadLocalPreference();
        if (localPref && localPref.rememberChoice) {
          preference.value = localPref;
          if (localPref.defaultMethod) {
            selectedMethod.value = localPref.defaultMethod;
          }
          return localPref;
        }

        // 返回默认偏好
        preference.value = defaultPreference;
        return preference.value;
      }
    } catch (err) {
      log.error("从后端加载偏好设置失败:", err);
      error.value = err;

      // 需求: 5.3 - 后端失败时尝试从本地存储加载
      const localPref = loadLocalPreference();
      if (localPref && localPref.rememberChoice) {
        preference.value = localPref;
        if (localPref.defaultMethod) {
          selectedMethod.value = localPref.defaultMethod;
        }
        return localPref;
      }

      // 返回默认偏好
      preference.value = defaultPreference;
      return preference.value;
    } finally {
      loadingPreference.value = false;
    }
  };

  /**
   * 保存用户偏好设置
   * 需求: 5.1, 5.2, 7.3 - 实现偏好保存方法，同时保存到本地存储和后端
   *
   * @async
   * @param {Object} params - 偏好参数
   * @param {string} params.defaultMethod - 默认采集方式
   * @param {boolean} params.rememberChoice - 是否记住选择
   * @param {number} params.costWarningThreshold - 成本警告阈值
   * @returns {Promise<void>}
   * @throws {Error} 保存失败时抛出错误
   */
  const savePreference = async (params: SavePreferenceParams) => {
    loadingPreference.value = true;
    error.value = null;

    const preferenceData: CollectionPreference = {
      defaultMethod: params.defaultMethod || selectedMethod.value,
      rememberChoice: params.rememberChoice !== false,
      costWarningThreshold: params.costWarningThreshold || 10.0,
      savedAt: new Date().toISOString(),
    };

    // 需求: 5.2 - 先保存到本地存储（即使后端失败也能保留偏好）
    try {
      localStorage.setItem(
        "collection_method_preference",
        JSON.stringify(preferenceData),
      );
    } catch (e) {
      log.warn("保存到本地存储失败:", e);
    }

    try {
      // 需求: 5.1 - 保存到后端
      const response = (await api.dataCollection.savePreferences({
        default_method: preferenceData.defaultMethod,
        remember_choice: preferenceData.rememberChoice,
        cost_warning_threshold: preferenceData.costWarningThreshold,
      } as unknown as Parameters<
        typeof api.dataCollection.savePreferences
      >[0])) as unknown as ApiResponse<unknown>;

      if (response.status === "success") {
        // 更新本地偏好状态
        preference.value = preferenceData;

        return response.data;
      } else {
        throw new Error(response.message || "保存偏好失败");
      }
    } catch (err) {
      log.error("保存偏好设置到后端失败:", err);
      error.value = err;
      // 即使后端失败，本地存储已保存，不抛出错误
      // 更新本地偏好状态
      preference.value = preferenceData;
      log.warn("偏好已保存到本地存储，但后端保存失败");
    } finally {
      loadingPreference.value = false;
    }
  };

  /**
   * 清除用户偏好设置（重置为默认）
   * 需求: 5.4 - 提供"重新选择"按钮清除保存的偏好
   *
   * @async
   * @returns {Promise<void>}
   */
  const clearPreference = async () => {
    loadingPreference.value = true;
    error.value = null;

    // 需求: 5.4 - 先清除本地存储
    try {
      localStorage.removeItem("collection_method_preference");
    } catch (e) {
      log.warn("清除本地存储失败:", e);
    }

    try {
      // 尝试从服务器重置偏好
      try {
        await api.dataCollection.savePreferences({
          default_method: "auto",
          remember_choice: false,
          cost_warning_threshold: 10.0,
        } as unknown as Parameters<
          typeof api.dataCollection.savePreferences
        >[0]);
      } catch (e) {
        log.warn("服务器重置偏好失败:", e);
      }

      // 重置本地状态
      preference.value = {
        defaultMethod: "auto",
        rememberChoice: false,
        costWarningThreshold: 10.0,
      };
      selectedMethod.value = "auto";
    } catch (err) {
      log.error("清除偏好设置失败:", err);
      error.value = err;
      throw err;
    } finally {
      loadingPreference.value = false;
    }
  };

  // ==================== 连接测试方法 ====================

  /**
   * 测试服务连接
   * 需求: 7.1, 7.2, 7.3 - 实现连接测试方法
   *
   * @async
   * @param {string} serviceName - 服务名称
   * @returns {Promise<TestResult>}
   * @throws {Error} 测试失败时抛出错误
   */
  const testService = async (serviceName: string): Promise<TestResult> => {
    testingService.value = serviceName;
    testResults.value[serviceName] = null;
    error.value = null;

    try {
      const response =
        (await api.dataCollection.health()) as unknown as ApiResponse<{
          services: ServiceHealth[];
        }>;

      if (response.status === "success" && response.data?.services) {
        const serviceHealth = response.data.services.find(
          (s) => s.name === serviceName,
        );

        if (serviceHealth) {
          const result: TestResult = {
            success: serviceHealth.connected,
            message: serviceHealth.connected
              ? "连接成功"
              : serviceHealth.error || "连接失败",
            responseTime: serviceHealth.response_time_ms,
          };

          testResults.value[serviceName] = result;

          if (serviceHealth.connected) {
            ElMessage.success(
              `${serviceHealth.display_name || serviceName} 连接成功`,
            );
          } else {
            ElMessage.error(
              `${serviceHealth.display_name || serviceName} 连接失败: ${serviceHealth.error || "未知错误"}`,
            );
          }

          return result;
        } else {
          throw new Error(`未找到服务 ${serviceName} 的测试结果`);
        }
      } else {
        throw new Error(response.message || "健康检查失败");
      }
    } catch (err) {
      log.error("测试连接失败:", err);
      error.value = err;
      const errMsg = (err as Error)?.message || "测试失败";

      const result: TestResult = {
        success: false,
        message: errMsg,
        responseTime: null,
      };

      testResults.value[serviceName] = result;
      ElMessage.error(`测试连接失败: ${errMsg}`);

      return result;
    } finally {
      testingService.value = null;

      // 5秒后清除测试结果
      setTimeout(() => {
        testResults.value[serviceName] = null;
      }, 5000);
    }
  };

  /**
   * 测试所有服务连接
   *
   * @async
   * @returns {Promise<Object<string, TestResult>>}
   */
  const testAllServices = async () => {
    loading.value = true;
    error.value = null;

    try {
      const response =
        (await api.dataCollection.health()) as unknown as ApiResponse<{
          services: ServiceHealth[];
        }>;

      if (response.status === "success" && response.data?.services) {
        const results: Record<string, TestResult> = {};

        for (const serviceHealth of response.data.services) {
          results[serviceHealth.name] = {
            success: serviceHealth.connected,
            message: serviceHealth.connected
              ? "连接成功"
              : serviceHealth.error || "连接失败",
            responseTime: serviceHealth.response_time_ms,
          };
        }

        testResults.value = results;
        return results;
      } else {
        throw new Error(response.message || "健康检查失败");
      }
    } catch (err) {
      log.error("测试所有服务失败:", err);
      error.value = err;
      throw err;
    } finally {
      loading.value = false;
    }
  };

  // ==================== 辅助方法 ====================

  /**
   * 初始化 - 加载服务状态和偏好设置
   *
   * @async
   * @returns {Promise<void>}
   */
  const initialize = async () => {
    loading.value = true;
    error.value = null;

    try {
      // 并行加载服务状态和偏好设置
      await Promise.all([loadServiceStatus(), loadPreference()]);
    } catch (err) {
      log.error("初始化失败:", err);
      error.value = err;
    } finally {
      loading.value = false;
    }
  };

  /**
   * 刷新所有数据
   *
   * @async
   * @returns {Promise<void>}
   */
  const refresh = async () => {
    await initialize();
  };

  /**
   * 选择采集方式
   *
   * @param {string} method - 采集方式
   * @param {boolean} remember - 是否记住选择
   */
  const selectMethod = (method: string, remember = false) => {
    selectedMethod.value = method;

    if (remember) {
      savePreference({
        defaultMethod: method,
        rememberChoice: true,
        costWarningThreshold: preference.value?.costWarningThreshold || 10.0,
      }).catch((err) => {
        log.warn("保存偏好失败:", err);
      });
    }
  };

  /**
   * 获取服务显示名称
   *
   * @param {string} serviceName - 服务名称
   * @returns {string}
   */
  const getServiceDisplayName = (serviceName: string): string => {
    const service = serviceStatus.value.find((s) => s.name === serviceName);
    return service?.displayName || serviceName;
  };

  /**
   * 清理资源
   */
  const cleanup = () => {
    serviceStatus.value = [];
    costEstimate.value = null;
    preference.value = null;
    testResults.value = {};
    error.value = null;
  };

  // ==================== 返回值 ====================

  return {
    // 状态
    serviceStatus,
    selectedMethod,
    costEstimate,
    preference,
    loading,
    loadingServiceStatus,
    loadingCostEstimate,
    loadingPreference,
    testingService,
    testResults,
    error,

    // 计算属性
    hasAnyServiceConfigured,
    configuredServicesCount,

    // 方法
    loadServiceStatus,
    estimateCost,
    loadPreference,
    savePreference,
    clearPreference,
    testService,
    testAllServices,
    initialize,
    refresh,
    selectMethod,
    getServiceByMethod,
    isMethodAvailable,
    getServiceDisplayName,
    cleanup,
  };
}

export default useCollectionMethod;
