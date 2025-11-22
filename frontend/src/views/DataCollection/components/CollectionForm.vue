<template>
  <el-card class="collection-config modern-card" shadow="hover">
    <template #header>
      <div class="card-header-enhanced">
        <div class="header-left">
          <div class="header-icon">
            <el-icon><Setting /></el-icon>
          </div>
          <div class="header-info">
            <h3 class="header-title">采集配置</h3>
            <p class="header-subtitle">配置采集参数和数据源</p>
          </div>
        </div>
        <div class="header-actions">
          <el-button
            type="primary"
            :loading="collecting"
            :disabled="collecting"
            size="large"
            @click="handleStartCollection"
          >
            <el-icon><VideoPlay /></el-icon>
            {{ collecting ? "采集中..." : "开始采集" }}
          </el-button>
          <el-button
            v-if="collecting"
            type="danger"
            @click="handleStopCollection"
          >
            <el-icon><Close /></el-icon>
            停止采集
          </el-button>
        </div>
      </div>
    </template>

    <el-form ref="formRef" :model="formData" :rules="rules" label-width="100px">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="采集平台" prop="platforms">
            <el-select
              v-model="formData.platforms"
              multiple
              placeholder="选择采集平台"
              style="width: 100%"
            >
              <el-option
                v-for="platform in availablePlatforms"
                :key="platform.value"
                :label="platform.label"
                :value="platform.value"
              >
                <div class="platform-option">
                  <el-icon :class="platform.icon"></el-icon>
                  <span>{{ platform.label }}</span>
                </div>
              </el-option>
            </el-select>
          </el-form-item>
        </el-col>

        <el-col :span="12">
          <el-form-item label="采集数量" prop="count">
            <el-input-number
              v-model="formData.count"
              :min="1"
              :max="100"
              :step="1"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="关键词过滤">
            <el-input
              v-model="formData.keywords"
              placeholder="输入关键词，用逗号分隔"
              type="textarea"
              :rows="2"
              aria-label="搜索关键词"
            />
          </el-form-item>
        </el-col>

        <el-col :span="12">
          <el-form-item label="自定义URL" prop="customUrl">
            <el-input
              v-model="formData.customUrl"
              placeholder="输入自定义采集URL（支持多个URL，每行一个）"
              type="textarea"
              :rows="2"
              aria-label="自定义采集URL"
              @blur="validateUrl"
            />
            <div v-if="formData.customUrl" class="url-actions">
              <el-button
                type="primary"
                size="small"
                :loading="collectingUrl"
                @click="handleCollectFromUrl"
              >
                <el-icon><Link /></el-icon>
                采集URL
              </el-button>
              <el-button type="info" size="small" @click="clearUrl">
                <el-icon><Close /></el-icon>
                清空
              </el-button>
            </div>
            <div v-if="urlValidationMessage" class="form-hint">
              <el-icon
                :class="
                  urlValidationStatus === 'success'
                    ? 'success-icon'
                    : 'error-icon'
                "
              >
                <component
                  :is="
                    urlValidationStatus === 'success'
                      ? 'SuccessFilled'
                      : 'WarningFilled'
                  "
                />
              </el-icon>
              <span>{{ urlValidationMessage }}</span>
            </div>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="采集策略">
            <el-select
              v-model="formData.strategy"
              placeholder="选择采集策略"
              style="width: 100%"
            >
              <el-option label="自动选择（推荐）" value="auto">
                <div class="strategy-option">
                  <span class="option-label">自动选择</span>
                  <span class="option-desc">系统自动选择最优策略</span>
                </div>
              </el-option>
              <el-option label="API采集" value="api_only">
                <div class="strategy-option">
                  <span class="option-label">API采集</span>
                  <span class="option-desc">使用聚合数据API（快速、稳定）</span>
                </div>
              </el-option>
              <el-option label="AI智能采集" value="ai_only">
                <div class="strategy-option">
                  <span class="option-label">AI智能采集</span>
                  <span class="option-desc">使用Jina Reader（灵活、智能）</span>
                </div>
              </el-option>
              <el-option label="混合模式" value="hybrid">
                <div class="strategy-option">
                  <span class="option-label">混合模式</span>
                  <span class="option-desc">结合API和AI采集</span>
                </div>
              </el-option>
            </el-select>
            <div class="form-hint">
              <el-icon><InfoFilled /></el-icon>
              <span>{{ getStrategyHint(formData.strategy) }}</span>
            </div>
          </el-form-item>
        </el-col>

        <el-col :span="12">
          <el-form-item label="AI优化">
            <el-switch
              v-model="formData.useAIOptimization"
              active-text="启用"
              inactive-text="禁用"
              :active-value="true"
              :inactive-value="false"
            />
            <div class="form-hint">
              <el-icon><InfoFilled /></el-icon>
              <span>使用Dify智能体优化内容（提取关键词、生成摘要）</span>
            </div>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="采集模式">
            <el-radio-group v-model="formData.mode">
              <el-radio label="trending">热门内容</el-radio>
              <el-radio label="latest">最新内容</el-radio>
              <el-radio label="custom">自定义</el-radio>
            </el-radio-group>
          </el-form-item>
        </el-col>

        <el-col :span="12">
          <el-form-item label="数据格式">
            <el-checkbox-group v-model="formData.formats">
              <el-checkbox label="title">标题</el-checkbox>
              <el-checkbox label="content">内容</el-checkbox>
              <el-checkbox label="author">作者</el-checkbox>
              <el-checkbox label="stats">统计数据</el-checkbox>
            </el-checkbox-group>
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>
  </el-card>
