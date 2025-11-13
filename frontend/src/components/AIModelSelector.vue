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
          :key="model.adapter_name"
          :label="model.display_name"
          :value="model.adapter_name"
          :disabled="!model.is_available"
        >
          <div class="model-option">
            <div class="model-info">
              <span class="model-name">{{ model.display_name }}</span>
              <span class="model-desc">{{ model.description }}</span>
            </div>
            <div class="model-meta">
              <el-tag v-if="model.is_default" type="success" size="small">
                默认
              </el-tag>
              <span class="model-cost">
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
          {{ currentModelInfo.provider_name }}
        </el-descriptions-item>
        <el-descriptions-item label="模型">
          {{ currentModelInfo.display_name }}
        </el-descriptions-item>
        <el-descriptions-item label="最大Token">
          {{ currentModelInfo.max_tokens }}
        </el-descriptions-item>
        <el-descriptions-item label="成本">
          ¥{{ currentModelInfo.cost_per_1k_tokens }}/1K tokens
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
    value: {
      type: String,
      default: "",
    },
  },
  data() {
    return {
      selectedModel: this.value,
      models: [],
      loading: false,
      currentModelInfo: null,
    };
  },
  computed: {
    modelGroups() {
      const groups = {};

      this.models.forEach((model) => {
        const provider = model.provider;
        if (!groups[provider]) {
          groups[provider] = {
            provider: provider,
            label: model.provider_name,
            models: [],
          };
        }
        groups[provider].models.push(model);
      });

      return Object.values(groups);
    },
  },
  watch: {
    value(newVal) {
      this.selectedModel = newVal;
      this.loadModelInfo();
    },
  },
  mounted() {
    this.loadModels();
  },
  methods: {
    async loadModels() {
      this.loading = true;
      try {
        const response = await api.aiModels.getModels();
        if (response.success) {
          this.models = response.data.models;

          // 如果没有选中模型，使用默认模型
          if (!this.selectedModel && response.data.default_model) {
            this.selectedModel = response.data.default_model;
            this.$emit("input", this.selectedModel);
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
        const response = await api.aiModels.getModelInfo(this.selectedModel);
        if (response.success) {
          this.currentModelInfo = response.data;
        }
      } catch (error) {
        console.error("加载模型信息失败:", error);
      }
    },

    handleModelChange(value) {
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
