<template>
  <div class="ai-model-manager">
    <!-- 统一配置头部 -->
    <div class="settings-config-header">
      <div class="config-header-left">
        <div class="config-header-icon">🤖</div>
        <div class="config-header-info">
          <h3 class="config-header-title">AI模型配置</h3>
          <p class="config-header-subtitle">管理AI模型的增删改查、测试连接和默认模型设置</p>
        </div>
      </div>
      <div class="config-header-actions">
        <el-button type="primary" @click="showAddDialog">
          <el-icon><Plus /></el-icon>
          添加模型
        </el-button>
      </div>
    </div>

    <!-- 模型列表 -->
    <el-card class="models-card" shadow="hover">

      <el-table
        v-loading="loading"
        :data="models"
        element-loading-text="加载模型列表中..."
        size="default"
        style="width: 100%"
        :empty-text="loading ? '加载中...' : '暂无数据'"
        :show-overflow-tooltip="false"
      >
        <el-table-column prop="display_name" label="模型名称" min-width="200">
          <template #default="{ row }">
            <div class="model-name-cell">
              <el-icon
                v-if="row.is_default"
                class="default-icon"
                color="#67c23a"
                ><StarFilled
              /></el-icon>
              <span class="model-name-text">{{ row.display_name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="provider" label="提供商" width="120">
          <template #default="{ row }">
            <el-tag :type="getProviderTagType(row.provider)" size="small">
              {{ getProviderLabel(row.provider) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="model_type" label="模型类型" min-width="150">
          <template #default="{ row }">
            <span class="model-type-text">{{ row.model_type }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="140">
          <template #default="{ row }">
            <div class="status-tags">
              <el-tag
                v-if="row.is_default"
                type="success"
                size="small"
                effect="dark"
              >
                默认
              </el-tag>
              <el-tag :type="row.is_enabled ? 'success' : 'info'" size="small">
                {{ row.is_enabled ? "启用" : "禁用" }}
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <div class="table-action-buttons">
              <div class="button-row">
                <el-button
                  size="small"
                  :icon="Connection"
                  circle
                  plain
                  :loading="testingModels[row.model_name]"
                  title="测试连接"
                  @click.stop="testModel(row.model_name)"
                />
                <el-button
                  size="small"
                  :icon="Edit"
                  circle
                  plain
                  title="编辑"
                  @click.stop="editModel(row)"
                />
              </div>
              <div class="button-row">
                <el-button
                  v-if="!row.is_default"
                  size="small"
                  :icon="Star"
                  circle
                  plain
                  type="warning"
                  title="设为默认"
                  @click.stop="setDefault(row.model_name)"
                />
                <el-button
                  size="small"
                  :icon="Delete"
                  circle
                  plain
                  type="danger"
                  :disabled="row.is_default"
                  :title="row.is_default ? '默认模型不能删除' : '删除'"
                  @click.stop="deleteModel(row)"
                />
              </div>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 空状态 -->
    <el-empty
      v-if="!loading && (!models || models.length === 0)"
      description="暂无AI模型配置"
      class="empty-state"
    >
      <el-button type="primary" @click="showAddDialog"
        >添加第一个模型</el-button
      >
    </el-empty>

    <!-- 添加/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="750px"
      :close-on-click-modal="false"
      :close-on-press-escape="true"
      class="model-dialog"
      top="5vh"
      @close="handleDialogClose"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="rules"
        label-position="top"
        class="model-form"
        autocomplete="off"
        @submit.prevent
      >
        <!-- 隐藏的假输入框,防止浏览器密码保存提示 -->
        <input type="text" style="display: none" autocomplete="username" />
        <input
          type="password"
          style="display: none"
          autocomplete="new-password"
        />

        <!-- 基本信息 -->
        <div class="form-section">
          <div class="section-title">基本信息</div>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="提供商" prop="provider">
                <el-select
                  v-model="formData.provider"
                  :disabled="isEdit"
                  placeholder="请选择AI服务商"
                  style="width: 100%"
                  filterable
                  @change="onProviderChange"
                >
                  <el-option-group label="国内主流">
                    <el-option label="通义千问 (Qwen)" value="qwen" />
                    <el-option label="文心一言 (ERNIE)" value="wenxin" />
                    <el-option label="智谱AI (GLM)" value="zhipu" />
                    <el-option label="DeepSeek" value="deepseek" />
                    <el-option label="月之暗面 (Kimi)" value="moonshot" />
                    <el-option label="百川智能 (Baichuan)" value="baichuan" />
                    <el-option label="MiniMax" value="minimax" />
                  </el-option-group>
                  <el-option-group label="国际主流">
                    <el-option label="OpenAI (GPT)" value="openai" />
                    <el-option label="Anthropic (Claude)" value="anthropic" />
                    <el-option label="Google (Gemini)" value="google" />
                    <el-option label="Meta (Llama)" value="meta" />
                    <el-option label="Mistral AI" value="mistral" />
                    <el-option label="Cohere" value="cohere" />
                  </el-option-group>
                  <el-option-group label="其他">
                    <el-option label="自定义" value="custom" />
                  </el-option-group>
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="模型名称" prop="model_name">
                <el-input
                  v-model="formData.model_name"
                  :disabled="isEdit"
                  placeholder="例如: qwen-turbo"
                  autocomplete="off"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <!-- 平台信息面板 -->
          <PlatformInfoPanel
            v-if="formData.provider"
            :provider="formData.provider"
            class="platform-info-wrapper"
          />

          <el-form-item label="显示名称" prop="display_name">
            <el-input
              v-model="formData.display_name"
              placeholder="例如: 通义千问 Turbo"
              clearable
              autocomplete="off"
            >
              <template #suffix>
                <el-tooltip
                  content="根据提供商和模型自动生成显示名称"
                  placement="top"
                >
                  <el-button
                    link
                    type="primary"
                    :disabled="!formData.provider || !formData.model_type"
                    @click="autoGenerateDisplayName"
                  >
                    <el-icon><MagicStick /></el-icon>
                  </el-button>
                </el-tooltip>
              </template>
            </el-input>
          </el-form-item>
        </div>

        <!-- API配置 -->
        <div class="form-section">
          <div class="section-title">API配置</div>
          <el-form-item label="API密钥" prop="api_key">
            <el-input
              v-model="formData.api_key"
              type="password"
              :placeholder="isEdit ? '留空保持原密钥不变' : '请输入API密钥'"
              show-password
              autocomplete="off"
              readonly
              @focus="$event.target.removeAttribute('readonly')"
            >
              <template v-if="isEdit && !formData.api_key" #append>
                <el-button
                  :icon="View"
                  :loading="loadingApiKey"
                  title="查看已保存的密钥"
                  @click="loadSavedApiKey"
                >
                  查看
                </el-button>
              </template>
            </el-input>
            <div v-if="isEdit" class="form-hint">
              <el-icon><InfoFilled /></el-icon>
              <span
                >编辑时留空表示保持原密钥不变，点击"查看"按钮可查看已保存的密钥</span
              >
            </div>
          </el-form-item>

          <el-form-item
            v-if="formData.provider === 'wenxin'"
            label="Secret密钥"
            prop="secret_key"
          >
            <el-input
              v-model="formData.secret_key"
              type="password"
              :placeholder="isEdit ? '留空保持原密钥不变' : '请输入Secret密钥'"
              show-password
              autocomplete="off"
              readonly
              @focus="$event.target.removeAttribute('readonly')"
            >
              <template v-if="isEdit && !formData.secret_key" #append>
                <el-button
                  :icon="View"
                  :loading="loadingSecretKey"
                  title="查看已保存的密钥"
                  @click="loadSavedSecretKey"
                >
                  查看
                </el-button>
              </template>
            </el-input>
            <div v-if="isEdit" class="form-hint">
              <el-icon><InfoFilled /></el-icon>
              <span>编辑时留空表示保持原密钥不变</span>
            </div>
          </el-form-item>

          <el-form-item label="API端点 (可选)">
            <el-input
              v-model="formData.base_url"
              placeholder="留空使用默认端点"
              autocomplete="off"
            />
          </el-form-item>
        </div>

        <!-- 模型参数 -->
        <div class="form-section">
          <div class="section-title">模型参数</div>
          <el-row :gutter="20">
            <el-col :span="8">
              <el-form-item label="模型类型" prop="model_type">
                <el-input
                  v-model="formData.model_type"
                  placeholder="例如: qwen-turbo"
                  autocomplete="off"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="最大令牌数">
                <el-input-number
                  v-model="formData.max_tokens"
                  :min="1"
                  :max="8000"
                  :step="100"
                  style="width: 100%"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="温度">
                <el-input-number
                  v-model="formData.temperature"
                  :min="0"
                  :max="2"
                  :step="0.1"
                  :precision="1"
                  style="width: 100%"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item label="成本 (每1K令牌)">
            <el-input-number
              v-model="formData.cost_per_1k_tokens"
              :min="0"
              :step="0.001"
              :precision="3"
              style="width: 100%"
            />
          </el-form-item>
        </div>

        <!-- 模型选项 -->
        <div class="form-section">
          <div class="section-title">模型选项</div>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item>
                <el-checkbox v-model="formData.is_enabled">
                  启用此模型
                </el-checkbox>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item>
                <el-checkbox v-model="formData.is_default">
                  设为默认模型
                </el-checkbox>
              </el-form-item>
            </el-col>
          </el-row>
        </div>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button size="default" @click="handleDialogClose">
            <el-icon style="margin-right: 4px"><Close /></el-icon>
            取消
          </el-button>
          <el-button
            type="primary"
            :loading="testingCurrent"
            size="default"
            @click="testCurrentModel"
          >
            <el-icon style="margin-right: 4px"><Connection /></el-icon>
            测试连接
          </el-button>
          <el-button
            type="success"
            :loading="submitting"
            size="default"
            @click="submitForm"
          >
            <el-icon style="margin-right: 4px"><Check /></el-icon>
            确认
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  Setting,
  Plus,
  Check,
  Close,
  Connection,
  MagicStick,
  Edit,
  Delete,
  Star,
  StarFilled,
  InfoFilled,
  Operation,
  WarningFilled,
  View,
} from "@element-plus/icons-vue";
import api from "@/api";
import PlatformInfoPanel from "@/components/PlatformInfoPanel.vue";

// 响应式数据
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

// 表单验证规则 - 使用computed动态生成
const rules = computed(() => {
  return {
    provider: [
      { required: true, message: "请选择AI服务商", trigger: "change" },
    ],
    model_name: [
      { required: true, message: "请输入模型名称", trigger: "blur" },
      { min: 1, max: 100, message: "长度在 1 到 100 个字符", trigger: "blur" },
      {
        pattern: /^[a-zA-Z0-9_-]+$/,
        message: "只能包含字母、数字、下划线和连字符",
        trigger: "blur",
      },
    ],
    display_name: [
      { required: true, message: "请输入显示名称", trigger: "blur" },
      { min: 1, max: 200, message: "长度在 1 到 200 个字符", trigger: "blur" },
    ],
    api_key: [
      // 编辑模式下API密钥不是必填项（留空表示保持原密钥）
      { required: !isEdit.value, message: "请输入API密钥", trigger: "blur" },
      {
        min: 10,
        message: "API密钥长度至少10个字符",
        trigger: "blur",
        // 只有在有值的时候才验证长度
        validator: (rule, value, callback) => {
          if (!value && isEdit.value) {
            // 编辑模式下为空，跳过验证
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
});

// 获取提供商标签
const getProviderLabel = (provider) => {
  const labels = {
    qwen: "通义千问",
    wenxin: "文心一言",
    zhipu: "智谱AI",
    deepseek: "DeepSeek",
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

// 获取提供商标签类型
const getProviderTagType = (provider) => {
  const types = {
    qwen: "primary",
    wenxin: "success",
    zhipu: "warning",
    deepseek: "danger",
    moonshot: "info",
    openai: "primary",
    anthropic: "success",
    google: "warning",
    custom: "info",
  };
  return types[provider] || "info";
};

// 加载模型列表
const loadModels = async () => {
  loading.value = true;
  try {
    console.log("开始加载模型列表...");
    const res = await api.aiModels.getModels();
    console.log("API返回数据:", res);

    if (res.success && res.data && res.data.models) {
      models.value = res.data.models;
      console.log("模型列表已更新:", models.value);
    } else {
      models.value = [];
      console.warn("API返回数据格式不正确:", res);
    }
  } catch (error) {
    console.error("加载模型列表失败:", error);
    const errorMsg =
      error.response?.data?.message || error.message || "加载模型列表失败";
    ElMessage({
      message: errorMsg,
      type: "error",
      duration: 5000,
      showClose: true,
    });
    models.value = [];
  } finally {
    loading.value = false;
  }
};

// 显示添加对话框
const showAddDialog = () => {
  isEdit.value = false;
  dialogTitle.value = "添加AI模型";
  resetForm();
  dialogVisible.value = true;
};

// 编辑模型
const editModel = (model) => {
  isEdit.value = true;
  dialogTitle.value = "编辑AI模型";
  Object.assign(formData, {
    model_name: model.model_name,
    display_name: model.display_name,
    provider: model.provider,
    api_key: "", // 不显示原密钥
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

// 重置表单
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

// 提供商变更处理
const onProviderChange = (provider) => {
  // 根据提供商设置默认值
  const defaultModels = {
    qwen: "qwen-turbo",
    wenxin: "ernie-bot-turbo",
    zhipu: "glm-4",
    deepseek: "deepseek-chat",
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

  formData.model_type = defaultModels[provider] || "";

  // 自动生成显示名称
  if (!isEdit.value) {
    autoGenerateDisplayName();
  }
};

// 自动生成显示名称
const autoGenerateDisplayName = () => {
  if (!formData.provider || !formData.model_type) {
    return;
  }

  const providerNames = {
    qwen: "通义千问",
    wenxin: "文心一言",
    zhipu: "智谱AI",
    deepseek: "DeepSeek",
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
  const modelType = formData.model_type.toUpperCase();

  formData.display_name = `${providerName} ${modelType}`;
};

// 提交表单
const submitForm = async () => {
  if (!formRef.value) return;

  try {
    await formRef.value.validate();
  } catch (error) {
    ElMessage.warning("请完善表单信息");
    return;
  }

  submitting.value = true;
  try {
    // 准备提交数据
    const submitData = { ...formData };

    // 如果是编辑且密钥为空，不提交密钥字段
    if (isEdit.value && !submitData.api_key) {
      delete submitData.api_key;
    }
    if (isEdit.value && !submitData.secret_key) {
      delete submitData.secret_key;
    }

    if (isEdit.value) {
      const updateRes = await api.aiModels.updateModel(
        formData.model_name,
        submitData,
      );
      console.log("更新模型响应:", updateRes);
      ElMessage({
        message: "模型更新成功",
        type: "success",
        duration: 3000,
      });
    } else {
      const createRes = await api.aiModels.createModel(submitData);
      console.log("创建模型响应:", createRes);
      ElMessage({
        message: "模型添加成功",
        type: "success",
        duration: 3000,
      });
    }

    // 先重置提交状态，再关闭对话框，避免关闭时提示"操作进行中"
    submitting.value = false;
    dialogVisible.value = false;

    console.log("准备刷新模型列表...");
    await loadModels();
    console.log("模型列表刷新完成");
  } catch (error) {
    console.error("保存模型失败:", error);
    const errorMsg =
      error.response?.data?.message || error.message || "操作失败";
    ElMessage({
      message: errorMsg,
      type: "error",
      duration: 5000,
      showClose: true,
    });
    submitting.value = false;
  }
};

// 删除模型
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
        dangerouslyUseHTMLString: false,
      },
    );

    await api.aiModels.deleteModel(model.model_name);
    ElMessage({
      message: "模型删除成功",
      type: "success",
      duration: 3000,
    });
    await loadModels();
  } catch (error) {
    if (error !== "cancel") {
      console.error("删除模型失败:", error);
      const errorMsg =
        error.response?.data?.message || error.message || "删除失败";
      ElMessage({
        message: errorMsg,
        type: "error",
        duration: 5000,
        showClose: true,
      });
    }
  }
};

// 设置默认模型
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
    console.error("设置默认模型失败:", error);
    const errorMsg =
      error.response?.data?.message || error.message || "设置失败";
    ElMessage({
      message: errorMsg,
      type: "error",
      duration: 5000,
      showClose: true,
    });
  }
};

// 测试模型连接
const testModel = async (modelName) => {
  testingModels.value[modelName] = true;
  try {
    const res = await api.aiModels.testModel(modelName);
    if (res.success && res.data && res.data.is_available) {
      const responseTime = res.data.response_time?.toFixed(2) || "未知";
      ElMessage({
        message: `连接测试成功 (响应时间: ${responseTime}s)`,
        type: "success",
        duration: 3000,
      });
    } else {
      const errorMsg = res.data?.message || "连接测试失败";
      ElMessage({
        message: errorMsg,
        type: "error",
        duration: 5000,
        showClose: true,
      });
    }
  } catch (error) {
    console.error("测试连接失败:", error);
    const errorMsg =
      error.response?.data?.message || error.message || "测试失败";
    ElMessage({
      message: errorMsg,
      type: "error",
      duration: 5000,
      showClose: true,
    });
  } finally {
    testingModels.value[modelName] = false;
  }
};

// 关闭对话框处理
const handleDialogClose = () => {
  // 如果正在提交或测试,提示用户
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

// 测试当前编辑的模型
const testCurrentModel = async () => {
  if (!formRef.value) return;

  try {
    await formRef.value.validate();
  } catch (error) {
    ElMessage({
      message: "请先完善表单信息",
      type: "warning",
      duration: 3000,
    });
    return;
  }

  testingCurrent.value = true;
  try {
    // 如果是新建模型，需要先创建临时测试
    // 这里简化处理，直接提示用户先保存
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
      const responseTime = res.data.response_time?.toFixed(2) || "未知";
      ElMessage({
        message: `连接测试成功 (响应时间: ${responseTime}s)`,
        type: "success",
        duration: 3000,
      });
    } else {
      const errorMsg = res.data?.message || "连接测试失败";
      ElMessage({
        message: errorMsg,
        type: "error",
        duration: 5000,
        showClose: true,
      });
    }
  } catch (error) {
    console.error("测试连接失败:", error);
    const errorMsg =
      error.response?.data?.message || error.message || "测试失败";
    ElMessage({
      message: errorMsg,
      type: "error",
      duration: 5000,
      showClose: true,
    });
  } finally {
    testingCurrent.value = false;
  }
};

// 加载已保存的API密钥
const loadSavedApiKey = async () => {
  if (!isEdit.value || !formData.model_name) return;

  loadingApiKey.value = true;
  try {
    // 从服务器获取完整的模型配置（包括密钥）
    const res = await api.aiModels.getModels();
    if (res.success && res.data && res.data.models) {
      const model = res.data.models.find(
        (m) => m.model_name === formData.model_name,
      );
      if (model && model.api_key) {
        formData.api_key = model.api_key;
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
    }
  } catch (error) {
    console.error("加载API密钥失败:", error);
    ElMessage({
      message: "加载密钥失败",
      type: "error",
      duration: 3000,
    });
  } finally {
    loadingApiKey.value = false;
  }
};

// 加载已保存的Secret密钥
const loadSavedSecretKey = async () => {
  if (!isEdit.value || !formData.model_name) return;

  loadingSecretKey.value = true;
  try {
    const res = await api.aiModels.getModels();
    if (res.success && res.data && res.data.models) {
      const model = res.data.models.find(
        (m) => m.model_name === formData.model_name,
      );
      if (model && model.secret_key) {
        formData.secret_key = model.secret_key;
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
    }
  } catch (error) {
    console.error("加载Secret密钥失败:", error);
    ElMessage({
      message: "加载密钥失败",
      type: "error",
      duration: 3000,
    });
  } finally {
    loadingSecretKey.value = false;
  }
};

// 组件挂载时加载数据
onMounted(() => {
  loadModels();
});
</script>

<style scoped>
.ai-model-manager {
  width: 100%;
}

.models-card {
  margin-bottom: 0;
}

/* 表格样式 - 紧凑优化 */
.models-card :deep(.el-table) {
  font-size: 13px;
}

.models-card :deep(.el-table__header th) {
  background-color: var(--el-fill-color-light);
  font-weight: 600;
  color: var(--el-text-color-primary);
  padding: 10px 0;
}

.models-card :deep(.el-table__body td) {
  padding: 16px 0;
}

.models-card :deep(.el-table__row) {
  transition: all 0.3s ease;
}

.models-card :deep(.el-table__row:hover) {
  background-color: var(--el-fill-color-lighter);
}

/* 完全隐藏所有滚动条 */
.models-card :deep(.el-table__body-wrapper) {
  overflow: hidden !important;
}

.models-card :deep(.el-table__body-wrapper)::-webkit-scrollbar {
  display: none !important;
  width: 0 !important;
  height: 0 !important;
}

.models-card :deep(.el-table) {
  overflow: hidden !important;
}

/* 表格操作按钮 - 两排布局 */
.table-action-buttons {
  display: flex;
  flex-direction: column;
  gap: 4px;
  opacity: 0.6;
  transition: opacity 0.3s ease;
}

.models-card :deep(.el-table__row:hover) .table-action-buttons {
  opacity: 1;
}

.button-row {
  display: flex;
  gap: 4px;
  justify-content: center;
}

.table-action-buttons .el-button.is-circle {
  width: 26px;
  height: 26px;
  padding: 0;
  transition: all 0.3s ease;
}

.table-action-buttons .el-button.is-circle:hover {
  transform: translateY(-2px) scale(1.1);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-icon {
  font-size: 18px;
  color: var(--el-color-primary);
}

.header-title {
  font-size: 16px;
  font-weight: 600;
}

.model-name-cell {
  display: flex;
  align-items: center;
  gap: 6px;
}

.model-name-text {
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.model-type-text {
  font-size: 13px;
  color: var(--el-text-color-regular);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.default-icon {
  font-size: 14px;
  flex-shrink: 0;
}

.number-cell {
  font-family: "Monaco", "Menlo", "Consolas", monospace;
  font-size: 12px;
  color: var(--el-text-color-regular);
  font-weight: 500;
}

.status-tags {
  display: flex;
  gap: 4px;
  flex-wrap: nowrap;
  align-items: center;
}

.status-tags .el-tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 12px;
  padding: 0 6px;
  height: 22px;
}

.action-buttons {
  display: flex;
  gap: 6px;
  flex-wrap: nowrap;
  justify-content: flex-start;
}

.action-buttons .el-button.is-circle {
  transition: all 0.3s ease;
}

.action-buttons .el-button.is-circle:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
}

.empty-state {
  padding: 40px 0;
}

.model-dialog :deep(.el-dialog__body) {
  padding: 0; /* 移除padding,让表单自己控制 */
  background: var(--el-bg-color-page);
  overflow: hidden; /* 防止弹窗body出现滚动条 */
  height: 65vh; /* 固定高度 */
}

.model-dialog :deep(.el-dialog) {
  border-radius: 12px;
  overflow: visible; /* 允许阴影显示 */
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.15);
  max-height: 90vh; /* 限制弹窗最大高度 */
  display: flex;
  flex-direction: column;
}

.model-dialog :deep(.el-dialog__header) {
  flex-shrink: 0; /* 头部不收缩 */
}

.model-dialog :deep(.el-dialog__footer) {
  flex-shrink: 0; /* 底部不收缩 */
}

.model-form {
  height: 100%; /* 填满整个dialog body */
  overflow-y: auto;
  padding: 20px 30px; /* 在表单层级设置padding */
  box-sizing: border-box;
}

/* 美化滚动条 */
.model-form::-webkit-scrollbar {
  width: 8px;
}

.model-form::-webkit-scrollbar-track {
  background: var(--el-fill-color-lighter);
  border-radius: 4px;
}

.model-form::-webkit-scrollbar-thumb {
  background: var(--el-color-primary-light-5);
  border-radius: 4px;
  transition: background 0.3s ease;
}

.model-form::-webkit-scrollbar-thumb:hover {
  background: var(--el-color-primary);
}

/* Firefox滚动条样式 */
.model-form {
  scrollbar-width: thin;
  scrollbar-color: var(--el-color-primary-light-5) var(--el-fill-color-lighter);
}

.form-section {
  margin-bottom: 24px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.form-section:last-child {
  border-bottom: none;
  margin-bottom: 0;
  padding-bottom: 0;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-bottom: 16px;
  padding-left: 8px;
  border-left: 3px solid var(--el-color-primary);
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

/* 表格行悬停效果 */
:deep(.el-table__row) {
  transition: all 0.3s ease;
}

:deep(.el-table__row:hover) {
  background-color: var(--el-fill-color-light);
}

/* 按钮禁用状态样式 */
.action-buttons .el-button:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

/* 状态标签间距 */
.status-tags .el-tag {
  margin-right: 4px;
}

.status-tags .el-tag:last-child {
  margin-right: 0;
}

/* 加载状态优化 */
:deep(.el-loading-mask) {
  background-color: rgba(255, 255, 255, 0.8);
}

/* 表单项间距优化 */
.model-form .el-form-item {
  margin-bottom: 18px;
}

/* 对话框标题样式 */
:deep(.el-dialog__header) {
  border-bottom: 1px solid var(--el-border-color-lighter);
  padding: 20px 30px;
}

:deep(.el-dialog__title) {
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

/* 优化关闭按钮 - 更明显 */
:deep(.el-dialog__headerbtn) {
  top: 16px;
  right: 16px;
  width: 40px;
  height: 40px;
  font-size: 20px;
  transition: all 0.3s ease;
  background-color: var(--el-fill-color-light);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
}

:deep(.el-dialog__headerbtn:hover) {
  background-color: var(--el-color-danger-light-9);
  border-color: var(--el-color-danger-light-7);
  transform: scale(1.1);
  box-shadow: 0 2px 8px rgba(245, 108, 108, 0.3);
}

:deep(.el-dialog__headerbtn .el-dialog__close) {
  color: var(--el-text-color-regular);
  transition: all 0.3s ease;
  font-weight: bold;
}

:deep(.el-dialog__headerbtn:hover .el-dialog__close) {
  color: var(--el-color-danger);
  transform: rotate(90deg);
}

/* 对话框底部样式 */
:deep(.el-dialog__footer) {
  border-top: 1px solid var(--el-border-color-lighter);
  padding: 15px 30px;
}

/* 表单提示样式 */
.form-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
  padding: 8px 12px;
  background-color: var(--el-color-info-light-9);
  border-left: 3px solid var(--el-color-info);
  border-radius: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}

.form-hint .el-icon {
  font-size: 14px;
  color: var(--el-color-info);
  flex-shrink: 0;
}

/* 暗色主题适配 */
.dark .models-card {
  background-color: var(--el-bg-color);
}

.dark .section-title {
  color: var(--el-text-color-primary);
}

.dark :deep(.el-table__row:hover) {
  background-color: var(--el-fill-color-dark);
}

.dark :deep(.el-loading-mask) {
  background-color: rgba(0, 0, 0, 0.8);
}

/* 暗色主题下的按钮优化 - 增强可见性 */
.dark .table-action-buttons .el-button.is-circle {
  background-color: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.15);
}

.dark .table-action-buttons .el-button.is-circle:hover {
  background-color: rgba(255, 255, 255, 0.15);
  border-color: rgba(255, 255, 255, 0.3);
}

.dark .table-action-buttons .el-button.is-circle.el-button--primary {
  background-color: rgba(64, 158, 255, 0.2);
  border-color: rgba(64, 158, 255, 0.4);
  color: #409eff;
}

.dark .table-action-buttons .el-button.is-circle.el-button--primary:hover {
  background-color: rgba(64, 158, 255, 0.3);
  border-color: rgba(64, 158, 255, 0.6);
}

.dark .table-action-buttons .el-button.is-circle.el-button--warning {
  background-color: rgba(230, 162, 60, 0.2);
  border-color: rgba(230, 162, 60, 0.4);
  color: #e6a23c;
}

.dark .table-action-buttons .el-button.is-circle.el-button--warning:hover {
  background-color: rgba(230, 162, 60, 0.3);
  border-color: rgba(230, 162, 60, 0.6);
}

.dark .table-action-buttons .el-button.is-circle.el-button--danger {
  background-color: rgba(245, 108, 108, 0.2);
  border-color: rgba(245, 108, 108, 0.4);
  color: #f56c6c;
}

.dark .table-action-buttons .el-button.is-circle.el-button--danger:hover {
  background-color: rgba(245, 108, 108, 0.3);
  border-color: rgba(245, 108, 108, 0.6);
}

/* 暗色主题下按钮图标颜色增强 */
.dark .table-action-buttons .el-button.is-circle .el-icon {
  color: rgba(255, 255, 255, 0.8);
}

.dark .table-action-buttons .el-button.is-circle:hover .el-icon {
  color: rgba(255, 255, 255, 1);
}

.dark .table-action-buttons .el-button.is-circle.el-button--primary .el-icon {
  color: #409eff;
}

.dark .table-action-buttons .el-button.is-circle.el-button--warning .el-icon {
  color: #e6a23c;
}

.dark .table-action-buttons .el-button.is-circle.el-button--danger .el-icon {
  color: #f56c6c;
}

/* 浅色主题下确保MessageBox使用浅色样式 */
:deep(.el-message-box) {
  background-color: var(--el-bg-color) !important;
  border-color: var(--el-border-color) !important;
}

:deep(.el-message-box__header) {
  background-color: var(--el-bg-color) !important;
}

:deep(.el-message-box__title) {
  color: var(--el-text-color-primary) !important;
}

:deep(.el-message-box__content) {
  color: var(--el-text-color-regular) !important;
}

:deep(.el-message-box__message) {
  color: var(--el-text-color-regular) !important;
}

:deep(.el-message-box__btns .el-button) {
  background-color: var(--el-button-bg-color) !important;
  border-color: var(--el-button-border-color) !important;
  color: var(--el-button-text-color) !important;
}

:deep(.el-message-box__btns .el-button--primary) {
  background-color: var(--el-color-primary) !important;
  border-color: var(--el-color-primary) !important;
  color: #ffffff !important;
}

/* 平台信息面板样式 */
.platform-info-wrapper {
  margin: 16px 0;
}

/* 确保平台信息面板不影响表单滚动 */
.platform-info-wrapper :deep(.platform-info-panel) {
  margin: 0;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .action-buttons {
    flex-direction: column;
    align-items: stretch;
  }

  .action-buttons .el-button {
    width: 100%;
    margin-bottom: 4px;
  }

  .card-header {
    flex-direction: column;
    gap: 12px;
  }

  .card-header .el-button {
    width: 100%;
  }

  /* 移动端平台信息面板间距调整 */
  .platform-info-wrapper {
    margin: 12px 0;
  }
}
</style>
