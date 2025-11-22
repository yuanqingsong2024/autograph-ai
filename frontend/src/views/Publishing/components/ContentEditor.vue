<template>
  <div class="content-editor">
    <el-form-item label="选择内容" prop="contentId" class="content-select-item">
      <el-select
        :model-value="contentId"
        placeholder="请选择要发布的内容"
        class="content-select-narrow"
        @update:model-value="handleContentChange"
      >
        <el-option
          v-for="content in availableContents"
          :key="content.id"
          :label="content.title"
          :value="content.id"
        >
          <div class="content-option">
            <div class="content-title">{{ content.title }}</div>
            <div class="content-meta">
              <el-tag size="small" type="info">
                {{ getContentTypeLabel(content.contentType) }}
              </el-tag>
              <el-tag size="small" type="success">
                {{ getPlatformLabel(content.platform) }}
              </el-tag>
              <span class="meta-text">{{ content.wordCount }}字</span>
              <span class="meta-text">{{ formatDate(content.createdAt) }}</span>
            </div>
          </div>
        </el-option>
      </el-select>
    </el-form-item>

    <el-form-item label="发布时间" prop="publishTime">
      <el-radio-group
        :model-value="publishType"
        @update:model-value="$emit('update:publishType', $event)"
      >
        <el-radio label="immediate">立即发布</el-radio>
        <el-radio label="scheduled">定时发布</el-radio>
      </el-radio-group>
      <el-date-picker
        v-if="publishType === 'scheduled'"
        :model-value="publishTime"
        type="datetime"
        placeholder="选择发布时间"
        format="YYYY-MM-DD HH:mm:ss"
        value-format="YYYY-MM-DD HH:mm:ss"
        style="margin-left: 20px; min-width: 200px; max-width: 300px; flex: 1"
        @update:model-value="$emit('update:publishTime', $event)"
      />
    </el-form-item>

    <el-form-item label="发布选项">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-checkbox
            :model-value="autoOptimize"
            @update:model-value="$emit('update:autoOptimize', $event)"
          >
            自动优化内容
          </el-checkbox>
        </el-col>
        <el-col :span="8">
          <el-checkbox
            :model-value="addWatermark"
            @update:model-value="$emit('update:addWatermark', $event)"
          >
            添加水印
          </el-checkbox>
        </el-col>
        <el-col :span="8">
          <el-checkbox
            :model-value="enableComments"
            @update:model-value="$emit('update:enableComments', $event)"
          >
            开启评论
          </el-checkbox>
        </el-col>
      </el-row>
    </el-form-item>

    <el-form-item label="发布备注">
      <el-input
        :model-value="notes"
        type="textarea"
        :rows="3"
        placeholder="添加发布备注（可选）"
        @update:model-value="$emit('update:notes', $event)"
      />
    </el-form-item>
  </div>
</template>

<script setup>
/**
 * ContentEditor - 发布内容编辑器组件
 *
 * @component
 * @example
 * <ContentEditor
 *   v-model:content-id="contentId"
 *   v-model:publish-type="publishType"
 *   v-model:publish-time="publishTime"
 *   v-model:auto-optimize="autoOptimize"
 *   v-model:add-watermark="addWatermark"
 *   v-model:enable-comments="enableComments"
 *   v-model:notes="notes"
 *   :available-contents="contents"
 *   @content-select="handleContentSelect"
 * />
 */
import { formatDate } from "@/utils";

/**
 * @typedef {Object} Content
 * @property {string} id - 内容ID
 * @property {string} title - 内容标题
 * @property {string} contentType - 内容类型
 * @property {string} platform - 平台
 * @property {number} wordCount - 字数
 * @property {string} createdAt - 创建时间
 */

/**
 * Props定义
 */