</template>

<script setup>
/**
 * CollectionForm - 数据采集配置表单组件
 *
 * @component
 * @example
 * <CollectionForm
 *   v-model="collectionForm"
 *   :collecting="collecting"
 *   :available-platforms="platforms"
 *   @start-collection="handleStart"
 *   @stop-collection="handleStop"
 *   @collect-from-url="handleUrlCollect"
 * />
 */

import { ref, computed, watch } from "vue";
import { ElMessage } from "element-plus";
import {
  Setting,
  VideoPlay,
  Close,
  Link,
  InfoFilled,
  SuccessFilled,
  WarningFilled,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 表单数据对象 */
  modelValue: {
    type: Object,
    required: true,
  },
  /** 是否正在采集 */
  collecting: {
    type: Boolean,
    default: false,
  },
  /** 可用平台列表 */
  availablePlatforms: {
    type: Array,
    default: () => [],
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新表单数据 */
  "update:modelValue": (value) => true,
  /** 开始采集 */
  "start-collection": () => true,
  /** 停止采集 */
  "stop-collection": () => true,
  /** 从URL采集 */
  "collect-from-url": (urls) => true,
});

// 表单引用
const formRef = ref();

// URL采集状态
const collectingUrl = ref(false);
const urlValidationStatus = ref("");
const urlValidationMessage = ref("");

// 表单数据（使用computed实现v-model）
const formData = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});

// 表单验证规则
const rules = {
  platforms: [
    { required: true, message: "请选择至少一个采集平台", trigger: "change" },
  ],
  count: [
    { required: true, message: "请输入采集数量", trigger: "blur" },
    {
      type: "number",
      min: 1,
      max: 100,
      message: "采集数量应在1-100之间",
      trigger: "blur",
    },
  ],
};

/**
 * 获取采集策略提示
 * @param {string} strategy - 策略类型
 * @returns {string} 提示文本
 */
const getStrategyHint = (strategy) => {
  const hints = {
    auto: "系统将根据平台和配置自动选择最优的采集方式",
    api_only: "使用聚合数据API采集，速度快、成本低，适合热门平台",
    ai_only: "使用Jina Reader智能采集，灵活度高，适合自定义URL",
    hybrid: "结合API和AI采集，平衡速度和灵活性",
  };
  return hints[strategy] || "请选择采集策略";
};

/**
 * 验证URL格式
 * @returns {boolean} 验证结果
 */
const validateUrl = () => {
  const url = formData.value.customUrl?.trim();

  if (!url) {
    urlValidationStatus.value = "";
    urlValidationMessage.value = "";
    return false;
  }

  // 支持多个URL，每行一个
  const urls = url.split("\n").filter((u) => u.trim());
  const urlPattern =
    /^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$/;

  const invalidUrls = urls.filter((u) => !urlPattern.test(u.trim()));

  if (invalidUrls.length > 0) {
    urlValidationStatus.value = "error";
    urlValidationMessage.value = `发现 ${invalidUrls.length} 个无效URL，请检查格式`;
    return false;
  }

  urlValidationStatus.value = "success";
  urlValidationMessage.value = `已验证 ${urls.length} 个有效URL`;
  return true;
};

/**
 * 清空URL输入
 */
const clearUrl = () => {
  formData.value.customUrl = "";
  urlValidationStatus.value = "";
  urlValidationMessage.value = "";
};

/**
 * 处理从URL采集
 */
const handleCollectFromUrl = () => {
  if (!validateUrl()) {
    ElMessage.warning("请输入有效的URL");
    return;
  }

  const urls = formData.value.customUrl.split("\n").filter((u) => u.trim());
  emit("collect-from-url", urls);
};

/**
 * 处理开始采集
 */
const handleStartCollection = async () => {
  try {
    await formRef.value.validate();
    emit("start-collection");
  } catch (error) {
    console.error("表单验证失败:", error);
  }
};

/**
 * 处理停止采集
 */
const handleStopCollection = () => {
  emit("stop-collection");
};

/**
 * 验证表单
 * @returns {Promise<boolean>} 验证结果
 */
const validate = async () => {
  try {
    await formRef.value.validate();
    return true;
  } catch (error) {
    return false;
  }
};

// 暴露方法给父组件
defineExpose({
  validate,
  formRef,
});
</script>

<style scoped>
.platform-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.strategy-option {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.option-label {
  font-weight: 500;
}

.option-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.url-actions {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

.form-hint {
  margin-top: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.success-icon {
  color: var(--el-color-success);
}

.error-icon {
  color: var(--el-color-danger);
}
</style>
