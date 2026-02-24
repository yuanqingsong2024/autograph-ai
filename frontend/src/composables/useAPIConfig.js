/**
 * useAPIConfig - API配置逻辑组合式函数
 *
 * 管理第三方API服务的配置、测试和自动保存功能。
 * 支持多个服务（聚合数据、Jina Reader、Dify智能体）的配置管理。
 *
 * @module composables/useAPIConfig
 * @returns {Object} API配置相关的状态和方法
 *
 * @typedef {Object} APIService
 * @property {string} id - 服务ID (juhe, jina, dify)
 * @property {string} name - 服务名称
 * @property {string} description - 服务描述
 * @property {string} icon - 服务图标emoji
 * @property {string} color - 主题色
 * @property {boolean} configured - 是否已配置
 * @property {Array<string>} required_fields - 必填字段列表
 *
 * @typedef {Object} ServiceConfig
 * @property {string} [api_key] - API密钥
 * @property {string} [api_secret] - API密钥（聚合数据）
 * @property {string} [agent_id] - 智能体ID（Dify）
 * @property {string} [base_url] - 基础URL
 *
 * @typedef {Object} AutoSaveStatus
 * @property {boolean} isSaving - 是否正在保存
 * @property {string|null} error - 错误信息
 *
 * @returns {Ref<Array<APIService>>} services - 服务列表
 * @returns {Reactive<Object>} configs - 配置数据 {juhe, jina, dify}
 * @returns {Reactive<Object>} testing - 测试状态 {juhe, jina, dify}
 * @returns {Reactive<Object>} expandedServices - 展开状态（手风琴模式）
 * @returns {Ref<boolean>} saving - 保存状态
 * @returns {Computed<number>} configuredServicesCount - 已配置服务数量
 * @returns {Reactive<Object>} autoSaveStatus - 自动保存状态
 *
 * @returns {Function} loadConfigs - 加载所有配置
 *   @async
 *   @returns {Promise<void>}
 *   @throws {Error} 加载失败时抛出错误
 *   @description 从服务器加载所有API配置
 *
 * @returns {Function} saveConfig - 保存单个服务配置
 *   @async
 *   @param {string} serviceId - 服务ID
 *   @returns {Promise<void>}
 *   @throws {Error} 保存失败时抛出错误
 *   @description 保存指定服务的配置到服务器
 *
 * @returns {Function} saveAllConfigs - 保存所有已配置的服务
 *   @async
 *   @returns {Promise<void>}
 *   @throws {Error} 保存失败时抛出错误
 *   @description 批量保存所有已配置的服务
 *
 * @returns {Function} testConnection - 测试API连接
 *   @async
 *   @param {string} serviceId - 服务ID
 *   @returns {Promise<{success: boolean, message: string}>}
 *   @throws {Error} 测试失败时抛出错误
 *   @description 测试指定服务的API连接是否正常
 *
 * @returns {Function} toggleServiceExpand - 切换服务展开状态（手风琴模式）
 *   @param {string} serviceId - 服务ID
 *   @returns {void}
 *   @description 在手风琴模式下切换服务的展开/折叠状态
 *
 * @returns {Function} isServiceConfigured - 判断服务是否已配置
 *   @param {string} serviceId - 服务ID
 *   @returns {boolean} 是否已配置
 *   @description 检查服务的所有必填字段是否都已填写
 *
 * @returns {Function} updateServiceStatus - 更新服务配置状态
 *   @param {string} serviceId - 服务ID
 *   @returns {void}
 *   @description 根据当前配置更新服务的configured状态
 *
 * @returns {Function} setupAutoSave - 设置自动保存
 *   @returns {void}
 *   @description 为所有服务设置自动保存功能
 *
 * @returns {Function} getSaveStatus - 获取保存状态
 *   @param {string} serviceId - 服务ID
 *   @returns {AutoSaveStatus} 保存状态对象
 *   @description 获取指定服务的自动保存状态
 *
 * @returns {Function} saveNow - 立即保存
 *   @async
 *   @returns {Promise<void>}
 *   @description 立即保存所有配置，不等待防抖延迟
 *
 * @example
 * // 基本使用
 * import { useAPIConfig } from '@/composables/useAPIConfig'
 *
 * export default {
 *   setup() {
 *     const {
 *       services,
 *       configs,
 *       testing,
 *       expandedServices,
 *       loadConfigs,
 *       saveConfig,
 *       testConnection,
 *       toggleServiceExpand,
 *       setupAutoSave
 *     } = useAPIConfig()
 *
 *     onMounted(async () => {
 *       await loadConfigs()
 *       setupAutoSave()
 *     })
 *
 *     const handleSave = async (serviceId) => {
 *       await saveConfig(serviceId)
 *     }
 *
 *     const handleTest = async (serviceId) => {
 *       const result = await testConnection(serviceId)
 *       if (result.success) {
 *         console.log('连接成功')
 *       }
 *     }
 *
 *     return {
 *       services,
 *       configs,
 *       testing,
 *       expandedServices,
 *       handleSave,
 *       handleTest,
 *       toggleServiceExpand
 *     }
 *   }
 * }
 */
