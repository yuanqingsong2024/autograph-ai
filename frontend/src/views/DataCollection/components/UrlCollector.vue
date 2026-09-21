<template>
  <div class="url-collector">
    <div class="section-header">
      <el-icon><Link /></el-icon>
      <span>URL采集</span>
      <el-tooltip
        content="输入要采集的网页URL，支持批量输入，每行一个URL"
        placement="top"
      >
        <el-icon class="help-icon"><QuestionFilled /></el-icon>
      </el-tooltip>
    </div>

    <!-- 需求 7.1: 简化URL输入区域布局 -->
    <div class="url-input-wrapper">
      <div class="url-input-container">
        <!-- 批量输入提示 - 需求 7.1, 7.2 -->
        <div class="batch-input-hint">
          <el-icon><InfoFilled /></el-icon>
          <span
            >支持批量输入：每行一个URL，或使用换行符、逗号、分号分隔多个URL</span
          >
        </div>

        <el-input
          ref="inputRef"
          v-model="urlInput"
          placeholder="输入URL地址，支持批量输入（每行一个）&#10;例如：&#10;https://example.com/article1&#10;https://example.com/article2"
          type="textarea"
          :rows="4"
          :autosize="{ minRows: 3, maxRows: 8 }"
          aria-label="自定义采集URL"
          class="url-textarea"
          @input="handleInput"
          @blur="validateUrls"
        />

        <!-- URL计数和验证状态 -->
        <div class="url-status-bar">
          <div class="url-count">
            <el-icon><Document /></el-icon>
            <span>{{ urlCount }} 个URL</span>
            <span
              v-if="validUrlCount !== urlCount && urlCount > 0"
              class="valid-count"
            >
              （{{ validUrlCount }} 个有效）
            </span>
          </div>

          <div
            v-if="validationMessage"
            class="validation-status"
            :class="validationStatus"
          >
            <el-icon>
              <component
                :is="
                  validationStatus === 'success' ? SuccessFilled : WarningFilled
                "
              />
            </el-icon>
            <span>{{ validationMessage }}</span>
          </div>
        </div>
      </div>

      <!-- 操作按钮区 - 优化布局 -->
      <div class="url-actions-bar">
        <div class="actions-left">
          <el-button
            type="primary"
            :loading="collecting"
            :disabled="!hasValidUrls || collecting"
            @click="handleCollect"
          >
            <el-icon><VideoPlay /></el-icon>
            {{ collecting ? "采集中..." : "开始采集" }}
          </el-button>

          <el-button :disabled="!urlInput" @click="clearUrls">
            <el-icon><Delete /></el-icon>
            清空
          </el-button>
        </div>

        <div class="actions-right">
          <el-button text @click="showExamples = !showExamples">
            <el-icon><InfoFilled /></el-icon>
            {{ showExamples ? "收起示例" : "查看示例" }}
          </el-button>
        </div>
      </div>
    </div>

    <!-- URL示例 - 折叠面板 -->
    <el-collapse-transition>
      <div v-if="showExamples" class="url-examples">
        <div class="examples-header">
          <el-icon><Promotion /></el-icon>
          <span>支持的URL格式示例</span>
        </div>
        <div class="example-list">
          <div
            v-for="(example, index) in urlExamples"
            :key="index"
            class="example-item"
            @click="addExample(example.url)"
          >
            <span class="example-label">{{ example.label }}</span>
            <span class="example-url">{{ example.url }}</span>
            <el-icon class="add-icon"><Plus /></el-icon>
          </div>
        </div>
      </div>
    </el-collapse-transition>

    <!-- 已解析的URL列表 -->
    <div v-if="parsedUrls.length > 0" class="parsed-urls">
      <div class="parsed-header">
        <span>已解析的URL ({{ validUrlCount }}/{{ urlCount }})</span>
        <el-button type="primary" link size="small" @click="validateUrls">
          <el-icon><Refresh /></el-icon>
          重新验证
        </el-button>
      </div>
      <div class="url-list">
        <div
          v-for="(url, index) in parsedUrls"
          :key="index"
          class="url-item"
          :class="{ invalid: !url.valid }"
        >
          <el-icon :class="url.valid ? 'valid-icon' : 'invalid-icon'">
            <component :is="url.valid ? SuccessFilled : WarningFilled" />
          </el-icon>
          <div class="url-content">
            <span class="url-text" :title="url.url">{{ url.url }}</span>
            <!-- 需求 7.3: 显示验证错误提示 -->
            <span v-if="!url.valid" class="url-error">
              {{ getUrlValidationError(url.url) }}
            </span>
          </div>
          <el-button type="danger" link size="small" @click="removeUrl(index)">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * UrlCollector - URL采集组件
 *
 * 功能：
 * - 支持多URL输入（每行一个）
 * - 实时URL格式验证
 * - URL采集按钮
 *
 * @component
 * @example
 * <UrlCollector
 *   v-model="customUrl"
 *   :collecting="isCollecting"
 *   @collect="handleCollect"
 *   @validation-change="handleValidation"
 * />
 */

