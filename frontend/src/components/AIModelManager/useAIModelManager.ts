import { ref, reactive, computed, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import { getPlatformInfo } from "@/config/platformInfoConfig";
import { createLogger } from "@/utils/logger";

const log = createLogger("AIModelManager");

/**
 * AI 模型管理 Composable
 * 封装模型 CRUD、表单验证、连接测试等全部业务逻辑
 */
export function useAIModelManager() {
  // ==================== 响应式数据 ====================
  const models = ref([]);
  const loading = ref(false);
  const dialogVisible = ref(false);
  const dialogTitle = ref("添加AI模型");
  const isEdit = ref(false);
  const submitting = ref(false);
  const testingCurrent = ref(false);
  const testingModels = ref({});
  const formRef = ref(null);
  const loadingApiKey = ref(false);
  const loadingSecretKey = ref(false);
  const advancedExpanded = ref([]);

  // 表单数据
  const formData = reactive({
    model_name: "",
    display_name: "",
    provider: "qwen",
    api_key: "",
    secret_key: "",
    base_url: "",
    model_type: "",
    max_tokens: 2000,
    temperature: 0.7,
    cost_per_1k_tokens: 0.0,
    is_default: false,
    is_enabled: true,
  });

  // ==================== Computed ====================

  const currentPlatformInfo = computed(() => {
    return getPlatformInfo(formData.provider);
  });

  const rules = computed(() => {
    const baseRules = {
      provider: [
        { required: true, message: "请选择AI服务商", trigger: "change" },
      ],
      model_name: [
        { required: true, message: "请输入模型名称", trigger: "blur" },
        {
          min: 1,
          max: 100,
          message: "长度在 1 到 100 个字符",
          trigger: "blur",
        },
        {
          pattern: /^[a-zA-Z0-9_-]+$/,
          message: "只能包含字母、数字、下划线和连字符",
          trigger: "blur",
        },
      ],
      display_name: [
        { required: true, message: "请输入显示名称", trigger: "blur" },
        {
          min: 1,
          max: 200,
          message: "长度在 1 到 200 个字符",
          trigger: "blur",
        },
      ],
      api_key: [
        { required: !isEdit.value, message: "请输入API密钥", trigger: "blur" },
        {
          min: 10,
          message: "API密钥长度至少10个字符",
          trigger: "blur",
          validator: (rule, value, callback) => {
            if (!value && isEdit.value) {
              callback();
            } else if (value && value.length < 10) {
              callback(new Error("API密钥长度至少10个字符"));
            } else {
              callback();
            }
          },
        },
      ],
      model_type: [
        { required: true, message: "请输入模型类型", trigger: "blur" },
        { min: 1, max: 50, message: "长度在 1 到 50 个字符", trigger: "blur" },
      ],
    };

    if (formData.provider === "wenxin") {
      baseRules.secret_key = [
        {
          required: !isEdit.value,
          message: "请输入Secret密钥",
          trigger: "blur",
        },
        {
          validator: (rule, value, callback) => {
            if (!value && isEdit.value) {
              callback();
            } else if (value && value.length < 10) {
              callback(new Error("Secret密钥长度至少10个字符"));
            } else {
              callback();
            }
          },
          trigger: "blur",
        },
      ];
    }

    return baseRules;
  });

  // ==================== 工具函数 ====================

  const getProviderLabel = (provider) => {
    const labels = {
      qwen: "通义千问",
      wenxin: "文心一言",
      zhipu: "智谱AI",
      deepseek: "DeepSeek",
      doubao: "火山引擎(豆包)",
      moonshot: "月之暗面",
      baichuan: "百川智能",
      minimax: "MiniMax",
      openai: "OpenAI",
      anthropic: "Anthropic",
      google: "Google",
      meta: "Meta",
      mistral: "Mistral AI",
      cohere: "Cohere",
      custom: "自定义",
    };
    return labels[provider] || provider;
  };

  const getProviderTagType = (provider) => {
    const types = {
      qwen: "primary",
      wenxin: "success",
      zhipu: "warning",
      deepseek: "danger",
      doubao: "primary",
      moonshot: "info",
      openai: "primary",
      anthropic: "success",
      google: "warning",
      custom: "info",
    };
    return types[provider] || "info";
  };

  // ==================== CRUD 操作 ====================

  const loadModels = async () => {
    loading.value = true;
    try {
      log.debug("开始加载模型列表...");
      const res = await api.aiModels.getModels();
      log.debug("API返回数据:", res);
      if (res.success && res.data && res.data.models) {
        models.value = res.data.models;
      } else {
        models.value = [];
        log.warn("API返回数据格式不正确:", res);
      }
    } catch (error) {
      log.error("加载模型列表失败:", error);
      ElMessage({
        message:
          error.response?.data?.message || error.message || "加载模型列表失败",
        type: "error",
        duration: 5000,
        showClose: true,
      });
      models.value = [];
    } finally {
      loading.value = false;
    }
  };

  const showAddDialog = () => {
    isEdit.value = false;
    dialogTitle.value = "添加AI模型";
    resetForm();
    dialogVisible.value = true;
  };

  const editModel = (model) => {
    isEdit.value = true;
    dialogTitle.value = "编辑AI模型";
    Object.assign(formData, {
      model_name: model.model_name,
      display_name: model.display_name,
      provider: model.provider,
      api_key: "",
      secret_key: "",
      base_url: model.base_url || "",
      model_type: model.model_type,
      max_tokens: model.max_tokens,
      temperature: model.temperature,
      cost_per_1k_tokens: model.cost_per_1k_tokens,
      is_default: model.is_default,
      is_enabled: model.is_enabled,
    });
    dialogVisible.value = true;
  };

  const resetForm = () => {
    Object.assign(formData, {
      model_name: "",
      display_name: "",
      provider: "qwen",
      api_key: "",
      secret_key: "",
      base_url: "",
      model_type: "",
      max_tokens: 2000,
      temperature: 0.7,
      cost_per_1k_tokens: 0.0,
      is_default: false,
      is_enabled: true,
    });
    if (formRef.value) {
      formRef.value.clearValidate();
    }
  };

  // ==================== 提供商变更处理 ====================

  const onProviderChange = (provider) => {
    const defaultModels = {
      qwen: "qwen-turbo",
      wenxin: "ernie-bot-turbo",
      zhipu: "glm-4",
      deepseek: "deepseek-chat",
      doubao: "doubao-pro-4k",
      moonshot: "moonshot-v1-8k",
      baichuan: "baichuan2-turbo",
      minimax: "abab5.5-chat",
      openai: "gpt-3.5-turbo",
      anthropic: "claude-3-sonnet-20240229",
      google: "gemini-pro",
      meta: "llama-2-70b-chat",
      mistral: "mistral-medium",
      cohere: "command",
    };
    const defaultModel = defaultModels[provider] || "";
    formData.model_type = defaultModel;

    if (!isEdit.value) {
      const previousDefaults = Object.values(defaultModels);
      if (
        !formData.model_name ||
        previousDefaults.includes(formData.model_name)
      ) {
        formData.model_name = defaultModel;
      }
      autoGenerateDisplayName();
    }
  };

  const autoGenerateDisplayName = () => {
    if (!formData.provider || !formData.model_type) return;
    const providerNames = {
      qwen: "通义千问",
      wenxin: "文心一言",
      zhipu: "智谱AI",
      deepseek: "DeepSeek",
      doubao: "豆包(火山)",
      moonshot: "Kimi",
      baichuan: "百川",
      minimax: "MiniMax",
      openai: "OpenAI",
      anthropic: "Claude",
      google: "Gemini",
      meta: "Llama",
      mistral: "Mistral",
      cohere: "Cohere",
      custom: "自定义",
    };
    const providerName = providerNames[formData.provider] || formData.provider;
    formData.display_name = `${providerName} ${formData.model_type.toUpperCase()}`;
  };

  // ==================== 提交/删除/设置默认 ====================

  const submitForm = async () => {
    if (!formRef.value) return;
    try {
      await formRef.value.validate();
    } catch {
      const firstErrorField = document.querySelector(".el-form-item.is-error");
      if (firstErrorField) {
        firstErrorField.scrollIntoView({ behavior: "smooth", block: "center" });
      }
      ElMessage.warning("请完善表单信息");
      return;
    }

    submitting.value = true;
    try {
      const submitData = { ...formData };
      if (isEdit.value && !submitData.api_key) delete submitData.api_key;
      if (isEdit.value && !submitData.secret_key) delete submitData.secret_key;

      if (isEdit.value) {
        await api.aiModels.updateModel(formData.model_name, submitData);
        ElMessage({ message: "模型更新成功", type: "success", duration: 3000 });
      } else {
        await api.aiModels.createModel(submitData);
        ElMessage({ message: "模型添加成功", type: "success", duration: 3000 });
      }

      submitting.value = false;
      dialogVisible.value = false;
      await loadModels();
    } catch (error) {
      log.error("保存模型失败:", error);
      ElMessage({
        message: error.response?.data?.message || error.message || "操作失败",
        type: "error",
        duration: 5000,
        showClose: true,
      });
      submitting.value = false;
    }
  };

  const deleteModel = async (model) => {
    if (model.is_default) {
      ElMessage({
        message: "无法删除默认模型，请先设置其他模型为默认",
        type: "warning",
        duration: 4000,
        showClose: true,
      });
      return;
    }
    try {
      await ElMessageBox.confirm(
        `确定要删除模型"${model.display_name}"吗？此操作不可恢复。`,
        "删除确认",
        {
          confirmButtonText: "确定",
          cancelButtonText: "取消",
          type: "warning",
        },
      );
      await api.aiModels.deleteModel(model.model_name);
      ElMessage({ message: "模型删除成功", type: "success", duration: 3000 });
      await loadModels();
    } catch (error) {
      if (error !== "cancel") {
        log.error("删除模型失败:", error);
        ElMessage({
          message: error.response?.data?.message || error.message || "删除失败",
          type: "error",
          duration: 5000,
          showClose: true,
        });
      }
    }
  };

  const setDefault = async (modelName) => {
    try {
      await api.aiModels.setDefaultModel(modelName);
      ElMessage({
        message: "默认模型设置成功",
        type: "success",
        duration: 3000,
      });
      await loadModels();
    } catch (error) {
      log.error("设置默认模型失败:", error);
      ElMessage({
        message: error.response?.data?.message || error.message || "设置失败",
        type: "error",
        duration: 5000,
        showClose: true,
      });
    }
  };

  // ==================== 连接测试 ====================

  const testModel = async (modelName) => {
    testingModels.value[modelName] = true;
    try {
      const res = await api.aiModels.testModel(modelName);
      if (res.success && res.data && res.data.is_available) {
        ElMessage({
          message: `连接测试成功 (响应时间: ${res.data.response_time?.toFixed(2) || "未知"}s)`,
          type: "success",
          duration: 3000,
        });
      } else {
        ElMessage({
          message: res.data?.message || "连接测试失败",
          type: "error",
          duration: 5000,
          showClose: true,
        });
      }
    } catch (error) {
      log.error("测试连接失败:", error);
      ElMessage({
        message: error.response?.data?.message || error.message || "测试失败",
        type: "error",
        duration: 5000,
        showClose: true,
      });
    } finally {
      testingModels.value[modelName] = false;
    }
  };

  const handleDialogClose = () => {
    if (submitting.value || testingCurrent.value) {
      ElMessage({
        message: "操作进行中,请稍候...",
        type: "warning",
        duration: 2000,
      });
      return;
    }
    dialogVisible.value = false;
    resetForm();
  };

  const testCurrentModel = async () => {
    if (!formRef.value) return;
    try {
      await formRef.value.validate();
    } catch {
      ElMessage({
        message: "请先完善表单信息",
        type: "warning",
        duration: 3000,
      });
      return;
    }

    testingCurrent.value = true;
    try {
      if (!isEdit.value) {
        ElMessage({
          message: "请先保存模型后再测试连接",
          type: "info",
          duration: 3000,
        });
        testingCurrent.value = false;
        return;
      }
      const res = await api.aiModels.testModel(formData.model_name);
      if (res.success && res.data && res.data.is_available) {
        ElMessage({
          message: `连接测试成功 (响应时间: ${res.data.response_time?.toFixed(2) || "未知"}s)`,
          type: "success",
          duration: 3000,
        });
      } else {
        ElMessage({
          message: res.data?.message || "连接测试失败",
          type: "error",
          duration: 5000,
          showClose: true,
        });
      }
    } catch (error) {
      log.error("测试连接失败:", error);
      ElMessage({
        message: error.response?.data?.message || error.message || "测试失败",
        type: "error",
        duration: 5000,
        showClose: true,
      });
    } finally {
      testingCurrent.value = false;
    }
  };

  // ==================== 密钥加载 ====================

  const loadSavedApiKey = async () => {
    if (!isEdit.value || !formData.model_name) return;
    loadingApiKey.value = true;
    try {
      const res = await api.aiModels.getModelApiKey(formData.model_name);
      if (res.success && res.data && res.data.api_key) {
        formData.api_key = res.data.api_key;
        ElMessage({
          message: "已加载保存的API密钥",
          type: "success",
          duration: 2000,
        });
      } else {
        ElMessage({
          message: "未找到已保存的密钥",
          type: "warning",
          duration: 2000,
        });
      }
    } catch (error) {
      log.error("加载API密钥失败:", error);
      ElMessage({ message: "加载密钥失败", type: "error", duration: 3000 });
    } finally {
      loadingApiKey.value = false;
    }
  };

  const loadSavedSecretKey = async () => {
    if (!isEdit.value || !formData.model_name) return;
    loadingSecretKey.value = true;
    try {
      const res = await api.aiModels.getModelApiKey(formData.model_name);
      if (res.success && res.data && res.data.secret_key) {
        formData.secret_key = res.data.secret_key;
        ElMessage({
          message: "已加载保存的Secret密钥",
          type: "success",
          duration: 2000,
        });
      } else {
        ElMessage({
          message: "未找到已保存的密钥",
          type: "warning",
          duration: 2000,
        });
      }
    } catch (error) {
      log.error("加载Secret密钥失败:", error);
      ElMessage({ message: "加载密钥失败", type: "error", duration: 3000 });
    } finally {
      loadingSecretKey.value = false;
    }
  };

  // ==================== 生命周期 ====================

  onMounted(async () => {
    await loadModels();
  });

  // ==================== 返回 ====================

  return {
    // 响应式数据
    models,
    loading,
    dialogVisible,
    dialogTitle,
    isEdit,
    submitting,
    testingCurrent,
    testingModels,
    formRef,
    loadingApiKey,
    loadingSecretKey,
    advancedExpanded,
    formData,

    // Computed
    currentPlatformInfo,
    rules,

    // 工具函数
    getProviderLabel,
    getProviderTagType,

    // CRUD 操作
    loadModels,
    showAddDialog,
    editModel,
    resetForm,
    submitForm,
    deleteModel,
    setDefault,

    // 连接测试
    testModel,
    handleDialogClose,
    testCurrentModel,

    // 密钥加载
    loadSavedApiKey,
    loadSavedSecretKey,

    // 提供商处理
    onProviderChange,
    autoGenerateDisplayName,
  };
}