import {
  ref,
  reactive,
  computed,
  onMounted,
  onBeforeUnmount,
  watch,
} from "vue";
import { ElMessage } from "element-plus";
import service from "@/utils/request";
import { useAutoSave } from "./useAutoSave";

export function useAPIConfig() {
  // 初始化自动保存
  const {
    registerAutoSave,
    saveNow,
    getSaveStatus,
    setPreference,
    getPreference,
    onCrossTabSync,
  } = useAutoSave();

  // 服务列表
  const services = ref([
    {
      id: "juhe",
      name: "聚合数据",
      description: "提供新闻、天气等多种数据API",
      icon: "📊",
      color: "#409EFF",
      configured: false,
      required_fields: ["api_key"],
    },
    {
      id: "jina",
      name: "Jina Reader",
      description: "网页内容提取和解析服务",
      icon: "📖",
      color: "#67C23A",
      configured: false,
      required_fields: [], // Jina可以使用免费版，不强制要求API密钥
    },
    {
      id: "dify",
      name: "Dify智能体",
      description: "AI智能体对话和内容生成",
      icon: "🤖",
      color: "#E6A23C",
      configured: false,
      required_fields: ["api_key"],
    },
  ]);

  // 配置数据
  const configs = reactive({
    juhe: {
      api_key: "",
      api_secret: "",
    },
    jina: {
      api_key: "",
      base_url: "",
    },
    dify: {
      api_key: "",
      agent_id: "",
      base_url: "",
    },
  });

  // 测试状态
  const testing = reactive({
    juhe: false,
    jina: false,
    dify: false,
  });

  // 展开状态
  const expandedServices = reactive({
    juhe: false,
    jina: false,
    dify: false,
  });

  // 保存状态
  const saving = ref(false);

  // 自动保存状态
  const autoSaveStatus = reactive({
    juhe: { isSaving: false, error: null },
    jina: { isSaving: false, error: null },
    dify: { isSaving: false, error: null },
  });

  // 自动保存触发函数
  const autoSaveTriggers = reactive({
    juhe: null,
    jina: null,
    dify: null,
  });

  // 计算已配置的服务数量
  const configuredServicesCount = computed(() => {
    return services.value.filter((s) => s.configured).length;
  });

  /**
   * 判断服务是否已配置
   */
  const isServiceConfigured = (serviceId) => {
    const service = services.value.find((s) => s.id === serviceId);
    if (!service) return false;

    // 检查必填字段
    for (const field of service.required_fields) {
      if (!configs[serviceId][field]) {
        return false;
      }
    }

    return true;
  };

  /**
   * 更新服务状态
   */
  const updateServiceStatus = (serviceId) => {
    const service = services.value.find((s) => s.id === serviceId);
    if (service) {
      service.configured = isServiceConfigured(serviceId);
    }
  };

  /**
   * 加载配置
   */
  const loadConfigs = async () => {
    try {
      const response = await service.get("/api/api-config");

      if (response && response.status === "success" && response.data) {
        // 更新配置数据
        for (const item of response.data) {
          if (configs[item.service]) {
            // 如果已配置，获取详细信息
            if (item.configured) {
              try {
                const detailResponse = await service.get(
                  `/api/api-config/${item.service}`,
                );
                if (
                  detailResponse &&
                  detailResponse.status === "success" &&
                  detailResponse.data
                ) {
                  const detail = detailResponse.data;

                  // 设置非敏感字段
                  if (detail.agent_id) {
                    configs[item.service].agent_id = detail.agent_id;
                  }
                  if (detail.base_url) {
                    configs[item.service].base_url = detail.base_url;
                  }
                }
              } catch (error) {
                console.error(`获取${item.service}详细配置失败:`, error);
              }
            }

            // 更新配置状态
            const serviceObj = services.value.find(
              (s) => s.id === item.service,
            );
            if (serviceObj) {
              serviceObj.configured = item.configured;
            }
          }
        }
      }
    } catch (error) {
      console.error("加载API配置失败:", error);
      ElMessage.error("加载API配置失败");
    }
  };

  /**
   * 测试连接
   */
  const testConnection = async (serviceId) => {
    // 检查配置是否已保存
    const serviceObj = services.value.find((s) => s.id === serviceId);
    if (!serviceObj || !serviceObj.configured) {
      ElMessage.warning("请先保存配置后再测试");
      return;
    }

    testing[serviceId] = true;

    try {
      const response = await service.post(`/api/api-config/test/${serviceId}`);

      if (
        response &&
        response.status === "success" &&
        response.data &&
        response.data.valid
      ) {
        ElMessage.success(`${serviceObj.name} API连接测试成功`);
        return { success: true, message: "API连接测试成功" };
      } else {
        ElMessage.error(
          response.message || `${serviceObj.name} API连接测试失败`,
        );
        return {
          success: false,
          message: response.message || "API连接测试失败",
        };
      }
    } catch (error) {
      console.error("测试连接失败:", error);
      const errorMsg =
        error.response?.data?.detail || error.message || "未知错误";
      ElMessage.error("测试连接失败: " + errorMsg);
      return { success: false, message: errorMsg };
    } finally {
      testing[serviceId] = false;
    }
  };

  /**
   * 保存单个配置
   */
  const saveConfig = async (serviceId) => {
    const serviceObj = services.value.find((s) => s.id === serviceId);

    // Jina Reader 特殊处理：允许空配置（使用免费版）
    if (serviceId === "jina") {
      if (!serviceObj.configured && !configs[serviceId].api_key) {
        ElMessage.info("将使用 Jina Reader 免费版（每天20次）");
      }
    } else {
      // 其他服务的验证逻辑
      if (serviceObj && serviceObj.configured && !configs[serviceId].api_key) {
        const hasOtherFields =
          configs[serviceId].agent_id || configs[serviceId].base_url;
        if (!hasOtherFields) {
          ElMessage.info("没有需要更新的配置项");
          return;
        }
      } else if (!isServiceConfigured(serviceId)) {
        ElMessage.warning("请先完成必填配置项");
        return;
      }
    }

    saving.value = true;

    try {
      const configData = {
        service: serviceId,
        ...configs[serviceId],
      };

      const response = await service.post("/api/api-config", configData);

      if (response && response.status === "success") {
        ElMessage.success(response.message || "配置保存成功");

        // 重新加载配置状态
        await loadConfigs();

        // 确保服务状态已更新为已配置
        if (serviceObj) {
          serviceObj.configured = true;
        }
      } else {
        ElMessage.error(response.message || "配置保存失败");
      }
    } catch (error) {
      console.error("保存配置失败:", error);
      ElMessage.error("保存配置失败: " + (error.message || "未知错误"));
    } finally {
      saving.value = false;
    }
  };

  /**
   * 执行自动保存
   */
  const performAutoSave = async (serviceId, data) => {
    try {
      const configData = {
        service: serviceId,
        ...data,
      };

      const response = await service.post("/api/api-config", configData);

      if (response && response.status === "success") {
        // 重新加载配置状态
        await loadConfigs();

        // 更新服务状态
        const serviceObj = services.value.find((s) => s.id === serviceId);
        if (serviceObj) {
          serviceObj.configured = isServiceConfigured(serviceId);
        }

        return true;
      } else {
        throw new Error(response.message || "配置保存失败");
      }
    } catch (error) {
      console.error(`自动保存配置失败 (${serviceId}):`, error);
      throw error;
    }
  };

  /**
   * 设置自动保存
   */
  const setupAutoSave = () => {
    // 为每个服务设置自动保存
    services.value.forEach((service) => {
      const serviceId = service.id;

      // 注册自动保存
      autoSaveTriggers[serviceId] = registerAutoSave(
        `api_config_${serviceId}`,
        (data) => performAutoSave(serviceId, data),
        {
          debounceDelay: 2000,
          onSaveStart: () => {
            autoSaveStatus[serviceId].isSaving = true;
            autoSaveStatus[serviceId].error = null;
          },
          onSaveSuccess: () => {
            autoSaveStatus[serviceId].isSaving = false;
            autoSaveStatus[serviceId].error = null;
          },
          onSaveError: (error) => {
            autoSaveStatus[serviceId].isSaving = false;
            autoSaveStatus[serviceId].error = error.message;
          },
          onCrossTabUpdate: (value) => {
            // 从其他标签页接收更新
            Object.assign(configs[serviceId], value);
            ElMessage.info(`${service.name} 配置已在其他标签页更新`);
          },
        },
      );

      // 监听配置变化，触发自动保存
      watch(
        () => configs[serviceId],
        (newValue) => {
          if (autoSaveTriggers[serviceId]) {
            autoSaveTriggers[serviceId](newValue);
          }
        },
        { deep: true },
      );

      // 监听跨标签页同步
      onCrossTabSync(`api_config_${serviceId}`, (value, source) => {
        Object.assign(configs[serviceId], value);
      });
    });
  };

  /**
   * 保存所有配置
   */
  const saveAllConfigs = async () => {
    const configuredServices = services.value.filter((s) =>
      isServiceConfigured(s.id),
    );

    if (configuredServices.length === 0) {
      ElMessage.warning("没有需要保存的配置");
      return;
    }

    saving.value = true;

    try {
      const promises = configuredServices.map((s) => saveConfig(s.id));
      await Promise.all(promises);
      ElMessage.success("所有配置保存成功");
    } catch (error) {
      console.error("保存所有配置失败:", error);
      ElMessage.error("保存所有配置失败");
    } finally {
      saving.value = false;
    }
  };

  /**
   * 切换服务展开状态(手风琴模式)
   */
  const toggleServiceExpand = (serviceId) => {
    const currentState = expandedServices[serviceId];

    // 关闭所有其他服务
    Object.keys(expandedServices).forEach((key) => {
      expandedServices[key] = false;
    });

    // 切换当前服务的状态
    expandedServices[serviceId] = !currentState;
  };

  // 组件挂载时加载配置和设置自动保存
  onMounted(() => {
    loadConfigs();
    setupAutoSave();
  });

  // 组件卸载时清理
  onBeforeUnmount(() => {
    // 清理自动保存
    Object.values(autoSaveTriggers).forEach((trigger) => {
      if (trigger) {
        // 清理监听器
      }
    });
  });

  return {
    services,
    configs,
    testing,
    expandedServices,
    saving,
    configuredServicesCount,
    autoSaveStatus,
    loadConfigs,
    saveConfig,
    saveAllConfigs,
    testConnection,
    toggleServiceExpand,
    isServiceConfigured,
    updateServiceStatus,
    setupAutoSave,
    getSaveStatus,
    saveNow,
  };
}