import { ref, computed, watch } from "vue";
import {
  Link,
  QuestionFilled,
  Document,
  VideoPlay,
  Delete,
  InfoFilled,
  Promotion,
  Refresh,
  Close,
  SuccessFilled,
  WarningFilled,
  Plus,
} from "@element-plus/icons-vue";
import {
  isValidUrl,
  parseUrlsFromInput,
  getUrlValidationError,
} from "@/utils/url-parser";

/**
 * Props定义
 */
const props = defineProps({
  /** URL字符串（多个URL用换行分隔） */
  modelValue: {
    type: String,
    default: "",
  },
  /** 最大URL数量 */
  maxUrls: {
    type: Number,
    default: 10,
  },
  /** 是否在输入时验证 */
  validateOnInput: {
    type: Boolean,
    default: true,
  },
  /** 是否正在采集 */
  collecting: {
    type: Boolean,
    default: false,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新URL值 */
  "update:modelValue": (value) => typeof value === "string",
  /** 采集URL */
  collect: (urls) => Array.isArray(urls),
  /** 验证状态变化 */
  "validation-change": (result) => true,
});

// 组件状态
const inputRef = ref();
const showExamples = ref(false);
const validationStatus = ref("");
const validationMessage = ref("");

// URL输入（双向绑定）
const urlInput = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});

// URL示例
const urlExamples = [
  { label: "微博热搜", url: "https://weibo.com/hot/search" },
  { label: "知乎热榜", url: "https://www.zhihu.com/hot" },
  { label: "百度新闻", url: "https://news.baidu.com" },
  { label: "今日头条", url: "https://www.toutiao.com" },
];

// URL解析和验证函数从 @/utils/url-parser 导入
// 需求 7.2: 批量URL解析
// 需求 7.3: URL格式验证

// 解析后的URL列表 - 需求 7.2
const parsedUrls = computed(() => {
  if (!urlInput.value) return [];

  const urls = parseUrlsFromInput(urlInput.value);

  return urls.map((url) => ({
    url,
    valid: isValidUrl(url),
  }));
});

// URL计数
const urlCount = computed(() => parsedUrls.value.length);

// 有效URL计数
const validUrlCount = computed(
  () => parsedUrls.value.filter((u) => u.valid).length,
);

// 是否有有效URL
const hasValidUrls = computed(() => validUrlCount.value > 0);

/**
 * 处理输入
 */
const handleInput = () => {
  if (props.validateOnInput) {
    validateUrls();
  }
};

// 详细的验证错误信息 - 需求 7.3
// getUrlValidationError 函数从 @/utils/url-parser 导入
const validationErrors = computed(() => {
  if (!urlInput.value) return [];

  return parsedUrls.value
    .filter((u) => !u.valid)
    .map((u) => ({
      url: u.url,
      error: getUrlValidationError(u.url),
    }));
});

