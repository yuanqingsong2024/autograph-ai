import { ref, reactive, computed } from "vue";
import { service } from "@/api";
import { ElMessage } from "element-plus";
import { createLogger } from "@/utils/logger";
const log = createLogger("useServiceConfig");

/**
 * Service Configuration Composable
 *
 * Manages the state and operations for external API service configurations.
 * Handles loading, saving, and testing connection for services like Juhe, Jina, and Dify.
 *
 * @returns {Object} Service config state and methods
 */
export function useServiceConfig() {
  /**
   * List of supported services with their definition and state
   * @type {import('vue').Ref<Array>}
   */
  const services = ref([
    {
      id: "juhe",
      name: "聚合数据",
      description: "提供微博、知乎、百度等平台的热搜数据",
      icon: "📊",
      color: "#409EFF",
      required_fields: ["api_key"],
      optional_fields: [],
      field_hints: { api_key: "从聚合数据官网获取的API Key" },
      configured: false,
      configuredAt: null,
      lastTestTime: null,
      lastTestResult: null,
    },
    {
      id: "jina",
      name: "Jina Reader",
      description: "AI智能网页内容提取服务（免费版每天20次）",
      icon: "🤖",
      color: "#67C23A",
      required_fields: [],
      optional_fields: ["api_key"],
      field_hints: {
        api_key: "留空使用免费版（每天20次），或填入API Key使用付费版",
      },
      configured: false,
      configuredAt: null,
      lastTestTime: null,
      lastTestResult: null,
    },
    {
      id: "dify",
      name: "Dify智能体",
      description: "AI内容优化和分析服务",
      icon: "✨",
      color: "#E6A23C",
      required_fields: ["api_key"],
      optional_fields: ["agent_id"],
      field_hints: {
        api_key: "Dify平台的API Key",
        agent_id: "智能体ID（可选，用于指定特定智能体）",
      },
      configured: false,
      configuredAt: null,
      lastTestTime: null,
      lastTestResult: null,
    },
  ]);

  const configs = reactive({
    juhe: { api_key: "" },
    jina: { api_key: "" },
    dify: { api_key: "", agent_id: "" },
  });

  const expandedServices = reactive({ juhe: false, jina: false, dify: false });
  const testing = reactive({ juhe: false, jina: false, dify: false });
  const saving = ref(false);

  const configuredCount = computed(
    () => services.value.filter((s) => s.configured).length,
  );

  function toggleExpand(serviceId) {
    expandedServices[serviceId] = !expandedServices[serviceId];
  }

  function expandService(serviceId) {
    expandedServices[serviceId] = true;
  }

  async function loadConfigs() {
    try {
      const response = await service.get("/api/api-config");
      if (response?.status === "success" && response.data) {
        for (const item of response.data) {
          if (configs[item.service]) {
            const serviceObj = services.value.find(
              (s) => s.id === item.service,
            );
            if (serviceObj) serviceObj.configured = item.configured;
            if (item.configured) {
              try {
                const detail = await service.get(
                  `/api/api-config/${item.service}`,
                );
                if (detail?.status === "success" && detail.data) {
                  if (detail.data.agent_id)
                    configs[item.service].agent_id = detail.data.agent_id;
                  if (detail.data.base_url)
                    configs[item.service].base_url = detail.data.base_url;
                }
              } catch (e) {
                log.error(`获取${item.service}详细配置失败:`, e);
              }
            }
          }
        }
      }
    } catch (error) {
      log.error("加载API配置失败:", error);
      ElMessage.error("加载API配置失败");
    }
  }

  async function testConnection(serviceId) {
    const serviceObj = services.value.find((s) => s.id === serviceId);
    if (!serviceObj?.configured) {
      ElMessage.warning("请先保存配置后再测试");
      return;
    }
    testing[serviceId] = true;
    try {
      const response = await service.post(`/api/api-config/test/${serviceId}`);
      const testTime = new Date().toISOString();

      if (response?.status === "success" && response.data?.valid) {
        serviceObj.lastTestTime = testTime;
        serviceObj.lastTestResult = true;
        ElMessage.success(`${serviceObj.name} API连接测试成功`);
      } else {
        serviceObj.lastTestTime = testTime;
        serviceObj.lastTestResult = false;
        ElMessage.error(
          response.message || `${serviceObj.name} API连接测试失败`,
        );
      }
    } catch (error) {
      serviceObj.lastTestTime = new Date().toISOString();
      serviceObj.lastTestResult = false;
      ElMessage.error(
        "测试连接失败: " +
          (error.response?.data?.detail || error.message || "未知错误"),
      );
    } finally {
      testing[serviceId] = false;
    }
  }

  async function testConnectionAfterSave(serviceId) {
    const serviceObj = services.value.find((s) => s.id === serviceId);
    if (!serviceObj?.configured) return;

    testing[serviceId] = true;
    try {
      const response = await service.post(`/api/api-config/test/${serviceId}`);
      const testTime = new Date().toISOString();

      if (response?.status === "success" && response.data?.valid) {
        serviceObj.lastTestTime = testTime;
        serviceObj.lastTestResult = true;
        ElMessage.success(`${serviceObj.name} API密钥验证成功`);
      } else {
        serviceObj.lastTestTime = testTime;
        serviceObj.lastTestResult = false;
        ElMessage.warning(`${serviceObj.name} API密钥验证失败，请检查配置`);
      }
    } catch (error) {
      serviceObj.lastTestTime = new Date().toISOString();
      serviceObj.lastTestResult = false;
      ElMessage.warning(
        `${serviceObj.name} API密钥验证失败: ${error.message || "未知错误"}`,
      );
    } finally {
      testing[serviceId] = false;
    }
  }

  async function saveConfig(serviceId) {
    const serviceObj = services.value.find((s) => s.id === serviceId);

    // Jina特殊处理：允许空配置
    if (serviceId === "jina") {
      if (!serviceObj.configured && !configs[serviceId].api_key) {
        ElMessage.info("将使用 Jina Reader 免费版（每天20次）");
      }
    } else {
      // 其他服务需要验证必填字段
      if (serviceObj?.configured && !configs[serviceId].api_key) {
        const hasOther =
          configs[serviceId].agent_id || configs[serviceId].base_url;
        if (!hasOther) {
          ElMessage.info("没有需要更新的配置项");
          return;
        }
      } else if (
        !serviceObj?.required_fields?.every((f) => configs[serviceId][f])
      ) {
        ElMessage.warning("请先完成必填配置项");
        return;
      }
    }

    saving.value = true;
    try {
      const response = await service.post("/api/api-config", {
        service: serviceId,
        ...configs[serviceId],
      });
      if (response?.status === "success") {
        ElMessage.success(response.message || "配置保存成功");
        await loadConfigs();
        if (serviceObj) {
          serviceObj.configured = true;
          serviceObj.configuredAt = new Date().toISOString();
        }

        setTimeout(async () => {
          await testConnectionAfterSave(serviceId);
        }, 500);
      } else {
        ElMessage.error(response.message || "配置保存失败");
      }
    } catch (error) {
      ElMessage.error("保存配置失败: " + (error.message || "未知错误"));
    } finally {
      saving.value = false;
    }
  }

  return {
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
  };
}