const props = defineProps({
  /** 选中的内容ID */
  contentId: {
    type: String,
    default: "",
  },
  /** 发布类型 */
  publishType: {
    type: String,
    default: "immediate",
  },
  /** 发布时间 */
  publishTime: {
    type: String,
    default: "",
  },
  /** 自动优化 */
  autoOptimize: {
    type: Boolean,
    default: true,
  },
  /** 添加水印 */
  addWatermark: {
    type: Boolean,
    default: false,
  },
  /** 开启评论 */
  enableComments: {
    type: Boolean,
    default: true,
  },
  /** 备注 */
  notes: {
    type: String,
    default: "",
  },
  /** 可用内容列表 */
  availableContents: {
    type: Array,
    default: () => [],
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新内容ID */
  "update:contentId": (value) => typeof value === "string",
  /** 更新发布类型 */
  "update:publishType": (value) => typeof value === "string",
  /** 更新发布时间 */
  "update:publishTime": (value) => typeof value === "string",
  /** 更新自动优化 */
  "update:autoOptimize": (value) => typeof value === "boolean",
  /** 更新添加水印 */
  "update:addWatermark": (value) => typeof value === "boolean",
  /** 更新开启评论 */
  "update:enableComments": (value) => typeof value === "boolean",
  /** 更新备注 */
  "update:notes": (value) => typeof value === "string",
  /** 内容选择事件 */
  "content-select": (contentId) => typeof contentId === "string",
});

// 处理内容变化
const handleContentChange = (value) => {
  emit("update:contentId", value);
  emit("content-select", value);
};

// 辅助方法
const getContentTypeLabel = (value) => {
  const types = {
    article: "文章",
    social: "社交媒体",
    video: "视频脚本",
    product: "产品描述",
    news: "新闻",
    blog: "博客",
  };
  return types[value] || value;
};

const getPlatformLabel = (value) => {
  const platforms = {
    weibo: "微博",
    wechat: "微信",
    douyin: "抖音",
    xiaohongshu: "小红书",
    zhihu: "知乎",
  };
  return platforms[value] || value;
};
</script>

<style scoped>
.content-editor {
  width: 100%;
}

/* 第一个表单项增加上边距 */
.content-select-item {
  margin-top: 20px !important;
}

/* 选择内容框宽度限制 */
.content-select-narrow {
  width: 50% !important;
  max-width: 600px !important;
}

.content-option {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.content-title {
  font-weight: 500;
  color: var(--theme-text-primary);
  font-size: 14px;
}

.content-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.meta-text {
  font-size: 12px;
  color: var(--theme-text-tertiary);
}

:deep(.el-form-item) {
  margin-bottom: 18px !important;
}

:deep(.el-form-item:last-child) {
  margin-bottom: 0 !important;
}

:deep(.el-form-item__label) {
  padding-bottom: 8px !important;
  font-size: 14px !important;
  font-weight: 600 !important;
  color: #374151 !important;
  line-height: 1.5 !important;
}

.dark :deep(.el-form-item__label) {
  color: #e2e8f0 !important;
}

:deep(.el-input),
:deep(.el-select),
:deep(.el-date-picker) {
  .el-input__wrapper {
    padding: 10px 14px !important;
    border-radius: 8px !important;
  }
}

:deep(.el-textarea) {
  .el-textarea__inner {
    padding: 12px 14px !important;
    border-radius: 8px !important;
    line-height: 1.6 !important;
    min-height: 100px !important;
  }
}

:deep(.el-checkbox) {
  margin-right: 0 !important;
  padding: 8px 12px !important;
  border-radius: 8px !important;
  transition: all 0.3s ease;
}

:deep(.el-checkbox:hover) {
  background-color: #f3f4f6;
}

.dark :deep(.el-checkbox:hover) {
  background-color: #1e293b;
}

:deep(.el-checkbox__label) {
  font-size: 14px;
  font-weight: 500;
  color: #374151;
  padding-left: 10px;
}

.dark :deep(.el-checkbox__label) {
  color: #e2e8f0;
}

:deep(.el-radio) {
  margin-right: 20px !important;
}

:deep(.el-radio__label) {
  font-size: 14px;
  font-weight: 500;
  color: #374151;
}

.dark :deep(.el-radio__label) {
  color: #e2e8f0;
}
</style>
