<template>
  <el-dialog
    :model-value="visible"
    title="完整内容预览"
    width="80%"
    top="5vh"
    :close-on-click-modal="false"
    @update:model-value="$emit('update:visible', $event)"
  >
    <div v-if="content" class="full-content-preview">
      <div class="content-header">
        <h2>{{ content.title }}</h2>
        <div class="content-meta">
          <el-tag size="small">{{
            getContentTypeLabel(content.contentType)
          }}</el-tag>
          <el-tag size="small" type="success">{{
            getPlatformLabel(content.platform)
          }}</el-tag>
          <span class="meta-item">{{ content.wordCount }}字</span>
          <span class="meta-item"
            >质量评分: {{ content.qualityScore || "N/A" }}/100</span
          >
          <span class="meta-item">{{ formatDate(content.createdAt) }}</span>
        </div>
      </div>

      <div class="content-body">
        <div class="content-text">
          <RichTextEditor v-model="content.content" :read-only="true" />
        </div>
      </div>

      <div v-if="content.tags && content.tags.length > 0" class="content-tags">
        <h4>标签</h4>
        <el-tag v-for="tag in content.tags" :key="tag" class="tag-item">
          {{ tag }}
        </el-tag>
      </div>

      <div v-if="content.summary" class="content-summary">
        <h4>摘要</h4>
        <p>{{ content.summary }}</p>
      </div>
    </div>

    <template #footer>
      <el-button @click="$emit('close')">关闭</el-button>
      <el-button type="primary" @click="$emit('edit')">编辑内容</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
/**
 * PublishPreview - 发布预览组件
 *
 * @component
 * @example
 * <PublishPreview
 *   :content="selectedContent"
 *   :visible="previewVisible"
 *   @close="handleClose"
 *   @edit="handleEdit"
 * />
 */
import { formatDate } from "@/utils";
import RichTextEditor from "@/components/RichTextEditor.vue";

/**
 * @typedef {Object} Content
 * @property {string} id - 内容ID
 * @property {string} title - 标题
 * @property {string} content - 内容HTML
 * @property {string} contentType - 内容类型
 * @property {string} platform - 平台
 * @property {number} wordCount - 字数
 * @property {number} qualityScore - 质量评分
 * @property {string} createdAt - 创建时间
 * @property {Array<string>} tags - 标签列表
 * @property {string} summary - 摘要
 */

/**
 * Props定义
 */
const props = defineProps({
  /** 预览内容 */
  content: {
    type: Object,
    default: null,
  },
  /** 对话框可见性 */
  visible: {
    type: Boolean,
    default: false,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新可见性 */
  "update:visible": (value) => typeof value === "boolean",
  /** 关闭预览 */
  close: () => true,
  /** 编辑内容 */
  edit: () => true,
});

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
.full-content-preview {
  max-height: 70vh;
  overflow-y: auto;
}

.content-header {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid var(--theme-border-primary);
}

.content-header h2 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 20px;
  font-weight: 600;
}

.dark .content-header h2 {
  color: #e2e8f0;
}

.content-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.meta-item {
  font-size: 13px;
  color: #606266;
}

.dark .meta-item {
  color: #94a3b8;
}

.content-body {
  margin-bottom: 20px;
}

.content-text {
  font-size: 14px;
  /* 移除原有直接修饰 v-html 内容的样式，让 RichTextEditor 接管 */
  color: #303133;
}

.content-text :deep(h1),
.content-text :deep(h2),
.content-text :deep(h3) {
  margin: 20px 0 10px 0;
  color: #303133;
}

.dark .content-text :deep(h1),
.dark .content-text :deep(h2),
.dark .content-text :deep(h3) {
  color: #e2e8f0;
}

.content-text :deep(p) {
  margin: 10px 0;
}

.content-text :deep(ul),
.content-text :deep(ol) {
  margin: 10px 0;
  padding-left: 20px;
}

.content-tags,
.content-summary {
  margin-bottom: 20px;
  padding: 15px;
  background: var(--theme-bg-secondary);
  border-radius: 8px;
}

.content-tags h4,
.content-summary h4 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 14px;
  font-weight: 600;
}

.dark .content-tags h4,
.dark .content-summary h4 {
  color: #e2e8f0;
}

.content-summary p {
  margin: 0;
  font-size: 14px;
  line-height: 1.6;
  color: #606266;
}

.dark .content-summary p {
  color: #94a3b8;
}

.tag-item {
  margin-right: 6px;
  margin-bottom: 4px;
}
</style>
