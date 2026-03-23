<template>
  <el-card class="modern-card-compact theme-purple" shadow="hover">
    <template #header>
      <div class="unified-card-header gradient-danger compact">
        <h3 class="header-title">
          <el-icon><Setting /></el-icon>
          生成配置
        </h3>
        <div class="header-actions">
          <el-button
            type="info"
            size="small"
            @click="handleOpenTemplateLibrary"
          >
            <el-icon><Collection /></el-icon>
            选择模板
          </el-button>
          <el-button
            type="warning"
            size="small"
            :disabled="!canSaveTemplate"
            @click="handleSaveTemplate"
          >
            <el-icon><DocumentAdd /></el-icon>
            保存为模板
          </el-button>
          <el-button
            type="success"
            size="small"
            @click="handleOpenTemplateEditor"
          >
            <el-icon><Plus /></el-icon>
            新建模板
          </el-button>
          <el-button
            type="primary"
            :loading="generating"
            size="small"
            class="generate-btn"
            @click="handleGenerate"
          >
            <el-icon><MagicStick /></el-icon>
            {{ generating ? "生成中..." : "开始生成" }}
          </el-button>
        </div>
      </div>
    </template>

    <el-form
      ref="formRef"
      :model="formData"
      :rules="rules"
      label-width="80px"
      class="compact-form"
    >
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="内容类型" prop="contentType">
            <el-select
              v-model="formData.contentType"
              placeholder="请选择内容类型"
              style="width: 100%"
            >
              <el-option
                v-for="type in contentTypes"
                :key="type.value"
                :label="type.label"
                :value="type.value"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="写作风格" prop="writingStyle">
            <el-select
              v-model="formData.writingStyle"
              placeholder="请选择写作风格"
              style="width: 100%"
            >
              <el-option
                v-for="style in writingStyles"
                :key="style.value"
                :label="style.label"
                :value="style.value"
              />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="目标平台" prop="targetPlatform">
            <el-select
              v-model="formData.targetPlatform"
              placeholder="请选择目标平台"
              style="width: 100%"
            >
              <el-option
                v-for="platform in platforms"
                :key="platform.value"
                :label="platform.label"
                :value="platform.value"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="字数要求" prop="wordCount">
            <el-input-number
              v-model="formData.wordCount"
              :min="100"
              :max="10000"
              :step="100"
              style="width: 100%"
              placeholder="请输入字数要求"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="24">
          <el-form-item label="AI模型" prop="aiModel">
            <AIModelSelector v-model="formData.aiModel" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="关键词" prop="keywords">
        <el-input
          v-model="formData.keywords"
          placeholder="请输入主题关键词，多个关键词用逗号分隔"
          type="textarea"
          :rows="2"
          aria-label="主题关键词"
        />
      </el-form-item>

      <el-form-item label="内容要求" prop="requirements">
        <el-input
          v-model="formData.requirements"
          placeholder="请输入具体的内容要求和风格偏好"
          type="textarea"
          :rows="4"
          aria-label="内容要求"
        />
      </el-form-item>

      <el-form-item label="高级选项">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-checkbox v-model="formData.includeImages"
              >包含图片建议</el-checkbox
            >
          </el-col>
          <el-col :span="8">
            <el-checkbox v-model="formData.includeTags">生成标签</el-checkbox>
          </el-col>
          <el-col :span="8">
            <el-checkbox v-model="formData.seoOptimized">SEO优化</el-checkbox>
          </el-col>
        </el-row>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup>
/**
 * GenerationForm - AI内容生成配置表单组件
 *
 * @component
 * @example
 * <GenerationForm
 *   v-model="formData"
 *   :generating="generating"
 *   @generate="handleGenerate"
 *   @save-template="handleSaveTemplate"
 * />
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("GenerationForm");
import { ref, computed } from "vue";
import {
  Setting,
  Collection,
  DocumentAdd,
  Plus,
  MagicStick,
} from "@element-plus/icons-vue";
import AIModelSelector from "@/components/AIModelSelector.vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 表单数据 */
  modelValue: {
    type: Object,
    required: true,
  },
  /** 是否正在生成 */
  generating: {
    type: Boolean,
    default: false,
  },
  /** 内容类型选项 */
  contentTypes: {
    type: Array,
    default: () => [
      { label: "文章", value: "article" },
      { label: "新闻", value: "news" },
      { label: "博客", value: "blog" },
      { label: "产品介绍", value: "product" },
      { label: "营销文案", value: "marketing" },
      { label: "技术文档", value: "technical" },
    ],
  },
  /** 写作风格选项 */
  writingStyles: {
    type: Array,
    default: () => [
      { label: "专业", value: "professional" },
      { label: "轻松", value: "casual" },
      { label: "正式", value: "formal" },
      { label: "创意", value: "creative" },
      { label: "幽默", value: "humorous" },
      { label: "学术", value: "academic" },
    ],
  },
  /** 平台选项 */
  platforms: {
    type: Array,
    default: () => [
      { label: "微信公众号", value: "wechat" },
      { label: "微博", value: "weibo" },
      { label: "知乎", value: "zhihu" },
      { label: "今日头条", value: "toutiao" },
      { label: "小红书", value: "xiaohongshu" },
      { label: "抖音", value: "douyin" },
    ],
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新表单数据 */
  "update:modelValue": (value) => true,
  /** 开始生成 */
  generate: () => true,
  /** 保存为模板 */
  "save-template": () => true,
  /** 打开模板库 */
  "open-template-library": () => true,
  /** 打开模板编辑器 */
  "open-template-editor": () => true,
});

// 表单引用
const formRef = ref();

// 表单数据（使用计算属性实现双向绑定）
const formData = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});

// 表单验证规则
const rules = {
  contentType: [
    { required: true, message: "请选择内容类型", trigger: "change" },
  ],
  writingStyle: [
    { required: true, message: "请选择写作风格", trigger: "change" },
  ],
  targetPlatform: [
    { required: true, message: "请选择目标平台", trigger: "change" },
  ],
  wordCount: [{ required: true, message: "请输入字数要求", trigger: "blur" }],
  keywords: [{ required: true, message: "请输入主题关键词", trigger: "blur" }],
  requirements: [
    { required: true, message: "请输入内容要求", trigger: "blur" },
  ],
};

// 是否可以保存为模板
const canSaveTemplate = computed(() => {
  return formData.value.keywords && formData.value.requirements;
});

/**
 * 处理生成
 */
const handleGenerate = async () => {
  try {
    await formRef.value.validate();
    emit("generate");
  } catch (error) {
    log.error("表单验证失败:", error);
  }
};

/**
 * 处理保存为模板
 */
const handleSaveTemplate = () => {
  emit("save-template");
};

/**
 * 处理打开模板库
 */
const handleOpenTemplateLibrary = () => {
  emit("open-template-library");
};

/**
 * 处理打开模板编辑器
 */
const handleOpenTemplateEditor = () => {
  emit("open-template-editor");
};

/**
 * 暴露验证方法
 */
defineExpose({
  validate: () => formRef.value.validate(),
});
</script>

<style scoped>
.modern-card-compact {
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  overflow: hidden;
}

.modern-card-compact :deep(.el-card__header) {
  padding: 0;
  border-bottom: none;
}

.modern-card-compact :deep(.el-card__body) {
  padding: 24px;
}

.dark .modern-card-compact {
  background: #1e293b;
  border-color: #334155;
}

.compact-form {
  margin-top: 20px;
}

.generate-btn {
  font-weight: 600;
}

:deep(.el-form-item__label) {
  font-weight: 500;
}
</style>
