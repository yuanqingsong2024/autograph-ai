<template>
  <div class="ai-model-selector">
    <el-select
      v-model="selectedModel"
      placeholder="选择AI模型"
      :loading="loading"
      style="width: 100%"
      @change="handleModelChange"
    >
      <el-option-group
        v-for="group in modelGroups"
        :key="group.provider"
        :label="group.label"
      >
        <el-option
          v-for="model in group.models"
          :key="getModelKey(model)"
          :label="getModelDisplayName(model)"
          :value="getModelKey(model)"
          :disabled="!isModelAvailable(model)"
        >
          <div class="model-option">
            <div class="model-info">
              <span class="model-name">{{ getModelDisplayName(model) }}</span>
              <span class="model-desc">{{ model.description || "" }}</span>
            </div>
            <div class="model-meta">
              <el-tag v-if="model.is_default" type="success" size="small">
                默认
              </el-tag>
              <span v-if="model.cost_per_1k_tokens" class="model-cost">
                ¥{{ model.cost_per_1k_tokens }}/1K
              </span>
            </div>
          </div>
        </el-option>
      </el-option-group>
    </el-select>

    <!-- 模型信息展示 -->
    <div v-if="currentModelInfo" class="model-details">
      <el-descriptions :column="2" size="small" border>
        <el-descriptions-item label="提供商">
          {{ getProviderName(currentModelInfo) }}
        </el-descriptions-item>
        <el-descriptions-item label="模型">
          {{ getModelDisplayName(currentModelInfo) }}
        </el-descriptions-item>
        <el-descriptions-item label="最大Token">
          {{ currentModelInfo.max_tokens || "-" }}
        </el-descriptions-item>
        <el-descriptions-item label="成本">
          {{
            currentModelInfo.cost_per_1k_tokens
              ? `¥${currentModelInfo.cost_per_1k_tokens}/1K tokens`
              : "-"
          }}
        </el-descriptions-item>
      </el-descriptions>
    </div>
  </div>
</template>

<script>
import api from "@/api";

export default {
  name: "AIModelSelector",
  props: {
    // Vue 3 v-model 使用 modelValue
    modelValue: {
      type: String,
      default: "",
    },
    // 保持向后兼容 Vue 2 的 value prop
    value: {
      type: String,
      default: "",
    },
  },
  emits: ["update:modelValue", "input", "change"],
  data() {
    return {
      selectedModel: this.modelValue || this.value,
      models: [],
      loading: false,
      currentModelInfo: null,
    };
  },
  computed: {
    modelGroups() {
      const groups = {};

      this.models.forEach((model) => {
        const provider = model.provider || "unknown";
        if (!groups[provider]) {
          groups[provider] = {
            provider: provider,
            label: this.getProviderName(model),
            models: [],
          };
        }
        groups[provider].models.push(model);
      });

      return Object.values(groups);
    },
  },
  watch: {
    modelValue(newVal) {
      if (newVal !== this.selectedModel) {
        this.selectedModel = newVal;
        this.loadModelInfo();
      }
    },
    value(newVal) {
      if (newVal !== this.selectedModel) {
        this.selectedModel = newVal;
        this.loadModelInfo();
      }
    },
  },
  mounted() {
    this.loadModels();
  },
  methods: {
    // 兼容不同数据结构的辅助方法
    getModelKey(model) {
      // 优先使用 adapter_name，其次 model_name，最后 id
      return model.adapter_name || model.model_name || model.id || "";
    },

    getModelDisplayName(model) {
      // 优先使用 display_name，其次 name，最后 model_name
      return (
        model.display_name || model.name || model.model_name || "未命名模型"
      );
    },

    getProviderName(model) {
      // 优先使用 provider_name，其次根据 provider 映射
      if (model.provider_name) return model.provider_name;

      const providerMap = {
        openai: "OpenAI",
        qwen: "通义千问",
        wenxin: "文心一言",
        zhipu: "智谱AI",
        deepseek: "DeepSeek",
        moonshot: "月之暗面",
        custom: "自定义",
      };

      return providerMap[model.provider] || model.provider || "未知提供商";
    },

    isModelAvailable(model) {
      // 检查模型是否可用，兼容不同字段名
      if (typeof model.is_available !== "undefined") return model.is_available;
      if (typeof model.enabled !== "undefined") return model.enabled;
      if (typeof model.is_enabled !== "undefined") return model.is_enabled;
      return true; // 默认可用
    },

    async loadModels() {
      this.loading = true;
      try {
        const response = await api.aiModels.getModels();
        if (response.success) {
          // 确保 models 是数组
          this.models = Array.isArray(response.data.models)
            ? response.data.models
            : [];

          // 如果没有选中模型，使用默认模型
          if (!this.selectedModel) {
            // 尝试多种方式获取默认模型
            let defaultModel =
              response.data.default_model || response.data.default_model_id;

            // 如果没有明确的默认模型，查找标记为默认的模型
            if (!defaultModel && this.models.length > 0) {
              const defaultModelObj = this.models.find((m) => m.is_default);
              if (defaultModelObj) {
                defaultModel = this.getModelKey(defaultModelObj);
              } else {
                // 使用第一个模型
                defaultModel = this.getModelKey(this.models[0]);
              }
            }

            if (defaultModel) {
              this.selectedModel = defaultModel;
              // 同时触发 Vue 2 和 Vue 3 的事件
              this.$emit("update:modelValue", this.selectedModel);
              this.$emit("input", this.selectedModel);
            }
          }

          // 加载当前模型信息
          if (this.selectedModel) {
            this.loadModelInfo();
          }
        }
      } catch (error) {
        this.$message.error("加载模型列表失败");
        console.error(error);
      } finally {
        this.loading = false;
      }
    },

    async loadModelInfo() {
      if (!this.selectedModel) return;

      try {
        // 先从本地模型列表中查找
        const localModel = this.models.find(
          (m) => this.getModelKey(m) === this.selectedModel,
        );
        if (localModel) {
          this.currentModelInfo = localModel;
          return;
        }

        // 如果本地没有，尝试从API获取
        const response = await api.aiModels.getModelInfo(this.selectedModel);
        if (response.success) {
          this.currentModelInfo = response.data;
        }
      } catch (error) {
        console.error("加载模型信息失败:", error);
        // 失败时使用本地数据
        const localModel = this.models.find(
          (m) => this.getModelKey(m) === this.selectedModel,
        );
        if (localModel) {
          this.currentModelInfo = localModel;
        }
      }
    },

    handleModelChange(value) {
      // 同时触发 Vue 2 和 Vue 3 的事件
      this.$emit("update:modelValue", value);
      this.$emit("input", value);
      this.$emit("change", value);
      this.loadModelInfo();
    },
  },
};
</script>

<style scoped>
.ai-model-selector {
  width: 100%;
}

.model-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.model-info {
  display: flex;
  flex-direction: column;
  flex: 1;
}

.model-name {
  font-weight: 500;
  color: #303133;
}

.model-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.model-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.model-cost {
  font-size: 12px;
  color: #67c23a;
  font-weight: 500;
}

.model-details {
  margin-top: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 4px;
}
</style>