/**
 * 验证所有URL - 需求 7.3
 */
const validateUrls = () => {
  if (!urlInput.value) {
    validationStatus.value = "";
    validationMessage.value = "";
    emitValidationChange(true, []);
    return;
  }

  const urls = parsedUrls.value;
  const invalidUrls = urls.filter((u) => !u.valid);

  if (urls.length === 0) {
    validationStatus.value = "";
    validationMessage.value = "";
    emitValidationChange(true, []);
    return;
  }

  if (urls.length > props.maxUrls) {
    validationStatus.value = "error";
    validationMessage.value = `最多支持 ${props.maxUrls} 个URL，当前 ${urls.length} 个`;
    emitValidationChange(
      false,
      urls.filter((u) => u.valid).map((u) => u.url),
    );
    return;
  }

  if (invalidUrls.length > 0) {
    validationStatus.value = "error";
    // 提供更详细的错误信息
    if (invalidUrls.length === 1) {
      const error = getUrlValidationError(invalidUrls[0].url);
      validationMessage.value = error || "发现 1 个无效URL";
    } else {
      validationMessage.value = `发现 ${invalidUrls.length} 个无效URL`;
    }
    emitValidationChange(
      false,
      urls.filter((u) => u.valid).map((u) => u.url),
    );
    return;
  }

  validationStatus.value = "success";
  validationMessage.value = `已验证 ${urls.length} 个有效URL`;
  emitValidationChange(
    true,
    urls.map((u) => u.url),
  );
};

/**
 * 发送验证状态变化事件
 */
const emitValidationChange = (valid, urls) => {
  emit("validation-change", {
    valid,
    urls,
    count: urls.length,
  });
};

/**
 * 清空URL
 */
const clearUrls = () => {
  urlInput.value = "";
  validationStatus.value = "";
  validationMessage.value = "";
  emitValidationChange(true, []);
};

/**
 * 移除指定URL - 需求 7.2
 * 从解析后的URL列表中移除指定索引的URL
 */
const removeUrl = (index) => {
  const urls = parseUrlsFromInput(urlInput.value);
  urls.splice(index, 1);
  // 重新组合为换行分隔的字符串
  urlInput.value = urls.join("\n");
  validateUrls();
};

/**
 * 添加示例URL
 */
const addExample = (url) => {
  if (urlInput.value) {
    urlInput.value += "\n" + url;
  } else {
    urlInput.value = url;
  }
  validateUrls();
};

/**
 * 处理采集
 */
const handleCollect = () => {
  const validUrls = parsedUrls.value.filter((u) => u.valid).map((u) => u.url);

  if (validUrls.length > 0) {
    emit("collect", validUrls);
  }
};

/**
 * 聚焦输入框
 */
const focus = () => {
  inputRef.value?.focus();
};

// 暴露方法给父组件
defineExpose({
  focus,
  validateUrls,
  clearUrls,
});
</script>

<style scoped>
.url-collector {
  width: 100%;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.section-header .el-icon {
  font-size: 16px;
  color: var(--el-color-primary);
}

.help-icon {
  font-size: 14px;
  color: #909399;
  cursor: help;
  transition: all 0.3s ease;
}

.help-icon:hover {
  color: #667eea;
  transform: scale(1.1);
}

/* 需求 7.1: 简化URL输入区域布局 */
.url-input-wrapper {
  width: 100%;
}

.url-input-container {
  width: 100%;
}

/* 批量输入提示 - 需求 7.1 */
.batch-input-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  padding: 8px 12px;
  background: var(--el-color-primary-light-9);
  border-radius: 6px;
  font-size: 12px;
  color: var(--el-color-primary);
}

.batch-input-hint .el-icon {
  font-size: 14px;
}

.url-textarea :deep(.el-textarea__inner) {
  font-family: "Monaco", "Menlo", "Ubuntu Mono", monospace;
  font-size: 13px;
  line-height: 1.6;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.url-textarea :deep(.el-textarea__inner):focus {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.15);
}

.url-status-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
  font-size: 12px;
}

.url-count {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--el-text-color-secondary);
}

.url-count .el-icon {
  font-size: 14px;
}

.valid-count {
  color: var(--el-color-success);
}

.validation-status {
  display: flex;
  align-items: center;
  gap: 4px;
}

.validation-status.success {
  color: var(--el-color-success);
}

.validation-status.error {
  color: var(--el-color-danger);
}

/* 操作按钮区 - 优化布局 */
.url-actions-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--el-border-color-lighter);
}

.actions-left {
  display: flex;
  gap: 8px;
}

.actions-right {
  display: flex;
  align-items: center;
}

/* URL示例区域 */
.url-examples {
  margin-top: 12px;
  padding: 12px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  animation: slideDown 0.3s ease;
}

@keyframes slideDown {
  from {
    opacity: 0;
    transform: translateY(-8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.examples-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 10px;
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-secondary);
}

.example-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 8px;
}

.example-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
  background: var(--el-bg-color);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s ease;
  position: relative;
}

.example-item:hover {
  background: var(--el-color-primary-light-9);
  transform: translateY(-2px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.example-item .add-icon {
  position: absolute;
  top: 8px;
  right: 8px;
  font-size: 14px;
  color: var(--el-color-primary);
  opacity: 0;
  transition: opacity 0.3s ease;
}

.example-item:hover .add-icon {
  opacity: 1;
}

.example-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.example-url {
  font-size: 11px;
  color: var(--el-color-primary);
  font-family: monospace;
  word-break: break-all;
  opacity: 0.8;
}

.parsed-urls {
  margin-top: 16px;
  padding: 12px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
}

.parsed-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.url-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 200px;
  overflow-y: auto;
}

.url-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: var(--el-bg-color);
  border-radius: 6px;
  transition: all 0.3s ease;
}

.url-item:hover {
  background: var(--el-fill-color);
}

.url-item.invalid {
  background: var(--el-color-danger-light-9);
}

.valid-icon {
  color: var(--el-color-success);
  font-size: 14px;
}

.invalid-icon {
  color: var(--el-color-danger);
  font-size: 14px;
}

.url-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.url-text {
  font-size: 12px;
  font-family: monospace;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 需求 7.3: URL验证错误提示样式 */
.url-error {
  font-size: 11px;
  color: var(--el-color-danger);
  font-family: inherit;
}

/* 深色主题适配 */
.dark .section-header {
  border-bottom-color: var(--el-border-color-darker);
}

.dark .batch-input-hint {
  background: rgba(64, 158, 255, 0.15);
  color: #60a5fa;
}

.dark .url-textarea :deep(.el-textarea__inner):focus {
  box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.2);
}

.dark .url-status-bar {
  background: rgba(255, 255, 255, 0.05);
}

.dark .url-actions-bar {
  border-top-color: var(--el-border-color-darker);
}

.dark .url-examples {
  background: rgba(255, 255, 255, 0.03);
}

.dark .example-item {
  background: rgba(255, 255, 255, 0.05);
}

.dark .example-item:hover {
  background: rgba(102, 126, 234, 0.15);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

.dark .parsed-urls {
  background: rgba(255, 255, 255, 0.03);
}

.dark .url-item {
  background: rgba(255, 255, 255, 0.05);
}

.dark .url-item:hover {
  background: rgba(255, 255, 255, 0.08);
}

.dark .url-item.invalid {
  background: rgba(245, 108, 108, 0.15);
}

/* 响应式布局 - 需求 8.1 */
@media (max-width: 768px) {
  .url-actions-bar {
    flex-direction: column;
    gap: 12px;
  }

  .actions-left {
    width: 100%;
    justify-content: center;
  }

  .actions-left .el-button {
    flex: 1;
  }

  .actions-right {
    width: 100%;
    justify-content: center;
  }

  .example-list {
    grid-template-columns: 1fr;
  }
}
</style>
